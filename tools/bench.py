"""Repeatable benchmark of a placeforge page in headless Chrome (DevTools protocol).

    bench.py [name=]PAGE.html [[name=]PAGE.html ...]   (a project folder stands for its web/index.html)

  --looks photo,diorama   looks to measure (default both)
  --views hero,wide,...   camera views (default: the first view plus hero, wide, close, street, top where they exist)
  --frames 90             measured frames per view (the camera orbits a fixed step each frame)
  --size 1600x1000        --dpr 1
  --hash q=high           added to the page URL; q=high keeps the frame-rate governor off so every run does the same work
  --phone                 a phone: 390x844 at dpr 3, touch, coarse pointer, CPU slowed 4x (the GPU is still this machine's)
  --ablate                on the first view, switch one feature off at a time and report what the frame saves
  --load-only             load timings and memory only
  --cold                  every shader gets a new constant, so none is in the driver's cache (a first visit)
  --still                 the camera does not move (the usual state of a page being watched)
  --http MBPS             serve the page from this machine at MBPS megabit/s and 40 ms delay, nothing cached
  --runs 1                repeat; the pages are interleaved (A B A B), the table gives the median and the spread
  --json OUT              raw numbers

Frame times are the interval between animation frames with vsync and the frame-rate limit switched off, so they show
throughput (the slower of CPU and GPU). Per-pass GPU times come from EXT_disjoint_timer_query_webgl2 where Chrome
offers it. Other work on the machine adds noise: compare A and B in one run, and repeat.
"""
import argparse, json, os, re, shutil, socket, statistics, subprocess, sys, tempfile, time, urllib.parse, urllib.request
import websocket

CHROME = os.environ.get("PF_CHROME") or next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")) if c and os.path.exists(c)), None)

# marks put into a copy of the page before these pieces of the script; each is named after the step that starts there
MARKS = [("setup", "const META = "), ("decode", "const D = await load();"), ("bake textures", "await bkLoad(D);"), ("masks", "buildMasks(D.buf, D.trees);\n"),
         ("terrain+ground", "initTerrain(D.buf);\n"), ("city+trees+meshes", "const stats = { cityVerts"), ("baked meshes", "stats.baked = bkMeshes"),
         ("lamps+life", "buildLamps(D.lamps);"), ("falling+ambient", "buildFalling();\nstats"), ("post passes+ui", "const composer = new EffectComposer"),
         ("first 3 frames", "renderer.setAnimationLoop(() =>"), ("ready", "window.__ready = true; }")]

# counts what the page uploads to the GPU (buffers, textures, render buffers), before any of its scripts run
COLD = r"""
(() => { const P = WebGL2RenderingContext.prototype, o = P.shaderSource, salt = 'SALT'; P.shaderSource = function (sh, src) {
  if (this.getShaderParameter(sh, this.SHADER_TYPE) === this.VERTEX_SHADER) src = src.replace(/void\s+main\s*\(\s*\)\s*\{/, 'void pfMain();\nvoid main(){ pfMain(); gl_Position.x += 1e-9 * ' + salt + '; }\nvoid pfMain() {');
  return o.call(this, sh, src); }; })();
"""

