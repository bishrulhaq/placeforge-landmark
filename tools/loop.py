"""loop.py PROJECT [options] : "living postcard", a seamless looping MP4 (+ optional GIF) of the Three.js page.
Deterministic frames: performance.now and requestAnimationFrame are replaced by a virtual clock, the page's own frame
function is stepped by hand (time = frame / fps exactly), the canvas is read back with toDataURL, frames go to ffmpeg.
Seamless: a slow camera move that returns to its start (sin 2*pi*t/T) plus a crossfade of the last second into the first
(water and clouds are not periodic). Chrome DevTools Protocol, same approach as shot.py."""
import argparse, base64, io, json, math, os, shutil, socket, subprocess, sys, tempfile, time, urllib.parse, urllib.request, importlib.util
import numpy as np
import websocket
from PIL import Image

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WM = os.environ.get("PF_WATERMARK_PY", "")   # optional: a python file with watermark(img, where) that draws your own mark

INJECT = """
(() => {
  let V = 1000, id = 0, q = [];
  performance.now = () => V;
  window.requestAnimationFrame = cb => { q.push(cb); return ++id; };
  window.cancelAnimationFrame = () => {};
  window.__step = (ms) => { V += ms; const run = q; q = []; for (const cb of run) cb(V); };
})();
"""
HIDE = "(()=>{const s=document.createElement('style');s.textContent='#ui,#credit,#load,#hint,.hint{display:none!important}';document.head.appendChild(s);})()"
SETUP = "(()=>{const d=window.__dbg; d.Q.adapt=false; const c=d.camera.position, t=d.controls.target; window.__base={o:[c.x-t.x,c.y-t.y,c.z-t.z],d:d.controls.enableDamping}; d.controls.enableDamping=false; return 1;})()"
POSE = """((th, k) => { const d=window.__dbg, b=window.__base, c=Math.cos(th), s=Math.sin(th), t=d.controls.target;
  const x=(b.o[0]*c+b.o[2]*s)*k, z=(-b.o[0]*s+b.o[2]*c)*k, y=b.o[1]*k; d.camera.position.set(t.x+x, t.y+y, t.z+z); })"""


