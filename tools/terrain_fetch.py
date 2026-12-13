"""pf terrain <project> [--source auto|ign|gsi|3dep|terrarium] [--step 5] [--far-step 40] [--far 4000]

Ground heights for the place: a fine grid over the full-detail radius and a coarse one out to the far radius, in
metres relative to the ground at the pin (the pin's ground is 0). Writes <project>/map/terrain.json; the engine
lays the ground, streets, water, buildings, trees, lamps and everything that moves on it.

Sources:
  ign        France: IGN RGE ALTI, a bare-earth model at 1 to 5 m (the ground, not roofs or tree tops), through the
             public Geoplateforme altimetry service. Licence Ouverte / Etalab 2.0: credit "IGN".
  gsi        Japan: the Geospatial Information Authority's 5 m elevation tiles (DEM5A, B, C: airborne laser and
             photogrammetry, bare earth), with the 10 m model where there is no 5 m survey. Credit "GSI Japan"
             (https://maps.gsi.go.jp/development/ichiran.html).
  3dep       United States: USGS 3D Elevation Program, bare earth at 1 to 10 m, through the National Map image
             service (slow and sometimes busy: it retries). Public domain; credit "USGS 3DEP".
  terrarium  Anywhere: AWS Terrain Tiles (Terrarium PNG, zoom 15), built from SRTM, GMTED, NED, ETOPO1 and national
             models. Coarser and, in cities, partly a surface model (it can carry roof heights); smoothed here.
             Credit: see https://github.com/tilezen/joerd/blob/master/docs/attribution.md
  auto       ign inside metropolitan France, gsi in Japan, 3dep in the contiguous United States, terrarium elsewhere.
             Points a national source does not cover are filled from terrarium.
"""
import io, json, math, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "placeforge-terrain/1.0"}
IGN = "https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json"
TT = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png"
# Elevation tiles never change between runs: they are kept on disk and a second pf terrain (or another project
# nearby) reads them from there. PF_TILE_CACHE moves the folder; deleting it is always safe.
CACHE = os.environ.get("PF_TILE_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "placeforge", "tiles")
NONE = b"none"                                    # the server has no tile here (GSI outside a survey): remembered too


def cached(url, rel, tries=3):
    """The tile's bytes from the disk cache, else downloaded (a few tries) and kept. None when the server has none."""
    path = os.path.join(CACHE, rel)
    if os.path.exists(path):
        raw = open(path, "rb").read()
        return None if raw == NONE else raw
    raw = None
    for k in range(tries):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raw = NONE
                break
            if k == tries - 1:
                raise
        except Exception:
            if k == tries - 1:
                raise
        time.sleep(1 + 2 * k)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part%d" % os.getpid()
    open(tmp, "wb").write(raw)
    os.replace(tmp, path)                         # never a half-written tile in the cache
    return None if raw == NONE else raw


def tiles_for(pts, z):
    """Every z/x/y tile a bilinear sample at these (lat, lon) points reads (its 2 x 2 pixels can straddle a tile edge)."""
    n, need = 2 ** z, set()
    for lat, lon in pts:
        fx = (lon + 180.0) / 360.0 * n * 256 - 0.5
        fy = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n * 256 - 0.5
        x0, y0 = int(math.floor(fx)), int(math.floor(fy))
        for x in (x0, x0 + 1):
            for y in (y0, y0 + 1):
                need.add((x // 256, y // 256))
    return sorted(need)


def prefetch(jobs, workers):
    """Download [(url, rel)] side by side into the cache before the points are sampled one by one."""
    todo = [j for j in jobs if not os.path.exists(os.path.join(CACHE, j[1]))]
    if todo:
        print("  fetching %d tile(s), %d at a time (%d already cached)" % (len(todo), workers, len(jobs) - len(todo)), flush=True)
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(lambda j: cached(*j), todo))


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

    def job(self, tx, ty):
        return TT % (self.z, tx, ty), "terrarium/%d/%d/%d.png" % (self.z, tx, ty)

    def prefetch(self, pts):
        prefetch([self.job(*t) for t in tiles_for(pts, self.z)], 8)

    def tile(self, tx, ty):
        if (tx, ty) not in self.tiles:
            from PIL import Image
            raw = cached(*self.job(tx, ty))
            if raw is None:
                raise RuntimeError("terrarium: no tile %d/%d/%d" % (self.z, tx, ty))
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


GSI_T = "https://cyberjapandata.gsi.go.jp/xyz/%s/%d/%d/%d.png"
DEP = ("https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=%.7f,%.7f,%.7f,%.7f"
       "&bboxSR=4326&imageSR=4326&size=%d,%d&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image")


class GSI:
    """Japan's elevation tiles. Pixel = (R * 65536 + G * 256 + B) * 0.01 m; 2^23 is "no data", above it negative."""
    LAYERS = (("dem5a_png", 15), ("dem5b_png", 15), ("dem5c_png", 15), ("dem_png", 14))

    def __init__(self):
        self.tiles, self.used = {}, {}

    def prefetch(self, pts):
        layer, z = self.LAYERS[0]                     # the 5 m laser survey covers most places; the other layers load as needed
        prefetch([(GSI_T % (layer, z, tx, ty), "gsi/%s/%d/%d/%d.png" % (layer, z, tx, ty)) for tx, ty in tiles_for(pts, z)], 4)

    def tile(self, layer, z, tx, ty):
        k = (layer, tx, ty)
        if k not in self.tiles:
            from PIL import Image
            try:
                raw = cached(GSI_T % (layer, z, tx, ty), "gsi/%s/%d/%d/%d.png" % (layer, z, tx, ty))
                self.tiles[k] = None if raw is None else Image.open(io.BytesIO(raw)).convert("RGB").load()
            except Exception:
                self.tiles[k] = None                  # no survey here in this layer
        return self.tiles[k]

    def at(self, lat, lon):
        for layer, z in self.LAYERS:
            n = 2 ** z
            fx = (lon + 180.0) / 360.0 * n * 256 - 0.5
            fy = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n * 256 - 0.5
            x0, y0 = int(math.floor(fx)), int(math.floor(fy))
            ax, ay = fx - x0, fy - y0
            v = []
            for x, y in ((x0, y0), (x0 + 1, y0), (x0, y0 + 1), (x0 + 1, y0 + 1)):
                t = self.tile(layer, z, x // 256, y // 256)
                if t is None:
                    break
                r, g, b = t[x % 256, y % 256]
                c = r * 65536 + g * 256 + b
                if c == 2 ** 23:
                    break
                v.append((c if c < 2 ** 23 else c - 2 ** 24) * 0.01)
            if len(v) == 4:
                self.used[layer] = self.used.get(layer, 0) + 1
                return (v[0] * (1 - ax) + v[1] * ax) * (1 - ay) + (v[2] * (1 - ax) + v[3] * ax) * ay
        return None


def dep_heights(to_ll, x0, y0, st, nx, ny):
    """USGS 3DEP: one float raster whose pixel centres are the grid points (in blocks of at most 1000 x 1000)."""
    from PIL import Image
    z = [None] * (nx * ny)
    B = 1000
    for j0 in range(0, ny, B):
        for i0 in range(0, nx, B):
            w, h = min(B, nx - i0), min(B, ny - j0)
            s, wst = to_ll(x0 + (i0 - 0.5) * st, y0 + (j0 - 0.5) * st)
            n, est = to_ll(x0 + (i0 + w - 0.5) * st, y0 + (j0 + h - 0.5) * st)
            raw = None
            for k in range(6):
                try:
                    raw = urllib.request.urlopen(urllib.request.Request(DEP % (wst, s, est, n, w, h), headers=UA), timeout=180).read()
                    if raw[:2] in (b"II", b"MM"):
                        break
                    raw = None
                except Exception as e:
                    print("  3DEP busy (%s), retry %d" % (str(e)[:40], k + 1), flush=True)
                time.sleep(3 + 4 * k)
            if raw is None:
                print("  3DEP gave no raster for a block: filled from Terrarium")
                continue
            px = Image.open(io.BytesIO(raw)).load()
            for j in range(h):
                for i in range(w):
                    v = px[i, h - 1 - j]              # the image's top row is north
                    if v == v and -500.0 < v < 9000.0:
                        z[(j0 + j) * nx + i0 + i] = float(v)
    return z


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
        src = "ign" if 41.2 <= lat0 <= 51.2 and -5.3 <= lon0 <= 9.7 else \
              "gsi" if 24.0 <= lat0 <= 46.0 and 122.5 <= lon0 <= 146.0 else \
              "3dep" if 24.5 <= lat0 <= 49.4 and -124.8 <= lon0 <= -66.9 else "terrarium"
    step, fstep = float(opt(a, "--step", 5)), float(opt(a, "--far-step", 40))
    F = min(float(opt(a, "--far", 4000)), FR * 1.05)
    to_ll = ll(lat0, lon0)
    tt = Terrarium()
    gsi = GSI()
    TILES = "Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and others)"
    if src not in ("ign", "gsi", "3dep", "terrarium"):
        raise SystemExit("terrain: unknown source %r (auto, ign, gsi, 3dep, terrarium)" % src)
    out = {"source": src, "lat": lat0, "lon": lon0,
           "attribution": {"ign": "Elevation: IGN RGE ALTI (Licence Ouverte / Etalab 2.0)", "gsi": "Elevation: GSI Japan (elevation tiles)",
                           "3dep": "Elevation: USGS 3D Elevation Program"}.get(src, TILES)}
    filled = 0
    zs = {}
    for key, E, st in (("fine", R * 1.15, step), ("coarse", F, fstep)):
        x0, y0, st, nx, ny = grid(E, st)
        pts = [to_ll(x0 + i * st, y0 + j * st) for j in range(ny) for i in range(nx)]
        print("%s grid: %d x %d at %.0f m (%d points) from %s" % (key, nx, ny, st, len(pts), src), flush=True)
        if src == "gsi":
            gsi.prefetch(pts)
        if src in ("ign", "gsi", "3dep"):
            z = ign_heights(pts) if src == "ign" else [gsi.at(*p) for p in pts] if src == "gsi" else dep_heights(to_ll, x0, y0, st, nx, ny)
            nmiss = sum(v is None for v in z)
            if nmiss:                                    # outside the national model (sea, border, no survey): the tiles fill in
                print("  %d point(s) without %s data: filled from Terrarium" % (nmiss, src))
                filled += nmiss
                tt.prefetch([p for v, p in zip(z, pts) if v is None])
                z = [v if v is not None else tt.at(*p) for v, p in zip(z, pts)]
        else:
            tt.prefetch(pts)
            z = [tt.at(*p) for p in pts]
            z = smooth(z, nx, 2 if key == "fine" else 1)
        zs[key] = (fill_gaps(z, nx), x0, y0, st, nx, ny)
    if filled and src != "terrarium":
        out["attribution"] += " and " + TILES.split(": ", 1)[1]
    if src == "gsi" and gsi.used:
        print("  GSI layers used:", ", ".join("%s %d" % kv for kv in sorted(gsi.used.items())))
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
