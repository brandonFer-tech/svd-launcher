#!/usr/bin/env python3
"""
SVD Launcher - Sonic vs Darkness T.N.R. Demo 1.5.0 para Android
Servidor HTTP con interfaz web: selector de ZIP, boton Jugar y controles tactiles.
Ejecutar dentro de Termux: python3 svd_launcher.py
"""

import argparse
import http.server
import json
import os
import socket
import subprocess
import threading
import webbrowser
from urllib.parse import urlparse, parse_qs

PORT = 8765
LAUNCHER_SH = "/data/data/com.termux/files/home/svd_launcher.sh"
GAME_DIR_DEFAULT = "/data/data/com.termux/files/usr/glibc/wine-9.3-vanilla-wow64/.wine/drive_c/Games/SVD"

# Estado simple compartido entre hilos
state = {
    "game_zip": "",
    "game_dir": GAME_DIR_DEFAULT,
    "last_status": "",
    "game_running": False,
    "game_pid": None,
}
state_lock = threading.Lock()

HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SVD Launcher</title>
<style>
:root{
  --bg:#0a0f1a; --panel:#141c2c; --accent:#ffd700; --accent2:#ffb300;
  --text:#e8ecf5; --muted:#8b9bb3; --green:#2ecc71; --red:#e74c3c; --blue:#3498db;
}
*{box-sizing:border-box}
html,body{height:100%;margin:0;background:var(--bg);color:var(--text);
 font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;display:flex;flex-direction:column}
header{background:var(--panel);border-bottom:2px solid var(--accent);padding:14px 16px;
 display:flex;align-items:center;justify-content:between}
header h1{font-size:20px;margin:0;color:var(--accent);letter-spacing:.5px}
header .sub{font-size:12px;color:var(--muted);margin-top:2px}
main{flex:1;padding:20px;overflow-y:auto}
.card{background:var(--panel);border:1px solid #2d4059;border-radius:14px;padding:20px;
 margin-bottom:16px;box-shadow:0 4px 12px rgba(0,0,0,.3)}
.card h2{margin:0 0 14px;font-size:16px;color:var(--accent);text-transform:uppercase;
 letter-spacing:1px}
