"""pf inspect <project> [--only NAME,...] [--pages] [--blocks N] [--web] [--no-views] [--reuse] [--selftest]

Identity / geometry inspector. Every modelled or named building is checked in Blender (engine/pf_inspect.py: floating parts, piercing slabs,
overhangs, flipped normals, z-fighting, height and outline against the map) and then looked at from every direction on the web page:
8 compass directions at street level and at mid height, 4 high obliques, straight down, 4 ground-up views at each face, and a close-up of
every issue. One contact sheet per building: <project>/renders/inspect/<slug>_sheet.jpg (issues circled and numbered, a licensed reference
photo beside them when the project has one). --pages writes renders/inspect/index.html over all sheets.
Exit code 0 = no blocking issue, 2 = floating or piercing parts found (the list is printed), 1 = the tool failed.

Blender and Chrome both run through the RAM lock (PF_HEAVY, a runner script you set; none by default) unless PF_IN_HEAVY=1 says the caller holds it.
"""
import sys, os
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]    # this file is named inspect.py: keep it off the import path
import importlib.util, sysconfig
if not hasattr(sys.modules.get("inspect"), "signature"):     # make sure the stdlib inspect (not this file) answers `import inspect`
    _sp = importlib.util.spec_from_file_location("inspect", os.path.join(sysconfig.get_paths()["stdlib"], "inspect.py"))
    _m = importlib.util.module_from_spec(_sp)
    sys.modules["inspect"] = _m
    _sp.loader.exec_module(_m)
import base64, glob, html, json, math, re, shutil, socket, subprocess, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
import pf_cams
HEAVY = os.environ.get("PF_HEAVY", "")   # optional: a runner script that queues RAM-heavy jobs one at a time
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VW, VH = 960, 640
TW, TH = 480, 320


def heavy(cmd):
    """Wrap a command in the RAM lock; the word blender in its args routes it to the single Blender slot."""
    if os.environ.get("PF_IN_HEAVY") == "1" or not os.path.exists(HEAVY):
        return cmd
    return [HEAVY, "env", "PF_JOB=blender", "PF_IN_HEAVY=1"] + cmd


def blender():
    return os.environ.get("PF_BLENDER") or shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"


def opt(a, name, flag=False, default=None):
    if name in a:
        i = a.index(name)
        a.pop(i)
        return True if flag else a.pop(i)
    return False if flag else default


