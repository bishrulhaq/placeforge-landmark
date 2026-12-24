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
import array, base64, gzip, html, io, json, os, sys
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


def pack(meta, gz):
    """A smaller download, byte for byte the same scene: the hand-built meshes are triangle soups in which most corners repeat, so each
    distinct corner (position + normal, 24 bytes) is stored once, with a list of indices; bytes of the same rank are put together,
    which gzip likes. The page puts the soup back (unpack() in template.html). Returns (meta, gzip bytes), unchanged if it does not pay."""
    M = json.loads(meta)
    spans = sorted((g["off"], g["n"] * 24) for o in M.get("meshes", []) for g in o["groups"])
    if sum(n for _, n in spans) < 2e6:
        return meta, gz
    raw = gzip.decompress(gz)
    seen, idx, rest, at = {}, array.array("i"), [], 0
    add, get = idx.append, seen.setdefault
    for off, n in spans:
        if off < at or off + n > len(raw):
            return meta, gz                                  # overlapping ranges: leave the data as it is
        rest.append(raw[at:off])
        for i in range(off, off + n, 24):
            add(get(raw[i:i + 24], len(seen)))
        at = off + n
    rest.append(raw[at:])
    verts = b"".join(seen)
    steps = array.array("i", idx)
    for i in range(len(idx) - 1, 0, -1):
        steps[i] -= idx[i - 1]
    if sys.byteorder == "big":
        steps.byteswap()
    st = steps.tobytes()
    body = b"".join([verts[k::24] for k in range(24)] + [st[k::4] for k in range(4)] + rest)
    out = gzip.compress(body, 6, mtime=0)
    if len(out) > 0.95 * len(gz):
        return meta, gz
    M["pack"] = {"total": len(raw), "nv": len(seen), "ni": len(idx), "spans": spans}
    return json.dumps(M, separators=(",", ":")), out


def mesh_draws(M, raw):
    """Draw calls the hand-built meshes take, by the page's own joining rule (buildMeshes in template.html)."""
    keys, alone = set(), 0
    for o in M.get("meshes", []):
        for g in o["groups"]:
            mat = g["mat"]
            if g["n"] >= 6000 or mat.get("kind") == "water" or mat.get("alpha", 1) < 0.99 or o["name"] == "ground":
                alone += 1
                continue
            a = array.array("f", raw[g["off"]:g["off"] + g["n"] * 24])
            xs, ys = a[0::6], a[1::6]
            if max(xs) - min(xs) > 600 or max(ys) - min(ys) > 600:
                alone += 1
                continue
            flat = o["name"] in ("roads", "rails", "areas", "sea", "islands", "shore")
            keys.add((json.dumps(mat, sort_keys=True), "uv" in g, flat, int((min(xs) + max(xs)) // 1000), int((min(ys) + max(ys)) // 1000)))
    return alone + len(keys)


# what a page may hold before it stops being quick on an ordinary laptop (references/performance.md says where each comes from)
BUDGET = {"page MB": (30, "fewer or simpler hand-built meshes; a smaller bake"),
          "mesh triangles (thousand)": (1000, "coarser far meshes, fewer segments on round things"),
          "trees (thousand)": (100, "raise the far-tree thinning, or lower web.tree_full_r"),
          "full trees (thousand)": (30, "lower web.tree_full_r in place.json"),
          "mesh draw calls": (500, "use fewer materials in hand-built models, and share them between buildings"),
          "texture memory MB": (450, "pf bake with a lower res")}


def budget(meta, gz, size_mb):
    """One line per export: the page's numbers against their limits, a warning with a hint where one is over. Never a failure."""
    M = json.loads(meta)
    groups = [g for o in M.get("meshes", []) for g in o["groups"]]
    bake = M.get("bake") or {}
    tris = sum(g["n"] for g in groups) / 3 + sum(g["nt"] for o in bake.get("meshes", []) for g in o["groups"])
    chunks = M.get("chunks", {})
    trees = chunks.get("trees", {}).get("n", 0)
    full = 0
    raw = gzip.decompress(gz)
    if trees:
        c = chunks["trees"]
        t = array.array("f", raw[c["off"]:c["off"] + c["n"] * 20])
        r = M.get("tree_full_r") or M.get("radius", 0) * 1.05
        full = sum(1 for i in range(0, len(t), 5) if t[i] * t[i] + t[i + 1] * t[i + 1] <= r * r)
    tex = 2048 ** 2 * 4 + 4096 ** 2 * 8                      # the ground mask and the sun's shadow map
    if bake.get("ground"):
        tex += 3 * bake["ground"]["n"] ** 2 * 4 * 4 / 3
    got = {"page MB": size_mb, "mesh triangles (thousand)": tris / 1e3, "trees (thousand)": trees / 1e3, "full trees (thousand)": full / 1e3,
           "mesh draw calls": mesh_draws(M, raw), "texture memory MB": tex / 1e6}
    over = [k for k, v in got.items() if v > BUDGET[k][0]]
    print("check budget: " + ", ".join("%s %.0f/%d" % (k, v, BUDGET[k][0]) for k, v in got.items()) + ("" if over else "  ok"))
    for k in over:
        print("check budget: WARNING %s is %.0f, over %d. To cut: %s." % (k, got[k], BUDGET[k][0], BUDGET[k][1]))


def main():
    proj = os.path.abspath(sys.argv[1])
    data = os.path.join(proj, "web", "data")
    meta = open(os.path.join(data, "scene.json")).read()
    M = json.loads(meta)
    if M.get("relief"):                                    # pf relief: {colour, normal: project files, half, warp, from, to}
        for k in ("colour", "normal"):
            raw = open(os.path.join(proj, M["relief"][k]), "rb").read()
            M["relief"][k] = "data:image/jpeg;base64," + base64.b64encode(raw).decode()
        meta = json.dumps(M, separators=(",", ":"))
    gz = open(os.path.join(data, "scene.bin.gz"), "rb").read()
    packed_meta, packed = pack(meta, gz)
    b64 = base64.b64encode(packed).decode()
    t = open(os.path.join(HERE, "template.html")).read()
    title = html.escape(json.loads(meta)["name"] + " 3D")
    packed_meta = packed_meta.replace("<", "\\u003c")          # a "</script>" in a text of place.json must not end the page's script
    out = t.replace("%%TITLE%%", title).replace("%%META%%", packed_meta).replace("%%DATA%%", b64)
    size = len(out) / 1e6
    out = out.replace("%%LOADER%%", loader(proj, json.loads(meta), size))
    dst = os.path.join(proj, "web", "index.html")
    open(dst, "w").write(out)
    print("viewer: %s (%.1f MB)" % (dst, len(out) / 1e6))
    budget(meta, gz, len(out) / 1e6)


if __name__ == "__main__":
    main()
