"""test_page.py PROJECT : drive a built page (PROJECT/web/index.html) as a visitor would, in headless Chrome, and look for what breaks silently.

It loads with nonsense in the address, goes through every season, weather, evening and night, leaves the tab for an hour, moves a slider with
the keyboard and loses the graphics context. A shader that does not compile throws nothing, it only writes to the console: that counts as a
failure here. Takes 30 to 60 seconds. Exit code 1 when something failed."""
import base64, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.parse, urllib.request


def chrome():
    for c in (os.environ.get("PF_CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"),
              shutil.which("chromium"), shutil.which("chromium-browser")):
        if c and os.path.exists(c):
            return c
    sys.exit("test_page: Chrome or Chromium not found (set PF_CHROME)")


class Tab:
    def __init__(self, url):
        import websocket
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        self.prof, self.n, self.errors = tempfile.mkdtemp(prefix="pf-test-"), 0, []
        self.p = subprocess.Popen([chrome(), "--headless=new", "--remote-debugging-port=%d" % port, "--user-data-dir=" + self.prof, "--window-size=900,620",
                                   "--hide-scrollbars", "--remote-allow-origins=*", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tabs = []
        for _ in range(100):
            try:
                tabs = [t for t in json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % port)) if t["type"] == "page"]
                if tabs:
                    break
            except OSError:
                pass
            time.sleep(0.2)
        self.ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=150)
        self.call("Runtime.enable"); self.call("Page.enable"); self.call("Page.navigate", url=url)

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.n:
                return m.get("result", {})
            if m.get("method") == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]
                self.errors.append((d.get("exception", {}).get("description") or d.get("text") or "")[:400])
            if m.get("method") == "Runtime.consoleAPICalled" and m["params"].get("type") == "error":
                self.errors.append(" ".join(str(a.get("value", a.get("description", ""))) for a in m["params"].get("args", []))[:400])

    def ev(self, js, wait=False):
        return self.call("Runtime.evaluate", expression=js, awaitPromise=wait, returnByValue=True).get("result", {}).get("value")

    def frames(self, k=6):
        """Wait for k drawn frames; the longest gap between two of them in milliseconds."""
        return self.ev("new Promise(r => { let n = 0, a = Date.now(), w = 0; const f = () => { const b = Date.now(); w = Math.max(w, b - a); a = b; if (++n >= %d) r(w); else requestAnimationFrame(f); }; requestAnimationFrame(f); })" % k, True)

    def light(self):
        from PIL import Image, ImageStat
        im = Image.open(io.BytesIO(base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"]))).convert("L")
        w, h = im.size
        return ImageStat.Stat(im.crop((int(w * 0.35), int(h * 0.35), w, h))).mean[0]

    def close(self):
        self.p.terminate(); self.p.wait(10); shutil.rmtree(self.prof, ignore_errors=True)


def main(proj):
    page = os.path.join(os.path.abspath(proj), "web", "index.html")
    if not os.path.exists(page):
        sys.exit("test_page: %s is missing (pf web first)" % page)
    bad, t = [], Tab("file://%s#now=%%&wind=x&amount=x&season=nonsense&sound=0" % urllib.parse.quote(page))

    def check(name, ok, say=""):
        errs, t.errors = t.errors, []
        print("%-34s %s%s" % (name, "ok" if ok and not errs else "FAIL", "  " + say if say else ""))
        for e in errs[:2]:
            print("    " + e.replace("\n", "\n    "))
        if errs or not ok:
            bad.append(name)
    try:
        t0 = time.time()
        while time.time() - t0 < 90 and t.ev("window.__ready === true") is not True:
            time.sleep(0.3)
        ready = t.ev("window.__ready === true") is True
        check("loads, nonsense in the address", ready, "%.1f s" % (time.time() - t0) if ready else str(t.ev("(document.querySelector('#load .ls') || {}).textContent")))
        if not ready:
            return bad
        t.frames(12)
        before = t.light()
        pick = "(() => { const s = document.getElementById('%s'); s.value = '%s'; s.dispatchEvent(new Event('change')); return 1; })()"
        sun = "(() => { const s = document.getElementById('sun'); s.value = %s; s.dispatchEvent(new Event('input')); return 1; })()"
        lo = t.ev("+document.getElementById('sun').min")
        day = t.ev("+document.getElementById('sun').value")
        gap = max((t.ev(sun % e), t.frames(8))[1] for e in (10, 2, lo))
        check("day to night with the slider", True, "longest frame %d ms%s" % (gap, ", a visitor sees a freeze" if gap > 1200 else ""))
        t.ev(sun % day)
        for s in t.ev("[...document.getElementById('season').options].map(o => o.value)"):
            t.ev(pick % ("season", s)); t.frames(20)
            check("season " + s, True)
        t.ev(pick % ("season", "summer"))
        for w in t.ev("[...document.getElementById('wx').options].map(o => o.value)"):
            t.ev(pick % ("wx", w)); t.frames(12)
            check("weather " + w, True)
        t.ev(pick % ("wx", "fair")); t.frames(30)
        t.ev("(() => { window.__dbg.Q.level = 0; const p = performance.now.bind(performance), k = 3.6e6; performance.now = () => p() + k; return 1; })()"); t.frames(3)
        lv = t.ev("window.__dbg.Q.level")
        check("an hour in another tab", lv == 0, "quality level %s" % lv)
        key = "(() => { const a = document.getElementById('sun'); %s; const e = new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true }); (%s).dispatchEvent(e); dispatchEvent(new Event('blur')); return e.defaultPrevented; })()"
        check("arrow keys on a slider and off it", t.ev(key % ("a.focus()", "a")) is False and t.ev(key % ("a.blur()", "document.body")) is True)
        t.frames(20)
        a = t.light()
        t.ev("(() => { const x = window.__dbg.renderer.getContext().getExtension('WEBGL_lose_context'); window.__x = x; x.loseContext(); return 1; })()"); time.sleep(0.6)
        t.errors = [e for e in t.errors if "Context Lost" not in e]
        t.ev("(() => { window.__x.restoreContext(); return 1; })()"); time.sleep(2.0); t.frames(30)
        b = t.light()
        check("graphics context lost and back", abs(a - b) < 0.12 * max(a, 1), "brightness %.0f, then %.0f (at the start %.0f)" % (a, b, before))
    finally:
        t.close()
    print("test_page: %s" % ("all ok" if not bad else "FAILED: " + ", ".join(bad)))
    return bad


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    sys.exit(1 if main(sys.argv[1]) else 0)
