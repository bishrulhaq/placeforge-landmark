"""pf outline <project> <render name or file> [--photo NAME | --target FILE] [--cols A,B] [--rows A,B]

The landmark's outline against the sky, photo beside render, scored by shape alone. `pf compare` scores pixels, so
a different season, sky or hour drowns the shape error; this one finds the skyline in both pictures (the first row
down each column that is not sky) and compares only that. It is the score to use for every solved photo
(pf camera --photo), not just the target.

--photo NAME   a camera solved with `pf camera --photo` (place.json "cameras"); default: the target photo
--cols A,B     only these photo columns (the landmark's; default: the whole width)
--rows A,B     only skyline points between these photo rows

Writes <render>_outline.jpg (photo skyline red, render skyline cyan, on the blend) and <render>_outline.json, and
prints: the mean and worst gap as a share of the picture height, split into left, middle and right thirds, and the
overlap (IoU) of the two not-sky shapes. Under 1.5 % mean gap is a match; fix the third with the biggest number.
"""
import json, os, sys


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def frame(im):
    """A flat border round a photo (a mount, a keyline, a caption strip): how much to trim (left, top, right, bottom).
    Only a border on both sides counts; rows are trimmed only where they carry the side border's colours, so a clear
    sky is never taken for a frame."""
    import numpy as np
    a = np.asarray(im.convert("RGB"), dtype=np.float32)
    H, W, _ = a.shape

    def flat(v):                                   # one row or column: its colour, and is it (nearly) all that colour
        m = np.median(v, axis=0)
        return m, float((np.abs(v - m).sum(axis=1) < 40.0).mean()) > 0.9

    def side(get, n):
        cols, k = [], 0
        while k < n * 0.2:
            m, ok = flat(get(k))
            if not ok:
                break
            cols.append(m)
            k += 1
        return k, cols

    l, cl = side(lambda k: a[:, k], W)
    r, cr = side(lambda k: a[:, W - 1 - k], W)
    if l < 2 or r < 2:
        return 0, 0, 0, 0
    pal = np.array(cl + cr)

    def rows(get):
        k = 0
        while k < H * 0.2:
            m, ok = flat(get(k)[l:W - r])
            if not ok or np.abs(pal - m).sum(axis=1).min() > 40.0:
                break
            k += 1
        return k

    t, b = rows(lambda k: a[k]), rows(lambda k: a[H - 1 - k])
    return l + 2, t + 2, r + 2, b + 2              # and the soft edge where the border meets the picture


def flood(seed, allowed):
    """Everything in `allowed` joined to `seed` (4-neighbours), by sweeps."""
    import numpy as np
    r = seed & allowed
    H, W = r.shape
    while True:
        n = int(r.sum())
        for y in range(1, H):
            r[y] |= r[y - 1] & allowed[y]
        for y in range(H - 2, -1, -1):
            r[y] |= r[y + 1] & allowed[y]
        for x in range(1, W):
            r[:, x] |= r[:, x - 1] & allowed[:, x]
        for x in range(W - 2, -1, -1):
            r[:, x] |= r[:, x + 1] & allowed[:, x]
        if int(r.sum()) == n:
            return r


