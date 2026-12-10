// MaxTube's public download page (Bangla), like Cloner's.
//   /              the page: newest version, size, what's new, big download link, install steps
//   /MaxTube.apk   redirects to the newest release's MaxTube.apk on GitHub (the auto build publishes it)
//   /MaxTube-TV.apk  redirects to the newest MaxTube TV universal APK (link from maxtube_tv.json on main)
//   /logo.png      the app icon
// Version info comes from the newest release's maxtube.json (cached 10 minutes).
import { LOGO } from "./logo.js";

const REPO = "nilloyahmadr443-web/MaxTube";
const APK = `https://github.com/${REPO}/releases/latest/download/MaxTube.apk`;
const MANIFEST = `https://github.com/${REPO}/releases/latest/download/maxtube.json`;
const TV_MANIFEST = `https://raw.githubusercontent.com/${REPO}/main/maxtube_tv.json`;
const BN = "০১২৩৪৫৬৭৮৯";
const bn = (s) => String(s).replace(/[0-9]/g, (d) => BN[d]);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

async function latest() {
  try {
    const r = await fetch(MANIFEST, { cf: { cacheTtl: 600, cacheEverything: true } });
    if (!r.ok) return {};
    const m = await r.json();
    let best = null;
    for (const [name, e] of Object.entries(m)) {
      if (name === "package" || !e || !Number.isInteger(e.versionCode)) continue;
      if (!best || e.versionCode > best.code) best = { name, code: e.versionCode, notes: Array.isArray(e.changelog) ? e.changelog : [] };
    }
    return { ...(best || {}), size: m.package?.downloadSize || 0 };
  } catch {
    return {};
  }
}

async function tvLatest() {
  try {
    const r = await fetch(TV_MANIFEST, { cf: { cacheTtl: 600, cacheEverything: true } });
    if (!r.ok) return {};
    const m = await r.json();
    let best = null;
    for (const [name, e] of Object.entries(m)) {
      if (name === "package" || !e || !Number.isInteger(e.versionCode)) continue;
      if (!best || e.versionCode > best.code) best = { name, code: e.versionCode };
    }
    const url = m.package?.downloadUrl;
    return { ...(best || {}), url: typeof url === "string" && url.startsWith(`https://github.com/${REPO}/`) ? url : "" };
  } catch {
    return {};
  }
}

