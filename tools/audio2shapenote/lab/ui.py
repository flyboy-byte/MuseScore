#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Control page for the overnight runner: how much of the computer it uses, progress, results.

    python3 ui.py            # then open http://127.0.0.1:8765  (add --open to open it for you)

Only this computer can reach it. Standard library only. Nothing starts until a button is pressed.
"""
import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import night  # noqa: E402

TOKEN = secrets.token_urlsafe(16)  # a web page you visit cannot press these buttons without it
ACTION = threading.Lock()
LAST_CPU = {}


def meminfo():
    values = {line.split(":")[0]: int(line.split()[1]) / 1048576 for line in Path("/proc/meminfo").read_text().splitlines()}
    return {"total": values["MemTotal"], "free": values["MemAvailable"]}


def machine_busy():
    """Share of all processor threads in use since the last look."""
    numbers = [int(x) for x in Path("/proc/stat").read_text().split("\n")[0].split()[1:9]]
    total, idle = sum(numbers), numbers[3] + numbers[4]
    before = LAST_CPU.get("machine")
    LAST_CPU["machine"] = (total, idle)
    return None if not before or total == before[0] else 100 * (1 - (idle - before[1]) / (total - before[0]))


def service():
    keys = "ActiveState,MemoryCurrent,MemoryMax,CPUUsageNSec,CPUQuotaPerSecUSec,TasksCurrent"
    p = subprocess.run(["systemctl", "--user", "show", night.UNIT, "-p", keys], capture_output=True, text=True,
                       timeout=10)
    s = dict(line.split("=", 1) for line in p.stdout.splitlines() if "=" in line)
    running = s.get("ActiveState") in ("active", "activating", "deactivating")
    out = {"running": running, "memory": None, "cap": None, "cores": None, "core_cap": None, "tasks": None}
    if not running:
        LAST_CPU.pop("service", None)
        return out
    if s.get("MemoryCurrent", "").isdigit():
        out["memory"] = int(s["MemoryCurrent"]) / 2 ** 30
    if s.get("MemoryMax", "").isdigit():
        out["cap"] = int(s["MemoryMax"]) / 2 ** 30
    quota = re.match(r"([\d.]+)s$", s.get("CPUQuotaPerSecUSec", ""))
    out["core_cap"] = float(quota[1]) if quota else None
    out["tasks"] = s.get("TasksCurrent")
    if s.get("CPUUsageNSec", "").isdigit():
        now = (time.time(), int(s["CPUUsageNSec"]) / 1e9)
        before = LAST_CPU.get("service")
        LAST_CPU["service"] = now
        if before and now[0] - before[0] > 0.5:
            out["cores"] = max(0.0, (now[1] - before[1]) / (now[0] - before[0]))
    return out


def folder_gb(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total / 2 ** 30


def read(path, limit=60000):
    try:
        return path.read_text(errors="replace")[-limit:]
    except OSError:
        return ""


DISK = {"at": 0.0, "value": {}}


def disk():
    if time.time() - DISK["at"] > 60:
        engine = night.lab.ENGINE
        DISK.update(at=time.time(), value={
            "free": shutil.disk_usage(LAB).free / 2 ** 30, "engine": folder_gb(engine / ".venv") +
            folder_gb(engine / "models"), "lab": folder_gb(night.lab.OUT)})
    return DISK["value"]


def state():
    run = night.latest_run()
    status = {}
    if run:
        try:
            status = json.loads((run / "status.json").read_text())
        except (OSError, ValueError):
            pass
    return {"service": service(), "memory": meminfo(), "cpu": machine_busy(), "threads": os.cpu_count(),
            "disk": disk(), "battery": night.on_low_battery(), "run": run.name if run else None, "status": status,
            "log": "".join(read(run / "night.log").splitlines(True)[-14:]) if run else "",
            "night": read(run / "NIGHT.md") if run else "", "lab": read(night.lab.OUT / "LATEST.md"),
            "train": train_state()}


def train_state():
    out = night.lab.OUT / "train"
    try:
        s = json.loads((out / "status.json").read_text())
    except (OSError, ValueError):
        s = {}
    s["running"] = subprocess.run(["systemctl", "--user", "is-active", "--quiet", "shapenote-train"]).returncode == 0
    s["report"] = read(out / "REPORT.md") if s.get("done") else ""
    return s


def number(body, key, low, high, kind=int):
    value = kind(body[key])
    if not low <= value <= high:
        raise ValueError(f"{key} must be between {low} and {high}")
    return value


def action(name, body):
    base = [sys.executable, str(LAB / "night.py")]
    if name in ("start", "check"):
        command = base + ["start", "--hours", str(number(body, "hours", 0.1, 24, float)),
                          "--workers", str(number(body, "workers", 1, 8)),
                          "--memory-gb", str(number(body, "memory", 4, 12)),
                          "--cores", str(number(body, "cores", 1, os.cpu_count()))]
        if body.get("rehearsal"):
            command += ["--songs", "12", "--max-candidates", "70", "--new"]
        if name == "check":
            command.append("--dry-run")
    elif name in ("train_start", "train_stop"):
        command = [sys.executable, str(LAB / "train.py"), name[6:]]
        if name == "train_start":
            command += ["--hours", str(number(body, "train_hours", 0.1, 24, float))]
    elif name in ("stop", "faulttest", "report"):
        command = base + [name]
    else:
        raise ValueError("unknown action")
    p = subprocess.run(command, capture_output=True, text=True, timeout=300, cwd=LAB)
    text = (p.stdout + p.stderr).strip()
    if name == "report" and p.returncode == 0:
        text = "report rebuilt"
    return {"ok": p.returncode == 0, "output": text[-4000:] or ("done" if p.returncode == 0 else "failed")}


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Shape-note Lab</title><style>
:root{--bg:#f6f4ef;--card:#fff;--text:#1d1b18;--dim:#6b665d;--line:#ddd8cd;--accent:#2f6f5e;--warn:#a4481f}
@media (prefers-color-scheme:dark){:root{--bg:#151614;--card:#1f211e;--text:#e9e6df;--dim:#9b978d;--line:#34372f;--accent:#6fc3a8;--warn:#e08a5f}}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,sans-serif;padding:20px 16px}
main{max-width:980px;margin:0 auto;display:grid;gap:14px}h1{font-size:21px;margin:0}h2{font-size:15px;margin:0 0 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;min-width:0}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.meter{margin:9px 0}.meter div:first-child{display:flex;justify-content:space-between;gap:8px}
.bar{height:9px;background:var(--line);border-radius:5px;overflow:hidden}.bar i{display:block;height:100%;background:var(--accent);width:0}
label{display:grid;grid-template-columns:105px 1fr 62px;gap:8px;align-items:center;margin:7px 0}input[type=range]{accent-color:var(--accent);width:100%}
button{font:inherit;padding:8px 14px;border-radius:7px;border:1px solid var(--line);background:var(--card);color:var(--text);cursor:pointer}
button.go{background:var(--accent);border-color:var(--accent);color:var(--bg);font-weight:600}button:disabled{opacity:.45;cursor:default}
.row{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.dim{color:var(--dim)}.warn{color:var(--warn)}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12.5px/1.4 ui-monospace,monospace;margin:8px 0 0;max-height:260px;overflow:auto}
.scroll{overflow-x:auto}table{border-collapse:collapse;font-size:13px;margin:8px 0}td,th{border:1px solid var(--line);padding:4px 8px;text-align:left;font-variant-numeric:tabular-nums}
</style></head><body><main>
<div><h1>Shape-note Lab</h1><div class="dim" id="head">connecting…</div></div>
<section class="card" id="tcard"><h2>Model search</h2><div id="tstate" style="font-size:19px;font-weight:600"></div>
<div class="bar" style="margin:9px 0"><i id="tbar"></i></div><div class="dim" id="tinfo"></div>
<label>Hours<input type="range" id="train_hours" min="1" max="14" step="1" value="6"><span></span></label>
<div class="row"><button class="go" id="train_start">Start search</button><button id="train_stop">Stop search</button></div>
<div id="treport"></div></section>
<div class="two">
<section class="card"><h2>This computer right now</h2><div id="meters"></div></section>
<section class="card"><h2>How much the overnight run may use</h2>
<label>Hours<input type="range" id="hours" min="0.5" max="14" step="0.5" value="9"><span></span></label>
<label>Memory cap<input type="range" id="memory" min="4" max="12" step="1" value="5"><span></span></label>
<label>CPU cap<input type="range" id="cores" min="2" max="12" step="1" value="9"><span></span></label>
<label>Jobs at once<input type="range" id="workers" min="1" max="8" step="1" value="4"><span></span></label>
<div class="dim" id="share"></div>
<label style="display:flex"><input type="checkbox" id="rehearsal"> Short rehearsal (12 songs). Set hours to 0.5.</label>
<div class="row"><button class="go" id="start">Start run</button><button id="stop">Stop</button>
<button id="check">Check settings</button><button id="faulttest">Safety test</button><button id="report">Rebuild report</button></div>
<pre id="said"></pre></section></div>
<section class="card"><h2>Progress</h2><div id="progress" class="dim"></div><pre id="log"></pre></section>
<section class="card"><h2>Overnight results</h2><div id="night" class="dim"></div></section>
<section class="card"><h2>Last quick test (lab.py)</h2><div id="lab" class="dim"></div></section>
</main><script>
const TOKEN="__TOKEN__",$=id=>document.getElementById(id);let last={},busy=false;
const esc=t=>String(t).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
function meter(name,value,max,text){const p=value==null?0:Math.min(100,100*value/max);
 return `<div class="meter"><div><span>${name}</span><span class="dim">${text}</span></div><div class="bar"><i style="width:${p}%"></i></div></div>`}
function markdown(t){if(!t)return"Nothing yet.";let out="",rows=[];
 const flush=()=>{if(!rows.length)return;out+='<div class="scroll"><table>'+rows.filter(r=>!/^\|[-:|\s]+\|$/.test(r)).map((r,i)=>
  "<tr>"+r.slice(1,-1).split("|").map(c=>i?`<td>${esc(c.trim())}</td>`:`<th>${esc(c.trim())}</th>`).join("")+"</tr>").join("")+"</table></div>";rows=[]};
 for(const l of t.split("\n")){if(l.startsWith("|")){rows.push(l);continue}flush();
  if(l.startsWith("#"))out+=`<h2>${esc(l.replace(/^#+\s*/,""))}</h2>`;else if(l.trim())out+=`<div>${esc(l.replace(/`/g,""))}</div>`}
 flush();return out}
function share(){for(const i of document.querySelectorAll("input[type=range]"))i.nextElementSibling.textContent=
 i.value+({train_hours:" h",hours:" h",memory:" GB",cores:"",workers:""}[i.id]);
 if(last.memory)$("share").textContent=`At most ${Math.round(100*$("memory").value/last.memory.total)}% of memory and ${Math.round(100*$("cores").value/last.threads)}% of the processor, at low priority.`}
async function refresh(){try{const r=await fetch("/api/state",{headers:{"X-Token":TOKEN}});if(!r.ok)throw 0;last=await r.json()}
 catch(e){$("head").innerHTML='<span class="warn">Lost contact. Run python3 ui.py again and reload.</span>';return}
 const s=last.service,m=last.memory,d=last.disk,st=last.status;
 $("head").innerHTML=(s.running?"Overnight run is <b>running</b>":"Nothing is running")+(last.battery?' · <span class="warn">low battery: paused</span>':"");
 let h=meter("Memory, whole computer",m.total-m.free,m.total,`${(m.total-m.free).toFixed(1)} of ${m.total.toFixed(1)} GB`)+
  meter("Processor, whole computer",last.cpu,100,last.cpu==null?"…":Math.round(last.cpu)+"%");
 if(s.running)h+=meter("Memory, this run",s.memory,s.cap,`${(s.memory??0).toFixed(1)} of ${s.cap} GB cap`)+
  meter("Processor, this run",s.cores,s.core_cap,`${s.cores==null?"…":s.cores.toFixed(1)} of ${s.core_cap} threads cap`);
 h+=`<div class="dim">Disk: ${d.free.toFixed(0)} GB free · engine ${d.engine.toFixed(1)} GB · lab files ${d.lab.toFixed(1)} GB (a full night adds about 6 GB)</div>`;
 $("meters").innerHTML=h;
 $("progress").textContent=last.run?`${last.run} · ${st.phase??"?"} · ${st.jobs_ok??0} jobs done, ${st.jobs_failed??0} failed, ${st.left_in_phase??0} left in this step${st.note?" · "+st.note:""} · updated ${st.updated??"?"}`:"No run yet.";
 $("log").textContent=last.log;$("night").innerHTML=markdown(last.night);$("lab").innerHTML=markdown(last.lab);
 $("start").disabled=busy||s.running;$("stop").disabled=busy||!s.running;
 for(const id of["check","faulttest","report"])$(id).disabled=busy;
 const t=last.train,done=t.done&&!t.running;
 $("tstate").textContent=t.running?"Running…":done?"✓ DONE":t.phase=="failed"?"Failed":t.phase=="stopped"?"Stopped":t.phase?"Not running":"Never started";
 document.title=(done?"✓ Done · ":t.running?"Running · ":"")+"Shape-note Lab";
 let pct=done?100:0;if(t.running&&t.ends){const[h,m]=t.ends.split(":"),e=new Date();e.setHours(h,m,0,0);if(e<new Date(Date.now()-6e4))e.setDate(e.getDate()+1);
  pct=Math.max(0,Math.min(100,100*(1-(e-Date.now())/36e5/$("train_hours").value)))}
 $("tbar").style.width=pct+"%";
 $("tinfo").textContent=[t.phase,t.rounds!=null?t.rounds+" rounds":null,t.best?"best "+t.best:null,t.running&&t.ends?"search ends about "+t.ends:null,t.note,t.updated].filter(Boolean).join(" · ");
 $("treport").innerHTML=done?markdown(t.report):"";
 $("train_start").disabled=busy||t.running||s.running;$("train_stop").disabled=busy||!t.running;share()}
async function act(name){if(name=="train_start"&&!confirm(`Search for ${$("train_hours").value} hours?`))return;
 if(name=="train_stop"&&!confirm("Stop the search?"))return;
if(name=="start"&&!confirm(`Start a run for ${$("hours").value} hours?`))return;
 if(name=="stop"&&!confirm("Stop the run? Starting again resumes it."))return;
 busy=true;$("said").textContent="working…";await refresh();
 const body={rehearsal:$("rehearsal").checked};for(const k of["train_hours","hours","memory","cores","workers"])body[k]=$(k).value;
 try{const r=await fetch("/api/"+name,{method:"POST",headers:{"X-Token":TOKEN,"Content-Type":"application/json"},body:JSON.stringify(body)});
  const j=await r.json();$("said").textContent=j.output;$("said").className=j.ok?"":"warn"}catch(e){$("said").textContent="request failed"}
 busy=false;refresh()}
for(const id of["train_start","train_stop","start","stop","check","faulttest","report"])$(id).onclick=()=>act(id);
for(const i of document.querySelectorAll("input[type=range]"))i.oninput=share;
refresh();setInterval(refresh,3000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def local(self):  # refuses another site's hostname pointed at this computer
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if not self.local():
            return self.send(403, {"output": "local only"})
        if self.path == "/":
            return self.send(200, PAGE.replace("__TOKEN__", TOKEN), "text/html")
        if self.path == "/api/state" and self.headers.get("X-Token") == TOKEN:
            try:
                return self.send(200, state())
            except Exception as e:
                return self.send(500, {"output": f"{type(e).__name__}: {e}"})
        self.send(403, {"output": "no"})

    def do_POST(self):
        if not self.local() or self.headers.get("X-Token") != TOKEN or not self.path.startswith("/api/"):
            return self.send(403, {"ok": False, "output": "reload the page and try again"})
        if not ACTION.acquire(blocking=False):
            return self.send(409, {"ok": False, "output": "another button is still working"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > 4096:
                raise ValueError("request too large")
            self.send(200, action(self.path[5:], json.loads(self.rfile.read(length) or "{}")))
        except subprocess.TimeoutExpired:
            self.send(200, {"ok": False, "output": "took longer than 5 minutes; check Progress"})
        except Exception as e:
            self.send(400, {"ok": False, "output": f"{type(e).__name__}: {e}"})
        finally:
            ACTION.release()

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="open the page in the default browser")
    a = ap.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError as e:
        sys.exit(f"cannot use port {a.port} ({e}); is the page already running? Try --port {a.port + 1}")
    url = f"http://127.0.0.1:{a.port}"
    print(f"Shape-note Lab page: {url}   (Ctrl+C closes the page; a running job keeps going)", flush=True)
    if a.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