def skyline(im):
    """Row of the first solid pixel down each column, and the sky mask. Sky-coloured is smooth and near the sky's own
    colour (tracked down each column as it fades towards the horizon). Solid is whatever is not sky-coloured and
    stands on the bottom or the lower sides of the frame; the rest floats (a cloud, a bird, a plane) and is sky."""
    import numpy as np
    from PIL import ImageFilter
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)).convert("RGB"), dtype=np.float32)
    H, W, _ = a.shape
    wts = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lum = a @ wts
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1]))
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    g = np.maximum(gx, gy)
    top = a[:max(4, H // 40)].reshape(-1, 3)
    med = np.median(top, axis=0)
    spread = max(18.0, float(np.percentile(np.abs(top - med).sum(axis=1), 90)))
    thr = max(9.0, 4.0 * float(np.median(g[:max(4, H // 20)])) + 6.0)
    like = np.zeros((H, W), bool)                  # pass 1: straight down each column, to learn the sky's colour per row
    row = np.ones(W, bool)
    ref = np.tile(med, (W, 1))
    for y in range(H):
        d = np.abs(a[y] - ref).sum(axis=1)
        near = (g[y] < thr) & (d < spread * 2.2 + 30.0)
        like[y] = near                             # sky-coloured and smooth here, whatever is above it
        up = row & near
        ref[up] = ref[up] * 0.9 + a[y][up] * 0.1
        row = row & near
    edge = np.zeros((H, W), bool)
    edge[-1] = True
    edge[H // 2:, 0] = True
    edge[H // 2:, -1] = True
    hard = ~like
    k = max(3, H // 50)                            # joined across a thin sky-coloured band (a glass storey, a dark podium at night)
    pad = np.pad(hard, ((k, k), (1, 1)))
    wide = np.zeros((H, W), bool)
    for dy in range(2 * k + 1):
        for dx in range(3):
            wide |= pad[dy:dy + H, dx:dx + W]
    sky = ~(flood(edge, wide) & hard)              # solid = not sky-coloured and standing on the bottom or lower sides
    line = np.where(sky.all(axis=0), H, np.argmin(sky, axis=0)).astype(np.float32)
    k = max(1, W // 300)                           # a median over a few columns: wires, birds and noise do not count
    pad = np.pad(line, k, mode="edge")
    line = np.median(np.stack([pad[i:i + W] for i in range(2 * k + 1)]), axis=0)
    return line, sky


def main():
    import numpy as np
    from PIL import Image, ImageDraw
    a = sys.argv[1:]
    if len(a) < 2 or a[0].startswith("-"):
        raise SystemExit(__doc__)
    proj = os.path.abspath(a[0])
    P = json.load(open(os.path.join(proj, "place.json")))
    rp = a[1]
    if not os.path.exists(rp):
        c = [os.path.join(proj, d, rp + e) for d in ("renders", "web") for e in (".png", ".jpg", "")]
        c = [f for f in c if os.path.isfile(f)]
        if not c:
            raise SystemExit("outline: no render '%s' in %s/renders or web" % (rp, proj))
        rp = c[0]
    name = opt(a, "--photo")
    tgt = opt(a, "--target")
    if name:
        cam = (P.get("cameras") or {}).get(name)
        if not cam:
            raise SystemExit("outline: no solved camera '%s' (pf camera <project> --photo refs/<file> ...)" % name)
        tgt = cam["photo"]
    tgt = tgt or (P.get("refs") or {}).get("target")
    if not tgt:
        raise SystemExit('outline: no photo. Set "refs": {"target": ...} or pass --target FILE / --photo NAME')
    tgt = tgt if os.path.isabs(tgt) else os.path.join(proj, tgt)
    ref = Image.open(tgt).convert("RGB")
    full_w = ref.width
    if ref.width > 1400:
        ref = ref.resize((1400, int(ref.height * 1400 / ref.width)), Image.LANCZOS)
    ren = Image.open(rp).convert("RGB").resize(ref.size, Image.LANCZOS)
    l, t, r, b = frame(ref)                        # a mounted photo: the render was matched to the whole file, so both lose the same strip
    if l or t or r or b:
        box = (l, t, ref.width - r, ref.height - b)
        ref, ren = ref.crop(box), ren.crop(box)
    W, H = ref.size
    sc = (W + l + r) / full_w
    off = l
    la, sa = skyline(ref)
    lb, sb = skyline(ren)
    c0, c1 = (int(float(v) * sc) - off for v in (opt(a, "--cols") or "0,%d" % full_w).split(","))
    c0, c1 = max(0, c0), min(W, c1)
    use = np.zeros(W, bool)
    use[c0:c1] = True
    use &= (la < H) | (lb < H)                     # columns where at least one picture has something against the sky
    if opt(a, "--rows"):
        r0, r1 = (float(v) * sc - t for v in opt(a, "--rows").split(","))
        use &= (la >= r0) & (la <= r1)
    if not use.any():
        raise SystemExit("outline: no skyline in those columns (is the top of the picture sky?)")
    gap = (lb - la) / H * 100.0                    # + = the render's outline is lower in the frame (shorter) than the photo's
    thirds = {}
    idx = np.nonzero(use)[0]
    for nm, part in zip(("left", "middle", "right"), np.array_split(idx, 3)):
        if len(part):
            thirds[nm] = {"mean_gap_pct": round(float(np.abs(gap[part]).mean()), 2), "signed_pct": round(float(gap[part].mean()), 2)}
    ma, mb = ~sa[:, c0:c1], ~sb[:, c0:c1]
    lim = int(min(H, max(la[use].max(), lb[use].max()) + 1))          # down to the lowest skyline point: below it both are ground
    ma, mb = ma[:lim], mb[:lim]
    iou = float((ma & mb).sum()) / max(1.0, float((ma | mb).sum()))
    res = {"photo": os.path.relpath(tgt, proj), "render": os.path.relpath(rp, proj), "mean_gap_pct": round(float(np.abs(gap[use]).mean()), 2),
           "worst_gap_pct": round(float(np.abs(gap[use]).max()), 2), "signed_pct": round(float(gap[use].mean()), 2), "iou": round(iou, 3),
           "thirds": thirds, "columns": [int((c0 + off) / sc), int((c1 + off) / sc)]}
    pre = os.path.splitext(rp)[0]
    img = Image.blend(ref, ren, 0.5)
    d = ImageDraw.Draw(img)
    for line, col in ((la, (255, 40, 40)), (lb, (0, 230, 255))):
        pts = [(x, float(line[x])) for x in range(c0, c1) if line[x] < H]
        for i in range(len(pts) - 1):
            if pts[i + 1][0] - pts[i][0] == 1:
                d.line((pts[i], pts[i + 1]), fill=col, width=2)
    d.text((8, 6), "photo: red   render: cyan   mean gap %.2f%%   IoU %.2f" % (res["mean_gap_pct"], iou), fill=(255, 255, 0))
    img.save(pre + "_outline.jpg", quality=88)
    json.dump(res, open(pre + "_outline.json", "w"), indent=1)
    print("outline: mean gap %.2f%% of the height, worst %.2f%%, overlap (IoU) %.2f" % (res["mean_gap_pct"], res["worst_gap_pct"], iou))
    for nm, t in thirds.items():
        print("  %-6s %.2f%%  (%s)" % (nm, t["mean_gap_pct"], "render lower / shorter" if t["signed_pct"] > 0.3 else
                                       "render higher / taller" if t["signed_pct"] < -0.3 else "level"))
    print("  " + ("a match: under 1.5%" if res["mean_gap_pct"] < 1.5 else "fix the third with the biggest gap, then rerun"))
    print("wrote", pre + "_outline.jpg")


if __name__ == "__main__":
    main()
