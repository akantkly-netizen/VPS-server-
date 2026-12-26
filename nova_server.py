import base64
import html
import json
import mimetypes
import os
import platform
import shutil
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

HOST = "0.0.0.0"
PORT = 8765
PASSWORD = os.environ.get("NOVA_PANEL_PASSWORD", "")
FILES = Path(os.environ.get("NOVA_FILES_DIR", r"C:\NOVA\Files")).resolve()
BACKUPS = Path(os.environ.get("NOVA_BACKUPS_DIR", r"C:\NOVA\Backups")).resolve()
FILES.mkdir(parents=True, exist_ok=True)
BACKUPS.mkdir(parents=True, exist_ok=True)

# Intentionally limited app catalogue; no arbitrary shell/PowerShell endpoint.
APPS = {
    "7zip": "7zip.7zip",
    "vlc": "VideoLAN.VLC",
    "notepadplusplus": "Notepad++.Notepad++",
    "python": "Python.Python.3.12",
    "git": "Git.Git",
}

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NOVA SERVER</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#0b1020;color:#e8eefc;font:15px system-ui}
header{padding:24px 5%;background:#121a30;border-bottom:1px solid #293653}h1{margin:0;font-size:26px}
small,.muted{color:#9eacc8}.wrap{max-width:1100px;margin:24px auto;padding:0 16px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.card{background:#121a30;border:1px solid #293653;border-radius:14px;padding:18px;margin-bottom:14px}
h2{font-size:17px;margin:0 0 14px}button,input{font:inherit;border-radius:8px;padding:9px 11px;border:1px solid #405174;background:#1b2945;color:#fff}
button{cursor:pointer;margin:4px 3px 4px 0}button:hover{background:#2b416b}input{max-width:100%}
.value{font-size:23px;font-weight:700;margin-top:8px;overflow-wrap:anywhere}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1020;padding:10px;border-radius:8px}
a{color:#9cc4ff}#files{max-height:260px;overflow:auto}li{margin:6px 0}
</style></head><body>
<header><h1>NOVA SERVER</h1><small>Windows cloud management • Tailscale protected</small></header>
<div class="wrap">
<div class="grid">
<div class="card"><small>Operating system</small><div class="value" id="os">Loading…</div></div>
<div class="card"><small>CPU load</small><div class="value" id="cpu">—</div></div>
<div class="card"><small>Memory used</small><div class="value" id="ram">—</div></div>
<div class="card"><small>Disk free (C:)</small><div class="value" id="disk">—</div></div>
<div class="card"><small>Uptime</small><div class="value" id="uptime">—</div></div>
<div class="card"><small>Network / Tailscale</small><div class="value" id="net">—</div></div>
</div>
<div class="card"><h2>Windows management</h2>
<div class="row"><button onclick="loadProcesses()">Refresh processes</button><button onclick="loadServices()">Refresh services</button><button onclick="backup()">Backup NOVA files</button></div>
<pre id="adminout">Choose an action.</pre></div>
<div class="card"><h2>File manager (C:\NOVA\Files)</h2>
<div class="row"><input type="file" id="upload"><button onclick="uploadFile()">Upload</button><button onclick="loadFiles()">Refresh files</button></div>
<ul id="files"></ul></div>
<div class="card"><h2>Install approved applications</h2>
<div class="row"><button onclick="installApp('7zip')">7-Zip</button><button onclick="installApp('vlc')">VLC</button><button onclick="installApp('notepadplusplus')">Notepad++</button><button onclick="installApp('python')">Python</button><button onclick="installApp('git')">Git</button></div>
<pre id="appout">Only the listed packages can be installed from this panel.</pre></div>
<div class="card"><h2>Network diagnostics</h2>
<div class="row"><input id="host" value="1.1.1.1" aria-label="Host"><button onclick="pingHost()">Ping test</button><button onclick="tailscale()">Tailscale status</button></div>
<pre id="netout">Ready.</pre></div>
<div class="card"><h2>About security</h2><small>Dashboard requires HTTP Basic authentication and the Windows firewall limits inbound access to Tailscale CGNAT addresses (100.64.0.0/10). Do not expose port 8765 publicly. File operations are confined to C:\NOVA\Files. This panel does not provide arbitrary command execution.</small></div>
</div>
<script>
async function api(path,opts={}){let r=await fetch(path,opts);let t=await r.text();if(!r.ok)throw Error(t||r.status);try{return JSON.parse(t)}catch{return t}}
function show(id,x){document.getElementById(id).textContent=typeof x==='string'?x:JSON.stringify(x,null,2)}
async function refresh(){try{let d=await api('/api/status');for(let k of ['os','cpu','ram','disk','uptime','net'])document.getElementById(k).textContent=d[k]}catch(e){show('os','Error: '+e.message)}}
async function loadFiles(){try{let a=await api('/api/files');let ul=document.getElementById('files');ul.innerHTML='';for(let f of a){let li=document.createElement('li');let link=document.createElement('a');link.href='/api/download?name='+encodeURIComponent(f.name);link.textContent=f.name;li.append(link,document.createTextNode(' ('+f.size+') '));let b=document.createElement('button');b.textContent='Delete';b.onclick=async()=>{if(confirm('Delete '+f.name+'?')){await api('/api/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:f.name})});loadFiles()}};li.append(b);ul.append(li)}}catch(e){show('files',e.message)}}
async function uploadFile(){let f=document.getElementById('upload').files[0];if(!f)return alert('Choose a file');let b=await f.arrayBuffer();await api('/api/upload?name='+encodeURIComponent(f.name),{method:'POST',body:b});loadFiles()}
async function loadProcesses(){show('adminout',await api('/api/processes'))}
async function loadServices(){show('adminout',await api('/api/services'))}
async function backup(){show('adminout',await api('/api/backup',{method:'POST'}))}
async function installApp(name){show('appout',await api('/api/install',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name})}))}
async function pingHost(){let h=document.getElementById('host').value;show('netout',await api('/api/ping?host='+encodeURIComponent(h)))}
async function tailscale(){show('netout',await api('/api/tailscale'))}
refresh();loadFiles();setInterval(refresh,15000);
</script></body></html>"""

def run(args, timeout=30):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout, shell=False)
        return (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()[:12000]
    except Exception as e:
        return str(e)

def safe_path(name):
    name = unquote(str(name or ""))
    if not name or name in (".", "..") or Path(name).name != name or any(c in name for c in ("/", "\\", "\0")):
        raise ValueError("Invalid filename")
    p = (FILES / name).resolve()
    if p.parent != FILES:
        raise ValueError("Invalid path")
    return p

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
            return supplied == PASSWORD
        except Exception:
            return False

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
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
            try:
                import psutil
                cpu = f"{psutil.cpu_percent(interval=0.3):.0f}%"
                vm = psutil.virtual_memory()
                ram = f"{vm.percent:.0f}% ({vm.used//(1024**3)} / {vm.total//(1024**3)} GB)"
                disk = psutil.disk_usage("C:\\")
                disk_s = f"{disk.free//(1024**3)} GB free / {disk.total//(1024**3)} GB"
                uptime = f"{int((time.time()-psutil.boot_time())//3600)} hours"
            except Exception:
                cpu, ram, disk_s, uptime = "n/a", "n/a", "n/a", "n/a"
            tsip = os.environ.get("NOVA_TAILSCALE_IP", "check Tailscale")
            return self.send(200, json.dumps({"os":platform.system()+" "+platform.release(),"cpu":cpu,"ram":ram,"disk":disk_s,"uptime":uptime,"net":tsip}))
        if u.path == "/api/files":
            data = [{"name":p.name,"size":f"{p.stat().st_size} bytes"} for p in FILES.iterdir() if p.is_file()]
            return self.send(200, json.dumps(data))
        if u.path == "/api/download":
            from urllib.parse import parse_qs
            try:
                name = parse_qs(u.query).get("name", [""])[0]
                p = safe_path(name)
                if not p.is_file(): return self.send(404, "Not found")
                return self.send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            except Exception as e: return self.send(400, str(e))
        if u.path in ("/api/processes","/api/services","/api/tailscale","/api/ping"):
            from urllib.parse import parse_qs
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
                package = APPS.get(name)
                if not package: return self.send(400,"Package not allowed")
                out = run(["winget","install","--id",package,"--exact","--silent","--accept-package-agreements","--accept-source-agreements"],timeout=240)
                return self.send(200,json.dumps(out))
            return self.send(404,"Not found")
        except Exception as e:
            return self.send(400,str(e))

if __name__ == "__main__":
    if not PASSWORD:
        raise SystemExit("NOVA_PANEL_PASSWORD environment variable is required")
    print(f"NOVA dashboard listening on {HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