# ------------------------------------------------------------------ stage A
def stage_a(proj, only, blocks, selftest):
    kv = ["project=" + proj]
    if selftest:
        cmd = [blender(), "-b", "--python", os.path.join(ROOT, "engine", "pf_inspect.py"), "--"] + kv + ["selftest=1"]
    else:
        cmd = [blender(), "-b", "--python", os.path.join(ROOT, "engine", "pf_scene.py"), "--"] + kv + ["inspect=1", "life=0"]
        if only:
            kv_only = "only=" + only
            cmd.append(kv_only)
        if blocks:
            cmd.append("blocks=%s" % blocks)
    p = subprocess.Popen(heavy(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    txt = []
    for line in p.stdout:
        txt.append(line)
        if line.startswith("pf: inspect") or line.startswith("pf: INSPECT") or line.startswith("pf: SELFTEST") or "Traceback" in line or "Error" in line or line.startswith("   "):
            print(line.rstrip(), flush=True)
    p.wait()
    return "".join(txt)


def load_results(out):
    res = []
    sm = os.path.join(out, "_summary.json")
    if not os.path.exists(sm):
        return res
    for b in json.load(open(sm))["buildings"]:
        res.append(json.load(open(os.path.join(out, b["slug"] + ".json"))))
    return res


def table(res):
    rows = [("building", "sev", "issue", "part", "x, y, z (m)", "size m", "detail")]
    for r in res:
        for i in r["issues"]:
            if i["severity"] == "info":
                continue
            if i.get("count", 1) > 1:
                i = dict(i, part="%s (x%d)" % (i["part"], i["count"]))
            rows.append((r["building"], "BLOCK" if i["severity"] == "blocking" else "warn", i["kind"], i["part"], "%.1f, %.1f, %.1f" % tuple(i["at"]),
                         "%.1f x %.1f x %.1f" % tuple(i["size"]), i["detail"]))
    w = [max(len(str(r[k])) for r in rows) for k in range(7)]
    w[6] = min(w[6], 110)
    return "\n".join("  ".join(str(c)[:w[k]].ljust(w[k]) for k, c in enumerate(r)) for r in rows)


# ------------------------------------------------------------------ stage B: cameras
# ------------------------------------------------------------------ stage B: Chrome
class Page:
    def __init__(self, url):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        self.port = s.getsockname()[1]
        s.close()
        self.prof = tempfile.mkdtemp()
        self.p = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=%d" % self.port, "--user-data-dir=" + self.prof,
                                   "--window-size=%d,%d" % (VW, VH), "--hide-scrollbars", "--remote-allow-origins=*", "about:blank"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import websocket
        tabs = None
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % self.port))
                break
            except Exception:
                time.sleep(0.2)
        self.ws = websocket.create_connection([t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"], timeout=180)
        self.n = 0
        self.errors = []
        self.call("Runtime.enable")
        self.call("Page.enable")
        self.call("Page.navigate", url=url)
        t0 = time.time()
        while time.time() - t0 < 180:
            if self.ev("window.__ready === true"):
                return
            time.sleep(0.5)
        raise RuntimeError("page never became ready")

    def clean(self):
        """Hide the page's own panels so only the 3D shows."""
        self.ev("[...document.body.children].forEach(e=>{if(!/^(CANVAS|SCRIPT|STYLE)$/.test(e.tagName))e.style.display='none'})")

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.n:
                return m.get("result", {})
            if m.get("method") == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]
                self.errors.append((d.get("exception", {}).get("description") or d.get("text") or "")[:300])
            if m.get("method") == "Runtime.consoleAPICalled" and m["params"].get("type") == "error":      # a shader that fails to compile throws nothing: its objects vanish
                self.errors.append(" ".join(str(x.get("value", x.get("description", ""))) for x in m["params"].get("args", []))[:300])

    def ev(self, js, wait=False):
        return self.call("Runtime.evaluate", expression=js, awaitPromise=wait, returnByValue=True).get("result", {}).get("value")

    def shot(self, pos, tgt, fov, hl=()):
        """One screenshot (jpeg bytes). hl: [{"color": "#rrggbb", "tris": flat x,y,z list in Blender coordinates}] drawn as tinted overlays, then removed."""
        if hl:
            self.ev("""(()=>{const d=window.__dbg,S=d.scene;let m=null;S.traverse(o=>{if(!m&&o.isMesh&&o.geometry&&o.geometry.attributes&&o.geometry.attributes.position&&o.material&&(o.material.isMeshStandardMaterial||o.material.isMeshPhysicalMaterial))m=o});
              if(!m)return 0;const G=m.geometry.constructor,A=m.geometry.attributes.position.constructor,M=m.material.constructor,O=m.constructor;window.__hl=[];
              for(const h of %s){const a=h.tris,f=new Float32Array(a.length);for(let i=0;i<a.length;i+=3){f[i]=a[i];f[i+1]=a[i+2];f[i+2]=-a[i+1];}
                const g=new G();g.setAttribute('position',new A(f,3));g.computeVertexNormals();
                const mat=new M({color:h.color,emissive:h.color,emissiveIntensity:1.6,side:2,transparent:true,opacity:0.8,depthTest:false});
                const mesh=new O(g,mat);mesh.renderOrder=999;mesh.frustumCulled=false;mesh.castShadow=false;mesh.receiveShadow=false;S.add(mesh);window.__hl.push(mesh);}return 1})()""" % json.dumps(hl))
        js = ("(()=>{const d=window.__dbg,c=d.camera;c.position.set(%f,%f,%f);d.controls.target.set(%f,%f,%f);c.fov=%f;c.updateProjectionMatrix();d.controls.update();return 1})()" %
              (pos[0], pos[2], -pos[1], tgt[0], tgt[2], -tgt[1], fov))
        self.ev(js)
        self.ev("new Promise(r=>{let n=0;const f=()=>{if(++n>=8)r(1);else requestAnimationFrame(f)};requestAnimationFrame(f)})", wait=True)
        time.sleep(0.25)
        data = base64.b64decode(self.call("Page.captureScreenshot", format="jpeg", quality=85)["data"])
        if hl:
            self.ev("(window.__hl||[]).forEach(m=>{window.__dbg.scene.remove(m);m.geometry.dispose();m.material.dispose()});window.__hl=[]")
        return data

    def close(self):
        try:
            self.p.terminate()
            self.p.wait(10)
        finally:
            shutil.rmtree(self.prof, ignore_errors=True)


# ------------------------------------------------------------------ reference photo, sheet
STOP = {"dubai", "tower", "the", "tops", "unassigned", "garage", "block", "mapped", "blocks", "and", "of", "al"}


def best_ref(proj, name):
    """A licensed daylight photo for the building: place.json inspect.refs {"Name": "cc_215"} wins; else the best title match, no night shots."""
    from PIL import Image, ImageStat
    sp = os.path.join(proj, "refs", "_sources.json")
    if not os.path.exists(sp):
        return None
    src = json.load(open(sp))
    try:
        over = json.load(open(os.path.join(proj, "place.json"))).get("inspect", {}).get("refs", {})
    except Exception:
        over = {}
    if name in over:
        for s_ in src:
            if s_.get("file", "").startswith(over[name]) and os.path.exists(os.path.join(proj, "refs", s_["file"])):
                return os.path.join(proj, "refs", s_["file"]), s_
    toks = [t for t in re.findall(r"[a-z]{3,}", name.lower()) if t not in STOP]
    best, bs = None, 0
    for s_ in src:
        f = os.path.join(proj, "refs", s_.get("file", ""))
        if not s_.get("file", "").startswith("cc_") or not os.path.exists(f):
            continue
        hay = (s_.get("title", "") + " " + s_.get("page", "")).lower()
        hit = sum(t in hay for t in toks)
        if not hit or (hit < len(toks) and name.lower().split()[0] not in hay):
            continue
        try:
            if ImageStat.Stat(Image.open(f).convert("L").resize((48, 48))).mean[0] < 85:       # night or very dark: not a useful identity reference
                continue
        except Exception:
            continue
        sc = hit * 1e8 + s_.get("w", 0) * s_.get("h", 0) - s_.get("tier", 1) * 1e6
        if sc > bs:
            best, bs = (f, s_), sc
    return best


def font(size):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_sheet(proj, r, shots, out, stale):
    from PIL import Image, ImageDraw
    cols = 5
    tiles = []
    ref = best_ref(proj, r["building"])
    if ref:
        im = Image.open(ref[0]).convert("RGB")
        im.thumbnail((TW, TH))
        tiles.append((im, "REFERENCE  %s  (%s, %s)" % (os.path.basename(ref[0]), ref[1].get("licence", "?"), ref[1].get("author", "?")[:24]), False))
    for label, jpg, marks in shots:
        tiles.append((jpg, label, marks))
    rows = (len(tiles) + cols - 1) // cols
    iss = r["issues"]
    lines = ["%d  %s  %s  %s  %s" % (k + 1, "BLOCK" if i["severity"] == "blocking" else "warn ", i["kind"].ljust(11), i["part"], i["detail"]) for k, i in enumerate(iss) if i["severity"] != "info"][:24]
    head = 96
    foot = 26 * max(1, len(lines)) + 20
    W = cols * (TW + 6) + 6
    sheet = Image.new("RGB", (W, head + rows * (TH + 26) + foot), (18, 20, 26))
    d = ImageDraw.Draw(sheet)
    nb = sum(i["severity"] == "blocking" for i in iss)
    d.text((12, 8), r["building"], font=font(34), fill=(255, 255, 255))
    d.text((12, 52), "%d part(s), top %.0f m, map %s m | %d issue(s), %d blocking | pierce: %d through, %d keyed, %d buried, %d shallow%s" % (r["parts"], r["info"]["top_m"], r["info"].get("map_height_m") or "?",
                                                                                                          sum(i["severity"] != "info" for i in iss), nb, *(r.get("pierce_classes", {}).get(k_, 0) for k_ in ("through", "keyed", "hidden", "shallow")),
                                                                             "   | WEB PAGE OLDER THAN THE MODEL: rebuild with pf web" if stale else ""),
           font=font(20), fill=(255, 120, 110) if nb or stale else (140, 230, 150))
    d.text((W - 560, 14), "close-ups: magenta = faulty part, cyan = the part it crosses", font=font(16), fill=(200, 205, 220))
    for k, (im, label, marks) in enumerate(tiles):
        x, y = 6 + (k % cols) * (TW + 6), head + (k // cols) * (TH + 26)
        if isinstance(im, (bytes, bytearray)):
            import io
            im = Image.open(io.BytesIO(im)).convert("RGB")
            im = im.resize((TW, TH), Image.LANCZOS)
            dd = ImageDraw.Draw(im)
            for (u, v, n, sev) in marks:
                cx, cy = u * TW, v * TH
                col = (255, 40, 40) if sev == "blocking" else (255, 190, 0)
                dd.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], outline=col, width=3)
                dd.text((cx + 18, cy - 20), str(n), font=font(20), fill=col)
        sheet.paste(im, (x, y + 22))
        d.text((x + 2, y + 2), label, font=font(16), fill=(220, 225, 235))
    y = head + rows * (TH + 26) + 8
    for ln in lines or ["no issues found"]:
        d.text((12, y), ln, font=font(18), fill=(235, 235, 240))
        y += 26
    sheet.save(out, quality=88)


