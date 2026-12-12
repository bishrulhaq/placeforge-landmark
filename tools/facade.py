"""pf facade <project> <photo> --quad x1,y1,x2,y2,x3,y3,x4,y4 [--height M] [--width M] [--floors A,B] [--bays A,B]

Count the floors and bays of one facade from a photo, instead of guessing them. --quad is the facade's four corners
in photo pixels: top-left, top-right, bottom-right, bottom-left (read them off the photo in any image viewer). The
tool flattens that quad to a straight-on view, finds the spacing that repeats down it (floors) and across it (bays),
and prints the counts with a confidence. With --height or --width in metres it also gives the storey height and bay
width, which is what a neighbours.py building or a landmark's elevation needs.

--floors A,B / --bays A,B   only accept counts in this range (when the picture's strongest rhythm is something else:
                            double-height glazing, mullions inside a bay)

Writes refs/<photo>_facade.jpg (the flattened facade with the counted grid on it: check it by eye) and
refs/<photo>_facade.json. A confidence under 0.25 means the facade has no clear rhythm in this photo: count by hand
on the flattened picture.
"""
import json, os, sys


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def flatten(im, quad, long_side=720):
    """The quad (tl, tr, br, bl in pixels) as a straight-on rectangle."""
    import numpy as np
    from PIL import Image
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = quad
    d = lambda a, b, c, e: ((a - c) ** 2 + (b - e) ** 2) ** 0.5
    w = (d(x0, y0, x1, y1) + d(x3, y3, x2, y2)) / 2.0
    h = (d(x0, y0, x3, y3) + d(x1, y1, x2, y2)) / 2.0
    s = long_side / max(w, h)
    W, H = max(8, int(round(w * s))), max(8, int(round(h * s)))
    dst = [(0, 0), (W, 0), (W, H), (0, H)]
    A, B = [], []
    for (u, v), (x, y) in zip(dst, quad):          # output pixel (u, v) -> photo pixel (x, y)
        A += [[u, v, 1, 0, 0, 0, -x * u, -x * v], [0, 0, 0, u, v, 1, -y * u, -y * v]]
        B += [x, y]
    co = np.linalg.solve(np.array(A, float), np.array(B, float))
    return im.transform((W, H), Image.PERSPECTIVE, tuple(co), Image.BICUBIC)