HOOK = r"""
(() => {
  const G = window.__gpu = { buf: new Map(), tex: new Map(), rb: new Map() };
  const P = WebGL2RenderingContext.prototype, bound = {}, boundTex = {}, boundRb = {}; let unit = 0;
  const BPP = { 0x8058: 4, 0x8C43: 4, 0x881A: 8, 0x8814: 16, 0x822D: 2, 0x822F: 4, 0x8C3A: 4, 0x8229: 1, 0x822B: 2, 0x81A5: 2, 0x81A6: 4, 0x8CAC: 4, 0x88F0: 4, 0x8CAD: 8, 0x8051: 3, 0x8C41: 3, 0x1908: 4, 0x1907: 3, 0x822E: 4 };
  const wrap = (n, f) => { const o = P[n]; P[n] = function (...a) { f.apply(this, a); return o.apply(this, a); }; };
  wrap('bindBuffer', (t, b) => { bound[t] = b; });
  wrap('bufferData', (t, d) => { const b = bound[t]; if (b) G.buf.set(b, typeof d === 'number' ? d : d ? d.byteLength : 0); });
  wrap('deleteBuffer', b => G.buf.delete(b));
  wrap('activeTexture', u => { unit = u; });
  wrap('bindTexture', (t, x) => { boundTex[unit + ':' + t] = x; });
  const texAt = t => boundTex[unit + ':' + (t >= 0x8515 && t <= 0x851A ? 0x8513 : t)];
  const put = (x, key, bytes) => { if (!x) return; let m = G.tex.get(x); if (!m) G.tex.set(x, m = {}); m[key] = bytes; };
  wrap('texStorage2D', (t, lv, f, w, h) => { let s = 0; for (let i = 0; i < lv; i++) s += Math.max(1, w >> i) * Math.max(1, h >> i) * (BPP[f] || 4); put(texAt(t), 'all', s * (t === 0x8513 ? 6 : 1)); });
  const o2 = P.texImage2D; P.texImage2D = function (...a) { const t = a[0], lv = a[1], f = a[2]; let w, h; if (a.length >= 9) { w = a[3]; h = a[4]; } else { const s = a[5]; w = s.width || s.videoWidth || 0; h = s.height || s.videoHeight || 0; } put(texAt(t), t + ':' + lv, w * h * (BPP[f] || 4)); return o2.apply(this, a); };
  wrap('generateMipmap', t => { const x = texAt(t), m = x && G.tex.get(x); if (m && !m.all) m.mip = Object.values(m).reduce((a, b) => a + b, 0) / 3; });
  wrap('deleteTexture', x => G.tex.delete(x));
  wrap('bindRenderbuffer', (t, r) => { boundRb[t] = r; });
  wrap('renderbufferStorage', (t, f, w, h) => { if (boundRb[t]) G.rb.set(boundRb[t], w * h * (BPP[f] || 4)); });
  wrap('renderbufferStorageMultisample', (t, s, f, w, h) => { if (boundRb[t]) G.rb.set(boundRb[t], w * h * (BPP[f] || 4) * Math.max(1, s)); });
  wrap('deleteRenderbuffer', r => G.rb.delete(r));
  G.sum = () => { const add = m => { let s = 0; for (const v of m.values()) s += typeof v === 'number' ? v : Object.values(v).reduce((a, b) => a + b, 0); return s / 1e6; }; return { buffers: add(G.buf), textures: add(G.tex), renderbuffers: add(G.rb) }; };
})();
"""

# in the page: pass counters and GPU timers round renderer.render and shadowMap.render
SETUP = r"""
(() => {
  const d = window.__dbg, r = d.renderer, gl = r.getContext(), info = r.info; info.autoReset = false;
  const ext = gl.getExtension('EXT_disjoint_timer_query_webgl2'), dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const B = window.__b = { pass: {}, gpu: {}, pending: [], timing: false, stack: [] };
  const acc = (name, calls, tris) => { const p = B.pass[name] || (B.pass[name] = [0, 0]); p[0] += calls; p[1] += tris; };
  const begin = name => { const q = gl.createQuery(); gl.beginQuery(ext.TIME_ELAPSED_EXT, q); B.pending.push([name, q]); };
  const enter = name => { if (!B.timing) return; if (B.stack.length) gl.endQuery(ext.TIME_ELAPSED_EXT); B.stack.push(name); begin(name); };
  const leave = () => { if (!B.timing || !B.stack.length) return; gl.endQuery(ext.TIME_ELAPSED_EXT); B.stack.pop(); if (B.stack.length) begin(B.stack[B.stack.length - 1]); };
  const around = (obj, fn, nameOf) => { const o = obj[fn].bind(obj); obj[fn] = (...a) => {
    const name = nameOf(...a); if (name === null) return o(...a);
    const c0 = info.render.calls, t0 = info.render.triangles, kids = B.kids || [0, 0]; B.kids = [0, 0]; enter(name); o(...a); leave();
    const dc = info.render.calls - c0, dt = info.render.triangles - t0; acc(name, dc - B.kids[0], dt - B.kids[1]); B.kids = [kids[0] + dc, kids[1] + dt]; }; };
  around(r, 'render', (scene, cam) => cam === d.camera ? 'scene' : cam.isPerspectiveCamera ? 'reflection' : 'post');
  around(r.shadowMap, 'render', () => r.shadowMap.enabled && (r.shadowMap.autoUpdate || r.shadowMap.needsUpdate) ? 'shadow' : null);
  B.ext = !!ext;
  B.poll = () => { if (!ext) return; const bad = gl.getParameter(ext.GPU_DISJOINT_EXT); while (B.pending.length) { const [n, q] = B.pending[0];
      if (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) break; B.pending.shift(); if (!bad) B.gpu[n] = (B.gpu[n] || 0) + gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(q); } };
  return { backend: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER), timer: !!ext, buffer: [gl.drawingBufferWidth, gl.drawingBufferHeight] };
})()
"""

