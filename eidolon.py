"""Eidolon - a picture into a 3D model, on your own PC. Part of Atelier.

    python eidolon.py [--port 7890] [--lan] [--no-browser]
    python eidolon.py --make PICTURE OUT.glb [--resolution 256] [--threshold 25] [--foreground 0.85] [--smooth 0]

Serves the page (app/) at http://127.0.0.1:7890 and does the work: TripoSR (Stability AI and Tripo AI, MIT) on the
graphics card. Standard library server; the model work is in eidolon/engine.py.
"""
import argparse
import base64
import io
import json
import mimetypes
import os
import sys
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
APP = os.path.join(HERE, "app")
VERSION = "1.0.0"

from eidolon.engine import Engine, export   # noqa: E402

STATUS = {"stage": "Starting", "busy": False, "ready": False, "device": ""}
engine = Engine(say=lambda s: STATUS.update(stage=s))
MESHES = {}          # id -> the last few meshes made, for exporting
FORMATS = {"glb": "model/gltf-binary", "obj": "text/plain", "stl": "model/stl", "ply": "application/octet-stream"}


def warm_up():
    try:
        engine.load()
        STATUS.update(ready=True, device=engine.gpu, stage=f"Ready, on {engine.gpu}")
    except Exception as e:   # shown on the page
        STATUS.update(stage=f"Couldn't load TripoSR: {e}")


class Handler(BaseHTTPRequestHandler):
    server_version = "Eidolon/" + VERSION

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/status":
            return self.send(200, STATUS | {"version": VERSION})
        if path == "/api/export":
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            mid, fmt = q.get("id", [""])[0], q.get("fmt", ["glb"])[0]
            height = float(q.get("height", ["0"])[0] or 0)
            name = "".join(c for c in q.get("name", ["eidolon"])[0] if c.isalnum() or c in "-_ ")[:60] or "eidolon"
            if mid not in MESHES or fmt not in FORMATS:
                return self.send(404, {"error": "Make a model first"})
            data = export(MESHES[mid], fmt, height)
            return self.send(200, data, FORMATS[fmt], {"Content-Disposition": f'attachment; filename="{name}.{fmt}"'})
        # the page and its files
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        full = os.path.abspath(os.path.join(APP, rel))
        if not full.startswith(APP) or not os.path.isfile(full):
            return self.send(404, "Not found", "text/plain")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if full.endswith(".js"):
            ctype = "text/javascript"
        with open(full, "rb") as f:
            self.send(200, f.read(), ctype)

    def do_POST(self):
        if self.path != "/api/make":
            return self.send(404, {"error": "Not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(n))
            data = req["image"].split(",", 1)[-1]
            from PIL import Image
            img = Image.open(io.BytesIO(base64.b64decode(data)))
            s = req.get("settings", {})
            STATUS["busy"] = True
            mesh, cutout, stats = engine.make(img, remove_bg=bool(s.get("removeBg", True)),
                                              foreground=float(s.get("foreground", 0.85)),
                                              resolution=int(s.get("resolution", 256)),
                                              threshold=float(s.get("threshold", 25)), smooth=int(s.get("smooth", 0)),
                                              colours=bool(s.get("colours", True)), largest=bool(s.get("largest", True)))
            mid = uuid.uuid4().hex[:12]
            MESHES[mid] = mesh
            while len(MESHES) > 8:
                MESHES.pop(next(iter(MESHES)))
            glb = base64.b64encode(export(mesh, "glb")).decode()
            buf = io.BytesIO()
            cutout.save(buf, "PNG")
            STATUS.update(busy=False, ready=True, stage=f"Made in {stats['seconds']} s: {stats['faces']:,} triangles")
            self.send(200, {"id": mid, "glb": glb, "cutout": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(),
                            "stats": stats})
        except Exception as e:
            STATUS.update(busy=False, stage=f"Couldn't make it: {e}")
            self.send(500, {"error": str(e)})


def make_cli(a):
    """One picture to one file, without the page."""
    from PIL import Image
    t0 = time.time()
    mesh, _, stats = engine.make(Image.open(a.make[0]), remove_bg=not a.keep_background, foreground=a.foreground,
                                 resolution=a.resolution, threshold=a.threshold, smooth=a.smooth)
    fmt = os.path.splitext(a.make[1])[1].lstrip(".").lower() or "glb"
    with open(a.make[1], "wb") as f:
        f.write(export(mesh, fmt if fmt in FORMATS else "glb", a.height))
    print(f"Saved {a.make[1]}: {stats['faces']:,} triangles in {time.time() - t0:.1f} s on {stats['device']}")


def main():
    ap = argparse.ArgumentParser(description="Eidolon: a picture into a 3D model")
    ap.add_argument("--port", type=int, default=7890)
    ap.add_argument("--lan", action="store_true", help="serve to other PCs and phones on the network too")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--make", nargs=2, metavar=("PICTURE", "OUT"), help="make one model and quit (.glb .obj .stl .ply)")
    ap.add_argument("--resolution", type=int, default=256); ap.add_argument("--threshold", type=float, default=25.0)
    ap.add_argument("--foreground", type=float, default=0.85); ap.add_argument("--smooth", type=int, default=0)
    ap.add_argument("--height", type=float, default=0, help="height in cm for the file (0: as made)")
    ap.add_argument("--keep-background", action="store_true")
    a = ap.parse_args()
    if a.make:
        return make_cli(a)
    threading.Thread(target=warm_up, daemon=True).start()
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    try:
        srv = ThreadingHTTPServer((host, a.port), Handler)
    except OSError as e:
        sys.exit(f"Eidolon: port {a.port} is busy ({e}). Try --port 7891.")
    url = f"http://127.0.0.1:{a.port}/"
    print(f"Eidolon is open at {url}" + ("  (and on the LAN)" if a.lan else ""))
    if not a.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nEidolon closed.")


if __name__ == "__main__":
    main()
