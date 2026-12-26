import base64
import hmac
import ipaddress
import json
import mimetypes
import os
import platform
import shutil
import socket
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

HOST = "0.0.0.0"
PORT = 8765
PASSWORD = os.environ.get("NOVA_PANEL_PASSWORD", "")
FILES = Path(os.environ.get("NOVA_FILES_DIR", r"C:\NOVA\Files")).resolve()
BACKUPS = Path(os.environ.get("NOVA_BACKUPS_DIR", r"C:\NOVA\Backups")).resolve()
FILES.mkdir(parents=True, exist_ok=True)
BACKUPS.mkdir(parents=True, exist_ok=True)

# Intentionally limited app catalogue; no arbitrary shell/PowerShell endpoint.
APPS = {
    "opencode": "SST.opencode",
    "opencode-desktop": "SST.OpenCodeDesktop",
    "chatgpt": "9PLM9XGG6VKS",   # Microsoft Store (current ChatGPT app, not Classic)
    "freebuff": "freebuff",      # npm package; Node.js is installed first if missing
    "7zip": "7zip.7zip",
    "vlc": "VideoLAN.VLC",
    "notepadplusplus": "Notepad++.Notepad++",
    "python": "Python.Python.3.12",
    "git": "Git.Git",
}

PAGE = r"""<!doctype html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NOVA SERVER | پنل مدیریت</title>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>
:root{color-scheme:dark;--line:#98a6ff29;--mu:#9da6d4;--vi:#8b5cf6;--cy:#22d3ee;--ok:#34d399;--bad:#fb7185}
*{box-sizing:border-box;margin:0;padding:0}
body{font:14px/1.8 Vazirmatn,"Segoe UI",Tahoma,sans-serif;color:#eef0ff;background:radial-gradient(900px 600px at 85% -10%,#4c1d9566,transparent),radial-gradient(800px 600px at 0 100%,#0e749040,transparent),#070b1d fixed;min-height:100vh}
aside{position:fixed;inset:0 0 0 auto;width:250px;padding:20px 14px;overflow:auto;background:#0c1130e8;border-left:1px solid var(--line);backdrop-filter:blur(18px);z-index:20;transition:transform .3s}
.logo{font-size:19px;font-weight:800;direction:ltr;text-align:right;padding:0 10px 18px;letter-spacing:1px}
nav a{display:flex;gap:12px;align-items:center;padding:9px 12px;margin:3px 0;border-radius:12px;color:var(--mu);text-decoration:none;transition:.2s}
nav a:hover{background:#ffffff0c;color:#fff}nav a.on{color:#fff;background:linear-gradient(270deg,#8b5cf655,#22d3ee14);box-shadow:inset -3px 0 var(--cy)}
svg.i{width:19px;height:19px;flex:none;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
main{margin-right:250px;padding:24px clamp(14px,3vw,36px) 50px}
header{display:flex;align-items:center;gap:12px;margin-bottom:22px}h1{font-size:23px;font-weight:800;flex:1}
.pill{display:inline-flex;gap:8px;align-items:center;padding:5px 14px;border-radius:99px;border:1px solid var(--line);background:#ffffff08;white-space:nowrap}
.pill:before{content:"";width:8px;height:8px;border-radius:50%;background:var(--c,#fbbf24);box-shadow:0 0 10px var(--c,#fbbf24);animation:p 2s infinite}
@keyframes p{50%{opacity:.35}}@keyframes in{from{opacity:0;transform:translateY(8px)}}
section{display:none}section.on{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;animation:in .35s}
.c{grid-column:span 4;background:linear-gradient(150deg,#232c66a6,#111739a6);border:1px solid var(--line);border-radius:20px;padding:20px;backdrop-filter:blur(16px);box-shadow:0 14px 40px #0006;min-width:0}
.h{grid-column:span 6}.f{grid-column:1/-1}h2{font-size:14px;font-weight:700;margin-bottom:8px}p,.mu{color:var(--mu)}
.v{font-size:30px;font-weight:800;line-height:1.5;overflow-wrap:anywhere}.ltr{direction:ltr;unicode-bidi:isolate;text-align:right}
.ch{width:100%;height:120px;direction:ltr;margin-top:8px;border-bottom:1px solid var(--line);background:repeating-linear-gradient(#0000 0 29px,#98a6ff12 29px 30px)}
.ch path{fill:none;stroke:var(--k);stroke-width:2.5}.ch .a{fill:var(--k);opacity:.14;stroke:none}
.bar{height:9px;border-radius:9px;background:#ffffff12;overflow:hidden;margin:10px 0}.bar i{display:block;height:100%;width:0;background:linear-gradient(270deg,var(--vi),var(--cy));transition:width .6s}
button,.btn,input,select{font:inherit;color:#fff;border-radius:11px;border:1px solid var(--line);padding:7px 15px;background:#ffffff0d}
button,.btn{cursor:pointer;text-decoration:none;display:inline-block;transition:.2s}button:hover,.btn:hover{border-color:var(--cy);background:#22d3ee1a}
.pri{background:linear-gradient(135deg,#7c3aed,#2563eb);border:0;font-weight:700}.pri:hover{filter:brightness(1.15);background:linear-gradient(135deg,#7c3aed,#2563eb)}.del{color:var(--bad)}
button:disabled{opacity:.5;cursor:wait}:focus-visible{outline:2px solid var(--cy);outline-offset:2px}select option{background:#111739}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:8px 0}.row input:not([type=file]){flex:1;min-width:160px}
.tw{overflow:auto;max-height:65vh}table{width:100%;border-collapse:collapse;white-space:nowrap}th,td{padding:9px 12px;text-align:right;border-bottom:1px solid var(--line)}th{position:sticky;top:0;background:#151c48;color:var(--mu);font-weight:500}tbody tr:hover{background:#ffffff08}
pre{direction:ltr;text-align:left;white-space:pre-wrap;overflow-wrap:anywhere;background:#050819b3;border:1px solid var(--line);border-radius:12px;padding:14px;max-height:360px;overflow:auto;margin-top:10px;font:12.5px/1.7 Consolas,monospace}
#drop{border:2px dashed #8b5cf680;border-radius:16px;padding:24px;text-align:center}#appout{unicode-bidi:plaintext;text-align:start}#drop input{max-width:100%}#drop.over{background:#22d3ee14;border-color:var(--cy)}
#toast{position:fixed;bottom:20px;left:20px;max-width:min(420px,90vw);padding:12px 18px;border-radius:14px;background:#17205a;border:1px solid var(--ok);z-index:30;overflow-wrap:anywhere}#toast.bad{border-color:var(--bad)}#toast:empty{display:none}
#menu{display:none}
@media(max-width:1150px){.c{grid-column:span 6}.f{grid-column:1/-1}}
@media(max-width:900px){aside{transform:translateX(100%);visibility:hidden}aside.open{transform:none;visibility:visible}main{margin:0}#menu{display:block}}
@media(max-width:620px){.c{grid-column:1/-1}h1{font-size:18px}.v{font-size:25px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}.calm *{animation:none!important;transition:none!important}
#bg{position:fixed;inset:0;z-index:-1;pointer-events:none}
body[data-theme=cyber]{--vi:#2563eb;--cy:#06f0ff}body[data-theme=matrix]{--vi:#059669;--cy:#a3ff5c}body[data-theme=sunset]{--vi:#db2777;--cy:#fb923c}
.c{background-image:radial-gradient(280px at var(--mx,-999px) var(--my,-999px),color-mix(in srgb,var(--cy) 17%,transparent),transparent),linear-gradient(150deg,#232c66a6,#111739b3);transition:transform .25s,border-color .25s}
.c:hover{border-color:color-mix(in srgb,var(--cy) 55%,transparent)}#dash .c:hover{transform:translateY(-3px)}section.on>.c{animation:in .5s backwards}
nav a.on{background:linear-gradient(270deg,color-mix(in srgb,var(--vi) 45%,transparent),transparent)}.pri,.pri:hover{background:linear-gradient(135deg,var(--vi),color-mix(in srgb,var(--cy) 45%,#1e3a8a))}
.hero{display:flex;gap:30px;align-items:center;flex-wrap:wrap;box-shadow:0 0 60px color-mix(in srgb,var(--vi) 30%,transparent)}
.orb{position:relative;width:220px;height:220px;margin-inline:auto}.orb svg{width:100%;height:100%;overflow:visible}.orb>div{position:absolute;inset:0;display:grid;place-content:center;text-align:center}.orb b{font-size:52px;line-height:1.2}
circle{fill:none;stroke-width:8}.tr{stroke:#ffffff12}.fg{stroke:url(#gr);stroke-linecap:round;stroke-dasharray:100;stroke-dashoffset:100;transition:stroke-dashoffset .9s cubic-bezier(.3,1.4,.5,1);filter:drop-shadow(0 0 5px var(--cy))}.fg.hot{stroke:var(--bad)}
.d{stroke:var(--cy);stroke-width:1;stroke-dasharray:2 7;opacity:.6;transform-origin:center}.spin{animation:sp 18s linear infinite}.rev{animation-direction:reverse;animation-duration:11s}@keyframes sp{to{transform:rotate(360deg)}}
.hi{flex:1;min-width:230px}.hi h2{font-size:32px;direction:ltr;text-align:right;background:linear-gradient(90deg,var(--cy),#fff,var(--vi));-webkit-background-clip:text;background-clip:text;color:transparent;overflow-wrap:anywhere}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.chips span{padding:4px 12px;border:1px solid var(--line);border-radius:99px;background:#0004}
.ring{position:relative;width:min(160px,100%);aspect-ratio:1;margin:auto}.ring svg{width:100%;height:100%;transform:rotate(-90deg);overflow:visible}.ring .v{position:absolute;inset:0;display:grid;place-content:center}
.ch2{display:block;width:100%;height:200px;direction:ltr}
#top li,#feed li{list-style:none;display:flex;justify-content:space-between;gap:10px;padding:6px 12px;margin:5px 0;border-radius:10px;background:linear-gradient(to left,color-mix(in srgb,var(--vi) 38%,transparent) var(--w,0%),#ffffff08 var(--w,0%))}
dialog{margin:10vh auto auto;width:min(520px,92vw);padding:14px;color:#fff;background:#10163af5;border:1px solid var(--cy);border-radius:18px;box-shadow:0 0 60px #000}dialog::backdrop{background:#000a;backdrop-filter:blur(5px)}#pq{width:100%}#pl{max-height:55vh;overflow:auto}#pl button{display:block;width:100%;text-align:right;margin-top:6px}#pl .sel{background:color-mix(in srgb,var(--vi) 50%,transparent)}
@media(min-width:621px){.c.tri{grid-column:span 4}}
</style></head><body>
<canvas id="bg" aria-hidden="true"></canvas><dialog id="pal" aria-label="دستور سریع"><input id="pq" placeholder="چه کاری انجام بدهم؟"><div id="pl"></div></dialog>
<aside id="side"><div class="logo">NOVA SERVER</div><nav id="nav"></nav></aside>
<main>
<header><button id="menu" aria-label="منو">☰</button><h1 id="title"></h1><button data-cmd aria-label="دستور سریع">⌕ Ctrl+K</button><span class="pill" id="state" role="status">در حال اتصال</span></header>

<section id="dash">
<div class="c f hero"><svg width="0" height="0" style="position:absolute"><linearGradient id="gr"><stop style="stop-color:var(--cy)"/><stop offset="1" style="stop-color:var(--vi)"/></linearGradient></svg>
<div class="orb"><svg viewBox="0 0 120 120"><circle class="spin d" cx="60" cy="60" r="58"/><circle class="spin rev d" cx="60" cy="60" r="43"/><g transform="rotate(-90 60 60)"><circle class="tr" cx="60" cy="60" r="50"/><circle class="fg" id="rscore" cx="60" cy="60" r="50" pathLength="100"/></g></svg><div><b id="score">—</b><span class="mu">امتیاز سلامت</span></div></div>
<div class="hi"><h2 id="hname">NOVA</h2><p class="v" id="verdict">در حال اتصال…</p><p id="os" class="ltr"></p><div class="chips"><span>روشن: <b id="uptime">—</b></span><span>IP: <b class="ltr" data-ip>—</b></span><span id="clock"></span></div><button data-copy>کپی آی‌پی</button></div></div>
<div class="c tri"><h2>پردازنده</h2><div class="ring"><svg viewBox="0 0 120 120"><circle class="tr" cx="60" cy="60" r="52"/><circle class="fg" id="rcpu" cx="60" cy="60" r="52" pathLength="100"/></svg><div class="v" id="cpu">—</div></div></div><div class="c tri"><h2>حافظه</h2><div class="ring"><svg viewBox="0 0 120 120"><circle class="tr" cx="60" cy="60" r="52"/><circle class="fg" id="rram" cx="60" cy="60" r="52" pathLength="100"/></svg><div class="v" id="ram">—</div></div><p class="ltr" id="ramd"></p></div><div class="c tri"><h2>دیسک C</h2><div class="ring"><svg viewBox="0 0 120 120"><circle class="tr" cx="60" cy="60" r="52"/><circle class="fg" id="rdisk" cx="60" cy="60" r="52" pathLength="100"/></svg><div class="v" id="disk">—</div></div><p class="ltr" id="diskd"></p></div>
<div class="c f"><h2>نبض زنده <span class="mu"><i style="color:var(--cy)">● پردازنده</i> <i style="color:var(--vi)">● حافظه</i></span></h2><canvas class="ch2" id="wave"></canvas></div>
<div class="c h"><h2>شبکه: <span id="netst">—</span></h2><div class="row"><span>دریافت: <b id="down">—</b></span><span>ارسال: <b id="up">—</b></span></div><canvas class="ch2" id="netc"></canvas></div>
<div class="c h"><h2>پردازش‌های پرمصرف (حافظه)</h2><ul id="top"><li class="mu">در حال دریافت…</li></ul></div>
<div class="c f"><h2>رویدادهای زنده</h2><ul id="feed"></ul></div>
</section>

<section id="files">
<div class="c f"><h2>بارگذاری فایل</h2><div id="drop"><p>فایل‌ها را اینجا رها کنید (هر فایل حداکثر ۲۵ مگابایت). فایل هم‌نام جایگزین می‌شود.</p><input type="file" id="pick" multiple aria-label="انتخاب فایل"></div></div>
<div class="c f"><div class="row"><input id="qf" placeholder="جستجوی فایل"><button data-load="files">تازه‌سازی</button></div><div class="tw"><table><thead><tr><th>نام فایل<th>حجم<th>تاریخ<th>عملیات</thead><tbody id="tf"></tbody></table></div></div>
</section>

<section id="win">
<div class="c f"><h2>این سرور</h2><div class="v ltr" id="hostn">—</div><p class="ltr" id="os2"></p></div>
<div class="c"><h2>پردازش‌ها</h2><p>مشاهده مصرف حافظه و زمان پردازنده.</p><a class="btn" href="#proc">باز کردن پردازش‌ها</a></div>
<div class="c"><h2>سرویس‌ها</h2><p>مشاهده وضعیت سرویس‌های ویندوز.</p><a class="btn" href="#svc">باز کردن سرویس‌ها</a></div>
<div class="c"><h2>برنامه‌ها</h2><p>نصب برنامه‌های تأییدشده.</p><a class="btn" href="#apps">باز کردن نصب برنامه‌ها</a></div>
</section>

<section id="proc"><div class="c f"><div class="row"><input id="qp" placeholder="جستجو با نام یا شناسه"><button data-load="proc">تازه‌سازی</button></div><p id="np"></p><div class="tw"><table><thead><tr><th>شناسه<th>نام<th>زمان CPU (ثانیه)<th>حافظه (MB)</thead><tbody id="tp"></tbody></table></div></div></section>

<section id="svc"><div class="c f"><div class="row"><input id="qs" placeholder="جستجوی سرویس"><button data-load="svc">تازه‌سازی</button></div><p id="ns"></p><div class="tw"><table><thead><tr><th>وضعیت<th>نام<th>عنوان</thead><tbody id="ts"></tbody></table></div></div></section>

<section id="apps"><div class="c f"><h2>خروجی نصب</h2><p>فقط برنامه‌های همین فهرست قابل نصب‌اند. نصب ممکن است چند دقیقه طول بکشد.</p><pre id="appout">آماده</pre></div></section>

<section id="net">
<div class="c f"><h2>آزمایش Ping</h2><div class="row"><input id="host" class="ltr" value="1.1.1.1" aria-label="میزبان"><button class="pri" id="ping">اجرای Ping</button></div><pre id="pingout">آماده</pre></div>
</section>

<section id="tail">
<div class="c"><h2>آی‌پی این سرور</h2><div class="v ltr" data-ip>—</div><button data-copy>کپی آی‌پی</button></div>
<div class="c f"><div class="row"><h2>وضعیت دستگاه‌های شبکه خصوصی</h2><button data-load="tail">تازه‌سازی</button></div><pre id="tsout">…</pre></div>
</section>

<section id="sec">
<div class="c h"><h2>احراز هویت</h2><p>همه مسیرها با HTTP Basic محافظت می‌شوند. رمز از متغیر NOVA_PANEL_PASSWORD خوانده می‌شود.</p></div>
<div class="c h"><h2>دسترسی شبکه</h2><p>پورت ۸۷۶۵ را عمومی نکنید. فایروال ویندوز باید ورودی را به محدوده 100.64.0.0/10 محدود کند. این صفحه قانون فایروال را بررسی نمی‌کند.</p></div>
<div class="c h"><h2>فایل‌ها</h2><p>عملیات فایل فقط داخل پوشه فایل‌های NOVA انجام می‌شود.</p></div>
<div class="c h"><h2>اجرای دستور</h2><p>امکان اجرای دستور دلخواه PowerShell یا Shell وجود ندارد. درخواست‌های تغییردهنده از سایت‌های دیگر رد می‌شوند.</p></div>
</section>

<section id="bak"><div class="c f"><h2>پشتیبان فایل‌های NOVA</h2><p>از پوشه فایل‌ها یک آرشیو ZIP در پوشه پشتیبان‌ها ساخته می‌شود.</p><div class="row"><button class="pri" id="mkbak">ساخت پشتیبان جدید</button></div><div class="tw"><table><thead><tr><th>آرشیو<th>حجم<th>تاریخ</thead><tbody id="tb"></tbody></table></div></div></section>

<section id="set"><div class="c f"><h2>نمایش پنل</h2><div class="row"><label for="iv">تازه‌سازی زنده هر</label><select id="iv"><option value="2000">۲ ثانیه<option value="3000">۳ ثانیه<option value="5000">۵ ثانیه<option value="10000">۱۰ ثانیه</select></div><div class="row"><label><input type="checkbox" id="calm"> کاهش حرکت و انیمیشن</label></div><div class="row" id="themes"><span>رنگ‌بندی:</span></div><p>این تنظیمات فقط در همین مرورگر ذخیره می‌شوند.</p></div></section>
</main><div id="toast" aria-live="polite"></div>
<script>
const $=s=>document.querySelector(s),$$=s=>document.querySelectorAll(s);
const NAV=[['dash','داشبورد','M4 4h7v7H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 13h7v7H4z'],['files','مدیریت فایل‌ها','M3 6h6l2 2h10v11H3z'],['win','مدیریت ویندوز','M4 5l7-1v7H4zM13 4l7-1v8h-7zM4 13h7v7l-7-1zM13 13h7v8l-7-1z'],['proc','پردازش‌ها','M3 12h4l3-8 4 16 3-8h4'],['svc','سرویس‌ها','M4 5h16v6H4zM4 13h16v6H4zM8 8h.01M8 16h.01'],['apps','نصب برنامه‌ها','M12 3v12m-5-5 5 5 5-5M4 20h16'],['net','مدیریت شبکه','M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6zM12 8v4M6 16v-4h12v4'],['tail','Tailscale','M5 5h.01M12 5h.01M19 5h.01M5 12h.01M12 12h.01M19 12h.01M12 19h.01M5 19h.01M19 19h.01'],['sec','امنیت','M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM9 12l2 2 4-4'],['bak','پشتیبان‌گیری','M4 8h16v12H4zM3 4h18v4H3zM10 12h4'],['set','تنظیمات','M4 7h10m4 0h2M4 17h4m4 0h8M16 5v4M10 15v4']];
function el(t,x,c){const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e}
async function api(p,o){const r=await fetch(p,o),t=await r.text();if(!r.ok)throw Error(t||r.status);try{return JSON.parse(t)}catch{return t}}
const post=(p,b)=>api(p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});
let tt;function toast(m,bad){log(m,bad);const t=$('#toast');t.textContent=m;t.className=bad?'bad':'';clearTimeout(tt);tt=setTimeout(()=>t.textContent='',6000)}
async function busy(b,fn){if(b)b.disabled=true;try{await fn()}catch(e){toast('خطا: '+e.message.slice(0,300),true)}finally{if(b)b.disabled=false}}
const fa=(n,d=0)=>n.toLocaleString('fa-IR',{maximumFractionDigits:d});
const size=b=>b<1024?fa(b)+' بایت':b<1048576?fa(b/1024,1)+' کیلوبایت':fa(b/1048576,1)+' مگابایت';
const date=s=>new Date(s*1000).toLocaleString('fa-IR');
function table(id,rows,empty){const b=$(id);b.replaceChildren(...rows.map(cells=>{const r=el('tr');for(const c of cells){const d=el('td');d.append(c instanceof Node?c:el('bdi',c));r.append(d)}return r}));if(!rows.length){const d=el('td',empty,'mu');d.colSpan=4;const r=el('tr');r.append(d);b.append(r)}}
let files=[],procs=[],svcs=[];
function drawFiles(){const q=$('#qf').value.toLowerCase();table('#tf',files.filter(f=>f.name.toLowerCase().includes(q)).map(f=>{const w=el('span',null,'row'),a=el('a','دانلود','btn'),d=el('button','حذف','del');a.href='/api/download?name='+encodeURIComponent(f.name);d.onclick=()=>{if(confirm('فایل «'+f.name+'» حذف شود؟'))busy(d,async()=>{await post('/api/delete',{name:f.name});toast('فایل حذف شد');await LOAD.files()})};w.append(a,d);return[f.name,size(f.bytes),date(f.mtime),w]}),'فایلی نیست. یک فایل بارگذاری کنید.')}
function drawProc(){const q=$('#qp').value.toLowerCase(),l=procs.filter(p=>(p.ProcessName+' '+p.Id).toLowerCase().includes(q));$('#np').textContent=fa(l.length)+' پردازش';table('#tp',l.map(p=>[String(p.Id),p.ProcessName,fa(p.CPU||0,1),fa((p.WorkingSet64||0)/1048576,1)]),'پردازشی یافت نشد')}
function drawSvc(){const q=$('#qs').value.toLowerCase(),l=svcs.filter(s=>(s.Name+' '+s.DisplayName).toLowerCase().includes(q));$('#ns').textContent=fa(svcs.filter(s=>s.Status=='Running').length)+' سرویس در حال اجرا از '+fa(svcs.length);table('#ts',l.map(s=>{const p=el('span',s.Status=='Running'?'در حال اجرا':s.Status=='Stopped'?'متوقف':s.Status,'pill');p.style.setProperty('--c',s.Status=='Running'?'var(--ok)':'var(--bad)');return[p,s.Name,s.DisplayName]}),'سرویسی یافت نشد')}
const LOAD={
files:async()=>{files=await api('/api/files');drawFiles()},
proc:async()=>{table('#tp',[],'در حال دریافت…');try{procs=await api('/api/processes?format=json');drawProc()}catch(e){table('#tp',[],'دریافت پردازش‌ها ناموفق بود');throw e}},
svc:async()=>{table('#ts',[],'در حال دریافت…');try{svcs=await api('/api/services?format=json');drawSvc()}catch(e){table('#ts',[],'دریافت سرویس‌ها ناموفق بود');throw e}},
tail:async()=>{$('#tsout').textContent='در حال دریافت…';$('#tsout').textContent=await api('/api/tailscale')},
bak:async()=>table('#tb',(await api('/api/backups')).map(f=>[f.name,size(f.bytes),date(f.mtime)]),'هنوز پشتیبانی ساخته نشده است')};
for(const[id,name,d]of NAV){const a=el('a');a.href='#'+id;a.innerHTML='<svg class="i" viewBox="0 0 24 24"><path d="'+d+'"/></svg>';a.append(el('span',name));$('#nav').append(a)}
function route(){const n=NAV.find(x=>'#'+x[0]==location.hash)||NAV[0];$$('section').forEach(s=>s.classList.toggle('on',s.id==n[0]));$$('nav a').forEach(a=>a.classList.toggle('on',a.hash=='#'+n[0]));$('#title').textContent=n[1];$('#side').classList.remove('open');scrollTo(0,0);if(LOAD[n[0]])busy(null,LOAD[n[0]])}
addEventListener('hashchange',route);
$('#menu').onclick=e=>{e.stopPropagation();$('#side').classList.toggle('open')};$('main').onclick=()=>$('#side').classList.remove('open');
$$('[data-load]').forEach(b=>b.onclick=()=>busy(b,LOAD[b.dataset.load]));
$('#qf').oninput=drawFiles;$('#qp').oninput=drawProc;$('#qs').oninput=drawSvc;
async function upload(list){const p=$('#pick');p.disabled=true;for(const f of list)await busy(null,async()=>{if(!f.size||f.size>26214400)throw Error(f.name+': حجم باید بین ۱ بایت و ۲۵ مگابایت باشد');toast('در حال بارگذاری '+f.name);await api('/api/upload?name='+encodeURIComponent(f.name),{method:'POST',body:f});toast(f.name+' بارگذاری شد')});p.value='';p.disabled=false;busy(null,LOAD.files)}
$('#pick').onchange=e=>upload([...e.target.files]);
const dr=$('#drop');dr.ondragover=e=>{e.preventDefault();dr.classList.add('over')};dr.ondragleave=()=>dr.classList.remove('over');dr.ondrop=e=>{e.preventDefault();dr.classList.remove('over');upload([...e.dataTransfer.files])};
for(const[k,n,d]of[['opencode','OpenCode','دستیار کدنویسی در ترمینال'],['opencode-desktop','OpenCode Desktop','نسخهٔ دسکتاپ OpenCode'],['chatgpt','ChatGPT','برنامهٔ دسکتاپ از Microsoft Store'],['freebuff','Freebuff','دستیار کدنویسی رایگان؛ در صورت نیاز Node.js هم نصب می‌شود'],['7zip','7-Zip','فشرده‌سازی و استخراج فایل'],['vlc','VLC','پخش صدا و ویدئو'],['notepadplusplus','Notepad++','ویرایشگر متن و کد'],['python','Python 3.12','محیط اجرای پایتون'],['git','Git','مدیریت نسخه کد']]){const c=el('div',null,'c'),b=el('button','نصب '+n,'pri inst');c.append(el('h2',n),el('p',d),b);b.onclick=()=>{if(!confirm(n+' نصب شود؟'))return;const all=$$('.inst');all.forEach(x=>x.disabled=true);$('#appout').textContent='در حال نصب '+n+' …';busy(null,async()=>{try{$('#appout').textContent=await post('/api/install',{name:k})||'دستور پایان یافت'}catch(e){$('#appout').textContent=e.message;throw e}finally{all.forEach(x=>x.disabled=false)}})};$('#apps').append(c)}
$('#ping').onclick=e=>busy(e.target,async()=>{$('#pingout').textContent='در حال آزمایش…';try{$('#pingout').textContent=await api('/api/ping?host='+encodeURIComponent($('#host').value.trim()))}catch(x){$('#pingout').textContent=x.message;throw x}});
$('#mkbak').onclick=e=>busy(e.target,async()=>{const r=await post('/api/backup');toast('پشتیبان ساخته شد: '+r.backup);await LOAD.bak()});
let ip='';$$('[data-copy]').forEach(b=>b.onclick=()=>{if(!ip)return toast('آی‌پی Tailscale پیدا نشد',true);const i=el('input');i.value=ip;document.body.append(i);i.select();document.execCommand('copy');i.remove();toast('آی‌پی کپی شد')});
const hist={cpu:[],ram:[]};
function metric(k,v){$('#'+k).textContent=v==null?'—':fa(v)+'٪';const r=$('#r'+k);r.style.strokeDashoffset=100-(v||0);r.classList.toggle('hot',v>=90);if(v!=null&&hist[k]){hist[k].push(v);if(hist[k].length>40)hist[k].shift()}}
function state(on){if(last!==on){last=on;log(on?'ارتباط با سرور برقرار شد':'ارتباط با سرور قطع شد',!on)}const s=$('#state');s.textContent=on?'سرور آنلاین':'ارتباط قطع است';s.style.setProperty('--c',on?'var(--ok)':'var(--bad)')}
let prev,timer,run=false,every=3000;
async function tick(){if(run)return;clearTimeout(timer);run=true;if(!document.hidden)try{const d=await api('/api/status'),now=Date.now();state(true);metric('cpu',d.cpu_pct);metric('ram',d.ram_pct);$('#ramd').textContent=d.ram;
metric('disk',d.disk_pct);$('#diskd').textContent=d.disk;
boot=d.uptime_seconds==null?null:Date.now()/1000-d.uptime_seconds;
$('#os').textContent=$('#os2').textContent=d.os;$('#hostn').textContent=d.hostname;ip=d.tailscale_ip||'';$$('[data-ip]').forEach(e=>e.textContent=ip||'—');
$('#netst').textContent=d.net_up==null?'نامشخص':d.net_up?'رابط شبکه فعال':'رابط شبکه غیرفعال';
if(prev&&d.net_recv!=null){const t=(now-prev.t)/1000,sp=(a,b)=>size(Math.round(Math.max(0,a-b)/t))+' در ثانیه';$('#down').textContent=sp(d.net_recv,prev.r);$('#up').textContent=sp(d.net_sent,prev.s)}after(d,now);prev={t:now,r:d.net_recv,s:d.net_sent}}catch{state(false);prev=null;boot=null;$('#score').textContent='—';$('#verdict').textContent='ارتباط قطع است'}run=false;timer=setTimeout(tick,every)}
function save(){try{localStorage.nova=JSON.stringify({every,calm:$('#calm').checked})}catch{}}
try{const c=JSON.parse(localStorage.nova);every=c.every||3000;$('#calm').checked=c.calm}catch{}
$('#iv').value=every;document.body.classList.toggle('calm',$('#calm').checked);
$('#iv').onchange=e=>{every=+e.target.value;save();tick()};$('#calm').onchange=e=>{document.body.classList.toggle('calm',e.target.checked);save()};
document.addEventListener('visibilitychange',()=>{if(!document.hidden)tick()});
let last,boot,sel=0,shown=[],pc='#22d3ee',P=[],mx=-999,my=-999;const net=[],hot={};
function log(m,bad){const li=el('li');li.append(el('span',(bad?'⚠ ':'✦ ')+m),el('span',new Date().toLocaleTimeString('fa-IR'),'mu'));$('#feed').prepend(li);while($('#feed').children.length>6)$('#feed').lastChild.remove()}
function after(d,now){$('#hname').textContent=d.hostname;
if(d.cpu_pct!=null){const v=Math.max(0,Math.round(100-Math.max(0,d.cpu_pct-50)*.5-Math.max(0,d.ram_pct-60)*.9-Math.max(0,(d.disk_pct||0)-75)*1.5));$('#score').textContent=fa(v);$('#rscore').style.strokeDashoffset=100-v;$('#verdict').textContent=v>=80?'همه‌چیز عالیه':v>=50?'کمی تحت فشار':'نیاز به رسیدگی'}else $('#verdict').textContent='آنلاین';
for(const[k,n]of[['cpu','پردازنده'],['ram','حافظه'],['disk','دیسک']]){const v=d[k+'_pct'];if(v>=90&&!hot[k]){hot[k]=1;toast(n+' از ۹۰٪ گذشت',true)}else if(v<80)hot[k]=0}
if(prev&&d.net_recv!=null){net.push(Math.max(0,d.net_recv-prev.r)/((now-prev.t)/1000));if(net.length>40)net.shift()}redraw()}
function draw(id,series,max){const c=$(id),w=c.clientWidth,h=c.clientHeight;if(!w)return;const r=devicePixelRatio||1;c.width=w*r;c.height=h*r;const g=c.getContext('2d');g.scale(r,r);g.strokeStyle='#98a6ff1c';for(let i=1;i<4;i++){g.beginPath();g.moveTo(0,h*i/4);g.lineTo(w,h*i/4);g.stroke()}
for(const[a,v]of series){if(a.length<2)continue;const col=getComputedStyle(document.body).getPropertyValue(v).trim(),X=i=>w-(a.length-1-i)*w/39,Y=y=>h-6-y/max*(h-16);g.beginPath();g.moveTo(X(0),Y(a[0]));for(let i=1;i<a.length;i++){const m=(X(i-1)+X(i))/2;g.bezierCurveTo(m,Y(a[i-1]),m,Y(a[i]),X(i),Y(a[i]))}g.strokeStyle=g.fillStyle=g.shadowColor=col;g.lineWidth=2.5;g.shadowBlur=14;g.stroke();g.shadowBlur=0;g.lineTo(X(a.length-1),h);g.lineTo(X(0),h);g.globalAlpha=.13;g.fill();g.globalAlpha=1}}
function redraw(){draw('#wave',[[hist.cpu,'--cy'],[hist.ram,'--vi']],100);draw('#netc',[[net,'--cy']],Math.max(1024,...net))}
async function top5(){if(document.hidden||!$('#dash').classList.contains('on'))return;try{const l=(await api('/api/processes?format=json')).sort((a,b)=>b.WorkingSet64-a.WorkingSet64).slice(0,5);$('#top').replaceChildren(...l.map(p=>{const li=el('li');li.append(el('bdi',p.ProcessName),el('span',size(p.WorkingSet64),'mu'));li.style.setProperty('--w',p.WorkingSet64/l[0].WorkingSet64*100+'%');return li}))}catch{$('#top').replaceChildren(el('li','در دسترس نیست','mu'))}}
const TH=[['','نبولا'],['cyber','سایبر'],['matrix','ماتریکس'],['sunset','غروب']];
function theme(t){document.body.dataset.theme=t;pc=getComputedStyle(document.body).getPropertyValue('--cy').trim();try{localStorage.novaTheme=t}catch{}redraw()}
for(const[k,n]of TH){const b=el('button',n);b.onclick=()=>theme(k);$('#themes').append(b)}
const CMDS=[...NAV.map(n=>['رفتن به '+n[1],()=>location.hash=n[0]]),['ساخت پشتیبان',()=>{location.hash='bak';$('#mkbak').click()}],['تغییر رنگ‌بندی',()=>theme(TH[(TH.findIndex(t=>t[0]==document.body.dataset.theme)+1)%TH.length][0])],['تمام‌صفحه',()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.()],['کپی آی‌پی Tailscale',()=>$('[data-copy]').click()]];
function pdraw(){const q=$('#pq').value.trim().toLowerCase();shown=CMDS.filter(c=>c[0].toLowerCase().includes(q));sel=Math.max(0,Math.min(sel,shown.length-1));$('#pl').replaceChildren(...shown.map((c,i)=>{const b=el('button',c[0],i==sel?'sel':'');b.onclick=()=>{$('#pal').close();c[1]()};return b}))}
function palette(){const p=$('#pal');if(p.open)return p.close();$('#pq').value='';sel=0;pdraw();p.showModal()}
$$('[data-cmd]').forEach(b=>b.onclick=palette);$('#pq').oninput=pdraw;$('#pal').onclick=e=>{if(e.target==e.currentTarget)e.target.close()};
$('#pq').onkeydown=e=>{if(e.key=='ArrowDown'||e.key=='ArrowUp'){e.preventDefault();sel+=e.key=='ArrowDown'?1:-1;pdraw()}else if(e.key=='Enter')$('#pl').children[sel]?.click()};
addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.code=='KeyK'){e.preventDefault();palette()}});
const bg=$('#bg'),bx=bg.getContext('2d');
function fit(){bg.width=innerWidth;bg.height=innerHeight;P=Array.from({length:Math.min(80,innerWidth/14|0)},()=>[Math.random()*bg.width,Math.random()*bg.height,Math.random()-.5,Math.random()-.5]);redraw()}
function anim(){requestAnimationFrame(anim);if(document.hidden||$('#calm').checked||matchMedia('(prefers-reduced-motion:reduce)').matches)return;bx.clearRect(0,0,bg.width,bg.height);bx.fillStyle=bx.strokeStyle=pc;
const line=(a,x,y,max)=>{const d=Math.hypot(a[0]-x,a[1]-y);if(d<max){bx.globalAlpha=(1-d/max)*.3;bx.beginPath();bx.moveTo(a[0],a[1]);bx.lineTo(x,y);bx.stroke()}};
P.forEach((p,i)=>{p[0]=(p[0]+p[2]*.4+bg.width)%bg.width;p[1]=(p[1]+p[3]*.4+bg.height)%bg.height;bx.globalAlpha=.6;bx.fillRect(p[0],p[1],2,2);for(let j=i+1;j<P.length;j++)line(p,P[j][0],P[j][1],120);line(p,mx,my,180)})}
addEventListener('pointermove',e=>{mx=e.clientX;my=e.clientY;const c=e.target.closest?.('.c');if(c){const r=c.getBoundingClientRect();c.style.setProperty('--mx',mx-r.left+'px');c.style.setProperty('--my',my-r.top+'px')}});
addEventListener('resize',fit);addEventListener('hashchange',()=>{redraw();top5()});
setInterval(()=>{$('#clock').textContent=new Date().toLocaleTimeString('fa-IR');if(boot){const t=Math.floor(Date.now()/1000-boot);$('#uptime').textContent=fa(Math.floor(t/86400))+' روز و '+new Date(t%86400*1000).toLocaleTimeString('fa-IR',{timeZone:'UTC',hourCycle:'h23'})}},1000);
$$('section').forEach(x=>[...x.children].forEach((c,i)=>c.style.animationDelay=i*60+'ms'));
let saved='';try{saved=localStorage.novaTheme||''}catch{}
route();theme(saved);fit();anim();tick();top5();setInterval(top5,30000);
</script></body></html>"""

