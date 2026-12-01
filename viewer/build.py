"""Inline the exported scene (web/data/scene.json + scene.bin.gz) into viewer/template.html -> <project>/web/index.html.
One self-contained file: opens by double-click, can be hosted anywhere (three.js comes from the jsDelivr CDN).

    python3 build.py <project dir>

The loading card (shown while the page parses and builds the city, faded after the first frames) comes from
place.json "web.loader", all optional:
    {"place": "Dubai, United Arab Emirates",           the line beside the flag
     "flag": "web/flag.png",                            a small flag image (project-relative)
     "thumb": "renders/final_hero.png",                 a picture of the landmark, cropped to 3:4 round "thumb_x" (0..1)
     "thumb_x": 0.5,
     "kicker": "REBUILT IN 3D",
     "status": "Building Dubai... streets, lake, 3D city."}   the size of the page is appended
Without it the card shows the name, height and coordinates only.
"""
import base64, html, io, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))


def data_url(path, kind, max_w=None, crop_x=None):
    """A small embedded image. With PIL: optional 3:4 crop round crop_x and a resize; without it: the file as is."""
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        if crop_x is not None:
            w = int(im.height * 3 / 4)
            x0 = max(0, min(im.width - w, int(im.width * crop_x - w / 2)))
            im = im.crop((x0, 0, x0 + w, im.height))
        if max_w and im.width > max_w:
            im = im.resize((max_w, round(im.height * max_w / im.width)))
        buf = io.BytesIO()
        if kind == "png":
            im.save(buf, "PNG", optimize=True)
        else:
            im.save(buf, "JPEG", quality=80, optimize=True)        # saved fresh: no metadata travels with it
        raw = buf.getvalue()
    except ImportError:
        raw = open(path, "rb").read()
    return "data:image/%s;base64,%s" % ("png" if kind == "png" else "jpeg", base64.b64encode(raw).decode())


def loader(proj, meta, size_mb):
    P = json.load(open(os.path.join(proj, "place.json")))
    L = (P.get("web") or {}).get("loader") or {}
    e = html.escape
    lat, lon = float(P.get("lat", 0)), float(P.get("lon", 0))
    h = (P.get("landmark") or {}).get("height_m")
    facts = " · ".join(x for x in (("%s m" % (("%g" % float(h)))) if h else "",
                                        "%.4f° %s, %.4f° %s" % (abs(lat), "N" if lat >= 0 else "S", abs(lon), "E" if lon >= 0 else "W")) if x)
    thumb = flag = ""
    tp = L.get("thumb") and os.path.join(proj, L["thumb"])
    if tp and os.path.exists(tp):
        thumb = data_url(tp, "jpeg", 600, float(L.get("thumb_x", 0.5)))
    fp = L.get("flag") and os.path.join(proj, L["flag"])
    if fp and os.path.exists(fp):
        flag = data_url(fp, "png", 96)
    name = meta.get("name", "")
    status = L.get("status") or "Building the city: streets, buildings, water."
    out = ['<div id="load"%s><div class="lc">' % (' style="--ldbg: url(%s)"' % thumb if thumb else "")]
    if thumb:
        out.append('  <img class="lt" alt="%s, rendered in 3D" src="%s">' % (e(name), thumb))
    out.append("  <div>")
    out.append('    <div class="lk">%s</div>' % e(L.get("kicker", "REBUILT IN 3D")))
    out.append("    <h2>%s</h2>" % e(name))
    if L.get("place"):
        out.append('    <div class="lp">%s%s</div>' % ('<img alt="Flag" src="%s">' % flag if flag else "", e(L["place"])))
    out.append('    <div class="lm">%s</div>' % e(facts))
    out.append('    <div class="lb"><i></i></div>')
    out.append('    <div class="ls">%s About %d MB.</div>' % (e(status), round(size_mb)))
    out.append("  </div>")
    out.append("</div></div>")
    return "\n".join(out)


def main():
    proj = os.path.abspath(sys.argv[1])
    data = os.path.join(proj, "web", "data")
    meta = open(os.path.join(data, "scene.json")).read()
    b64 = base64.b64encode(open(os.path.join(data, "scene.bin.gz"), "rb").read()).decode()
    t = open(os.path.join(HERE, "template.html")).read()
    title = json.loads(meta)["name"] + " 3D"
    out = t.replace("%%TITLE%%", title).replace("%%META%%", meta).replace("%%DATA%%", b64)
    size = len(out) / 1e6
    out = out.replace("%%LOADER%%", loader(proj, json.loads(meta), size))
    dst = os.path.join(proj, "web", "index.html")
    open(dst, "w").write(out)
    print("viewer: %s (%.1f MB)" % (dst, len(out) / 1e6))


if __name__ == "__main__":
    main()
