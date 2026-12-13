// The admin panel page (Bangla). Served as "/" + "/app.js" (no inline script: strict CSP).
import { MM_GROUPS } from "./mm.js";

export const PAGE = `<!doctype html>
<html lang="bn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#e11d48">
<title>MaxTube Admin</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Bengali:wght@500;700&text=%E0%A7%A6%E0%A7%A7%E0%A7%A8%E0%A7%A9%E0%A7%AA%E0%A7%AB%E0%A7%AC%E0%A7%AD%E0%A7%AE%E0%A7%AF&display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#f6f7fb;--card:#fff;--ink:#111827;--mut:#6b7280;--line:#e5e7eb;--brand:#e11d48;--brand2:#f97316;--soft:#fff1f2;--ok:#059669;--warn:#d97706;
  --font:"Noto Sans Bengali","Hind Siliguri",system-ui,sans-serif;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#0b0d12;--card:#151821;--ink:#f3f4f6;--mut:#9ca3af;--line:#262b36;--soft:#2a1118;color-scheme:dark}}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--font);padding-bottom:84px}
button,input,select,textarea{font:inherit;color:inherit}
.top{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:blur(14px);
  border-bottom:1px solid var(--line);display:flex;align-items:center;gap:10px;padding:12px 16px}
.logo{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,var(--brand),var(--brand2));display:grid;place-items:center;color:#fff;font-weight:700}
.top h1{font-size:18px;margin:0;flex:1}.top small{color:var(--mut);font-weight:500}
.wrap{max-width:1080px;margin:0 auto;padding:16px}
.tabs{display:flex;gap:6px;margin-bottom:14px}
.tab{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:7px 14px;cursor:pointer}
.tab.on{background:var(--brand);border-color:var(--brand);color:#fff}
@media (max-width:720px){.tabs{position:fixed;left:0;right:0;bottom:0;z-index:6;margin:0;padding:8px 10px calc(8px + env(safe-area-inset-bottom));
  background:var(--card);border-top:1px solid var(--line);justify-content:space-around}.tab{flex:1;text-align:center;padding:8px 4px;font-size:13px}}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
@media (max-width:720px){.grid{grid-template-columns:repeat(2,1fr)}}
.tile{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:14px}
.tile b{display:block;font-size:26px;line-height:1.2}.tile span{color:var(--mut);font-size:13px}
.tile.hot{background:linear-gradient(135deg,var(--brand),var(--brand2));color:#fff;border:0}.tile.hot span{color:#ffe4e6}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#22c55e;margin-right:6px;box-shadow:0 0 0 4px #22c55e33}
.card{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:16px;margin-top:12px}
.card h2{font-size:16px;margin:0 0 10px}.mut{color:var(--mut);font-size:13px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media (max-width:720px){.two{grid-template-columns:1fr}}
.bars{display:flex;align-items:flex-end;gap:3px;height:150px;margin-top:8px}
.bar{flex:1;background:color-mix(in srgb,var(--brand) 30%,transparent);border-radius:5px 5px 2px 2px;position:relative;min-height:2px}
.bar i{position:absolute;left:0;right:0;bottom:0;background:var(--brand);border-radius:5px 5px 2px 2px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--mut);margin-top:6px}.legend em{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:4px;vertical-align:-1px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:7px 4px;border-bottom:1px solid var(--line);text-align:left}th{color:var(--mut);font-weight:500;font-size:12px}
td.n{text-align:right;font-weight:600;white-space:nowrap}
.meter{height:6px;border-radius:9px;background:var(--line);margin-top:3px}.meter i{display:block;height:100%;border-radius:9px;background:var(--brand)}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.set{border:1px solid var(--line);border-radius:16px;padding:14px;margin-top:10px}
.set h3{margin:0 0 4px;font-size:15px}
.opts{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}
.opt{border:1px solid var(--line);border-radius:12px;padding:8px 12px;cursor:pointer;background:transparent}
.opt.ic{width:96px;padding:8px 4px;font-size:12px;text-align:center;line-height:1.3}
.opt.ic img{border-radius:14px;display:inline-block;margin-bottom:4px}
.sw{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:6px;vertical-align:-2px;border:1px solid var(--line)}
.sw-Black{background:#000}.sw-White{background:#fff}.sw-Red{background:#e11d2a}.sw-Glass{background:linear-gradient(135deg,#cfe3ff,#8fb0d8)}
.opt.on{border-color:var(--brand);background:var(--soft);color:var(--brand);font-weight:600}
.btn{border:0;border-radius:12px;padding:10px 14px;cursor:pointer;background:var(--brand);color:#fff;font-weight:600}
.btn.ghost{background:transparent;border:1px solid var(--line);color:var(--ink)}
.btn.danger{background:#dc2626}
.lic-in{width:100%;border:1px solid var(--line);border-radius:12px;padding:10px 12px;background:var(--card)}
.codes{font-family:ui-monospace,Menlo,monospace;font-size:15px;white-space:pre-wrap;background:var(--soft);border-radius:14px;padding:12px;margin:10px 0;user-select:all}
.pill{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600;white-space:nowrap}
.pill.ok{background:#05966922;color:var(--ok)}.pill.no{background:#dc262622;color:#dc2626}.pill.free{background:#d9770622;color:var(--warn)}
.swt{display:flex;align-items:center;gap:12px;cursor:pointer}.swt input{width:22px;height:22px;accent-color:var(--brand)}
.btn:disabled{opacity:.5;cursor:default}
input[type=text],input[type=password],input[type=url],input[type=number],textarea,select{width:100%;border:1px solid var(--line);background:var(--card);border-radius:12px;padding:10px 12px;font-size:16px}
textarea{min-height:110px;resize:vertical}
label.f{display:block;margin-top:10px;font-size:13px;color:var(--mut)}
.chip{display:inline-block;font-size:12px;border-radius:999px;padding:2px 9px;background:var(--soft);color:var(--brand)}
.login{max-width:380px;margin:12vh auto;padding:16px}
.toast{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);background:#111827;color:#fff;padding:10px 16px;border-radius:12px;font-size:14px;opacity:0;transition:.25s;pointer-events:none;z-index:9}
.toast.show{opacity:1}
.hide{display:none!important}
.notice{border-left:4px solid var(--brand);background:var(--soft);border-radius:12px;padding:12px;margin-top:8px;white-space:pre-wrap}
</style>
</head>
<body>
<div id="login" class="login hide">
  <div class="row" style="justify-content:center;margin-bottom:14px"><div class="logo">M</div><h1 style="margin:0;font-size:20px">MaxTube Admin</h1></div>
  <div class="card">
    <label class="f" for="pw">পাসওয়ার্ড</label>
    <input id="pw" type="password" autocomplete="current-password">
    <p id="lerr" class="mut" style="color:#dc2626"></p>
    <button id="lbtn" class="btn" style="width:100%">প্রবেশ করুন</button>
  </div>
</div>
<div id="app" class="hide">
  <div class="top"><div class="logo">M</div><h1>MaxTube Admin <small id="upd"></small></h1>
    <button id="reload" class="btn ghost" title="নতুন করে দেখুন">⟳</button><button id="logout" class="btn ghost">বের হন</button></div>
  <div class="wrap">
    <div class="tabs">
      <button class="tab on" data-t="dash">ড্যাশবোর্ড</button>
      <button class="tab" data-t="settings">থিম ও সেটিংস</button>
      <button class="tab" data-t="music">MaxMusic</button>
      <button class="tab" data-t="phones">ফোনগুলো</button>
      <button class="tab" data-t="lic">সাবস্ক্রিপশন</button>
    </div>
    <section id="t-dash"></section>
    <section id="t-settings" class="hide"></section>
    <section id="t-music" class="hide"></section>
    <section id="t-phones" class="hide"></section>
    <section id="t-lic" class="hide"></section>
  </div>
</div>
<div id="toast" class="toast"></div>
<script src="/app.js"></script>
</body>
</html>`;

