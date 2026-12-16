"""shot.py URL OUT.png [settle_seconds] [WxH] : open the page in headless Chrome, wait for window.__ready, capture.
Set PF_SHOT_FPS=0 to skip the two-second benchmark for batch exports.
Prints console messages and uncaught errors. (Chrome DevTools Protocol over a websocket.)"""
import os, sys, json, time, shutil, subprocess, urllib.request, base64, tempfile, websocket

def _find_chrome():
    for c in (os.environ.get("PF_CHROME"),
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")):
        if c and os.path.exists(c):
            return c
    raise SystemExit("shot.py: Chrome/Chromium not found (set PF_CHROME)")

url, out = sys.argv[1], sys.argv[2]
settle = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
W, H = (sys.argv[4] if len(sys.argv) > 4 else "1200x800").split("x")
import socket
_s = socket.socket(); _s.bind(("127.0.0.1", 0)); port = _s.getsockname()[1]; _s.close()      # a free port: parallel runs must not share a Chrome
profile = tempfile.TemporaryDirectory(prefix="pf-shot-")
prof = profile.name
p = subprocess.Popen([_find_chrome(), "--headless=new", "--remote-debugging-port=%d" % port,
                      "--user-data-dir=" + prof, "--window-size=%s,%s" % (W, H), "--hide-scrollbars", "--remote-allow-origins=*", "about:blank"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    tabs = None
    for _ in range(50):
        try:
            tabs = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % port)); break
        except Exception:
            time.sleep(0.2)
    pages = [t for t in (tabs or []) if t.get("type") == "page"]
    if not pages:
        raise SystemExit("shot.py: headless Chrome did not open a DevTools page on port %d" % port)
    ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=120)
    n = [0]
    def call(method, **params):
        n[0] += 1; ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == n[0]: return m.get("result", {})
            if m.get("method") == "Runtime.consoleAPICalled":
                print("console:", " ".join(str(a.get("value", a.get("description", ""))) for a in m["params"]["args"])[:300])
            if m.get("method") == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]; print("EXCEPTION:", (d.get("exception", {}).get("description") or d.get("text"))[:600])
    call("Runtime.enable"); call("Page.enable")
    call("Page.navigate", url=url)
    t0 = time.time(); ready = False
    while time.time() - t0 < 120:
        r = call("Runtime.evaluate", expression="window.__ready === true")
        if r.get("result", {}).get("value"): ready = True; break
        time.sleep(0.2)
    print("ready" if ready else "NOT READY", "%.1f s" % (time.time() - t0))
    if os.environ.get("PRE"): call("Runtime.evaluate", expression=os.environ["PRE"])
    time.sleep(settle)
    if os.environ.get("PF_SHOT_FPS", "1") != "0":
        r = call("Runtime.evaluate", awaitPromise=True, expression="new Promise(r => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < 2000) requestAnimationFrame(f); else r(n / ((performance.now() - t0) / 1000)); }; requestAnimationFrame(f); })")
        print("FPS %.1f" % r.get("result", {}).get("value", 0))
    call("Runtime.evaluate", expression="1")
    open(out, "wb").write(base64.b64decode(call("Page.captureScreenshot", format="png")["data"]))
finally:
    p.terminate()
    p.wait()
    shutil.rmtree(prof, ignore_errors=True)
