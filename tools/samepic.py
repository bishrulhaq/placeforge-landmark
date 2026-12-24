"""Is it still the same picture? Frozen views of one or more pages, and the difference between two sets.

    samepic.py shoot OUT_DIR [name=]PAGE.html ... [--looks photo,diorama,watercolour] [--conds day,night,winter] [--views hero,wide,close]
    samepic.py diff DIR_A DIR_B OUT_DIR

shoot: every page x look x condition x view at 1600x1000 with the clock held (#freeze=12) and the frame-rate governor off.
diff: per picture the mean difference (0..255) and the share of pixels off by more than 16 and 48, worst first, and a
side-by-side sheet (A, B, difference x4) of each in OUT_DIR. A page shot twice gives the noise floor.
"""
import argparse, base64, os, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench

WAIT = "new Promise(r => { let n = 0; const f = () => ++n < %d ? requestAnimationFrame(f) : r(1); requestAnimationFrame(f); })"


def shoot(a):
    os.makedirs(a.out, exist_ok=True)
    cache = os.path.join(bench.tempfile.gettempdir(), "pf-bench-cache")
    for spec in a.pages:
        name, eq, path = spec.partition("=")
        if not eq:
            name, path = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(spec)))), spec
        path = os.path.abspath(path)
        views = bench.views_of(path, a.views)
        ch = bench.Chrome(1600, 1000, cache)
        try:
            ch.call("Runtime.enable"); ch.call("Page.enable")
            ch.call("Emulation.setDeviceMetricsOverride", width=1600, height=1000, deviceScaleFactor=1, mobile=False)
            for look in a.looks.split(","):
                for cond in a.conds.split(","):
                    season = "winter" if cond == "winter" else "summer"
                    url = "file://%s#style=%s&season=%s&freeze=12&q=high&sound=0&weather=fair" % (urllib.parse.quote(path), look, season)
                    ch.call("Page.navigate", url="about:blank"); ch.call("Page.navigate", url=url)
                    t0 = time.time()
                    while time.time() - t0 < 90:
                        time.sleep(.2)
                        try:
                            if ch.ev("window.__ready === true && location.protocol === 'file:'"):
                                break
                        except RuntimeError:
                            pass
                    ch.ev("for (const e of document.body.children) if (e.tagName !== 'CANVAS' && e.tagName !== 'SCRIPT') e.style.display = 'none'; 1")
                    if cond == "night":
                        ch.ev("window.__dbg.setSun(-8); 1")
                    for v in views:
                        ch.ev("window.__dbg.setView('%s'); 1" % v)
                        ch.ev(WAIT % 45, True)
                        png = base64.b64decode(ch.call("Page.captureScreenshot", format="png")["data"])
                        open(os.path.join(a.out, "%s__%s__%s__%s.png" % (name, look, cond, v)), "wb").write(png)
            print(name, "shot", len(views), "views;", len(ch.errors), "page errors")
        finally:
            ch.close()


def diff(a):
    from PIL import Image, ImageChops, ImageDraw
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for f in sorted(os.listdir(a.a)):
        if not f.endswith(".png") or f.startswith(".") or not os.path.exists(os.path.join(a.b, f)):
            continue
        x, y = Image.open(os.path.join(a.a, f)).convert("RGB"), Image.open(os.path.join(a.b, f)).convert("RGB")
        d = ImageChops.difference(x, y)
        r, g, b = d.split()
        m = ImageChops.lighter(ImageChops.lighter(r, g), b)
        h = m.histogram()
        n = float(sum(h))
        rows.append((sum(i * c for i, c in enumerate(h)) / n, 100 * sum(h[17:]) / n, 100 * sum(h[49:]) / n, f))
        W, H = x.width // 2, x.height // 2
        s = Image.new("RGB", (W * 3, H))
        s.paste(x.resize((W, H)), (0, 0)); s.paste(y.resize((W, H)), (W, 0)); s.paste(d.point(lambda v: min(255, v * 4)).resize((W, H)), (2 * W, 0))
        ImageDraw.Draw(s).text((8, 8), f[:-4] + "   A | B | difference x4", fill=(255, 255, 0))
        s.save(os.path.join(a.out, f[:-4] + ".jpg"), quality=88)
    print("%-52s %6s %8s %8s" % ("picture", "mean", ">16 %", ">48 %"))
    for mean, p16, p48, f in sorted(rows, key=lambda r: -r[1]):
        print("%-52s %6.2f %8.2f %8.2f" % (f[:-4], mean, p16, p48))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shoot"); s.add_argument("out"); s.add_argument("pages", nargs="+")
    s.add_argument("--looks", default="photo,diorama,watercolour"); s.add_argument("--conds", default="day,night,winter"); s.add_argument("--views", default="hero,wide,close")
    d = sub.add_parser("diff"); d.add_argument("a"); d.add_argument("b"); d.add_argument("out")
    a = ap.parse_args()
    shoot(a) if a.cmd == "shoot" else diff(a)