function page(v, tv) {
  const mb = v.size ? bn((v.size / 1048576).toFixed(1)) + " MB" : "";
  const notes = (v.notes || []).slice(0, 12).map((n) => `<li>${esc(n)}</li>`).join("");
  return `<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MaxTube ডাউনলোড</title><meta name="description" content="MaxTube অ্যাপ ডাউনলোড করুন — ভিডিও আর MaxMusic-এ গান, এক অ্যাপে।">
<link rel="icon" href="/logo.png"><meta name="theme-color" content="#e11d2a"><style>
:root{--bg:#f4f1f1;--card:#fff;--text:#1c1a1a;--sub:#5b5555;--accent:#e11d2a;--line:#ece3e3}
@media (prefers-color-scheme:dark){:root{--bg:#121011;--card:#1e1b1c;--text:#eee7e7;--sub:#b3a9a9;--accent:#ff3b47;--line:#2f2a2b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,'Noto Sans Bengali',sans-serif;line-height:1.6}
main{max-width:560px;margin:0 auto;padding:28px 16px 48px}
.card{background:var(--card);border-radius:24px;padding:22px 20px;margin-bottom:16px;border:1px solid var(--line)}
.logo{width:72px;height:72px;border-radius:20px;display:block}
h1{font-size:28px;margin:14px 0 2px}.ver{color:var(--sub);margin:0 0 18px}
.dl{display:block;text-align:center;background:var(--accent);color:#fff;text-decoration:none;font-size:19px;font-weight:600;padding:16px;border-radius:18px;box-shadow:0 8px 22px rgba(225,29,42,.28)}
.dl.tv{margin-top:12px;background:#1c1a1a;box-shadow:none}@media (prefers-color-scheme:dark){.dl.tv{background:#3a3435}}
.dl:active{transform:scale(.98)}.note{color:var(--sub);font-size:14px;margin-top:10px;text-align:center}
h2{font-size:18px;margin:0 0 8px}ol,ul{margin:0;padding-left:22px}li{margin:6px 0}
.warn{background:rgba(225,29,42,.07);border-color:rgba(225,29,42,.35)}.warn b{color:var(--accent)}
.new{color:var(--sub);font-size:15px}
</style></head><body><main>
<div class="card"><img class="logo" src="/logo.png" alt="MaxTube" width="72" height="72"><h1>MaxTube</h1>
<p class="ver">${v.name ? "সর্বশেষ সংস্করণ " + esc(bn(v.name)) : "সর্বশেষ সংস্করণ"}${mb ? " · " + mb : ""}</p>
<a class="dl" href="/MaxTube.apk">⬇ MaxTube ডাউনলোড করুন</a>
<p class="note">সব Android ফোনে চলে। এই লিংকে সবসময় সর্বশেষ MaxTube থাকে।</p></div>
${notes ? `<div class="card"><h2>এই সংস্করণে নতুন</h2><ul class="new">${notes}</ul></div>` : ""}
<div class="card warn"><h2>⚠️ জরুরি</h2><p>ফোনে আগে থেকে MaxTube থাকলে <b>uninstall করবেন না</b>। নতুন ফাইলটি আগেরটার ওপরেই install করুন। তাহলে আপনার সেটিংস, ডাউনলোড আর লাইব্রেরি যেমন আছে তেমনই থাকবে। পরের আপডেটগুলো অ্যাপের ভেতরেই চলে আসবে।</p></div>
<div class="card"><h2>কীভাবে install করবেন</h2><ol>
<li>ওপরের "MaxTube ডাউনলোড করুন" চাপুন।</li>
<li>ডাউনলোড শেষ হলে ফাইলটি (MaxTube.apk) চাপুন।</li>
<li>প্রথমবার ফোন অনুমতি চাইলে "Settings" → "এই উৎস থেকে install করার অনুমতি দিন" চালু করে ফিরে আসুন।</li>
<li>"Install" (আগে থেকে থাকলে "Update") চাপুন।</li></ol></div>
${tv.url ? `<div class="card"><h2>📺 MaxTube TV</h2><p class="new">Android TV ও TV box-এর জন্য MaxTube${tv.name ? " (সংস্করণ " + esc(bn(tv.name)) + ")" : ""}।</p>
<p class="new"><b>সবচেয়ে সহজ উপায়:</b> ফোনের MaxTube → Settings → About → "Install on my TV"। ফোন ও TV একই Wi-Fi-তে থাকলে অ্যাপটি নিজেই TV-তে install করে দেবে।</p>
<a class="dl tv" href="/MaxTube-TV.apk">⬇ MaxTube TV ডাউনলোড করুন</a>
<p class="note">TV-র browser বা Downloader অ্যাপে এই Page-এর ঠিকানা লিখেও ডাউনলোড করা যায়।</p></div>` : ""}
<div class="card"><h2>MaxMusic</h2><p class="new">গান শুনতে MaxTube-এর উপরের লোগোতে চাপ দিন, অ্যাপটি MaxMusic-এ চলে যাবে। আবার চাপ দিলে ভিডিওতে ফিরে আসবে।</p></div>
</main></body></html>`;
}

const SEC = { "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "x-frame-options": "DENY" };

export default {
  async fetch(req) {
    const { pathname } = new URL(req.url);
    if (pathname === "/MaxTube.apk" || pathname === "/maxtube.apk" || pathname === "/download") {
      return new Response(null, { status: 302, headers: { location: APK, "cache-control": "no-store" } });
    }
    if (pathname === "/MaxTube-TV.apk" || pathname === "/tv") {
      const tv = await tvLatest();
      if (tv.url) return new Response(null, { status: 302, headers: { location: tv.url, "cache-control": "no-store" } });
      return Response.redirect(new URL("/", req.url).toString(), 302);
    }
    if (pathname === "/logo.png" || pathname === "/favicon.ico") {
      const bin = Uint8Array.from(atob(LOGO), (c) => c.charCodeAt(0));
      return new Response(bin, { headers: { "content-type": "image/png", "cache-control": "public, max-age=86400" } });
    }
    if (pathname === "/") {
      const [v, tv] = await Promise.all([latest(), tvLatest()]);
      return new Response(page(v, tv), {
        headers: {
          "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300", ...SEC,
          "content-security-policy": "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
        },
      });
    }
    return Response.redirect(new URL("/", req.url).toString(), 302);
  },
};
