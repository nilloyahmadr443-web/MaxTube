// MaxTube panel ↔ maxottify.com (owner 2026-12-10).
// 1) The shop asks for new access codes: maxottify.com signs each request with its own Ed25519 key (kept in the
//    shop's database); the panel only stores the PUBLIC key, fetched from https://maxottify.com/api/maxtube/key
//    when the owner presses "সংযোগ করুন". No shared password lives anywhere.
// 2) MeeTube watcher: a cron every minute looks at the newest MeeTube / MeeTube TV release and, when it changes,
//    starts the GitHub build of MaxTube (needs a GitHub token the owner pastes once; never shown again).
import { makeCode, showCode } from "./license.js";

const SHOP_KEY_URL = "https://maxottify.com/api/maxtube/key";
const REPO = "nilloyahmadr443-web/MaxTube";
const WORKFLOW = "build.yml";
const UPSTREAMS = [
  ["meetube", "yashoncode/meetube", /^v\d+\.\d+\.\d+$/],
  ["tv", "yashoncode/meetube-tv", /^tv-v\d+\.\d+\.\d+$/],
];
export const SHOP_TABLES = [
  `CREATE TABLE IF NOT EXISTS shop_nonce (n TEXT PRIMARY KEY, at INTEGER)`,
];
export const MAX_BATCH = 1000;