def stage_b(proj, out, results, max_close=10):
    web = os.path.join(proj, "web", "index.html")
    if not os.path.exists(web):
        print("inspect: no web/index.html: run pf web first (views skipped)")
        return {}
    newest = max([os.path.getmtime(f) for f in glob.glob(os.path.join(proj, "*.py"))] + [0])
    data = os.path.join(proj, "web", "data", "scene.json")
    stale = os.path.exists(data) and os.path.getmtime(data) < newest or os.path.getmtime(web) < newest
    if stale:
        print("inspect: WARNING the web page is older than the model scripts: the views show the old model (pf inspect --web rebuilds it)")
    page = Page("file://%s/web/index.html#weather=clear&q=high" % urllib.request.quote(proj))
    sheets = {}
    try:
        page.clean()
        for r in results:
            t0 = time.time()
            iss = r["issues"]
            shots = []
            for c in r["cams"]:
                pos, tgt, fov = c["pos"], c["tgt"], c["fov"]
                jpg = page.shot(pos, tgt, fov, c.get("hl", ()))
                marks = []
                close = c["kind"] == "close"
                for k, i in enumerate(iss):
                    if i["severity"] == "info" or (i["severity"] != "blocking" and not (close and math.dist(i["at"], tgt) < 30.0)):    # warnings only where a close-up looks
                        continue
                    q = pf_cams.project(i["at"], pos, tgt, fov, VW / VH)
                    if q:
                        marks.append((q[0], q[1], k + 1, i["severity"]))
                label = c["label"] + ("  [part tinted]" if c.get("hl") else "") + ("  [moved]" if c.get("moved") else "") + \
                    ("  [NO CLEAR VIEW]" if c.get("no_clear_view") else "")
                shots.append((label, jpg, marks))
            sp = os.path.join(out, r["slug"] + "_sheet.jpg")
            make_sheet(proj, r, shots, sp, stale)
            sheets[r["slug"]] = sp
            print("inspect: sheet %s (%d views, %.0f s)" % (sp, len(shots), time.time() - t0), flush=True)
    finally:
        page.close()
    if page.errors:
        print("inspect: page errors:", page.errors[:3])
    return sheets