def main():
    ap = argparse.ArgumentParser(prog="pf loop")
    ap.add_argument("project")
    ap.add_argument("--view"); ap.add_argument("--cam", help="x,y,z,tx,ty,tz (metres, as #cam=)")
    ap.add_argument("--style"); ap.add_argument("--aspect", default="9:16", choices=list(SIZES))
    ap.add_argument("--seconds", type=float, default=8); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out"); ap.add_argument("--season"); ap.add_argument("--t", help="sun hour, as #t=")
    ap.add_argument("--time", default="0", help="page life start (s), as #time=")
    ap.add_argument("--motion", default="orbit", choices=["orbit", "dolly", "still"])
    ap.add_argument("--deg", type=float, default=4.0, help="orbit amplitude in degrees (+-)")
    ap.add_argument("--xfade", type=float, default=1.0, help="crossfade seconds (0 = none)")
    ap.add_argument("--watermark", nargs="?", const="", default=None, help="a PNG (logo, transparent) to put on every frame; with no file, PF_WATERMARK_PY draws it"); ap.add_argument("--gif", action="store_true")
    ap.add_argument("--crf", type=int, default=17); ap.add_argument("--keep", action="store_true", help="keep the frame PNGs")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    W, H = SIZES[a.aspect]
    fps = a.fps; N = round(a.seconds * fps); F = round(a.xfade * fps) if a.xfade > 0 else 0
    F = min(F, N // 2)
    total = N + F
    view = a.view or ""
    name = (a.view or "cam") + "_" + a.aspect.replace(":", "x")
    out = os.path.abspath(a.out or os.path.join(proj, "web", "loop_%s.mp4" % name))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    h = [view]
    if a.style: h.append("style=" + a.style)
    if a.cam: h.append("cam=" + a.cam)
    if a.t is not None: h.append("t=" + a.t)
    if a.season: h.append("season=" + a.season)
    if a.time != "0": h.append("time=" + a.time)
    url = "file://%s/web/index.html#%s" % (urllib.parse.quote(proj), "&".join(h))
    T0 = time.time()
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    prof = tempfile.mkdtemp(); frames = tempfile.mkdtemp(prefix="pfloop_")
    p = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=%d" % port, "--user-data-dir=" + prof,
                          "--window-size=%d,%d" % (W, H), "--hide-scrollbars", "--remote-allow-origins=*", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        tabs = None
        for _ in range(60):
            try: tabs = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % port)); break
            except Exception: time.sleep(0.2)
        ws = websocket.create_connection([t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"], timeout=300, max_size=None)
        n = [0]
        def call(method, **params):
            n[0] += 1; ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
            while True:
                m = json.loads(ws.recv())
                if m.get("id") == n[0]: return m.get("result", {})
                if m.get("method") == "Runtime.exceptionThrown":
                    d = m["params"]["exceptionDetails"]; print("EXCEPTION:", (d.get("exception", {}).get("description") or d.get("text"))[:400])
        def ev(expr):
            r = call("Runtime.evaluate", expression=expr, returnByValue=True)
            if "exceptionDetails" in r: print("EVAL ERROR:", r["exceptionDetails"].get("exception", {}).get("description", "")[:400])
            return r.get("result", {}).get("value")
        call("Runtime.enable"); call("Page.enable")
        call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)
        call("Page.addScriptToEvaluateOnNewDocument", source=INJECT)
        call("Page.navigate", url=url)
        t0 = time.time()
        while time.time() - t0 < 240:                       # step the virtual loop until the page says ready
            ev("window.__step && window.__step(33.3)")
            if ev("window.__ready === true"): break
            time.sleep(0.05)
        else:
            sys.exit("page not ready")
        ev(HIDE)
        for _ in range(90): ev("window.__step(1000/%d)" % fps)   # 3 s warm-up: view tweens, shadows, AO settle
        ev(SETUP)
        print("ready %.1f s, rendering %d frames (%d + %d overlap) at %dx%d" % (time.time() - T0, total, N, F, W, H))
        pose = "(" + POSE + ")"
        for i in range(total):
            ph = 2 * math.pi * i / N
            if a.motion == "orbit": th, k = math.radians(a.deg) * math.sin(ph), 1.0
            elif a.motion == "dolly": th, k = 0.0, 1.0 + 0.05 * math.sin(ph)
            else: th, k = 0.0, 1.0
            # the page's frame (tick, controls.update, shadow fit, composer.render) runs inside __step; the camera is posed first,
            # and the canvas is read in the same task so the drawing buffer is still valid
            d = ev("(%s)(%r, %r); window.__step(1000/%d); window.__dbg.renderer.domElement.toDataURL('image/png')" % (pose, th, k, fps))
            open(os.path.join(frames, "f%04d.png" % i), "wb").write(base64.b64decode(d.split(",", 1)[1]))
            if i % 30 == 0: print("  frame %d/%d  %.0f s" % (i, total, time.time() - T0), flush=True)
    finally:
        p.terminate(); p.wait(); shutil.rmtree(prof, ignore_errors=True)
    t_cap = time.time() - T0
    overlay = None
    if a.watermark:                                         # a logo PNG: centred, near the top for 9:16 and near the bottom otherwise
        overlay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        logo = Image.open(a.watermark).convert("RGBA")
        k = min(1.0, 0.42 * W / logo.width); logo = logo.resize((max(1, int(logo.width * k)), max(1, int(logo.height * k))))
        y = int(0.06 * H) if a.aspect == "9:16" else H - logo.height - int(0.05 * H)
        overlay.alpha_composite(logo, ((W - logo.width) // 2, y))
    elif a.watermark == "" and WM:
        spec = importlib.util.spec_from_file_location("wm", WM); wm = importlib.util.module_from_spec(spec); spec.loader.exec_module(wm)
        overlay = wm.watermark(Image.new("RGBA", (W, H), (255, 255, 255, 0)), "top" if a.aspect == "9:16" else "bottom")
    elif a.watermark == "":
        print("loop: --watermark needs a PNG (or PF_WATERMARK_PY); none given, so no watermark")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    def load(i): return Image.open(os.path.join(frames, "f%04d.png" % i)).convert("RGB")
    for j in range(N):
        im = load(j)
        if j < F:                                           # out[j] = mix(frame[N+j] -> frame[j]): the tail dissolves into the head
            x = j / F
            im = Image.blend(load(N + j), im, x)
        if overlay is not None:
            im = im.convert("RGBA"); im.alpha_composite(overlay); im = im.convert("RGB")
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    if a.gif:
        g = os.path.splitext(out)[0] + ".gif"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-vf", "fps=15,scale=480:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", g])
        print("gif:", g)
    if not a.keep: shutil.rmtree(frames, ignore_errors=True)
    else: print("frames:", frames)
    print("video: %s  (capture %.0f s, total %.0f s)" % (out, t_cap, time.time() - T0))


if __name__ == "__main__":
    main()