def run(args, timeout=30, limit=12000, encoding=None):
    try:
        p = subprocess.run(args, capture_output=True, text=True, encoding=encoding, errors="replace", timeout=timeout, shell=False)
        return (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()[:limit]
    except Exception as e:
        return str(e)

def step(args, timeout=300):
    try:
        p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        # 0x8A15002B / 0x8A150061: winget reports the package is already installed/current.
        ok = (p.returncode & 0xFFFFFFFF) in (0, 0x8A15002B, 0x8A150061)
        return ok, (p.stdout + "\n" + p.stderr).strip()[-6000:]
    except Exception as e:
        return False, str(e)

def winget(package, source="winget"):
    return step(["winget","install","--id",package,"--exact","--source",source,"--silent",
                 "--disable-interactivity","--accept-package-agreements","--accept-source-agreements"])

def find_npm():
    # A freshly installed Node.js is not on this process's PATH yet, so also check its default folder.
    default = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "nodejs" / "npm.cmd"
    return shutil.which("npm") or (str(default) if default.is_file() else None)

def install(name):
    package = APPS[name]
    if name == "freebuff":
        ok, log = True, ""
        if not find_npm():
            ok, log = winget("OpenJS.NodeJS.LTS")
        npm = find_npm()
        if npm:
            ok, out = step([npm, "install", "-g", package])
            log = (log + "\n\n" + out).strip()
        else:
            ok, log = False, log + "\nnpm not found"
    else:
        ok, log = winget(package, "msstore" if name == "chatgpt" else "winget")
    return ("✅ نصب انجام شد" if ok else "❌ نصب ناموفق بود") + "\n\n" + log

def safe_path(name):
    name = str(name or "")
    if not name or name in (".", "..") or Path(name).name != name or any(c in name for c in ("/", "\\", ":", "\0")):
        raise ValueError("Invalid filename")
    p = (FILES / name).resolve()
    if p.parent != FILES:
        raise ValueError("Invalid path")
    return p

def listing(folder):
    items = []
    for p in folder.iterdir():
        if p.is_file():
            st = p.stat()
            items.append({"name": p.name, "size": f"{st.st_size} bytes", "bytes": st.st_size, "mtime": st.st_mtime})
    return sorted(items, key=lambda x: x["mtime"], reverse=True)

# Fixed read-only queries; no request data is ever placed in these commands.
PS_JSON = {
    "/api/processes": "Get-Process -ErrorAction SilentlyContinue | Sort-Object CPU -Descending | Select-Object -First 100 Id,ProcessName,CPU,WorkingSet64",
    "/api/services": "Get-Service -ErrorAction SilentlyContinue | Sort-Object DisplayName | Select-Object @{n='Status';e={\"$($_.Status)\"}},Name,DisplayName",
}

class Handler(BaseHTTPRequestHandler):
    server_version = "NOVA/1.0"
    def log_message(self, fmt, *args):
        print("NOVA:", fmt % args)

    def authorized(self):
        if not PASSWORD:
            return False
        header = self.headers.get("Authorization", "")
        if not header.startswith("Basic "):
            return False
        try:
            raw = base64.b64decode(header[6:]).decode("utf-8")
            _, supplied = raw.split(":", 1)
            return hmac.compare_digest(supplied.encode(), PASSWORD.encode())
        except Exception:
            return False

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def guard(self):
        if not self.authorized():
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="NOVA SERVER"')
            self.send_header("Content-Length", "0")
            self.end_headers()
            return False
        return True

    def do_GET(self):
        if not self.guard(): return
        u = urlparse(self.path)
        if u.path == "/":
            return self.send(200, PAGE, "text/html; charset=utf-8")
        if u.path == "/api/status":
            tsip = os.environ.get("NOVA_TAILSCALE_IP", "")
            d = {"os": platform.system()+" "+platform.release(), "hostname": platform.node(),
                 "cpu": "n/a", "ram": "n/a", "disk": "n/a", "uptime": "n/a"}
            try:
                import psutil
                cpu = psutil.cpu_percent(interval=0.3)
                d.update(cpu=f"{cpu:.0f}%", cpu_pct=round(cpu))
                vm = psutil.virtual_memory()
                d.update(ram=f"{vm.percent:.0f}% ({vm.used//(1024**3)} / {vm.total//(1024**3)} GB)", ram_pct=round(vm.percent))
                seconds = int(time.time()-psutil.boot_time())
                d.update(uptime=f"{seconds//3600} hours", uptime_seconds=seconds)
                io = psutil.net_io_counters()
                d.update(net_sent=io.bytes_sent, net_recv=io.bytes_recv)
                d["net_up"] = any(v.isup for k, v in psutil.net_if_stats().items() if not k.lower().startswith("lo"))
                if not tsip:
                    cgnat = ipaddress.ip_network("100.64.0.0/10")
                    tsip = next((a.address for group in psutil.net_if_addrs().values() for a in group
                                 if a.family == socket.AF_INET and ipaddress.ip_address(a.address) in cgnat), "")
                disk = psutil.disk_usage("C:\\")
                d.update(disk=f"{disk.free//(1024**3)} GB free / {disk.total//(1024**3)} GB", disk_pct=round(disk.percent))
            except Exception as e:
                self.log_message("status: %s", e)
            d.update(net=tsip or "check Tailscale", tailscale_ip=tsip)
            return self.send(200, json.dumps(d))
        if u.path == "/api/files":
            return self.send(200, json.dumps(listing(FILES)))
        if u.path == "/api/backups":
            return self.send(200, json.dumps(listing(BACKUPS)))
        if u.path == "/api/download":
            from urllib.parse import parse_qs
            try:
                name = parse_qs(u.query).get("name", [""])[0]
                p = safe_path(name)
                if not p.is_file(): return self.send(404, "Not found")
                return self.send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream",
                                 {"Content-Disposition": "attachment; filename*=UTF-8''" + quote(p.name)})
            except Exception as e: return self.send(400, str(e))
        if u.path in ("/api/processes","/api/services","/api/tailscale","/api/ping"):
            from urllib.parse import parse_qs
            if u.path in PS_JSON and parse_qs(u.query).get("format") == ["json"]:
                script = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + PS_JSON[u.path] + " | ConvertTo-Json -Compress"
                out = run(["powershell","-NoProfile","-Command",script], 60, 2000000, "utf-8")
                try:
                    rows = json.loads(out)
                except ValueError:
                    return self.send(502, out[:2000] or "No output")
                return self.send(200, json.dumps(rows if isinstance(rows, list) else [rows]))
            if u.path == "/api/processes":
                out = run(["powershell","-NoProfile","-Command","Get-Process | Sort-Object CPU -Descending | Select-Object -First 30 Id,ProcessName,CPU,WorkingSet64 | Format-Table -AutoSize"])
            elif u.path == "/api/services":
                out = run(["powershell","-NoProfile","-Command","Get-Service | Sort-Object Status,DisplayName | Select-Object -First 60 Status,Name,DisplayName | Format-Table -AutoSize"])
            elif u.path == "/api/tailscale":
                out = run([r"C:\Program Files\Tailscale\tailscale.exe","status"])
            else:
                host = parse_qs(u.query).get("host",["1.1.1.1"])[0]
                import re
                if not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", host): return self.send(400,"Invalid host")
                out = run(["ping","-n","4",host],timeout=15)
            return self.send(200,json.dumps(out))
        return self.send(404, "Not found")

    def do_POST(self):
        if not self.guard(): return
        u = urlparse(self.path)
        # Block cross-site requests that would reuse the browser's saved Basic credentials.
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            return self.send(403, "Cross-origin request blocked")
        try:
            if u.path == "/api/upload":
                from urllib.parse import parse_qs
                name = parse_qs(u.query).get("name",[""])[0]
                p = safe_path(name)
                length = int(self.headers.get("Content-Length","0"))
                if length < 1 or length > 25*1024*1024: return self.send(413,"File must be 1 byte to 25 MB")
                data = self.rfile.read(length)
                p.write_bytes(data)
                return self.send(200,json.dumps({"saved":p.name,"bytes":len(data)}))
            length = int(self.headers.get("Content-Length","0"))
            if not 0 <= length <= 65536: return self.send(413,"Request too large")
            payload = json.loads(self.rfile.read(length) or b"{}")
            if u.path == "/api/delete":
                p = safe_path(payload.get("name"))
                if not p.is_file(): return self.send(404,"Not found")
                p.unlink()
                return self.send(200,json.dumps({"deleted":p.name}))
            if u.path == "/api/backup":
                target = BACKUPS / ("nova-files-" + time.strftime("%Y%m%d-%H%M%S") + ".zip")
                shutil.make_archive(str(target.with_suffix("")),"zip",FILES)
                return self.send(200,json.dumps({"backup":str(target)}))
            if u.path == "/api/install":
                name = payload.get("name")
                if name not in APPS: return self.send(400,"Package not allowed")
                return self.send(200,json.dumps(install(name)))
            return self.send(404,"Not found")
        except Exception as e:
            return self.send(400,str(e))

if __name__ == "__main__":
    if not PASSWORD:
        raise SystemExit("NOVA_PANEL_PASSWORD environment variable is required")
    print(f"NOVA dashboard listening on {HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