def index_html(out, results, sheets):
    cards = []
    for r in results:
        nb = sum(i["severity"] == "blocking" for i in r["issues"])
        s = sheets.get(r["slug"])
        rows = "".join("<tr class=%s><td>%d<td>%s<td>%s<td>%s<td>%s</tr>" % ("b" if i["severity"] == "blocking" else "w", k + 1, i["kind"], html.escape(i["part"]),
                                                                           ", ".join("%.1f" % v for v in i["at"]), html.escape(i["detail"])) for k, i in enumerate(r["issues"]))
        cards.append("<section><h2>%s <small class=%s>%d issue(s), %d blocking</small></h2>%s<table>%s</table></section>" % (
            html.escape(r["building"]), "b" if nb else "ok", len(r["issues"]), nb, ('<a href="%s"><img src="%s"></a>' % ((os.path.basename(s),) * 2)) if s else "<p>no sheet</p>", rows))
    open(os.path.join(out, "index.html"), "w").write(
        "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>pf inspect</title><style>body{background:#12141a;color:#e8eaf0;font:14px system-ui;margin:16px}"
        "img{max-width:100%%}h2 small{font-size:14px}.b{color:#ff6a60}.ok{color:#7fe08a}table{border-collapse:collapse;margin:8px 0 28px}td{padding:2px 10px;border-bottom:1px solid #333}"
        "tr.w td{color:#ffc04a}tr.b td{color:#ff6a60}</style><h1>pf inspect</h1>" + "".join(cards))


