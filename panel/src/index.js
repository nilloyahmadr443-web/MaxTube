// MaxTube admin panel (Cloudflare Worker + D1).
// App side: POST /api/app/hello (anonymous install id + app/phone info) -> settings + notice.
// Owner side: /  (panel page), /app.js, /api/admin/* behind ADMIN_PASSWORD (secret) and an
// HMAC session cookie (SESSION_KEY secret). Nothing personal is stored: a random install id,
// app version, Android version, phone model, language and the country Cloudflare sees.
import { PAGE, SCRIPT } from "./page.js";
import { ICON_PNG } from "./icons.js";
import { MM_ITEMS, mmRule } from "./mm.js";
import { LICENSE_TABLES, appLicense, appRedeem, adminLicense } from "./license.js";
import { SHOP_TABLES, shopCodes, watchTick, adminShop } from "./shop.js";

export const ICONS = ["Default", "Classic", "Fantasy", "GlassHeart", "Ruby", "Play", "PlayDark", "Blaze",
  "RedCrt", "Chrome", "PixelPlay", "StarryNight", "ViceCity"];

const DAY = 86400000;
const BD = 6 * 3600000;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const LATEST_URL = "https://github.com/nilloyahmadr443-web/MaxTube/releases/latest/download/maxtube.json";

export const DEFAULT_CONFIG = {
  settings: {
    theme: { v: "system", rev: 0 },
    accent: { v: 0, rev: 0 },
    liquid: { v: true, rev: 0 },
    splash: { v: 1, rev: 0 },
    buffer: { v: "highest", rev: 0 },
    icon: { v: "Default", rev: 0 },
    icon_bg: { v: "", rev: 0 },
    mtb_brand_name: { v: true, rev: 0 },
    mts_brand_label: { v: "", rev: 0 },
    // MaxMusic (the music side): see mm.js
    ...Object.fromEntries(MM_ITEMS.map((i) => [i.k, { v: i.def, rev: 0 }])),
  },
  notice: null,
  profile: null,
  ping_minutes: 10,
};

const SETTING_RULES = {
  theme: (v) => ["system", "light", "dark"].includes(v),
  accent: (v) => Number.isInteger(v) && v >= 0 && v <= 7,
  liquid: (v) => typeof v === "boolean",
  splash: (v) => Number.isInteger(v) && v >= 0 && v <= 5,
  buffer: (v) => ["low", "medium", "high", "highest"].includes(v),
  // MeeTube's built-in launcher icons (AppIcon.ICONS) and their plates ("" = black).
  icon: (v) => ICONS.includes(v),
  icon_bg: (v) => ["", "White", "Red", "Glass"].includes(v),
  mtb_brand_name: (v) => typeof v === "boolean",
  mts_brand_label: (v) => typeof v === "string" && v.length <= 15 && !/[\u0000-\u001f]/.test(v),
  ...Object.fromEntries(MM_ITEMS.map((i) => [i.k, mmRule(i)])),
};

let ready = false;
async function init(env) {
  if (ready) return;
  await env.DB.batch([
    env.DB.prepare(`CREATE TABLE IF NOT EXISTS devices (id TEXT PRIMARY KEY, first_seen INTEGER, last_seen INTEGER,
      vc INTEGER, vn TEXT, sdk INTEGER, model TEXT, lang TEXT, country TEXT, starts INTEGER DEFAULT 0, pings INTEGER DEFAULT 0)`),
    env.DB.prepare(`CREATE TABLE IF NOT EXISTS days (day TEXT, id TEXT, PRIMARY KEY (day, id))`),
    env.DB.prepare(`CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)`),
    env.DB.prepare(`CREATE TABLE IF NOT EXISTS auth_fail (ip TEXT PRIMARY KEY, n INTEGER, first INTEGER, until INTEGER)`),
    env.DB.prepare(`CREATE INDEX IF NOT EXISTS devices_last ON devices (last_seen)`),
    env.DB.prepare(`CREATE TABLE IF NOT EXISTS diag (at INTEGER, run TEXT, ev TEXT, ms INTEGER, n INTEGER, note TEXT)`),
    ...LICENSE_TABLES.map((s) => env.DB.prepare(s)),
    ...SHOP_TABLES.map((s) => env.DB.prepare(s)),
  ]);
  ready = true;
}

export const bdDay = (t) => new Date(t + BD).toISOString().slice(0, 10);
const json = (o, status = 200, extra = {}) =>
  new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra } });
const clip = (s, n) => String(s ?? "").replace(/[\u0000-\u001f]/g, "").slice(0, n);

let configCache = null;
let configAt = 0;
async function getConfig(env) {
  if (configCache && Date.now() - configAt < 20000) return configCache;
  const row = await env.DB.prepare("SELECT v FROM kv WHERE k='config'").first();
  let c = DEFAULT_CONFIG;
  if (row) {
    try { c = mergeConfig(JSON.parse(row.v)); } catch { /* keep default */ }
  }
  configCache = c;
  configAt = Date.now();
  return c;
}
export function mergeConfig(saved) {
  const c = structuredClone(DEFAULT_CONFIG);
  for (const k of Object.keys(c.settings)) {
    const s = saved?.settings?.[k];
    if (s && SETTING_RULES[k](s.v) && Number.isInteger(s.rev)) c.settings[k] = { v: s.v, rev: s.rev };
  }
  if (saved?.notice && typeof saved.notice.text === "string") c.notice = saved.notice;
  if (saved?.profile && Number.isInteger(saved.profile.rev)) c.profile = saved.profile;
  if (Number.isInteger(saved?.ping_minutes)) c.ping_minutes = Math.min(120, Math.max(5, saved.ping_minutes));
  return c;
}
async function saveConfig(env, c) {
  await env.DB.prepare("INSERT INTO kv (k, v) VALUES ('config', ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v").bind(JSON.stringify(c)).run();
  configCache = c;
  configAt = Date.now();
}

// ---------- app ----------
// Speed report from MaxTube's YouTube feed (owner 2026-12-11): event, time, count, short note - no account or
// personal data. Kept 3 days, read with SQL (SELECT * FROM diag ORDER BY at DESC).
const DIAG_EV = /^[a-z_0-9]{1,24}$/;
async function diag(req, env) {
  let b;
  try { b = await req.json(); } catch { return json({ error: "bad_json" }, 400); }
  const ev = String(b?.ev || "");
  if (!DIAG_EV.test(ev)) return json({ error: "bad_ev" }, 400);
  const num = (v, max) => (Number.isFinite(v) ? Math.max(0, Math.min(max, Math.round(v))) : 0);
  const now = Date.now();
  const stmts = [env.DB.prepare("INSERT INTO diag (at, run, ev, ms, n, note) VALUES (?, ?, ?, ?, ?, ?)")
    .bind(now, clip(String(b.run || "").replace(/[^a-z0-9]/g, ""), 8), ev, num(b.ms, 600000), num(b.n, 100000),
      clip(String(b.note || "").replace(/[^A-Za-z0-9 _.:=-]/g, ""), 40))];
  if (Math.random() < 0.05) stmts.push(env.DB.prepare("DELETE FROM diag WHERE at < ?").bind(now - 3 * 86400000));
  await env.DB.batch(stmts);
  return json({ ok: true });
}

async function hello(req, env) {
  let b;
  try { b = await req.json(); } catch { return json({ error: "bad_json" }, 400); }
  const id = String(b?.id || "").toLowerCase();
  if (!UUID.test(id)) return json({ error: "bad_id" }, 400);
  const now = Date.now();
  const vc = Number.isInteger(b.vc) ? b.vc : 0;
  const sdk = Number.isInteger(b.sdk) ? b.sdk : 0;
  const start = b.start === true ? 1 : 0;
  const country = clip(req.cf?.country || "", 4);
  await env.DB.batch([
    env.DB.prepare(`INSERT INTO devices (id, first_seen, last_seen, vc, vn, sdk, model, lang, country, starts, pings)
      VALUES (?1, ?2, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, 1)
      ON CONFLICT(id) DO UPDATE SET last_seen=?2, vc=?3, vn=?4, sdk=?5, model=?6, lang=?7, country=?8,
        starts=starts+?9, pings=pings+1`)
      .bind(id, now, vc, clip(b.vn, 40), sdk, clip(b.model, 60), clip(b.lang, 20), country, start),
    env.DB.prepare("INSERT OR IGNORE INTO days (day, id) VALUES (?, ?)").bind(bdDay(now), id),
  ]);
  return json(await getConfig(env));
}