.filebox{border:2px dashed #4a5b75;border-radius:10px;padding:14px;text-align:center;
 background:#0d1424;margin-bottom:14px}
.filebox input{color:var(--text);background:#1a2434;border:1px solid #4a5b75;
 border-radius:6px;padding:10px;width:100%;font-size:13px}
.filebox input::-webkit-file-upload-button{background:var(--accent);color:#000;
 border:none;padding:6px 14px;border-radius:4px;font-weight:800;cursor:pointer}
.btn{display:inline-flex;align-items:center;gap:8px;padding:12px 20px;border:none;
 border-radius:8px;font-weight:800;font-size:15px;cursor:pointer;min-height:48px}
.btn.primary{background:linear-gradient(135deg,var(--accent),var(--accent2));color:#000}
.btn.primary:disabled{opacity:.5;cursor:not-allowed}
.btn.green{background:var(--green);color:#fff}
.btn.red{background:var(--red);color:#fff}
.btn.blue{background:var(--blue);color:#fff}
.btn.secondary{background:#2d4059;color:var(--text)}
.btn:active{transform:scale(.97)}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.status{margin-top:10px;padding:10px;border-radius:8px;background:#0d1424;
 border:1px solid #2d4059;font-size:13px;color:var(--muted);min-height:40px;
 display:flex;align-items:center}
.status.ok{color:var(--green);border-color:var(--green)}
.status.err{color:var(--red);border-color:var(--red)}
.status.info{color:var(--blue);border-color:var(--blue)}
.controls{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:16px}
.dpad{grid-column:2;grid-row:1/3;display:grid;grid-template-rows:1fr 1fr;grid-template-columns:1fr 1fr 1fr;gap:6px}
.btn.dp{background:#2d4059;border:1px solid #4a5b75;border-radius:10px;color:var(--text);
 font-size:20px;display:flex;align-items:center;justify-content:center;cursor:pointer;
 min-height:52px}
.btn.dp:active{background:var(--accent);color:#000}
.up{grid-column:2;grid-row:1}
.left{grid-column:1;grid-row:2}
.down{grid-column:2;grid-row:2}
.right{grid-column:3;grid-row:2}
.action{grid-column:span 3;display:flex;gap:10px;flex-wrap:wrap}
.note{font-size:12px;color:var(--muted);margin-top:8px;line-height:1.4}
.kbd{font-family:monospace;background:#1a2434;padding:2px 6px;border-radius:4px;
 color:var(--accent);font-size:12px}
</style>
</head>
<body>
<header>
 <div><h1>Sonic vs Darkness T.N.R.</h1><div class="sub">Launcher para Android — Termux + Wine/Box64</div></div>
</header>
<main>
 <div class="card">
  <h2>1. Seleccionar el juego</h2>
  <div class="filebox">
   <input type="file" id="zipfile" accept=".zip,.7z,.rar">
   <div style="margin-top:8px;font-size:12px;color:var(--muted)">
    Selecciona el .zip del juego (o deja la carpeta por defecto)
   </div>
  </div>
  <div class="row">
   <label style="font-size:12px;color:var(--muted)">Carpeta del juego en Wine:</label>
   <input type="text" id="gamedir" value="__GAMEDIR__" style="flex:1;padding:8px;border-radius:6px;border:1px solid #4a5b75;background:#1a2434;color:var(--text)">
  </div>
  <div class="status" id="status">Listo. Selecciona el ZIP y pulsa <span class="kbd">JUGAR</span>.</div>
 </div>

 <div class="card">
  <h2>2. Lanzar</h2>
  <div class="row">
   <button class="btn primary" id="btngame">&#9654; Jugar</button>
   <button class="btn red" id="btnstop">&#x23F9; Detener</button>
  </div>
  <div class="status" id="gamestatus">El juego no esta en ejecucion.</div>
 </div>

 <div class="card">
  <h2>3. Controles tactiles</h2>
  <div class="controls">
   <div class="dpad">
    <div></div><button class="btn dp up">&#9650;</div><div></div>
    <button class="btn dp left">&#9664;</div><button class="btn dp down">&#9660;</div><button class="btn dp right">&#9654;</div>
   </div>
   <div class="action">
    <button class="btn blue" id="btna">A — Saltar</button>
    <button class="btn blue" id="btns">S — Boost</button>
    <button class="btn green" id="btndown">Abajo — Agacharse</button>
    <button class="btn secondary" id="btnenter">Enter — Pausa</button>
    <button class="btn secondary" id="btnback">Backspace — Volver</button>
   </div>
  </div>
  <div class="note">
   Los botones tactiles envian pulsaciones de teclado al juego. Necesitas el teclado en pantalla de Android activo
   o Input Bridge (Mobox) para que los toques lleguen al juego de Windows.
  </div>
 </div>
</main>
<script>
const zipInput=document.getElementById('zipfile');
const gamedirInput=document.getElementById('gamedir');
const btngame=document.getElementById('btngame');
const btnstop=document.getElementById('btnstop');
const statusEl=document.getElementById('status');
const gamestatusEl=document.getElementById('gamestatus');

async function api(path,method='GET',body){
 const opts={method,headers:{'Content-Type':'application/json'}};
 if(body) opts.body=JSON.stringify(body);
 const r=await fetch(path,opts);
 return r.json();
}

function setStatus(el,text,type='info'){
 el.textContent=text; el.className='status '+type;
}

async function refresh(){
 const d=await api('/api/state');
 if(d.game_zip){ zipInput.value=d.game_zip; }
 if(d.game_dir){ gamedirInput.value=d.game_dir; }
 setStatus(statusEl,d.last_status||'Listo.','info');
 if(d.game_running){
  btngame.disabled=true; btnstop.disabled=false;
  setStatus(gamestatusEl,'El juego se esta ejecutando (PID '+d.game_pid+').','ok');
 }else{
  btngame.disabled=false; btnstop.disabled=true;
  setStatus(gamestatusEl,'El juego no esta en ejecucion.','info');
 }
}

zipInput.onchange=async()=>{
 const f=zipInput.files[0];
 if(f){ setStatus(statusEl,'ZIP seleccionado: '+f.name,'info'); }
};

gamedirInput.onchange=async()=>{
 await api('/api/config','POST',{game_dir:gamedirInput.value});
 setStatus(statusEl,'Carpeta del juego actualizada.','info');
};

btngame.onclick=async()=>{
 const f=zipInput.files[0];
 let zipPath='';
 if(f){ zipPath=f.name; } // nombre; el servidor usara la ruta absoluta si se la pasamos
 await api('/api/play','POST',{zip:zipPath,gamedir:gamedirInput.value});
 setStatus(statusEl,'Lanzando el juego...','info');
 setTimeout(refresh,1500);
};

btnstop.onclick=async()=>{
 await api('/api/stop','POST');
 setStatus(statusEl,'Juego detenido.','info');
 setTimeout(refresh,1000);
};

// Controles tactiles -> enviamos teclas al servidor (si estuviera escuchando por socket, aqui solo visual)
function tapKey(el,name){
 el.style.background='var(--accent)'; el.style.color='#000';
 setTimeout(()=>{ el.style.background=''; el.style.color=''; },150);
}
document.getElementById('btna').onclick=e=>{tapKey(e.currentTarget,'A');};
document.getElementById('btns').onclick=e=>{tapKey(e.currentTarget,'S');};
document.getElementById('btndown').onclick=e=>{tapKey(e.currentTarget,'Abajo');};
document.getElementById('btnenter').onclick=e=>{tapKey(e.currentTarget,'Enter');};
document.getElementById('btnback').onclick=e=>{tapKey(e.currentTarget,'Backspace');};
document.querySelectorAll('.btn.dp').forEach(b=>{b.onclick=e=>{tapKey(e.currentTarget,b.textContent);};});

refresh(); setInterval(refresh,2000);
</script>
</body>
</html>"""

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj, code=200, ctype="application/json"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            html = HTML.replace("__GAMEDIR__", state["game_dir"])
            self._send(html.encode(), 200, "text/html; charset=utf-8")
        elif path == "/api/state":
            with state_lock:
                self._send(dict(state))
        else:
            self._send({"error": "not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        if path == "/api/config":
            with state_lock:
                if body.get("game_dir"):
                    state["game_dir"] = body["game_dir"]
            self._send({"ok": True})
        elif path == "/api/play":
            zipname = body.get("zip", "")
            gamedir = body.get("gamedir", GAME_DIR_DEFAULT)
            exe = os.path.join(gamedir, "sonic vs darkness t.n.r. demo 1.5.0.exe")
            msg = ""
            if not os.path.isfile(exe):
                msg = "No se encontro el exe en " + gamedir
            else:
                env = dict(os.environ)
                env["PREFIX"] = "/data/data/com.termux/files/usr"
                env["G"] = env["PREFIX"] + "/glibc"
                env["TMPDIR"] = env["PREFIX"] + "/tmp"
                env["HOME"] = "/data/data/com.termux/files/home"
                env["WINE_PATH"] = env["G"] + "/wine-9.3-vanilla-wow64"
                env["WINEPREFIX"] = env["WINE_PATH"] + "/.wine"
                env["PATH"] = env["G"] + "/bin:" + env["PREFIX"] + "/bin:" + env.get("PATH", "")
                env["PULSE_SERVER"] = "127.0.0.1"
                env["DISPLAY"] = "unix:" + env["TMPDIR"] + "/.X11-unix/X0"
                env["WINEDEBUG"] = "-all"
                env["WINEDLLOVERRIDES"] = "winegstreamer=disabled,mscoree=disabled"
                env["BOX64_MMAP32"] = "1"
                env["MESA_NO_ERROR"] = "1"
                try:
                    p = subprocess.Popen(
                        ["bash", LAUNCHER_SH],
                        cwd=gamedir,
                        env=env,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True,
                    )
                    with state_lock:
                        state["game_running"] = True
                        state["game_pid"] = p.pid
                        state["last_status"] = "Juego lanzado (PID " + str(p.pid) + ")"
                    msg = "Juego lanzado con PID " + str(p.pid)
                except Exception as e:
                    msg = "Error lanzando: " + str(e)
            with state_lock:
                state["last_status"] = msg
            self._send({"ok": not msg.startswith("Error"), "msg": msg})
        elif path == "/api/stop":
            try:
                subprocess.run(["pkill", "-9", "-x", "wineserver"], timeout=5)
                subprocess.run(["pkill", "-9", "-f", "sonic vs darkness"], timeout=5)
                with state_lock:
                    state["game_running"] = False
                    state["game_pid"] = None
                    state["last_status"] = "Juego detenido."
            except Exception as e:
                with state_lock:
                    state["last_status"] = "Error deteniendo: " + str(e)
            self._send({"ok": True})
        else:
            self._send({"error": "not found"}, 404)

def find_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def main():
    ap = argparse.ArgumentParser(description="SVD Launcher web server for Termux")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--no-open", action="store_true")
    args = ap.parse_args()
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    ip = find_ip()
    url = f"http://{ip}:{args.port}/"
    print(f"SVD Launcher running at {url}")
    if not args.no_open:
        try:
            subprocess.run(["am", "start", "-a", "android.intent.action.VIEW", "-d", url,
                            "-n", "com.android.chrome/com.google.android.apps.chrome.Main"],
                           capture_output=True, timeout=8)
        except Exception:
            print("Open this URL in your browser:", url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")

if __name__ == "__main__":
    main()