# one view: warm up, then N frames of a slow orbit; frame intervals, draw calls, triangles and GPU time per pass
RUN = r"""
((view, N, warm, timing) => new Promise(res => {
  const d = window.__dbg, B = window.__b, c = d.camera, k = d.controls, info = d.renderer.info;
  if (view) d.setView(view);
  const off = c.position.clone().sub(k.target), Y = c.position.clone().set(0, 1, 0);
  let i = -warm, last = 0; const times = [];
  const f = now => {
    if (i === 0) { B.pass = {}; B.gpu = {}; B.timing = timing && B.ext; }
    if (i > 0) times.push(now - last);
    last = now; B.poll();
    if (i >= N) { B.timing = false; const done = () => { B.poll(); if (B.pending.length) return requestAnimationFrame(done);
        const per = {}; for (const [n, p] of Object.entries(B.pass)) per[n] = [p[0] / N, p[1] / N, (B.gpu[n] || 0) / N];
        c.position.copy(k.target).add(off); res({ times, pass: per }); }; return requestAnimationFrame(done); }
    if (!window.__still) c.position.copy(k.target).add(off.clone().applyAxisAngle(Y, 0.0035 * Math.sin(Math.max(i, 0) / N * Math.PI) * N / 6));
    info.reset(); i++; requestAnimationFrame(f);
  };
  requestAnimationFrame(f);
}))
"""

# one feature off at a time: [name, switch off, switch back]
ABLATE = [
    ["shadows", "d.sun.castShadow = false", "d.sun.castShadow = true"],
    ["reflection", "history.replaceState(null, '', location.hash + '&refl=0')", "history.replaceState(null, '', location.hash.replace('&refl=0', ''))"],
    ["ambient occlusion", "__rp = new (await import('three/addons/postprocessing/RenderPass.js')).RenderPass(d.scene, d.camera); __i = d.composer.passes.indexOf(d.ao); d.composer.passes[__i] = __rp; __rp.setSize(innerWidth, innerHeight)", "d.composer.passes[__i] = d.ao"],
    ["bloom", "d.bloom.enabled = false", "d.bloom.enabled = true"],
    ["tilt shift", "d.tiltH && (d.tiltH.enabled = d.tiltV.enabled = false)", "d.tiltH && (d.tiltH.enabled = d.tiltV.enabled = true)"],
    ["trees", "__h = []; d.scene.traverse(o => { if (o.visible && (o.userData.pfTree || (o.isInstancedMesh && o.geometry.attributes.aSeed))) { o.visible = false; __h.push(o); } })", "__h.forEach(o => o.visible = true)"],
    ["traffic and people", "__h = []; for (const C of window.__cull) if (C.kind !== 'static' && C.im.visible) { C.im.visible = false; __h.push(C.im); }", "__h.forEach(o => o.visible = true)"],
    ["all instances", "__h = []; d.scene.traverse(o => { if (o.visible && o.isInstancedMesh) { o.visible = false; __h.push(o); } })", "__h.forEach(o => o.visible = true)"],
    ["static meshes", "__h = []; d.scene.traverse(o => { if (o.visible && o.isMesh && !o.isInstancedMesh && o.name) { o.visible = false; __h.push(o); } })", "__h.forEach(o => o.visible = true)"],
]