def rhythm(sigs, lo=None, hi=None):
    """How many times the signals repeat along their length: (count, confidence 0..1, period in samples). Several
    strips of one facade are scored together, so a line that curves or leans across it still lines up with itself."""
    import numpy as np
    n = len(sigs[0])
    k = max(3, n // 6)
    acs = []
    for sig in sigs:
        pad = np.pad(sig, k, mode="reflect")
        s = sig - np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]    # drop the slow shading
        s = s - s.mean()
        if float(np.abs(s).max()) < 1e-3:
            continue
        ac = np.correlate(s, s, mode="full")[n - 1:]
        acs.append(ac / ac[0] * n / (n - np.arange(n)))    # unbiased: a long lag has fewer samples
    if not acs:
        return 0, 0.0, 0.0
    ac = np.mean(acs, axis=0)
    lmin = max(3, int(n / (hi + 0.5)) if hi else 3)
    lmax = min(n // 2, int(n / (lo - 0.5)) if lo else n // 2)
    peaks = [(float(ac[k]), k) for k in range(max(lmin, 1), lmax) if ac[k] > ac[k - 1] and ac[k] >= ac[k + 1]]
    if not peaks:
        return 0, 0.0, 0.0
    best = max(peaks)[0]
    if best <= 0.05:
        return 0, 0.0, 0.0
    k = min(k for v, k in peaks if v >= 0.7 * best)        # the shortest lag that repeats well: the multiples repeat too
    lo_k, hi_k = max(1, k - 1), min(n - 1, k + 1)          # the peak between samples
    den = ac[lo_k] - 2 * ac[k] + ac[hi_k]
    per = k + (0.5 * (ac[lo_k] - ac[hi_k]) / den if abs(den) > 1e-9 else 0.0)
    return int(round(n / per)), max(0.0, min(1.0, float(ac[k]))), float(per)


def count(flat, floors=None, bays=None):
    import numpy as np
    from PIL import ImageFilter
    g = np.asarray(flat.convert("L").filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32)
    H, W = g.shape
    strips = lambda n, axis: [p.mean(axis=axis) for p in np.array_split(g, min(6, max(1, n // 24)), axis=axis)]
    rows = strips(W, 1)                                    # brightness down the facade: glass, spandrel, glass ... once a floor
    cols = strips(H, 0)                                    # and across it: glass, pier, glass ... once a bay
    return rhythm(rows, *(floors or (None, None))), rhythm(cols, *(bays or (None, None)))


def main():
    from PIL import Image, ImageDraw
    a = sys.argv[1:]
    if len(a) < 2 or a[0].startswith("-") or "--quad" not in a:
        raise SystemExit(__doc__)
    proj = os.path.abspath(a[0])
    ph = a[1] if os.path.isabs(a[1]) or os.path.exists(a[1]) else os.path.join(proj, a[1])
    if not os.path.isfile(ph):
        ph = os.path.join(proj, "refs", os.path.basename(a[1]))
    if not os.path.isfile(ph):
        raise SystemExit("facade: no photo %s" % a[1])
    q = [float(v) for v in opt(a, "--quad").split(",")]
    if len(q) != 8:
        raise SystemExit("facade: --quad needs 8 numbers: top-left, top-right, bottom-right, bottom-left (x,y each)")
    quad = list(zip(q[0::2], q[1::2]))
    rng = lambda k: tuple(int(v) for v in opt(a, k).split(",")) if opt(a, k) else None
    im = Image.open(ph).convert("RGB")
    flat = flatten(im, quad)
    (nf, cf, pf_), (nb, cb, pb) = count(flat, rng("--floors"), rng("--bays"))
    W, H = flat.size
    res = {"photo": os.path.relpath(ph, proj), "quad": q, "floors": nf, "floors_confidence": round(cf, 2), "bays": nb, "bays_confidence": round(cb, 2)}
    hm, wm = opt(a, "--height"), opt(a, "--width")
    if hm and nf:
        res["storey_m"] = round(float(hm) / nf, 2)
    if wm and nb:
        res["bay_m"] = round(float(wm) / nb, 2)
    if hm and not wm:
        res["width_m"] = round(float(hm) * W / H, 1)       # the flattened picture keeps the facade's proportions
    if wm and not hm:
        res["height_m"] = round(float(wm) * H / W, 1)
    d = ImageDraw.Draw(flat)
    if nf:
        for i in range(1, nf):
            d.line((0, i * H / nf, W, i * H / nf), fill=(255, 60, 60), width=1)
    if nb:
        for i in range(1, nb):
            d.line((i * W / nb, 0, i * W / nb, H), fill=(0, 220, 255), width=1)
    pre = os.path.join(proj, "refs", os.path.splitext(os.path.basename(ph))[0] + "_facade")
    os.makedirs(os.path.dirname(pre), exist_ok=True)
    flat.save(pre + ".jpg", quality=90)
    json.dump(res, open(pre + ".json", "w"), indent=1)
    say = lambda n, c, what: ("%d %s (confidence %.2f%s)" % (n, what, c, ", weak: count by hand" if c < 0.25 else "")) if n else "no clear %s" % what
    print("facade: %s, %s" % (say(nf, cf, "floors"), say(nb, cb, "bays")))
    for k, t in (("storey_m", "storey height %.2f m"), ("bay_m", "bay width %.2f m"), ("width_m", "facade width about %.1f m"), ("height_m", "facade height about %.1f m")):
        if k in res:
            print("  " + t % res[k])
    if nf:
        print('  for neighbours.py or place.json: {"levels": %d%s}' % (nf, (', "height": %s' % hm) if hm else ""))
    print("wrote", pre + ".jpg  (red: floors, cyan: bays; check them against the picture)")


if __name__ == "__main__":
    main()
