"""pf terrain <project> [--source auto|ign|terrarium] [--step 5] [--far-step 40] [--far 4000]

Ground heights for the place: a fine grid over the full-detail radius and a coarse one out to the far radius, in
metres relative to the ground at the pin (the pin's ground is 0). Writes <project>/map/terrain.json; the engine
lays the ground, streets, water, buildings, trees, lamps and everything that moves on it.

Sources:
  ign        France: IGN RGE ALTI, a bare-earth model at 1 to 5 m (the ground, not roofs or tree tops), through the
             public Geoplateforme altimetry service. Licence Ouverte / Etalab 2.0: credit "IGN".
  terrarium  Anywhere: AWS Terrain Tiles (Terrarium PNG, zoom 15), built from SRTM, GMTED, NED, ETOPO1 and national
             models. Coarser and, in cities, partly a surface model (it can carry roof heights); smoothed here.
             Credit: see https://github.com/tilezen/joerd/blob/master/docs/attribution.md
  auto       ign inside metropolitan France, terrarium elsewhere.
"""
import io, json, math, os, sys, time, urllib.request

UA = {"User-Agent": "placeforge-terrain/1.0"}
IGN = "https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json"
TT = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png"


def opt(args, k, d=None):
    return args[args.index(k) + 1] if k in args and args.index(k) + 1 < len(args) else d


def ll(lat0, lon0):
    ky, kx = 110574.0, 111320.0 * math.cos(math.radians(lat0))
    return lambda x, y: (lat0 + y / ky, lon0 + x / kx)


def ign_heights(pts):
    """[(lat, lon)] -> [metres]; 5,000 points a request, a pause between requests."""
    out = []
    for i in range(0, len(pts), 5000):
        chunk = pts[i:i + 5000]
        body = json.dumps({"lon": "|".join("%.7f" % p[1] for p in chunk), "lat": "|".join("%.7f" % p[0] for p in chunk),
                           "resource": "ign_rge_alti_wld", "zonly": "true"}).encode()
        for attempt in range(4):
            try:
                r = urllib.request.urlopen(urllib.request.Request(IGN, data=body, headers=dict(UA, **{"Content-Type": "application/json"})), timeout=90)
                out += json.load(r)["elevations"]
                break
            except Exception as e:
                if attempt == 3:
                    raise
                print("  ign retry:", e)
                time.sleep(4 * (attempt + 1))
        print("  ign: %d of %d points" % (len(out), len(pts)), flush=True)
        time.sleep(0.6)
    return [None if (z is None or z < -1000) else float(z) for z in out]