def pct(a, q):
    a = sorted(a)
    return a[min(len(a) - 1, int(q * len(a)))] if a else float("nan")


class Chrome:
    def __init__(self, w, h, cache):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        self.prof = tempfile.mkdtemp(prefix="pf-bench-")
        self.p = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=%d" % port, "--user-data-dir=" + self.prof, "--disk-cache-dir=" + cache,
                                   "--window-size=%d,%d" % (w, h), "--hide-scrollbars", "--remote-allow-origins=*", "--disable-frame-rate-limit", "--disable-gpu-vsync",
                                   "--enable-webgl-draft-extensions", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "about:blank"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tabs = []
        for _ in range(80):
            try:
                tabs = [t for t in json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % port)) if t["type"] == "page"]
                if tabs:
                    break
            except Exception:
                pass
            time.sleep(.2)
        if not tabs:
            self.p.kill(); self.p.wait(); shutil.rmtree(self.prof, ignore_errors=True)
            raise SystemExit("bench: headless Chrome did not start")
        self.ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=180)
        self.n, self.errors = 0, []

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.n:
                if "error" in r:
                    raise RuntimeError("%s: %s" % (method, r["error"]))
                return r.get("result", {})
            if r.get("method") == "Runtime.exceptionThrown":
                d = r["params"]["exceptionDetails"]
                self.errors.append((d.get("exception", {}).get("description") or d.get("text"))[:400])
                print("EXCEPTION:", self.errors[-1])

    def cpu(self):
        """Main-thread script time so far, ms."""
        return 1000 * next(m["value"] for m in self.call("Performance.getMetrics")["metrics"] if m["name"] == "ScriptDuration")

    def ev(self, expr, wait=False):
        r = self.call("Runtime.evaluate", expression=expr, awaitPromise=wait, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description", "script error")[:400])
        return r.get("result", {}).get("value")

    def close(self):
        self.p.terminate(); self.p.wait()
        shutil.rmtree(self.prof, ignore_errors=True)


def marked_copy(page):
    s = open(page).read()
    at = s.index('<script type="module">')
    head, body = s[:at], s[at:]
    for name, anchor in MARKS:
        i = body.find(anchor)
        if i >= 0:
            body = body[:i] + "performance.mark('pf:%s'); " % name + body[i:]
    out = os.path.join(os.path.dirname(page), "_bench_" + os.path.basename(page))
    open(out, "w").write(head + body)
    return out


def views_of(page, wanted):
    m = re.search(r"^const META = (\{.*\});$", open(page).read(), re.M)
    meta = json.loads(m.group(1))
    have = [k for k, v in (meta.get("views") or {}).items() if not v.get("hidden")]
    if meta.get("photo"):
        have.insert(0, "photo")
    if wanted:
        return [v for v in wanted.split(",") if v in have]
    order = [v for v in ("photo", "hero", "wide", "close", "street", "top") if v in have]
    return order or have[:4]


def serve(folder):
    import functools, http.server, threading
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *x):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def measure(ch, page, copy, look, a):
    base = "file://" + urllib.parse.quote(os.path.abspath(copy))
    if a.http:
        srv = serve(os.path.dirname(copy))
        base = "http://127.0.0.1:%d/%s" % (srv.server_address[1], os.path.basename(copy))
        ch.call("Network.enable"); ch.call("Network.setCacheDisabled", cacheDisabled=True)
        ch.call("Network.emulateNetworkConditions", offline=False, latency=40, downloadThroughput=a.http * 125000, uploadThroughput=a.http * 125000)
    url = "%s#%s" % (base, "&".join(x for x in ("style=" + look, "sound=0", "weather=fair", a.hash) if x))
    ch.call("Page.navigate", url="about:blank")
    ch.call("Page.navigate", url=url)
    t0 = time.time()
    while time.time() - t0 < 120:
        time.sleep(.1)
        try:
            if ch.ev("window.__ready === true && location.href !== 'about:blank'"):
                break
        except RuntimeError:
            pass
    else:
        raise SystemExit("bench: %s not ready after 120 s (three.js comes from a CDN: is the network up?)" % page)
    ch.ev("new Promise(r => setTimeout(r, 1500))", True)
    nav = ch.ev("(() => { const n = performance.getEntriesByType('navigation')[0]; return { response: n.responseEnd }; })()")
    marks = ch.ev("Object.fromEntries(performance.getEntriesByType('mark').filter(m => m.name.startsWith('pf:')).map(m => [m.name.slice(3), m.startTime]))")
    ch.call("HeapProfiler.collectGarbage")
    heap = ch.call("Runtime.getHeapUsage")
    out = {"size_mb": os.path.getsize(page) / 1e6, "response_ms": nav["response"], "marks": marks, "ready_ms": marks.get("ready"),
           "heap_mb": heap.get("usedSize", 0) / 1e6, "arrays_mb": heap.get("backingStorageSize", 0) / 1e6, "views": {}}
    out.update(ch.ev(SETUP))
    ch.ev("window.__still = %s; 1" % ("true" if a.still else "false"))
    if not a.load_only:
        views = views_of(page, a.views)
        for v in views:
            cpu0 = ch.cpu()
            r = ch.ev("%s(%s, %d, %d, %s)" % (RUN.strip(), json.dumps(v), a.frames, 30, "false"), True)
            cpu = (ch.cpu() - cpu0) / (a.frames + 30)
            g = ch.ev("%s(%s, %d, %d, %s)" % (RUN.strip(), json.dumps(v), 30, 8, "true"), True) if a.gpu_timer and out["timer"] else r
            for n, p in r["pass"].items():
                p[2] = g["pass"].get(n, [0, 0, 0])[2] if a.gpu_timer else 0
            out["views"][v] = {"median": pct(r["times"], .5), "p95": pct(r["times"], .95), "cpu": cpu, "pass": r["pass"]}
        if a.ablate:
            out["ablate"] = {}
            v = a.ablate_view or views[0]
            run = lambda: pct(ch.ev("%s(%s, %d, %d, false)" % (RUN.strip(), json.dumps(v), a.frames, 30), True)["times"], .5)
            out["ablate"]["nothing off"] = run()
            for name, off, on in ABLATE:
                ch.ev("(async () => { const d = window.__dbg; %s; return 1; })()" % off, True)
                out["ablate"][name] = run()
                ch.ev("(async () => { const d = window.__dbg; %s; return 1; })()" % on, True)
    out["gpu_mb"] = ch.ev("window.__gpu.sum()")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", nargs="+")
    ap.add_argument("--looks", default="photo,diorama")
    ap.add_argument("--views")
    ap.add_argument("--frames", type=int, default=90)
    ap.add_argument("--size", default="1600x1000")
    ap.add_argument("--dpr", type=float, default=1)
    ap.add_argument("--hash", default="q=high")
    ap.add_argument("--phone", action="store_true")
    ap.add_argument("--gpu-timer", action="store_true", help="also time each pass on the GPU (unreliable on tile-based GPUs: passes overlap)")
    ap.add_argument("--ablate", action="store_true")
    ap.add_argument("--ablate-view")
    ap.add_argument("--load-only", action="store_true")
    ap.add_argument("--cold", action="store_true")
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--http", type=float)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--json")
    a = ap.parse_args()
    if not CHROME:
        raise SystemExit("bench: Chrome not found (set PF_CHROME)")
    pages = []
    for p in a.pages:
        name, eq, path = p.partition("=")
        if not eq or os.path.exists(p):
            name, path = "", p
        if os.path.isdir(path):
            path = os.path.join(path, "web", "index.html")
        path = os.path.abspath(path)
        if not os.path.exists(path):
            raise SystemExit("bench: no page at %s (pf web first)" % path)
        pages.append((name or os.path.basename(os.path.dirname(os.path.dirname(path))), path))
    w, h = (390, 844) if a.phone else tuple(int(v) for v in a.size.split("x"))
    dpr = 3 if a.phone else a.dpr
    cache = os.path.join(tempfile.gettempdir(), "pf-bench-cache")      # keeps the CDN files between runs, so loads are comparable
    copies = []
    res = {n: {look: [] for look in a.looks.split(",")} for n, _ in pages}
    try:
        for _, p in pages:
            copies.append(marked_copy(p))
        for run in range(a.runs):
            for look in a.looks.split(","):
                for (name, page), copy in zip(pages, copies):
                    ch = Chrome(w, h, cache)                 # a fresh browser per measurement: no leftover GPU memory or compiled shaders
                    try:
                        ch.call("Runtime.enable"); ch.call("Page.enable"); ch.call("HeapProfiler.enable"); ch.call("Performance.enable")
                        ch.call("Page.addScriptToEvaluateOnNewDocument", source=HOOK)
                        if a.cold:
                            ch.call("Page.addScriptToEvaluateOnNewDocument", source=COLD.replace("SALT", "%d.0" % (time.time() * 1000 % 900000 + 1)))
                        ch.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=dpr, mobile=a.phone)
                        if a.phone:
                            ch.call("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
                            ch.call("Emulation.setCPUThrottlingRate", rate=4)
                        r = measure(ch, page, copy, look, a)
                        r["errors"] = ch.errors
                        res[name][look].append(r)
                        report(name, look, r)
                    finally:
                        ch.close()
    finally:
        for c in copies:
            if os.path.exists(c):
                os.remove(c)
        if a.json:
            json.dump(res, open(a.json, "w"), indent=1)
    if a.runs > 1:
        print("\n== median of %d runs (lowest .. highest)" % a.runs)
        for name, looks in res.items():
            for look, rs in looks.items():
                def mm(f):
                    v = [f(r) for r in rs]
                    return "%.1f (%.1f..%.1f)" % (statistics.median(v), min(v), max(v))
                print("%-22s %-10s ready %s ms" % (name, look, mm(lambda r: r["ready_ms"])))
                for view in rs[0]["views"]:
                    print("%-22s %-10s %-8s median %s ms   p95 %s ms" % (name, look, view, mm(lambda r: r["views"][view]["median"]), mm(lambda r: r["views"][view]["p95"])))


def report(name, look, r):
    print("\n## %s, %s  (%s, buffer %sx%s, GPU timer %s)" % (name, look, r["backend"], r["buffer"][0], r["buffer"][1], "yes" if r["timer"] else "no"))
    m = r["marks"]
    have = [k for k, _ in MARKS if k in m]
    steps = ["parse+modules %.0f" % (m[have[0]] - r["response_ms"])] if have else []
    steps += ["%s %.0f" % (k, m[n] - m[k]) for k, n in zip(have, have[1:])]
    print("page %.1f MB   read %.0f ms   ready %.0f ms   steps (ms): %s" % (r["size_mb"], r["response_ms"], r["ready_ms"] or -1, ", ".join(steps)))
    g = r["gpu_mb"]
    print("memory MB: JS heap %.0f, array buffers %.0f, GPU buffers %.0f, textures %.0f, render buffers %.0f" % (r["heap_mb"], r["arrays_mb"], g["buffers"], g["textures"], g["renderbuffers"]))
    for v, d in r["views"].items():
        p = d["pass"]
        calls, tris = sum(x[0] for x in p.values()), sum(x[1] for x in p.values())
        print("  %-9s median %6.1f ms (%3.0f fps)  p95 %6.1f ms   script %4.1f ms   calls %4.0f  triangles %6.2f M   %s" % (
            v, d["median"], 1000 / max(d["median"], .1), d["p95"], d["cpu"], calls, tris / 1e6,
            "  ".join("%s %.0f/%.2fM%s" % (n, x[0], x[1] / 1e6, "/%.1fms" % x[2] if x[2] else "") for n, x in sorted(p.items()))))
    if r.get("ablate"):
        base = r["ablate"]["nothing off"]
        print("  switched off one at a time (median ms, saving): " + ", ".join("%s %.1f (%+.1f)" % (k, v, v - base) for k, v in r["ablate"].items()))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
