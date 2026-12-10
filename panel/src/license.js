// MaxTube access codes (owner 2026-12-10). A code is bought on maxottify.com and entered in the app:
// it adds its days to the Google account (Gmail) signed in to MaxTube, so every phone and TV signed in
// with that account works until the date. The app asks /api/app/license on start; /api/app/redeem
// spends a code. The owner turns the lock on/off, sets the Buy Now link, makes codes and gives access.
const DAY = 86400000;
const ALPHA = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
const json = (o, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });

export const LICENSE_TABLES = [
  `CREATE TABLE IF NOT EXISTS lic_codes (code TEXT PRIMARY KEY, days INTEGER, note TEXT, created_at INTEGER,
    used_by TEXT, used_at INTEGER)`,
  `CREATE TABLE IF NOT EXISTS lic_subs (account TEXT PRIMARY KEY, until INTEGER, created_at INTEGER, updated_at INTEGER,
    last_seen INTEGER, note TEXT)`,
  `CREATE TABLE IF NOT EXISTS lic_fail (k TEXT PRIMARY KEY, n INTEGER, first INTEGER, until INTEGER)`,
  `CREATE INDEX IF NOT EXISTS lic_codes_used ON lic_codes (used_at)`,
];

/** "MT-ABCDE-FGH23" style: case, spaces and dashes do not matter. */
export function normCode(s) {
  const c = String(s ?? "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  return /^MT[A-Z0-9]{10}$/.test(c) ? c : null;
}
export const showCode = (c) => `${c.slice(0, 2)}-${c.slice(2, 7)}-${c.slice(7)}`;

/** The signed-in account as the app reports it: an email (lower case) or YouTube's account line. */
export function normAccount(s) {
  const a = String(s ?? "").trim().replace(/[\u0000-\u001f]/g, "").toLowerCase();
  return a.length >= 3 && a.length <= 120 ? a : null;
}

export function makeCode() {
  const r = crypto.getRandomValues(new Uint8Array(10));
  let c = "MT";
  for (const x of r) c += ALPHA[x % ALPHA.length];
  return c;
}

export async function licenseConfig(env) {
  const row = await env.DB.prepare("SELECT v FROM kv WHERE k='license'").first();
  let c = {};
  try { c = row ? JSON.parse(row.v) : {}; } catch { /* default */ }
  return { on: c.on === true, buy_url: typeof c.buy_url === "string" ? c.buy_url : "" };
}

async function subOf(env, account) {
  return await env.DB.prepare("SELECT until FROM lic_subs WHERE account=?").bind(account).first();
}

// ---------- app ----------
export async function appLicense(req, env) {
  let b = {};
  try { b = await req.json(); } catch { /* empty */ }
  const cfg = await licenseConfig(env);
  const now = Date.now();
  const account = normAccount(b.account);
  let until = 0;
  if (account) {
    const s = await subOf(env, account);
    if (s) {
      until = s.until;
      await env.DB.prepare("UPDATE lic_subs SET last_seen=? WHERE account=?").bind(now, account).run();
    }
  }
  return json({ on: cfg.on, buy_url: cfg.buy_url, until, now });
}

export async function appRedeem(req, env) {
  let b = {};
  try { b = await req.json(); } catch { /* empty */ }
  const now = Date.now();
  const ip = req.headers.get("cf-connecting-ip") || "?";
  const f = await env.DB.prepare("SELECT n, first, until FROM lic_fail WHERE k=?").bind(ip).first();
  if (f && f.until > now) return json({ error: "locked", minutes: Math.ceil((f.until - now) / 60000) }, 429);
  const account = normAccount(b.account);
  if (!account) return json({ error: "sign_in" }, 400);
  const code = normCode(b.code);
  const row = code ? await env.DB.prepare("SELECT days, used_by FROM lic_codes WHERE code=?").bind(code).first() : null;
  if (!row || row.used_by) {
    const fresh = !f || now - f.first > 30 * 60000;
    const n = fresh ? 1 : f.n + 1;
    await env.DB.prepare(`INSERT INTO lic_fail (k, n, first, until) VALUES (?1, ?2, ?3, ?4)
      ON CONFLICT(k) DO UPDATE SET n=?2, first=?3, until=?4`)
      .bind(ip, n, fresh ? now : f.first, n >= 10 ? now + 30 * 60000 : 0).run();
    return json({ error: row ? "used" : "wrong" }, 400);
  }
  // spend the code first (only one request can win), then add its days
  const spent = await env.DB.prepare("UPDATE lic_codes SET used_by=?, used_at=? WHERE code=? AND used_by IS NULL")
    .bind(account, now, code).run();
  if (!spent.meta || spent.meta.changes !== 1) return json({ error: "used" }, 400);
  const s = await subOf(env, account);
  const until = Math.max(now, s ? s.until : 0) + row.days * DAY;
  await env.DB.prepare(`INSERT INTO lic_subs (account, until, created_at, updated_at, last_seen) VALUES (?1, ?2, ?3, ?3, ?3)
    ON CONFLICT(account) DO UPDATE SET until=?2, updated_at=?3, last_seen=?3`).bind(account, until, now).run();
  await env.DB.prepare("DELETE FROM lic_fail WHERE k=?").bind(ip).run();
  return json({ ok: true, until, now, days: row.days });
}

// ---------- admin (caller checked the session) ----------
export async function adminLicense(req, env, path, b) {
  const now = Date.now();
  if (path === "/api/admin/license" && req.method === "GET") {
    const one = (sql, ...a) => env.DB.prepare(sql).bind(...a);
    const r = await env.DB.batch([
      one("SELECT code, days, note, created_at, used_by, used_at FROM lic_codes ORDER BY created_at DESC LIMIT 400"),
      one("SELECT account, until, created_at, updated_at, last_seen, note FROM lic_subs ORDER BY until DESC LIMIT 500"),
      one("SELECT COUNT(*) n FROM lic_codes WHERE used_by IS NULL"),
      one("SELECT COUNT(*) n FROM lic_subs WHERE until > ?", now),
    ]);
    return json({
      config: await licenseConfig(env), now,
      codes: r[0].results.map((c) => ({ ...c, code: showCode(c.code) })),
      subs: r[1].results, unused: r[2].results[0].n, active: r[3].results[0].n,
    });
  }
  if (path === "/api/admin/license/config" && req.method === "PUT") {
    const cfg = await licenseConfig(env);
    if (typeof b.on === "boolean") cfg.on = b.on;
    if (typeof b.buy_url === "string") {
      const u = b.buy_url.trim();
      if (u && !/^https:\/\/[^\s<>"']{3,400}$/.test(u)) return json({ error: "bad_url" }, 400);
      cfg.buy_url = u;
    }
    await env.DB.prepare("INSERT INTO kv (k, v) VALUES ('license', ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v")
      .bind(JSON.stringify(cfg)).run();
    return json({ config: cfg });
  }
  if (path === "/api/admin/license/codes" && req.method === "POST") {
    const days = b.days, count = b.count;
    if (!Number.isInteger(days) || days < 1 || days > 3650) return json({ error: "bad_days" }, 400);
    if (!Number.isInteger(count) || count < 1 || count > 200) return json({ error: "bad_count" }, 400);
    const note = String(b.note ?? "").replace(/[\u0000-\u001f]/g, "").trim().slice(0, 80);
    const codes = new Set();
    while (codes.size < count) codes.add(makeCode());
    await env.DB.batch([...codes].map((c) =>
      env.DB.prepare("INSERT OR IGNORE INTO lic_codes (code, days, note, created_at) VALUES (?, ?, ?, ?)").bind(c, days, note, now)));
    return json({ codes: [...codes].map(showCode), days });
  }
  if (path === "/api/admin/license/code" && req.method === "DELETE") {
    const code = normCode(b.code);
    if (!code) return json({ error: "bad_code" }, 400);
    const r = await env.DB.prepare("DELETE FROM lic_codes WHERE code=? AND used_by IS NULL").bind(code).run();
    return r.meta.changes === 1 ? json({ ok: true }) : json({ error: "used_or_missing" }, 400);
  }
  if (path === "/api/admin/license/sub" && req.method === "PUT") {
    const account = normAccount(b.account);
    if (!account) return json({ error: "bad_account" }, 400);
    const s = await subOf(env, account);
    let until;
    if (b.stop === true) until = 0;
    else if (Number.isInteger(b.days) && b.days >= -3650 && b.days <= 3650 && b.days !== 0) until = Math.max(now, s ? s.until : 0) + b.days * DAY;
    else return json({ error: "bad_days" }, 400);
    const note = typeof b.note === "string" ? b.note.replace(/[\u0000-\u001f]/g, "").trim().slice(0, 80) : null;
    await env.DB.prepare(`INSERT INTO lic_subs (account, until, created_at, updated_at, note) VALUES (?1, ?2, ?3, ?3, ?4)
      ON CONFLICT(account) DO UPDATE SET until=?2, updated_at=?3, note=COALESCE(?4, note)`).bind(account, until, now, note).run();
    return json({ ok: true, until });
  }
  return null;
}