# ------------------------------------------------------------------ main
def main(a):
    if a and a[0] == "_views":                       # internal: stage B alone, inside the lock
        proj, out = a[1], a[2]
        res = load_results(out)
        names = a[3].lower().split(",") if len(a) > 3 and a[3] else []
        if names:
            res = [r for r in res if any(n in r["building"].lower() for n in names)]
        sheets = stage_b(proj, out, res)
        json.dump(sheets, open(os.path.join(out, "_sheets.json"), "w"))
        return 0
    pages, noviews, webrebuild, selftest = opt(a, "--pages", True), opt(a, "--no-views", True), opt(a, "--web", True), opt(a, "--selftest", True)
    reuse = opt(a, "--reuse", True)
    only, blocks = opt(a, "--only", default=""), opt(a, "--blocks", default="")
    if not a:
        print(__doc__)
        return 1
    proj = os.path.abspath(a[0])
    if not os.path.exists(os.path.join(proj, "place.json")):
        print("pf: %s has no place.json" % proj)
        return 1
    out = os.path.join(proj, "renders", "inspect")
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    if selftest:
        txt = stage_a(proj, "", "", True)
        return 0 if "SELFTEST OK" in txt else 1
    if webrebuild:
        print("inspect: rebuilding the web page (pf web)")
        subprocess.run(heavy([sys.executable, os.path.join(ROOT, "bin", "pf"), "web", proj]))
    txt = ""
    if not reuse:                                    # --reuse: look at the last geometry results again (views only)
        for f in glob.glob(os.path.join(out, "*.json")) + glob.glob(os.path.join(out, "*_sheet.jpg")):
            os.remove(f)
        txt = stage_a(proj, only, blocks, False)
    res = load_results(out)
    if not res:
        print("inspect: the geometry stage produced nothing (%s)" % ("see the log above" if "Traceback" in txt else "no building matched --only?"))
        return 1
    print("\n" + table(res))
    sheets = {}
    if not noviews:
        r = subprocess.run(heavy([sys.executable, os.path.abspath(__file__), "_views", proj, out, only]))
        sp = os.path.join(out, "_sheets.json")
        sheets = json.load(open(sp)) if os.path.exists(sp) else {}
        if r.returncode:
            print("inspect: the view stage failed (exit %d)" % r.returncode)
    if pages:
        index_html(out, res, sheets)
        print("inspect: index %s/index.html" % out)
    block = [(r["building"], i) for r in res for i in r["issues"] if i["severity"] == "blocking"]
    cls = {k: sum(r.get("pierce_classes", {}).get(k, 0) for r in res) for k in ("through", "keyed", "hidden", "shallow")}
    nocv = [(r["building"], c["label"]) for r in res for c in r.get("cams", []) if c.get("no_clear_view")]
    print("\ninspect: pierce classes: %d through (pass-through / thin plate / concave, blocking if 1.5 m or more across), %d keyed attachments (info), %d buried (info), %d nested under 30 cm (ignored)" % (cls["through"], cls["keyed"], cls["hidden"], cls["shallow"]))
    if nocv:
        print("inspect: no clear view for: " + "; ".join("%s / %s" % x for x in nocv))
    print("inspect: %d building(s), %d issue(s) listed, %d BLOCKING, %.0f s total" % (len(res), sum(i["severity"] != "info" for r in res for i in r["issues"]), len(block), time.time() - t0))
    for b, i in block:
        print("  BLOCKING  %s | %s | %s | at %.1f, %.1f, %.1f | %s" % (b, i["kind"], i["part"], *i["at"], i["detail"]))
    return 2 if block else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