class Terrarium:
    def __init__(self, z=15):
        self.z, self.tiles = z, {}

    def tile(self, tx, ty):
        if (tx, ty) not in self.tiles:
            from PIL import Image
            raw = urllib.request.urlopen(urllib.request.Request(TT % (self.z, tx, ty), headers=UA), timeout=60).read()
            self.tiles[(tx, ty)] = Image.open(io.BytesIO(raw)).convert("RGB").load()
        return self.tiles[(tx, ty)]

    def at(self, lat, lon):
        n = 2 ** self.z
        fx = (lon + 180.0) / 360.0 * n * 256 - 0.5
        fy = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n * 256 - 0.5
        x0, y0 = int(math.floor(fx)), int(math.floor(fy))
        ax, ay = fx - x0, fy - y0

        def px(x, y):
            r, g, b = self.tile(x // 256, y // 256)[x % 256, y % 256]
            return r * 256 + g + b / 256.0 - 32768

        return (px(x0, y0) * (1 - ax) + px(x0 + 1, y0) * ax) * (1 - ay) + (px(x0, y0 + 1) * (1 - ax) + px(x0 + 1, y0 + 1) * ax) * ay


def grid(E, step):
    n = int(round(2 * E / step)) + 1
    return -E, -E, step, n, n


def smooth(z, n, k):
    """k passes of a 3x3 box blur on an n x n grid (a surface model's roofs smeared into the ground)."""
    for _ in range(k):
        o = z[:]
        for j in range(n):
            for i in range(n):
                s = c = 0
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        a, b = i + di, j + dj
                        if 0 <= a < n and 0 <= b < n and z[b * n + a] is not None:
                            s += z[b * n + a]
                            c += 1
                o[j * n + i] = s / c if c else None
        z = o
    return z


def fill_gaps(z, n):
    """Holes (no data) take the mean of their neighbours, repeatedly."""
    for _ in range(50):
        miss = [k for k, v in enumerate(z) if v is None]
        if not miss:
            break
        for k in miss:
            i, j = k % n, k // n
            nb = [z[b * n + a] for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < n and 0 <= b < n and z[b * n + a] is not None]
            if nb:
                z[k] = sum(nb) / len(nb)
    return [v if v is not None else 0.0 for v in z]


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        raise SystemExit(__doc__)
    proj = a[0]
    P = json.load(open(os.path.join(proj, "place.json")))
    lat0, lon0, R = float(P["lat"]), float(P["lon"]), float(P.get("radius_m", 800))
    fr = P.get("far_radius_m", "auto")
    FR = max(R, min(8000.0, max(3000.0, 4 * R)) if fr in ("auto", None) else float(fr))
    src = opt(a, "--source", "auto")
    if src == "auto":
        src = "ign" if 41.2 <= lat0 <= 51.2 and -5.3 <= lon0 <= 9.7 else "terrarium"
    step, fstep = float(opt(a, "--step", 5)), float(opt(a, "--far-step", 40))
    F = min(float(opt(a, "--far", 4000)), FR * 1.05)
    to_ll = ll(lat0, lon0)
    tt = Terrarium()
    out = {"source": src, "lat": lat0, "lon": lon0,
           "attribution": "Elevation: IGN RGE ALTI (Licence Ouverte / Etalab 2.0)" if src == "ign" else
           "Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and others)"}
    zs = {}
    for key, E, st in (("fine", R * 1.15, step), ("coarse", F, fstep)):
        x0, y0, st, nx, ny = grid(E, st)
        pts = [to_ll(x0 + i * st, y0 + j * st) for j in range(ny) for i in range(nx)]
        print("%s grid: %d x %d at %.0f m (%d points) from %s" % (key, nx, ny, st, len(pts), src), flush=True)
        if src == "ign":
            z = ign_heights(pts)
            nmiss = sum(v is None for v in z)
            if nmiss:                                    # outside IGN's coverage (sea, border): the tiles fill in
                print("  %d point(s) without IGN data: filled from Terrarium" % nmiss)
                z = [v if v is not None else tt.at(*p) for v, p in zip(z, pts)]
        else:
            z = [tt.at(*p) for p in pts]
            z = smooth(z, nx, 2 if key == "fine" else 1)
        zs[key] = (fill_gaps(z, nx), x0, y0, st, nx, ny)
    # the pin's ground: the fine grid at (0, 0)
    z, x0, y0, st, nx, ny = zs["fine"]
    i, j = (0 - x0) / st, (0 - y0) / st
    pin = z[int(round(j)) * nx + int(round(i))]
    out["pin_m"] = round(pin, 2)
    for key, (z, x0, y0, st, nx, ny) in zs.items():
        out[key] = {"x0": x0, "y0": y0, "step": st, "nx": nx, "ny": ny, "z": [round(v - pin, 2) for v in z]}
    rel = out["fine"]["z"]
    print("ground at the pin: %.2f m above sea; full-detail grid from %.1f to %.1f m relative to it" % (pin, min(rel), max(rel)))
    dst = os.path.join(proj, "map", "terrain.json")
    json.dump(out, open(dst, "w"), separators=(",", ":"))
    print("wrote", dst, "(%.1f MB)" % (os.path.getsize(dst) / 1e6))
    print("credit wherever the result is shown:", out["attribution"])


if __name__ == "__main__":
    main()