const json = (o, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const b64 = (u8) => btoa(String.fromCharCode(...u8));
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

async function getKv(env, k) {
  const r = await env.DB.prepare("SELECT v FROM kv WHERE k=?").bind(k).first();
  try { return r ? JSON.parse(r.v) : null; } catch { return null; }
}
async function setKv(env, k, v) {
  await env.DB.prepare("INSERT INTO kv (k, v) VALUES (?1, ?2) ON CONFLICT(k) DO UPDATE SET v=excluded.v").bind(k, JSON.stringify(v)).run();
}

/** Creates `count` new unused codes worth `days` days; returns them as MT-XXXXX-XXXXX. */
export async function createCodes(env, days, count, note) {
  const now = Date.now();
  const codes = new Set();
  while (codes.size < count) codes.add(makeCode());
  const list = [...codes];
  const stmts = [];
  for (let i = 0; i < list.length; i += 20) { // 20 rows × 4 values = 80 bound values per statement (D1 limit 100)
    const part = list.slice(i, i + 20);
    stmts.push(env.DB.prepare(`INSERT OR IGNORE INTO lic_codes (code, days, note, created_at) VALUES ${part.map(() => "(?, ?, ?, ?)").join(",")}`)
      .bind(...part.flatMap((c) => [c, days, note, now])));
  }
  await env.DB.batch(stmts);
  // keep only the ones really stored (a clash with an existing code is practically impossible, but never hand one out twice)
  const kept = [];
  for (let i = 0; i < list.length; i += 90) {
    const part = list.slice(i, i + 90);
    const r = await env.DB.prepare(`SELECT code FROM lic_codes WHERE created_at = ? AND code IN (${part.map(() => "?").join(",")})`)
      .bind(now, ...part).all();
    kept.push(...r.results.map((x) => x.code));
  }
  return kept.map(showCode);
}

// ---------- shop API ----------
export async function shopCodes(req, env) {
  const shop = await getKv(env, "shop");
  if (!shop || !shop.pub) return json({ error: "not_connected" }, 403);
  const raw = await req.text();
  if (raw.length > 2000) return json({ error: "too_big" }, 413);
  let sig;
  try { sig = unb64(req.headers.get("x-maxtube-sig") || ""); } catch { sig = new Uint8Array(); }
  let ok = false;
  try {
    const key = await crypto.subtle.importKey("raw", unb64(shop.pub), { name: "Ed25519" }, false, ["verify"]);
    ok = sig.length === 64 && await crypto.subtle.verify({ name: "Ed25519" }, key, sig, new TextEncoder().encode(raw));
  } catch { ok = false; }
  if (!ok) return json({ error: "bad_signature" }, 401);
  let b;
  try { b = JSON.parse(raw); } catch { return json({ error: "bad_json" }, 400); }
  const now = Date.now();
  if (!Number.isFinite(b.ts) || Math.abs(now - b.ts) > 5 * 60000) return json({ error: "stale", now }, 401);
  if (typeof b.nonce !== "string" || !/^[A-Za-z0-9_-]{16,64}$/.test(b.nonce)) return json({ error: "bad_nonce" }, 400);
  const fresh = await env.DB.prepare("INSERT OR IGNORE INTO shop_nonce (n, at) VALUES (?, ?)").bind(b.nonce, now).run();
  if (!fresh.meta || fresh.meta.changes !== 1) return json({ error: "replay" }, 409);
  await env.DB.prepare("DELETE FROM shop_nonce WHERE at < ?").bind(now - 3600000).run();
  if (!Number.isInteger(b.days) || b.days < 1 || b.days > 3650) return json({ error: "bad_days" }, 400);
  if (!Number.isInteger(b.count) || b.count < 1 || b.count > MAX_BATCH) return json({ error: "bad_count" }, 400);
  const note = String(b.note ?? "maxottify.com").replace(/[\u0000-\u001f]/g, "").trim().slice(0, 80);
  const codes = await createCodes(env, b.days, b.count, note);
  return json({ codes, days: b.days });
}

// ---------- MeeTube watcher ----------
async function latestTag(name, repo, re, token) {
  const h = { "user-agent": "maxtube-panel", accept: "application/vnd.github+json" };
  if (token) h.authorization = `Bearer ${token}`;
  if (!token) {
    // without a token GitHub allows only 60 API calls an hour per address: use the public release feed
  } else if (name === "meetube") {
    const r = await fetch(`https://api.github.com/repos/${repo}/releases/latest`, { headers: h });
    if (r.ok) {
      const t = (await r.json()).tag_name;
      return re.test(t || "") ? t : null;
    }
  } else {
    const r = await fetch(`https://api.github.com/repos/${repo}/releases?per_page=30`, { headers: h });
    if (r.ok) {
      const t = (await r.json()).find((x) => !x.draft && !x.prerelease && re.test(x.tag_name || ""));
      return t ? t.tag_name : null;
    }
  }
  // no token / rate limited: the public release feed
  const f = await fetch(`https://github.com/${repo}/releases.atom`, { headers: { "user-agent": "maxtube-panel" } });
  if (!f.ok) return null;
  const xml = await f.text();
  for (const m of xml.matchAll(/\/releases\/tag\/([^"<>\s]+)/g)) {
    const t = decodeURIComponent(m[1]);
    if (re.test(t)) return t;
  }
  return null;
}

async function dispatch(token) {
  const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST",
    headers: { "user-agent": "maxtube-panel", accept: "application/vnd.github+json", authorization: `Bearer ${token}`, "content-type": "application/json" },
    body: JSON.stringify({ ref: "main" }),
  });
  return r.status === 204 ? null : `github_${r.status}`;
}

/** Runs every minute (and from the panel's "এখনই দেখুন"). */
export async function watchTick(env, force = false) {
  const w = (await getKv(env, "watch")) || {};
  const now = Date.now();
  const seen = {};
  let changed = false;
  for (const [name, repo, re] of UPSTREAMS) {
    try {
      const t = await latestTag(name, repo, re, w.token);
      if (!t) continue;
      seen[name] = t;
      if (w[name] && w[name] !== t) changed = true;
      w[name] = t;
    } catch { /* try again next minute */ }
  }
  w.last_check = now;
  if (changed) w.pending = { at: now, tags: seen };
  if (w.pending || force) {
    if (!w.token) {
      w.last_error = "no_token";
    } else {
      const err = await dispatch(w.token);
      if (err) {
        w.last_error = err;
      } else {
        w.last_dispatch = { at: now, tags: seen, why: w.pending ? "new" : "manual" };
        w.pending = null;
        w.last_error = null;
      }
    }
  }
  await setKv(env, "watch", w);
  return w;
}

function watchView(w) {
  return {
    has_token: !!(w && w.token), meetube: w?.meetube || null, tv: w?.tv || null, last_check: w?.last_check || 0,
    last_dispatch: w?.last_dispatch || null, pending: !!w?.pending, last_error: w?.last_error || null,
  };
}

// ---------- admin (caller checked the session) ----------
export async function adminShop(req, env, path, b) {
  if (path === "/api/admin/shop" && req.method === "GET") {
    const shop = await getKv(env, "shop");
    return json({ connected: !!(shop && shop.pub), at: shop?.at || 0, watch: watchView(await getKv(env, "watch")) });
  }
  if (path === "/api/admin/shop/connect" && req.method === "POST") {
    const r = await fetch(SHOP_KEY_URL, { headers: { "user-agent": "maxtube-panel" } });
    if (!r.ok) return json({ error: "shop_unreachable", status: r.status }, 502);
    let k;
    try { k = (await r.json()).key; } catch { k = null; }
    let raw;
    try { raw = unb64(k || ""); } catch { raw = new Uint8Array(); }
    if (raw.length !== 32) return json({ error: "bad_key" }, 502);
    await setKv(env, "shop", { pub: b64(raw), at: Date.now() });
    return json({ connected: true });
  }
  if (path === "/api/admin/shop" && req.method === "DELETE") {
    await env.DB.prepare("DELETE FROM kv WHERE k='shop'").run();
    return json({ connected: false });
  }
  if (path === "/api/admin/watch" && req.method === "PUT") {
    const w = (await getKv(env, "watch")) || {};
    const t = String(b.token ?? "").trim();
    if (!t) {
      delete w.token;
    } else {
      if (!/^[A-Za-z0-9_]{20,255}$/.test(t)) return json({ error: "bad_token" }, 400);
      const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}`, {
        headers: { "user-agent": "maxtube-panel", accept: "application/vnd.github+json", authorization: `Bearer ${t}` },
      });
      if (!r.ok) return json({ error: "token_rejected", status: r.status }, 400);
      w.token = t;
    }
    await setKv(env, "watch", w);
    return json({ watch: watchView(w) });
  }
  if (path === "/api/admin/watch/run" && req.method === "POST") {
    return json({ watch: watchView(await watchTick(env, b.build === true)) });
  }
  return null;
}