async function appProfile(env) {
  const row = await env.DB.prepare("SELECT v FROM kv WHERE k='profile'").first();
  if (!row) return json({ error: "none" }, 404);
  return new Response(row.v, { headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
}

/** The app's own Settings > export file ("meetube-settings"): checked, counted, kept as sent. */
export function checkProfile(text) {
  if (typeof text !== "string" || text.length > 1_000_000) return { error: "too_big" };
  let f;
  try { f = JSON.parse(text); } catch { return { error: "not_json" }; }
  if (!f || f.format !== "meetube-settings" || (typeof f.data !== "object" && typeof f.prefs !== "object")) return { error: "not_settings" };
  let keys = 0;
  for (const v of Object.values(f.prefs || {})) if (v && typeof v === "object") keys += Object.keys(v).length;
  const groups = Object.keys(f.data || {}).length + Object.keys(f.prefs || {}).length;
  return { file: JSON.stringify(f), keys, groups };
}

// ---------- auth ----------
const enc = new TextEncoder();
async function hmac(key, msg) {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", k, enc.encode(msg));
  return [...new Uint8Array(sig)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
function sameText(a, b) {
  const x = enc.encode(a), y = enc.encode(b);
  let d = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) d |= (x[i] || 0) ^ (y[i] || 0);
  return d === 0;
}
async function makeSession(env) {
  const exp = Date.now() + 30 * DAY;
  return `v1.${exp}.${await hmac(env.SESSION_KEY, "v1." + exp)}`;
}
async function isAdmin(req, env) {
  if (!env.SESSION_KEY) return false;
  const m = (req.headers.get("cookie") || "").match(/(?:^|;\s*)mt_session=([^;]+)/);
  if (!m) return false;
  const [v, exp, sig] = m[1].split(".");
  if (v !== "v1" || !(Number(exp) > Date.now())) return false;
  return sameText(sig || "", await hmac(env.SESSION_KEY, `v1.${exp}`));
}
const cookie = (val, maxAge) => `mt_session=${val}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=${maxAge}`;

async function login(req, env) {
  if (!env.ADMIN_PASSWORD || !env.SESSION_KEY) return json({ error: "not_set_up" }, 503);
  const ip = req.headers.get("cf-connecting-ip") || "?";
  const now = Date.now();
  const f = await env.DB.prepare("SELECT n, first, until FROM auth_fail WHERE ip=?").bind(ip).first();
  if (f && f.until > now) return json({ error: "locked", minutes: Math.ceil((f.until - now) / 60000) }, 429);
  let b = {};
  try { b = await req.json(); } catch { /* empty */ }
  if (typeof b.password === "string" && sameText(b.password, env.ADMIN_PASSWORD)) {
    await env.DB.prepare("DELETE FROM auth_fail WHERE ip=?").bind(ip).run();
    return json({ ok: true }, 200, { "set-cookie": cookie(await makeSession(env), 30 * 86400) });
  }
  const fresh = !f || now - f.first > 15 * 60000;
  const n = fresh ? 1 : f.n + 1;
  await env.DB.prepare(`INSERT INTO auth_fail (ip, n, first, until) VALUES (?1, ?2, ?3, ?4)
    ON CONFLICT(ip) DO UPDATE SET n=?2, first=?3, until=?4`)
    .bind(ip, n, fresh ? now : f.first, n >= 8 ? now + 30 * 60000 : 0).run();
  await new Promise((r) => setTimeout(r, 800));
  return json({ error: "wrong_password" }, 401);
}

// ---------- admin ----------
let latestCache = { at: 0, v: null };
async function latestVersion() {
  if (Date.now() - latestCache.at < 10 * 60000) return latestCache.v;
  let v = null;
  try {
    const r = await fetch(LATEST_URL, { redirect: "follow", cf: { cacheTtl: 300 } });
    if (r.ok) {
      const m = await r.json();
      for (const [k, e] of Object.entries(m)) {
        if (k !== "package" && e && Number.isInteger(e.versionCode) && (!v || e.versionCode > v.vc)) v = { vc: e.versionCode, vn: k };
      }
    }
  } catch { /* no release yet */ }
  latestCache = { at: Date.now(), v };
  return v;
}

async function stats(env) {
  const now = Date.now();
  const today = bdDay(now);
  const from7 = bdDay(now - 6 * DAY), from30 = bdDay(now - 29 * DAY);
  const todayStart = Date.parse(today + "T00:00:00Z") - BD;
  const one = (sql, ...a) => env.DB.prepare(sql).bind(...a);
  const r = await env.DB.batch([
    one("SELECT COUNT(*) n FROM devices"),
    one("SELECT COUNT(*) n FROM devices WHERE last_seen > ?", now - 15 * 60000),
    one("SELECT COUNT(*) n FROM days WHERE day = ?", today),
    one("SELECT COUNT(DISTINCT id) n FROM days WHERE day >= ?", from7),
    one("SELECT COUNT(DISTINCT id) n FROM days WHERE day >= ?", from30),
    one("SELECT COUNT(*) n FROM devices WHERE first_seen >= ?", todayStart),
    one("SELECT COUNT(*) n FROM devices WHERE first_seen >= ?", todayStart - 6 * DAY),
    one("SELECT COUNT(*) n FROM devices WHERE last_seen < ?", now - 30 * DAY),
    one("SELECT day d, COUNT(*) n FROM days WHERE day >= ? GROUP BY day", from30),
    one("SELECT strftime('%Y-%m-%d', (first_seen + 21600000) / 1000, 'unixepoch') d, COUNT(*) n FROM devices WHERE first_seen >= ? GROUP BY d", todayStart - 29 * DAY),
    one("SELECT vc, MAX(vn) vn, COUNT(*) n FROM devices WHERE last_seen > ? GROUP BY vc ORDER BY vc DESC LIMIT 20", now - 30 * DAY),
    one("SELECT country k, COUNT(*) n FROM devices WHERE last_seen > ? GROUP BY country ORDER BY n DESC LIMIT 20", now - 30 * DAY),
    one("SELECT sdk k, COUNT(*) n FROM devices WHERE last_seen > ? GROUP BY sdk ORDER BY sdk DESC LIMIT 20", now - 30 * DAY),
    one("SELECT model k, COUNT(*) n FROM devices WHERE last_seen > ? GROUP BY model ORDER BY n DESC LIMIT 15", now - 30 * DAY),
    one("SELECT lang k, COUNT(*) n FROM devices WHERE last_seen > ? GROUP BY lang ORDER BY n DESC LIMIT 15", now - 30 * DAY),
    one("SELECT substr(id,1,8) id, first_seen, last_seen, vn, sdk, model, country, starts FROM devices ORDER BY last_seen DESC LIMIT 60"),
    one("SELECT SUM(starts) n FROM devices WHERE last_seen > ?", now - 30 * DAY),
  ]);
  const n = (i) => r[i].results[0]?.n || 0;
  const active = Object.fromEntries(r[8].results.map((x) => [x.d, x.n]));
  const fresh = Object.fromEntries(r[9].results.map((x) => [x.d, x.n]));
  const series = [];
  for (let i = 29; i >= 0; i--) {
    const d = bdDay(now - i * DAY);
    series.push({ d, active: active[d] || 0, new: fresh[d] || 0 });
  }
  return {
    now, total: n(0), online: n(1), today: n(2), week: n(3), month: n(4), new_today: n(5), new_week: n(6),
    gone: n(7), opens_month: n(16), series,
    versions: r[10].results, countries: r[11].results, android: r[12].results, models: r[13].results,
    langs: r[14].results, recent: r[15].results, latest: await latestVersion(),
  };
}

async function admin(req, env, path) {
  if (!(await isAdmin(req, env))) return json({ error: "login" }, 401);
  if (req.method !== "GET") {
    const origin = req.headers.get("origin");
    if (origin && origin !== new URL(req.url).origin) return json({ error: "origin" }, 403);
  }
  if (path === "/api/admin/stats" && req.method === "GET") return json(await stats(env));
  if (path === "/api/admin/config" && req.method === "GET") return json(await getConfig(env));
  let b = {};
  try { b = await req.json(); } catch { /* empty */ }
  const c = structuredClone(await getConfig(env));
  if (path === "/api/admin/setting" && req.method === "PUT") {
    const rule = SETTING_RULES[b.key];
    if (!rule || !rule(b.v)) return json({ error: "bad_value" }, 400);
    c.settings[b.key] = { v: b.v, rev: c.settings[b.key].rev + (b.push === true ? 1 : 0) };
    await saveConfig(env, c);
    return json(c);
  }
  if (path === "/api/admin/notice" && req.method === "PUT") {
    const text = clip(b.text, 1500).trim();
    const url = clip(b.url, 400).trim();
    if (!text) return json({ error: "text_required" }, 400);
    if (url && !/^https:\/\/[^\s]+$/.test(url)) return json({ error: "bad_url" }, 400);
    const maxVc = Number.isInteger(b.max_vc) && b.max_vc > 0 ? b.max_vc : 0;
    c.notice = {
      id: crypto.randomUUID().slice(0, 8), title: clip(b.title, 120).trim(), text, button: clip(b.button, 40).trim(),
      url, every_open: b.every_open === true, max_vc: maxVc, at: Date.now(),
    };
    await saveConfig(env, c);
    return json(c);
  }
  if (path === "/api/admin/notice" && req.method === "DELETE") {
    c.notice = null;
    await saveConfig(env, c);
    return json(c);
  }
  if (path === "/api/admin/profile" && req.method === "PUT") {
    const rev0 = c.profile?.rev || 0;
    if (typeof b.file === "string") {
      const r = checkProfile(b.file);
      if (r.error) return json({ error: r.error }, 400);
      await env.DB.prepare("INSERT INTO kv (k, v) VALUES ('profile', ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v").bind(r.file).run();
      c.profile = { rev: rev0 + (b.push === true ? 1 : 0), at: Date.now(), keys: r.keys, groups: r.groups, name: clip(b.name, 80), size: r.file.length };
    } else if (b.push === true && c.profile) {
      c.profile = { ...c.profile, rev: rev0 + 1, pushed: Date.now() };
    } else {
      return json({ error: "no_file" }, 400);
    }
    await saveConfig(env, c);
    return json(c);
  }
  if (path === "/api/admin/profile" && req.method === "DELETE") {
    await env.DB.prepare("DELETE FROM kv WHERE k='profile'").run();
    c.profile = null;
    await saveConfig(env, c);
    return json(c);
  }
  if (path.startsWith("/api/admin/shop") || path.startsWith("/api/admin/watch")) {
    const r = await adminShop(req, env, path, b);
    if (r) return r;
  }
  if (path.startsWith("/api/admin/license")) {
    const r = await adminLicense(req, env, path, b);
    if (r) return r;
  }
  if (path === "/api/admin/ping" && req.method === "PUT") {
    if (!Number.isInteger(b.minutes) || b.minutes < 5 || b.minutes > 120) return json({ error: "bad_value" }, 400);
    c.ping_minutes = b.minutes;
    await saveConfig(env, c);
    return json(c);
  }
  return json({ error: "not_found" }, 404);
}

const SEC = {
  "x-content-type-options": "nosniff",
  "referrer-policy": "no-referrer",
  "x-frame-options": "DENY",
  "x-robots-tag": "noindex, nofollow",
};

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const path = url.pathname;
    try {
      await init(env);
      if (path === "/api/app/hello" && req.method === "POST") return await hello(req, env);
      if (path === "/api/app/profile" && req.method === "GET") return await appProfile(env);
      if (path === "/api/app/license" && req.method === "POST") return await appLicense(req, env);
      if (path === "/api/app/diag" && req.method === "POST") return await diag(req, env);
      if (path === "/api/app/redeem" && req.method === "POST") return await appRedeem(req, env);
      if (path === "/api/shop/codes" && req.method === "POST") return await shopCodes(req, env);
      if (path === "/api/login" && req.method === "POST") return await login(req, env);
      if (path === "/api/logout" && req.method === "POST") return json({ ok: true }, 200, { "set-cookie": cookie("", 0) });
      if (path === "/api/me") return json({ admin: await isAdmin(req, env) });
      if (path.startsWith("/api/admin/")) return await admin(req, env, path);
      if (path === "/app.js") return new Response(SCRIPT, { headers: { "content-type": "text/javascript; charset=utf-8", "cache-control": "no-cache", ...SEC } });
      const ic = path.match(/^\/icon\/([A-Za-z]+)\.png$/);
      if (ic && ICON_PNG[ic[1]]) {
        const bin = Uint8Array.from(atob(ICON_PNG[ic[1]]), (ch) => ch.charCodeAt(0));
        return new Response(bin, { headers: { "content-type": "image/png", "cache-control": "public, max-age=86400", ...SEC } });
      }
      if (path === "/robots.txt") return new Response("User-agent: *\nDisallow: /\n", { headers: { "content-type": "text/plain" } });
      if (path === "/" || path === "/admin") {
        return new Response(PAGE, {
          headers: {
            "content-type": "text/html; charset=utf-8", "cache-control": "no-cache", ...SEC,
            "content-security-policy": "default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
          },
        });
      }
      return json({ error: "not_found" }, 404);
    } catch (e) {
      console.log("error", path, e && e.message);
      return json({ error: "server" }, 500);
    }
  },
  async scheduled(event, env, ctx) {
    ctx.waitUntil((async () => {
      try {
        await init(env);
        await watchTick(env);
      } catch (e) {
        console.log("watch error", e && e.message);
      }
    })());
  },
};