export const SCRIPT = String.raw`(function(){
"use strict";
var $=function(id){return document.getElementById(id)};
var BN="০১২৩৪৫৬৭৮৯";
function bn(x){return String(x).replace(/[0-9]/g,function(d){return BN[d]})}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]})}
function toast(t){var e=$("toast");e.textContent=t;e.classList.add("show");clearTimeout(toast.t);toast.t=setTimeout(function(){e.classList.remove("show")},2200)}
function api(path,opt){opt=opt||{};opt.headers={"content-type":"application/json"};opt.credentials="same-origin";
  return fetch(path,opt).then(function(r){return r.json().then(function(j){if(r.status===401&&path!=="/api/login"){showLogin();throw new Error("login")}if(!r.ok)throw Object.assign(new Error(j.error||"error"),{j:j});return j})})}
var ANDROID={21:"5",22:"5.1",23:"6",24:"7",25:"7.1",26:"8",27:"8.1",28:"9",29:"10",30:"11",31:"12",32:"12L",33:"13",34:"14",35:"15",36:"16",37:"17"};
var COUNTRY={BD:"বাংলাদেশ",IN:"ভারত",US:"যুক্তরাষ্ট্র",GB:"যুক্তরাজ্য",SA:"সৌদি আরব",AE:"আরব আমিরাত",MY:"মালয়েশিয়া",QA:"কাতার",KW:"কুয়েত",OM:"ওমান",SG:"সিঙ্গাপুর",IT:"ইতালি",PK:"পাকিস্তান",NP:"নেপাল",CA:"কানাডা",AU:"অস্ট্রেলিয়া",JP:"জাপান",DE:"জার্মানি",FR:"ফ্রান্স"};
function ago(t){var s=(Date.now()-t)/1000;if(s<90)return "এইমাত্র";if(s<3600)return bn(Math.round(s/60))+" মিনিট আগে";if(s<86400)return bn(Math.round(s/3600))+" ঘণ্টা আগে";return bn(Math.round(s/86400))+" দিন আগে"}
function bdDate(t){return new Intl.DateTimeFormat("bn-BD",{timeZone:"Asia/Dhaka",day:"numeric",month:"short",hour:"numeric",minute:"2-digit"}).format(new Date(t))}

function showLogin(){$("app").classList.add("hide");$("login").classList.remove("hide");$("pw").focus()}
function showApp(){$("login").classList.add("hide");$("app").classList.remove("hide");load()}
$("lbtn").onclick=function(){var b=this;b.disabled=true;$("lerr").textContent="";
  api("/api/login",{method:"POST",body:JSON.stringify({password:$("pw").value})}).then(function(){$("pw").value="";showApp()})
  .catch(function(e){$("lerr").textContent=e.message==="locked"?"অনেকবার ভুল হয়েছে। অনুগ্রহ করে "+bn(e.j.minutes)+" মিনিট পর আবার চেষ্টা করুন।":e.message==="not_set_up"?"প্যানেল এখনো চালু হয়নি।":"দুঃখিত, পাসওয়ার্ড সঠিক নয়।"})
  .finally(function(){b.disabled=false})};
$("pw").onkeydown=function(e){if(e.key==="Enter")$("lbtn").click()};
$("logout").onclick=function(){api("/api/logout",{method:"POST"}).then(showLogin)};
$("reload").onclick=function(){load();toast("নতুন তথ্য আনা হয়েছে")};
Array.prototype.forEach.call(document.querySelectorAll(".tab"),function(b){b.onclick=function(){
  Array.prototype.forEach.call(document.querySelectorAll(".tab"),function(x){x.classList.toggle("on",x===b)});
  ["dash","settings","music","phones","lic"].forEach(function(t){$("t-"+t).classList.toggle("hide",t!==b.dataset.t)});
  try{localStorage.setItem("mt_tab",b.dataset.t)}catch(e){}if(b.dataset.t==="lic")loadLic()}});

var S=null,C=null;
function load(){Promise.all([api("/api/admin/stats"),api("/api/admin/config")]).then(function(r){S=r[0];C=r[1];render();
  $("upd").textContent="· "+bdDate(S.now)}).catch(function(){})}
setInterval(function(){if(!document.hidden&&!$("app").classList.contains("hide"))api("/api/admin/stats").then(function(s){S=s;renderDash();renderPhones()}).catch(function(){})},60000);

function list(rows,label,total){if(!rows.length)return '<p class="mut">এখনো কোনো তথ্য নেই।</p>';
  var max=Math.max.apply(null,rows.map(function(r){return r.n}))||1;
  return '<table>'+rows.map(function(r){return '<tr><td>'+esc(label(r))+'<div class="meter"><i style="width:'+Math.round(r.n/max*100)+'%"></i></div></td><td class="n">'+bn(r.n)+'</td></tr>'}).join("")+'</table>'}
function tile(n,t,cls){return '<div class="tile '+(cls||"")+'"><b>'+bn(n)+'</b><span>'+t+'</span></div>'}

function renderDash(){var s=S;if(!s)return;
  var max=Math.max.apply(null,s.series.map(function(d){return d.active}))||1;
  var bars=s.series.map(function(d){return '<div class="bar" title="'+bn(d.d)+": "+bn(d.active)+' জন, নতুন '+bn(d.new)+'" style="height:'+Math.max(2,d.active/max*100)+'%"><i style="height:'+(d.active?Math.min(100,d.new/d.active*100):0)+'%"></i></div>'}).join("");
  var latest=s.latest?s.versions.filter(function(v){return v.vc>=s.latest.vc}).reduce(function(a,v){return a+v.n},0):null;
  $("t-dash").innerHTML=
   '<div class="grid">'+tile(s.online,'<span class="dot"></span>এখন ব্যবহার করছেন','hot')+tile(s.today,"আজ ব্যবহার করেছেন")+tile(s.week,"গত ৭ দিনে")+tile(s.month,"গত ৩০ দিনে")+
   tile(s.total,"মোট ইনস্টল")+tile(s.new_today,"আজ নতুন ইনস্টল")+tile(s.new_week,"৭ দিনে নতুন ইনস্টল")+tile(s.gone,"৩০ দিনের বেশি খোলেননি")+'</div>'+
   '<div class="card"><h2>গত ৩০ দিন</h2><div class="bars">'+bars+'</div><div class="legend"><span><em style="background:color-mix(in srgb,var(--brand) 30%,transparent)"></em>সেদিন ব্যবহার করেছেন</span><span><em style="background:var(--brand)"></em>নতুন ইনস্টল</span></div>'+
   '<p class="mut">গত ৩০ দিনে অ্যাপ মোট '+bn(s.opens_month||0)+' বার খোলা হয়েছে। "এখন ব্যবহার করছেন" = গত ১৫ মিনিটে অ্যাপ খোলা ছিল।</p></div>'+
   '<div class="two"><div class="card"><h2>ভার্সন</h2>'+(s.latest?'<p class="mut">সর্বশেষ ভার্সন '+esc(s.latest.vn)+' — এতে আছেন '+bn(latest)+' জন</p>':'')+list(s.versions,function(r){return (r.vn||"?")+" ("+r.vc+")"})+'</div>'+
   '<div class="card"><h2>দেশ</h2>'+list(s.countries,function(r){return COUNTRY[r.k]||r.k||"অজানা"})+'</div>'+
   '<div class="card"><h2>Android ভার্সন</h2>'+list(s.android,function(r){return "Android "+(ANDROID[r.k]||("SDK "+r.k))})+'</div>'+
   '<div class="card"><h2>ফোনের মডেল</h2>'+list(s.models,function(r){return r.k||"অজানা"})+'</div>'+
   '<div class="card"><h2>ফোনের ভাষা</h2>'+list(s.langs,function(r){return r.k||"অজানা"})+'</div></div>'+
   '<p class="mut" style="margin-top:12px">ভার্সন, দেশ, মডেল আর ভাষার হিসাব গত ৩০ দিনে অ্যাপ খোলা ফোনগুলোর। কারো নাম, ইমেইল, অ্যাকাউন্ট বা কী দেখছেন তা কখনো জানা হয় না।</p>'}

var SETS=[
 {k:"theme",t:"থিম: Light / Dark",d:"অ্যাপ সাদা (Light) না কালো (Dark) হবে। \"ফোনের মতো\" = ফোনে যেটা চালু, সেটা।",o:[["system","ফোনের মতো"],["light","Light (সাদা)"],["dark","Dark (কালো)"]]},
 {k:"accent",t:"রং-থিম",d:"বাটন, আইকন আর হাইলাইটের রং।",o:[[0,"Ember (লাল)"],[1,"Sakura (গোলাপি)"],[2,"Sunset (কমলা)"],[3,"Honey (হলুদ)"],[4,"Jade (সবুজ)"],[5,"Ocean (নীল)"],[6,"Amethyst (বেগুনি)"],[7,"Pearl (সাদা)"]]},
 {k:"icon",img:1,t:"অ্যাপের আইকন",d:"ফোনের হোম স্ক্রিনের আইকন আর অ্যাপের ভেতরে MaxTube নামের পাশের লোগো। ফোনে বদলাবে অ্যাপ থেকে বের হওয়ার পর।",o:[["Default","Classic (Default)"],["Classic","Black Heart"],["Fantasy","Fantasy"],["GlassHeart","Glass Heart"],["Ruby","OG Glass"],["Play","OG Play"],["PlayDark","OG Neon"],["Blaze","Fiery Blaze"],["RedCrt","Red CRT"],["Chrome","Chrome Play"],["PixelPlay","Pixel Play"],["StarryNight","Starry Night"],["ViceCity","GTA VI"]]},
 {k:"icon_bg",sw:1,t:"আইকনের পেছনের রং",d:"শুধু প্রথম ৮টি আইকনের (Classic থেকে Fiery Blaze) জন্য। বাকি ৫টি পুরো ছবি, ওগুলোর পেছনের রং বদলায় না।",o:[["","কালো"],["White","সাদা"],["Red","লাল"],["Glass","কাচ"]]},
 {k:"mtb_brand_name",t:"Home-এ লোগোর পাশে নাম",d:"বন্ধ করলে উপরে শুধু লোগো (আইকন) দেখাবে, \"MaxTube\" লেখা থাকবে না।",o:[[true,"নাম + লোগো"],[false,"শুধু লোগো"]]},
 {k:"mts_brand_label",text:15,ph:"MaxTube",t:"লোগোর পাশের নাম",d:"খালি রাখলে \"MaxTube\" দেখাবে। সর্বোচ্চ ১৫ অক্ষর।"},
 {k:"liquid",t:"Liquid glass ইফেক্ট",d:"কাচের মতো ঝকঝকে ইফেক্ট। বন্ধ করলে সাধারণ ঝাপসা কাচ।",o:[[true,"চালু"],[false,"বন্ধ"]]},
 {k:"splash",t:"খোলার অ্যানিমেশন",d:"অ্যাপ খোলার সময় যে অ্যানিমেশন দেখায়।",o:[[1,"Glass tile"],[2,"Glass shadow"],[3,"Trace"],[4,"Pill"],[5,"Ripple"],[0,"বন্ধ"]]},
 {k:"buffer",t:"ভিডিও বাফার",d:"ভিডিও আগে থেকে কতটা নামিয়ে রাখবে। বেশি হলে নেট ধীর হলেও কম থামে।",o:[["low","কম"],["medium","মাঝারি"],["high","বেশি (৭৫ সেকেন্ড) — ভালো"],["highest","সবচেয়ে বেশি (২ মিনিট) — মেমরি বেশি লাগে, ভিডিও পিছিয়ে যেতে পারে"]]}];
var pick={};
var MM=/*@MM*/[];
function setHtml(s){var h='';var cur=C.settings[s.k];var sel=(s.k in pick)?pick[s.k]:cur.v;
   h+='<div class="set"><h3>'+s.t+'</h3><div class="mut">'+s.d+' এখন: <span class="chip">'+esc(label(s,cur.v))+'</span>'+(cur.rev?' · সবার ফোনে প্রয়োগ হয়েছে '+bn(cur.rev)+' বার':'')+'</div>'+(s.text?'<div class="opts"><input type="text" maxlength="'+s.text+'" data-txt="'+s.k+'" value="'+esc(sel)+'" placeholder="'+(s.ph||"MaxMusic")+'"></div>':'<div class="opts">'+
   s.o.map(function(o){return '<button class="opt'+(s.img?' ic':'')+(o[0]===sel?' on':'')+'" data-k="'+s.k+'" data-v=\''+esc(JSON.stringify(o[0]))+'\'>'+
     (s.img?'<img src="/icon/'+o[0]+'.png" alt="" width="56" height="56"><br>':'')+(s.sw?'<i class="sw sw-'+(o[0]||"Black")+'"></i>':'')+esc(o[1])+'</button>'}).join("")+'</div>')+
   '<div class="row"><button class="btn ghost" data-save="'+s.k+'">নতুন ইনস্টলের জন্য সংরক্ষণ</button><button class="btn" data-push="'+s.k+'">সবার ফোনে প্রয়োগ</button></div></div>';return h}
function renderMusic(){var h='<div class="card"><h2>MaxMusic-এর ডিফল্ট সেটিংস</h2><p class="mut">MaxMusic (গানের অংশ)-এর Settings-এর সবকিছু। আগের মতোই: <b>নতুন ইনস্টলের জন্য সংরক্ষণ</b> = নতুন ইনস্টলে শুরুতে এটাই থাকবে; <b>সবার ফোনে প্রয়োগ</b> = যাঁদের অ্যাপ আছে, তাঁদের ফোনেও পরের বার খোলার সময় একবার বসে যাবে। পরে তাঁরা চাইলে নিজে বদলাতে পারবেন।</p></div>';
  MM.forEach(function(g){h+='<div class="card"><h2>'+esc(g.t)+'</h2>';g.items.forEach(function(s){h+=setHtml(s)});h+='</div>'});
  $("t-music").innerHTML=h}

function profileCard(){var p=C.profile;
  return '<div class="card"><h2>আরও: অ্যাপের Settings-এর সবকিছু একসাথে (ঐচ্ছিক)</h2>'+
  '<p class="mut">অ্যাপের Settings-এ যা যা আছে — হোম, প্লেয়ার, ভিডিও মান, সাবটাইটেল, বাটন, থিম, আইকন সবকিছু — একসাথে নিয়ন্ত্রণ করুন:<br>'+
  '১. নিজের ফোনে MaxTube যেমন চান তেমন সাজান।<br>২. MaxTube → <b>Settings → Backup → Save settings to a file</b> চাপুন, ফাইলটা ফোনে সংরক্ষণ করুন।<br>৩. নিচে সেই ফাইলটা দিন।<br>'+
  'কারো অ্যাকাউন্ট, দেখার ইতিহাস, ডাউনলোড বা পাসওয়ার্ড এতে থাকে না, বদলায়ও না।</p>'+
  (p?'<div class="set"><h3>এখন রাখা ফাইল</h3><div class="mut">'+esc(p.name||"settings.json")+' · '+bn(p.groups||0)+'টি অংশ, '+bn(p.keys||0)+'টি সেটিং · '+bdDate(p.at)+(p.rev?' · সবার ফোনে প্রয়োগ হয়েছে '+bn(p.rev)+' বার':' · শুধু নতুন ইনস্টলে বসবে')+'</div>'+
    '<div class="row" style="margin-top:10px"><button class="btn" id="ppush">সবার ফোনে প্রয়োগ</button><button class="btn ghost" id="pdel">ফাইলটি মুছুন</button></div></div>':
    '<p class="mut">এখনো কোনো ফাইল রাখা হয়নি — নতুন ইনস্টল অ্যাপের নিজের সেটিংসেই চলবে।</p>')+
  '<div class="set"><h3>'+(p?'নতুন ফাইল দিন':'ফাইল দিন')+'</h3><input id="pfile" type="file" accept=".json,application/json,text/plain" style="margin:8px 0">'+
  '<div class="row"><button class="btn ghost" id="psave">নতুন ইনস্টলের জন্য সংরক্ষণ</button><button class="btn" id="psavepush">সংরক্ষণ করে সবার ফোনে প্রয়োগ</button></div>'+
  '<p class="mut">"সবার ফোনে প্রয়োগ" করলে যাঁদের অ্যাপ আছে, তাঁদের ফোনে পরের বার অ্যাপ খোলার সময় সেটিংস বসে অ্যাপটি একবার নিজে থেকে আবার চালু হবে।</p></div></div>'}
function bindProfile(){
  function send(push){var f=$("pfile").files[0];if(!f){toast("অনুগ্রহ করে আগে ফাইলটি বেছে নিন");return}
    if(f.size>1000000){toast("দুঃখিত, ফাইলটি অনেক বড়");return}
    if(push&&!confirm("যাঁদের অ্যাপ আছে, তাঁদের সবার ফোনে পরের বার খোলার সময় এই সেটিংস বসে যাবে। এগিয়ে যাবেন?"))return;
    f.text().then(function(t){return api("/api/admin/profile",{method:"PUT",body:JSON.stringify({file:t,name:f.name,push:push})})})
    .then(function(c){C=c;renderSettings();toast(push?"সংরক্ষণ করে সবার ফোনে প্রয়োগের জন্য পাঠানো হয়েছে":"নতুন ইনস্টলের জন্য সংরক্ষণ করা হয়েছে")})
    .catch(function(e){toast(e.message==="not_settings"||e.message==="not_json"?"দুঃখিত, এটি MaxTube-এর Settings ফাইল নয়":"দুঃখিত, সংরক্ষণ করা যায়নি")})}
  $("psave").onclick=function(){send(false)};$("psavepush").onclick=function(){send(true)};
  if($("ppush"))$("ppush").onclick=function(){if(!confirm("যাঁদের অ্যাপ আছে, তাঁদের সবার ফোনে পরের বার খোলার সময় এই সেটিংস বসে যাবে। এগিয়ে যাবেন?"))return;
    api("/api/admin/profile",{method:"PUT",body:JSON.stringify({push:true})}).then(function(c){C=c;renderSettings();toast("সবার ফোনে প্রয়োগের জন্য পাঠানো হয়েছে")})};
  if($("pdel"))$("pdel").onclick=function(){if(!confirm("ফাইলটি মুছে ফেলবেন? যাঁদের ফোনে আগেই বসেছে, তাঁদের সেটিংস বদলাবে না।"))return;
    api("/api/admin/profile",{method:"DELETE"}).then(function(c){C=c;renderSettings();toast("ফাইলটি মুছে ফেলা হয়েছে")})}}
function renderSettings(){if(!C)return;var h='<div class="card"><h2>ডিফল্ট থিম ও সেটিংস</h2><p class="mut">প্রতিটি সেটিং বেছে নিয়ে দুইভাবে সংরক্ষণ করা যায়:<br>• <b>নতুন ইনস্টলের জন্য</b> — যাঁরা এখন থেকে নতুন করে অ্যাপ ইনস্টল করবেন, তাঁরা শুরুতে এটাই পাবেন।<br>• <b>সবার ফোনে প্রয়োগ</b> — যাঁদের অ্যাপ আছে, তাঁদের ফোনেও পরের বার অ্যাপ খোলার সময় একবার এটা বসে যাবে। পরে তাঁরা চাইলে নিজে বদলাতে পারবেন।</p>';
  SETS.forEach(function(s){h+=setHtml(s)});
  h+='<div class="set"><h3>কত পর পর হিসাব পাঠাবে</h3><div class="mut">অ্যাপ খোলা থাকলে কত মিনিট পর পর প্যানেলে জানাবে (৫–১২০ মিনিট)। কম রাখলে "এখন ব্যবহার করছেন" বেশি সঠিক হয়।</div><div class="row" style="margin-top:10px"><input id="pingm" type="number" min="5" max="120" style="max-width:120px" value="'+C.ping_minutes+'"><button class="btn ghost" id="pingsave">সংরক্ষণ</button></div></div></div>';
  h+=profileCard();
  $("t-settings").innerHTML=h;bindProfile();renderMusic();
  Array.prototype.forEach.call(document.querySelectorAll(".opt"),function(b){b.onclick=function(){pick[b.dataset.k]=JSON.parse(b.dataset.v);renderSettings()}});
  Array.prototype.forEach.call(document.querySelectorAll("[data-save],[data-push]"),function(b){b.onclick=function(){var k=b.dataset.save||b.dataset.push;var push=!!b.dataset.push;
   var v=(k in pick)?pick[k]:C.settings[k].v;var tx=document.querySelector('[data-txt="'+k+'"]');if(tx)v=tx.value.trim();
   if(push&&!confirm("যাঁদের অ্যাপ আছে, তাঁদের সবার ফোনে পরের বার খোলার সময় এটা বসে যাবে। এগিয়ে যাবেন?"))return;
   b.disabled=true;api("/api/admin/setting",{method:"PUT",body:JSON.stringify({key:k,v:v,push:push})}).then(function(c){C=c;delete pick[k];renderSettings();
    toast(push?"সবার ফোনে প্রয়োগের জন্য পাঠানো হয়েছে":"নতুন ইনস্টলের জন্য সংরক্ষণ করা হয়েছে")}).catch(function(){toast("দুঃখিত, সংরক্ষণ করা যায়নি");b.disabled=false})}});
  $("pingsave").onclick=function(){var m=parseInt($("pingm").value,10);api("/api/admin/ping",{method:"PUT",body:JSON.stringify({minutes:m})}).then(function(c){C=c;toast("সংরক্ষণ করা হয়েছে")}).catch(function(){toast("অনুগ্রহ করে ৫ থেকে ১২০-এর মধ্যে লিখুন")})};}
function label(s,v){if(s.text)return v||s.ph||"MaxMusic";var o=s.o.filter(function(o){return o[0]===v})[0];return o?o[1]:String(v)}

function renderPhones(){var s=S;if(!s)return;
  $("t-phones").innerHTML='<div class="card"><h2>সাম্প্রতিক ফোন</h2><p class="mut">শেষ যাঁরা অ্যাপ খুলেছেন (সর্বোচ্চ ৬০টি)। প্রতিটি ফোন শুধু একটি এলোমেলো নম্বর দিয়ে চেনা যায়, কারো নাম-পরিচয় জানা যায় না।</p><div style="overflow-x:auto"><table><tr><th>ফোন</th><th>মডেল</th><th>ভার্সন</th><th>দেশ</th><th>শেষ খোলা</th><th>প্রথম</th><th>খুলেছেন</th></tr>'+
  s.recent.map(function(r){return '<tr><td><code>'+esc(r.id)+'</code></td><td>'+esc(r.model)+'<div class="mut">Android '+esc(ANDROID[r.sdk]||r.sdk)+'</div></td><td>'+esc(r.vn)+'</td><td>'+esc(COUNTRY[r.country]||r.country||"—")+'</td><td>'+ago(r.last_seen)+'</td><td>'+bdDate(r.first_seen)+'</td><td class="n">'+bn(r.starts)+' বার</td></tr>'}).join("")+'</table></div></div>'}


// ---------- সাবস্ক্রিপশন (access codes) ----------
var L=null,licFilter="free",lastCodes=null,SH=null;
function loadLic(){Promise.all([api("/api/admin/license"),api("/api/admin/shop").catch(function(){return null})]).then(function(r){L=r[0];SH=r[1];renderLic()}).catch(function(){})}
function daysLeft(u){return Math.ceil((u-Date.now())/86400000)}
function bdDay(t){return new Intl.DateTimeFormat("bn-BD",{timeZone:"Asia/Dhaka",day:"numeric",month:"long",year:"numeric"}).format(new Date(t))}
function renderLic(){if(!L)return;var c=L.config,h="";
  h+='<div class="grid">'+tile(L.active,"মেয়াদ চালু আছে","hot")+tile(L.unused,"অব্যবহৃত কোড")+tile(L.subs.length,"মোট অ্যাকাউন্ট")+tile(L.codes.filter(function(x){return x.used_by}).length,"ব্যবহৃত কোড")+'</div>';
  h+='<div class="card"><h2>অ্যাপে কোড লাগবে কি না</h2><label class="swt"><input type="checkbox" id="lon"'+(c.on?" checked":"")+'><span><b>'+(c.on?"চালু — কোড ছাড়া MaxTube চলবে না":"বন্ধ — সবাই ফ্রি চালাতে পারছে")+'</b><div class="mut">চালু করার আগে অনুগ্রহ করে নিচে নিজের Gmail-কে access দিয়ে নিন, নইলে আপনার ফোনেও কোড চাইবে।</div></span></label>'+
   '<div style="margin-top:14px"><b>Buy Now লিংক</b><div class="mut">অ্যাপের "Buy Now" চাপলে এই Page খুলবে (maxottify.com-এর MaxTube প্রোডাক্টের লিংক)।</div><div class="row" style="margin-top:8px"><input class="lic-in" id="lurl" style="flex:1" placeholder="https://maxottify.com/product/..." value="'+esc(c.buy_url)+'"><button class="btn ghost" id="lurlsave">সংরক্ষণ</button></div></div></div>';
  var W=SH&&SH.watch;
  h+='<div class="card"><h2>maxottify.com সংযোগ</h2><p class="mut">সংযোগ থাকলে maxottify.com-এর Admin → Products → MaxTube প্রোডাক্টের স্টক Page থেকেই কোড তৈরি হয়ে স্টকে বসে যায় (একবারে ১০০০টি পর্যন্ত)। কোনো পাসওয়ার্ড লাগে না — maxottify.com নিজের চাবি দিয়ে প্রতিটি অনুরোধে সই করে।</p>'+
   (SH&&SH.connected?'<p><span class="pill ok">সংযুক্ত</span> <span class="mut">'+bdDate(SH.at)+' থেকে</span></p><button class="btn ghost" id="shre">আবার সংযোগ করুন</button> <button class="btn ghost" id="shoff">সংযোগ বন্ধ করুন</button>':'<p><span class="pill no">সংযুক্ত নয়</span></p><button class="btn" id="shre">maxottify.com-এর সাথে সংযোগ করুন</button>')+'</div>';
  h+='<div class="card"><h2>অটো আপডেট — নতুন MeeTube এলেই MaxTube</h2><p class="mut">প্রতি মিনিটে MeeTube ও MeeTube TV-র নতুন ভার্সন দেখা হয়। নতুন এলে সাথে সাথে MaxTube তৈরি শুরু হয় (প্রায় ৬–১০ মিনিট), তারপর ফোনগুলো ১৫ মিনিটের মধ্যে নিজে থেকেই আপডেট নেয়। এজন্য একবার একটি GitHub token দিতে হয় (নিচের নির্দেশনা দেখুন)।</p>'+
   '<table><tr><td>MeeTube (সর্বশেষ)</td><td><b>'+esc(W&&W.meetube||"—")+'</b></td></tr><tr><td>MeeTube TV (সর্বশেষ)</td><td><b>'+esc(W&&W.tv||"—")+'</b></td></tr><tr><td>শেষ দেখা হয়েছে</td><td>'+(W&&W.last_check?ago(W.last_check):"—")+'</td></tr><tr><td>শেষ বিল্ড শুরু</td><td>'+(W&&W.last_dispatch?bdDate(W.last_dispatch.at):"—")+'</td></tr><tr><td>GitHub token</td><td>'+(W&&W.has_token?'<span class="pill ok">দেওয়া আছে</span>':'<span class="pill no">দেওয়া হয়নি</span>')+(W&&W.pending?' <span class="pill no">একটি বিল্ড অপেক্ষায়</span>':"")+(W&&W.last_error&&W.last_error!=="no_token"?' <span class="mut">সমস্যা: '+esc(W.last_error)+'</span>':"")+'</td></tr></table>'+
   '<div class="row" style="margin-top:10px"><input class="lic-in" id="wtok" type="password" autocomplete="off" style="flex:1;min-width:200px" placeholder="github_pat_…"><button class="btn" id="wsave">token সংরক্ষণ</button><button class="btn ghost" id="wrun">এখনই দেখুন</button><button class="btn ghost" id="wbuild">এখনই বিল্ড করুন</button></div>'+
   '<details style="margin-top:8px"><summary class="mut">GitHub token কীভাবে বানাবেন</summary><ol class="mut"><li>github.com-এ লগ ইন করে Settings → Developer settings → Personal access tokens → <b>Fine-grained tokens</b> → Generate new token</li><li>Expiration: No expiration (বা ১ বছর)</li><li>Repository access: <b>Only select repositories</b> → MaxTube</li><li>Permissions → Repository permissions → <b>Actions: Read and write</b></li><li>Generate token → কপি করে এখানে বসিয়ে "token সংরক্ষণ" চাপুন। token আর কোথাও দেখানো হয় না।</li></ol></details></div>';
  h+='<div class="card"><h2>নতুন কোড বানান</h2><p class="mut">প্রতিটি কোড একবারই ব্যবহার করা যায়। কোড দিলে সেই Gmail-এর মেয়াদ এত দিন বাড়বে (আগের মেয়াদ থাকলে তার সাথে যোগ হবে)। maxottify.com সংযুক্ত থাকলে স্টক সেখান থেকেই বানানো ভালো; এখানে বানানো কোড স্টকে যোগ হয় না — নিজের জন্য বা কাউকে দেওয়ার জন্য কপি করে নিন। যত ইচ্ছা তত কোড বানাতে পারবেন।</p>'+
   '<div class="opts" id="ldays">'+[[30,"১ মাস"],[120,"৪ মাস"],[180,"৬ মাস"],[240,"৮ মাস"],[365,"১২ মাস"]].map(function(d){return '<button class="opt'+(d[0]===(renderLic.days||30)?" on":"")+'" data-d="'+d[0]+'">'+d[1]+'</button>'}).join("")+'</div>'+
   '<div class="row"><label>কত দিন <input class="lic-in" id="ldn" type="number" min="1" max="3650" style="width:110px" value="'+(renderLic.days||30)+'"></label><label>কয়টি কোড <input class="lic-in" id="lcount" type="number" min="1" style="width:110px" value="10"></label><input class="lic-in" id="lnote" style="flex:1;min-width:160px" placeholder="নোট (ঐচ্ছিক), যেমন: maxottify ১ মাস"><button class="btn" id="lmake">কোড বানান</button></div>'+
   (lastCodes?'<div class="set"><h3>নতুন '+bn(lastCodes.codes.length)+'টি কোড — '+bn(lastCodes.days)+' দিন</h3><div class="codes" id="lcodes">'+esc(lastCodes.codes.join("\n"))+'</div><button class="btn" id="lcopy">সব কপি করুন</button></div>':"")+'</div>';
  h+='<div class="card"><h2>কাউকে নিজে access দিন</h2><p class="mut">যে Gmail দিয়ে সে MaxTube-এ সাইন ইন করে, সেটি লিখুন (নিজের জন্য বা কাউকে ফ্রি দিতে)।</p><div class="row"><input class="lic-in" id="gacc" style="flex:1;min-width:200px" placeholder="example@gmail.com"><input class="lic-in" id="gdays" type="number" style="width:110px" value="30" title="দিন"><span class="mut">দিন</span><button class="btn" id="ggive">access দিন</button></div></div>';
  var shown=L.codes.filter(function(x){return licFilter==="all"||(licFilter==="free"?!x.used_by:!!x.used_by)});
  h+='<div class="card"><h2>কোডগুলো</h2><div class="opts">'+[["free","অব্যবহৃত"],["used","ব্যবহৃত"],["all","সব"]].map(function(f){return '<button class="opt'+(licFilter===f[0]?" on":"")+'" data-f="'+f[0]+'">'+f[1]+'</button>'}).join("")+'</div>'+
   (shown.length?'<div style="overflow-x:auto"><table><tr><th>কোড</th><th>দিন</th><th>নোট</th><th>অবস্থা</th><th></th></tr>'+shown.map(function(x){return '<tr><td><code>'+esc(x.code)+'</code></td><td>'+bn(x.days)+'</td><td>'+esc(x.note||"")+'</td><td>'+(x.used_by?'<span class="pill no">ব্যবহৃত</span><div class="mut">'+esc(x.used_by)+' · '+bdDate(x.used_at)+'</div>':'<span class="pill ok">অব্যবহৃত</span>')+'</td><td>'+(x.used_by?"":'<button class="btn ghost" data-del="'+esc(x.code)+'">মুছুন</button>')+'</td></tr>'}).join("")+'</table></div>':'<p class="mut">কোনো কোড নেই।</p>')+'</div>';
  h+='<div class="card"><h2>অ্যাকাউন্ট ও মেয়াদ</h2>'+(L.subs.length?'<div style="overflow-x:auto"><table><tr><th>Gmail</th><th>মেয়াদ</th><th>শেষ খোলা</th><th></th></tr>'+L.subs.map(function(s){var d=daysLeft(s.until);
    return '<tr><td>'+esc(s.account)+(s.note?'<div class="mut">'+esc(s.note)+'</div>':"")+'</td><td>'+(d>0?'<span class="pill ok">'+bn(d)+' দিন বাকি</span><div class="mut">'+bdDay(s.until)+' পর্যন্ত</div>':'<span class="pill no">মেয়াদ শেষ</span>')+'</td><td>'+(s.last_seen?ago(s.last_seen):"—")+'</td><td style="white-space:nowrap"><button class="btn ghost" data-add="'+esc(s.account)+'">+৩০ দিন</button> '+(d>0?'<button class="btn ghost" data-stop="'+esc(s.account)+'">বন্ধ</button>':"")+'</td></tr>'}).join("")+'</table></div>':'<p class="mut">এখনো কেউ কোড ব্যবহার করেননি।</p>')+'</div>';
  $("t-lic").innerHTML=h;
  $("lon").onchange=function(){var on=this.checked;if(on&&!confirm("চালু করলে কোড বা access ছাড়া কেউ MaxTube চালাতে পারবেন না। চালু করবেন?")){this.checked=false;return}
    api("/api/admin/license/config",{method:"PUT",body:JSON.stringify({on:on})}).then(function(r){L.config=r.config;renderLic();toast(on?"চালু করা হয়েছে":"বন্ধ করা হয়েছে")})};
  $("shre").onclick=function(){var b=this;b.disabled=true;api("/api/admin/shop/connect",{method:"POST",body:"{}"}).then(function(){toast("maxottify.com-এর সাথে সংযোগ হয়েছে");loadLic()}).catch(function(){b.disabled=false;toast("দুঃখিত, সংযোগ করা যায়নি। maxottify.com-এ নতুন আপডেট চালু আছে কি না দেখে আবার চেষ্টা করুন।")})};
  if($("shoff"))$("shoff").onclick=function(){if(!confirm("সংযোগ বন্ধ করলে maxottify.com আর নিজে থেকে কোড তৈরি করতে পারবে না। বন্ধ করবেন?"))return;api("/api/admin/shop",{method:"DELETE"}).then(function(){toast("সংযোগ বন্ধ করা হয়েছে");loadLic()})};
  $("wsave").onclick=function(){var b=this;b.disabled=true;api("/api/admin/watch",{method:"PUT",body:JSON.stringify({token:$("wtok").value})}).then(function(){toast("সংরক্ষণ করা হয়েছে");loadLic()}).catch(function(){b.disabled=false;toast("দুঃখিত, token-টি কাজ করছে না। MaxTube repository ও Actions: Read and write দেওয়া আছে কি না দেখুন।")})};
  $("wrun").onclick=function(){var b=this;b.disabled=true;api("/api/admin/watch/run",{method:"POST",body:"{}"}).then(function(){toast("দেখা হয়েছে");loadLic()}).catch(function(){b.disabled=false;toast("দুঃখিত, এখন দেখা যায়নি")})};
  $("wbuild").onclick=function(){if(!confirm("এখনই MaxTube বিল্ড শুরু করবেন? (নতুন MeeTube না থাকলে কিছু বদলাবে না)"))return;var b=this;b.disabled=true;api("/api/admin/watch/run",{method:"POST",body:JSON.stringify({build:true})}).then(function(r){toast(r.watch.last_error?"দুঃখিত, শুরু করা যায়নি — আগে GitHub token দিন":"বিল্ড শুরু হয়েছে");loadLic()}).catch(function(){b.disabled=false;toast("দুঃখিত, শুরু করা যায়নি")})};
  $("lurlsave").onclick=function(){api("/api/admin/license/config",{method:"PUT",body:JSON.stringify({buy_url:$("lurl").value})}).then(function(r){L.config=r.config;toast("লিংক সংরক্ষণ করা হয়েছে")}).catch(function(){toast("অনুগ্রহ করে https:// দিয়ে শুরু হওয়া সঠিক লিংক দিন")})};
  Array.prototype.forEach.call(document.querySelectorAll("#ldays .opt"),function(b){b.onclick=function(){renderLic.days=+b.dataset.d;renderLic()}});
  $("lmake").onclick=function(){var b=this,d=parseInt($("ldn").value,10),n=parseInt($("lcount").value,10),note=$("lnote").value,all=[];
    if(!(d>=1&&d<=3650)||!(n>=1))return toast("অনুগ্রহ করে দিন (১–৩৬৫০) ও কোডের সংখ্যা ঠিকভাবে লিখুন");
    b.disabled=true;
    // the server makes up to 1000 codes per request: keep asking until the whole number is made
    function next(){var k=Math.min(1000,n-all.length);b.textContent="তৈরি হচ্ছে… "+bn(all.length)+" / "+bn(n);
      api("/api/admin/license/codes",{method:"POST",body:JSON.stringify({days:d,count:k,note:note})}).then(function(r){
        all=all.concat(r.codes);if(all.length<n&&r.codes.length)return next();
        lastCodes={codes:all,days:d};renderLic.days=d;loadLic();toast(bn(all.length)+"টি কোড বানানো হয়েছে")})
      .catch(function(){if(all.length){lastCodes={codes:all,days:d};renderLic.days=d;loadLic()}
        toast(all.length?"দুঃখিত, "+bn(all.length)+"টি বানানোর পর থেমে গেছে — বাকিগুলোর জন্য আবার চাপুন":"দুঃখিত, এখন কোড বানানো যায়নি");b.disabled=false;b.textContent="কোড বানান"})}
    next()};
  if($("lcopy"))$("lcopy").onclick=function(){var t=lastCodes.codes.join("\n");(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){toast("সব কোড কপি হয়েছে")}).catch(function(){toast("কোডগুলো নির্বাচন করে কপি করুন")})};
  $("ggive").onclick=function(){var a=$("gacc").value.trim(),d=parseInt($("gdays").value,10);if(!a)return toast("অনুগ্রহ করে Gmail লিখুন");
    api("/api/admin/license/sub",{method:"PUT",body:JSON.stringify({account:a,days:d})}).then(function(){toast("access দেওয়া হয়েছে");loadLic()}).catch(function(){toast("দুঃখিত, দেওয়া যায়নি")})};
  Array.prototype.forEach.call(document.querySelectorAll("[data-f]"),function(b){b.onclick=function(){licFilter=b.dataset.f;renderLic()}});
  Array.prototype.forEach.call(document.querySelectorAll("[data-del]"),function(b){b.onclick=function(){if(!confirm("এই কোডটি মুছে ফেলবেন? এরপর এটি আর কাজ করবে না।"))return;
    api("/api/admin/license/code",{method:"DELETE",body:JSON.stringify({code:b.dataset.del})}).then(function(){toast("মুছে ফেলা হয়েছে");loadLic()})}});
  Array.prototype.forEach.call(document.querySelectorAll("[data-add]"),function(b){b.onclick=function(){
    api("/api/admin/license/sub",{method:"PUT",body:JSON.stringify({account:b.dataset.add,days:30})}).then(function(){toast("৩০ দিন যোগ হয়েছে");loadLic()})}});
  Array.prototype.forEach.call(document.querySelectorAll("[data-stop]"),function(b){b.onclick=function(){if(!confirm(b.dataset.stop+" — এর মেয়াদ এখনই বন্ধ করবেন?"))return;
    api("/api/admin/license/sub",{method:"PUT",body:JSON.stringify({account:b.dataset.stop,stop:true})}).then(function(){toast("বন্ধ করা হয়েছে");loadLic()})}});
}
function render(){renderDash();renderSettings();renderPhones();
  var t;try{t=localStorage.getItem("mt_tab")}catch(e){}if(t){var b=document.querySelector('.tab[data-t="'+t+'"]');if(b)b.click()}}

api("/api/me").then(function(m){m.admin?showApp():showLogin()}).catch(showLogin);
})();`.replace("/*@MM*/[]", () => JSON.stringify(MM_GROUPS));
