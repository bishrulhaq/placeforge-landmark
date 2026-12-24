"""The real country beyond the detailed ground: hills and mountains out to about 28 km, for the film and the page.

    pf relief P        ->  P/map/relief.npz            a triangle net from the terrain grid's border outwards
                           P/map/relief_colour.jpg     what grows or stands there, seen from above
                           P/map/relief_normal.jpg     slope directions (red east, green north) and the light a valley loses (blue)

Heights:    AWS Terrain Tiles (the net 52 m, the slopes in the texture 26 m), joined to map/terrain.json at its border.
Land cover: ESA WorldCover 2021, CC BY 4.0 (10 m satellite classes, read at 20 m), corrected by height and slope, because the
            satellite calls a limestone face with a few tufts on it grass.
The net keeps its error under a constant angle seen from the pin: a true skyline, and a plain that costs nothing. The textures
are finer in the middle: u = 0.5 + 0.5 a (1 + k) / (1 + k |a|), a = x / half. The page drapes them over the engine's ground past
the planted trees and over the net, so no seam shows (engine/pf_relief.py, viewer/template.html).

place.json "relief" (all optional): reach_m 28000, tree_line_m and snow_line_m (metres above sea level, guessed from the
latitude), from_m / to_m (where the ground hands over to the texture), palette {wood, meadow, alp, rock, scree, field, town,
bare, water: [dark, light] linear RGB}. false switches it off.
For inland places. On a coast the sea would need clipping: not done yet."""
import json, math, os, struct, sys, urllib.error, urllib.request, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain_fetch as tf

WARP, TEX, WIDTH = 1.5, 2048, 18000
WC = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_%s_Map.tif"
PALETTE = {"wood": [[.017, .043, .019], [.044, .092, .027]], "meadow": [[.090, .165, .043], [.125, .195, .058]],
           "alp": [[.105, .142, .050], [.150, .168, .072]], "shrub": [[.046, .072, .030], [.085, .105, .048]],
           "rock": [[.200, .200, .192], [.470, .462, .438]], "scree": [[.365, .353, .321], [.495, .477, .435]],
           "ledge": [[.150, .160, .095], [.230, .235, .165]], "field": [[.150, .165, .070], [.205, .205, .095]],
           "town": [[.180, .150, .120], [.300, .235, .195]], "bare": [[.300, .255, .185], [.430, .375, .285]],
           "water": [[.030, .100, .110], [.030, .100, .110]], "snow": [[.780, .815, .870], [.780, .815, .870]]}


class Place:
    def __init__(self, proj):
        self.dir = proj
        P = json.load(open(os.path.join(proj, "place.json")))
        self.cfg = P.get("relief") or {}
        T = json.load(open(os.path.join(proj, "map", "terrain.json")))
        self.lat, self.lon, self.pin, g = T["lat"], T["lon"], T["pin_m"], T["coarse"]
        self.x0, self.y0, self.st, self.nx = g["x0"], g["y0"], float(g["step"]), g["nx"]
        self.ny = g.get("ny") or len(g["z"]) // g["nx"]
        self.C = np.array(g["z"], np.float64).reshape(self.ny, self.nx)
        self.kx, self.ky = 111320.0 * math.cos(math.radians(self.lat)), 110574.0
        self.edge = max(-self.x0, -self.y0)
        self.rout = float(self.cfg.get("reach_m", 28000.0))
        n = int(math.ceil((self.rout + 500 - self.edge) / self.st))
        self.bx0, self.by0 = self.x0 - n * self.st, self.y0 - n * self.st           # the big raster's corner, on the grid's own lines
        self.half = -min(self.bx0, self.by0)
        self.pad = n
        a = abs(self.lat)
        self.tree = float(self.cfg.get("tree_line_m") or np.interp(a, [0, 20, 30, 40, 47.5, 55, 62, 70], [3900, 3800, 3500, 2800, 1800, 900, 600, 200]))
        self.snow = float(self.cfg.get("snow_line_m") or np.interp(a, [0, 25, 35, 47.5, 60, 70], [5000, 5400, 4000, 2330, 1300, 700]))


def heights(P, x, y, z):
    """Metres above the pin at local points, bilinear from the terrarium tiles."""
    import io
    from PIL import Image
    lat, lon = P.lat + y / P.ky, P.lon + x / P.kx
    n = 2 ** z
    fx = (lon + 180.0) / 360.0 * n * 256 - 0.5
    r = np.radians(lat)
    fy = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / math.pi) / 2 * n * 256 - 0.5
    tx0, tx1, ty0, ty1 = int(fx.min() // 256), int((fx.max() + 1) // 256), int(fy.min() // 256), int((fy.max() + 1) // 256)
    at = [(a, b) for a in range(tx0, tx1 + 1) for b in range(ty0, ty1 + 1)]
    jobs = [(tf.TT % (z, a, b), "terrarium/%d/%d/%d.png" % (z, a, b)) for a, b in at]
    tf.prefetch(jobs, 8)
    M = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    for (u, rel), (a, b) in zip(jobs, at):
        p = np.asarray(Image.open(io.BytesIO(tf.cached(u, rel))).convert("RGB"), np.float32)
        M[(b - ty0) * 256:(b - ty0 + 1) * 256, (a - tx0) * 256:(a - tx0 + 1) * 256] = p[:, :, 0] * 256 + p[:, :, 1] + p[:, :, 2] / 256 - 32768
    fx, fy = fx - tx0 * 256, fy - ty0 * 256
    i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
    u, v = fx - i, fy - j
    return (1 - v) * ((1 - u) * M[j, i] + u * M[j, i + 1]) + v * ((1 - u) * M[j + 1, i] + u * M[j + 1, i + 1]) - P.pin


def cover(P, x, y):
    """WorldCover class at local points. The 3 x 3 degree tiles are cloud-optimised GeoTIFFs: only the blocks this place needs are
    read, by byte ranges (deflate, 1024 px blocks). No tile means open sea: class 80, water."""
    lat, lon = P.lat + y / P.ky, P.lon + x / P.kx
    out = np.full(len(x), 80, np.uint8)
    tla, tlo = (np.floor(lat / 3) * 3).astype(int), (np.floor(lon / 3) * 3).astype(int)
    for la, lo in sorted(set(zip(tla.tolist(), tlo.tolist()))):
        name = "%s%02d%s%03d" % ("N" if la >= 0 else "S", abs(la), "E" if lo >= 0 else "W", abs(lo))
        sel = (tla == la) & (tlo == lo)

        def part(a, b, rel):
            p = os.path.join(tf.CACHE, "worldcover", rel)
            if not os.path.exists(p):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with urllib.request.urlopen(urllib.request.Request(WC % name, headers=dict(tf.UA, Range="bytes=%d-%d" % (a, b - 1))), timeout=90) as r:
                    if r.status != 206:
                        raise SystemExit("relief: the land cover server did not answer a range request (status %d): try again later" % r.status)
                    raw = r.read(b - a + 1)
                open(p + ".part", "wb").write(raw)
                os.replace(p + ".part", p)
            return open(p, "rb").read()
        try:
            d = part(0, 65536, name + "_head.bin")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                continue
            raise
        off, tab = struct.unpack("<I", d[4:8])[0], None
        while off:
            n = struct.unpack("<H", d[off:off + 2])[0]
            t = {}
            for i in range(n):
                tag, typ, cnt = struct.unpack("<HHI", d[off + 2 + i * 12:off + 10 + i * 12])
                v = d[off + 10 + i * 12:off + 14 + i * 12]
                t[tag] = (cnt, struct.unpack("<H", v[:2])[0] if typ == 3 and cnt == 1 else struct.unpack("<I", v)[0])
            if t[256][1] == WIDTH:
                tab = t
                break
            off = struct.unpack("<I", d[off + 2 + n * 12:off + 6 + n * 12])[0]
        cnt, o = tab[324]
        offs, lens = struct.unpack("<%dI" % cnt, d[o:o + 4 * cnt]), struct.unpack("<%dI" % cnt, d[tab[325][1]:tab[325][1] + 4 * cnt])
        per, px = -(-WIDTH // 1024), WIDTH / 3.0
        i = np.clip(((lon[sel] - lo) * px).astype(int), 0, WIDTH - 1)
        j = np.clip(((la + 3 - lat[sel]) * px).astype(int), 0, WIDTH - 1)
        bi, bj = i // 1024, j // 1024
        got = np.zeros(len(i), np.uint8)
        for k in np.unique(bj * per + bi):
            raw = part(offs[k], offs[k] + lens[k], "%s_%d_%d.bin" % (name, WIDTH, k)) if lens[k] else b""
            B = np.frombuffer(zlib.decompress(raw), np.uint8).reshape(1024, 1024) if raw else np.full((1024, 1024), 80, np.uint8)
            m = bj * per + bi == k
            got[m] = B[j[m] % 1024, i[m] % 1024]
        got[got == 0] = 80
        out[sel] = got
    return out


def fbm(x, y, seed=1, octaves=4):
    """Value noise 0..1 at points, for tones that vary in patches."""
    out, amp, tot = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        X, Y = x * 2 ** o, y * 2 ** o
        i, j = np.floor(X), np.floor(Y)
        u, v = X - i, Y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + (seed + o) * 74.7) * 43758.5453))[0]
        out += amp * ((1 - v) * ((1 - u) * h(i, j) + u * h(i + 1, j)) + v * ((1 - u) * h(i, j + 1) + u * h(i + 1, j + 1)))
        tot += amp
        amp *= 0.5
    return out / tot


def net(P, target=30000):
    """The ring from the grid's border to the last circle as a triangle net."""
    from scipy import ndimage as nd
    from scipy.spatial import Delaunay
    st, a, n, m = P.st, P.pad, P.nx, P.ny
    NX, NY = n + 2 * a, m + 2 * a
    ax, ay = P.bx0 + st * np.arange(NX), P.by0 + st * np.arange(NY)
    X, Y = np.meshgrid(ax, ay)
    H = heights(P, X.ravel(), Y.ravel(), 11).reshape(NY, NX)
    ci, cj = np.clip(np.arange(NX) - a, 0, n - 1), np.clip(np.arange(NY) - a, 0, m - 1)
    near_c, near_h = P.C[np.ix_(cj, ci)], H[np.ix_(cj + a, ci + a)]                # both at the nearest point of the border
    ex, ey = ax[a + n - 1], ay[a + m - 1]
    d = np.hypot(np.maximum(np.maximum(P.x0 - X, X - ex), 0), np.maximum(np.maximum(P.y0 - Y, Y - ey), 0))
    w = np.clip(1 - d / 900.0, 0, 1)
    w = w * w * (3 - 2 * w)
    r = np.hypot(X, Y)
    print("  tiles against the grid at its border: 95%% within %.1f m" % np.percentile(np.abs(near_h - near_c)[d == 0], 95))
    Z = H + (near_c - near_h) * w - np.where(d > 0, 0.87 * np.maximum(r ** 2 - P.edge ** 2, 0) / (2 * 6371000.0), 0) * (1 - w)      # and the earth's curve
    Z[a:a + m, a:a + n] = P.C
    floor = float(np.percentile(Z[(r < P.rout) & (d > 0)], 4)) - 4.0               # valleys deeper than this are lifted: the page's flat sheet lies there
    Z = np.where(d > 0, Z * w + (floor + 9.0 * np.logaddexp(0, (Z - floor) / 9.0)) * (1 - w), Z)
    asl = H + P.pin
    take = np.ones((NY, NX), bool)                                                # by cell
    take[a:a + m - 1, a:a + n - 1] = False
    take &= np.hypot(X + st / 2, Y + st / 2) < P.rout + 300
    take[-1, :] = take[:, -1] = False
    c4 = np.zeros((NY, NX), int)
    for dj in (0, 1):
        for di in (0, 1):
            c4[dj:, di:] += take[:NY - dj, :NX - di]
    J, I = np.nonzero((c4 > 0) & (c4 < 4) & (r < P.rout))                          # the border to the engine's ground: every point
    ang = np.linspace(0, 2 * math.pi, 240, endpoint=False)
    V = np.unique(np.vstack([np.c_[ax[I], ay[J]], np.c_[P.rout * np.cos(ang), P.rout * np.sin(ang)]]), axis=0)
    look = lambda p: nd.map_coordinates(Z, [(p[:, 1] - P.by0) / st, (p[:, 0] - P.bx0) / st], order=1)
    s2 = max(1, int(round(100.0 / st)))
    keep = np.zeros((NY, NX), bool)
    keep[::s2, ::s2] = True
    J, I = np.nonzero((c4 > 0) & keep & (r < P.rout - 60))
    Q, qz = np.c_[ax[I], ay[J]], Z[J, I]
    tol = np.hypot(Q[:, 0], Q[:, 1]) * 0.0011                                     # metres of error that make 0.06 degrees from the pin
    tol = tol * np.where(asl[J, I] > P.tree - 300, 0.8, np.where(asl[J, I] < P.tree - 850, 1.7, 1.0))
    for it in range(40):
        D = Delaunay(V)
        s = D.find_simplex(Q)
        t = D.transform[s]
        b2 = np.einsum("nij,nj->ni", t[:, :2], Q - t[:, 2])
        b = np.c_[b2, 1 - b2.sum(1)]
        e = np.abs((look(V)[D.simplices[s]] * b).sum(1) - qz) / tol
        e[s < 0] = 0
        o = np.argsort(-e)
        o = o[e[o] > 1.0]
        _, first = np.unique(s[o], return_index=True)
        new = o[np.sort(first)][:max(200, min(6000, target - len(V)))]
        if not len(new) or len(V) >= target:
            break
        V = np.vstack([V, Q[new]])
    F, V = D.simplices, np.c_[V, look(V)]
    c = V[F].mean(1)
    i, j = np.floor((c[:, 0] - P.bx0) / st).astype(int), np.floor((c[:, 1] - P.by0) / st).astype(int)
    F = F[take[np.clip(j, 0, NY - 1), np.clip(i, 0, NX - 1)]]
    a1, a2 = V[F[:, 1], :2] - V[F[:, 0], :2], V[F[:, 2], :2] - V[F[:, 0], :2]
    cr = a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0]
    F = np.where((cr < 0)[:, None], F[:, ::-1], F)[np.abs(cr) > 1.0]
    u, inv = np.unique(F, return_inverse=True)
    V, F = V[u], inv.reshape(-1, 3)
    p = os.path.join(P.dir, "map", "relief.npz")
    np.savez_compressed(p, v=V.astype(np.float32), f=F.astype(np.int32), half=P.half, warp=WARP, rout=P.rout, floor=floor)
    print("  net: %d points, %d faces, %.0f to %.0f m over the pin, %.1f%% of the heights off by more than 0.06 degrees, %.0f kB" % (
        len(V), len(F), V[:, 2].min(), V[:, 2].max(), 100.0 * (e > 1).mean(), os.path.getsize(p) / 1024))


def textures(P):
    from PIL import Image
    from scipy import ndimage as nd
    st = 25.0
    N = int(2 * P.half / st) + 1
    ax = -P.half + st * np.arange(N)
    X, Y = np.meshgrid(ax, ax)
    H = heights(P, X.ravel(), Y.ravel(), 12).reshape(N, N) + P.pin
    H = nd.gaussian_filter(H, 0.6)
    gy, gx = np.gradient(H, st)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    dim = np.zeros_like(H)                                                         # how far the surroundings rise over a point, at three scales
    for sg, k in ((4, 90.0), (14, 220.0), (40, 520.0)):
        dim += np.clip((nd.gaussian_filter(H, sg) - H) / k, -0.6, 1.0)
    light = np.clip(0.80 - 0.30 * dim, 0.35, 1.0)
    t = (np.arange(TEX) + 0.5) / TEX * 2 - 1
    m = P.half * t / (1 + WARP - WARP * np.abs(t))                                 # inverse of the warp
    px, py = np.meshgrid(m, m[::-1])                                               # row 0 is north
    S = lambda g: nd.map_coordinates(g, [(py.ravel() + P.half) / st, (px.ravel() + P.half) / st], order=1).reshape(TEX, TEX)
    h, sl, nx, ny, li = S(H), S(slope), S(-gx), S(-gy), S(light)
    q = np.sqrt(nx * nx + ny * ny + 1)
    nx, ny = nx / q, ny / q
    lc = cover(P, px.ravel(), py.ravel()).reshape(TEX, TEX)
    n1, n2, n3 = fbm(px / 900, py / 900, 1), fbm(px / 260, py / 260, 7), fbm(px / 70, py / 70, 21, 3)
    ha = h + (n1 - 0.5) * 260 + (n2 - 0.5) * 120
    north = ny / np.maximum(np.hypot(nx, ny), 1e-6) * (1 if P.lat >= 0 else -1)
    pal = {k: [np.array(c, np.float32) for c in v] for k, v in dict(PALETTE, **(P.cfg.get("palette") or {})).items()}
    mix = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]
    two = lambda k, w: mix(pal[k][0], pal[k][1], w)
    tl, tone = P.tree, (0.88 + 0.24 * n3)[..., None]
    # woods: dark conifers on shaded and high slopes, lighter leaf trees lower down and on the sunny side, a mottle of single stands
    leaf = 0.95 - (h - (tl - 950)) / 750 - 0.25 * north + (n2 - 0.5) * 1.5 + (n3 - 0.5) * 0.8
    wood = two("wood", leaf) * (0.70 + 0.62 * n3)[..., None]
    past = mix(two("meadow", n2 * 1.6 - .3), two("alp", n2 * 1.6 - .3), (h - (tl - 800)) / 400) * tone
    shrub = two("shrub", n3 * 1.5 - .25)
    bed = 0.5 + 0.5 * np.sin((h + 0.12 * px + (n2 - .5) * 90) / 21.0)              # rock in beds that dip a little
    rock = two("rock", 0.62 * n3 + 0.40 * n2 - 0.05 + 0.18 * (bed - .5))
    out = past.copy()
    for k, c in ((10, wood), (20, shrub), (40, mix(past, two("field", n3), (n2 - .50) * 9)), (50, mix(past, two("town", n3), (n3 - .36) * 6)),
                 (60, two("bare", 0.6 * n2 + 0.4 * n3) * tone), (95, wood)):
        out[lc == k] = c[lc == k]
    high = (lc == 10) & (h > tl)
    out[high] = shrub[high]
    wall = np.clip((sl - np.interp(ha - tl, [-800, -500, -200, 100, 450, 700], [64, 56, 47, 40, 27, 14])) / 6.0 + (n3 - .5) * 1.2, 0, 1)
    wall = np.maximum(wall, np.where((lc == 60) & (h > tl - 800), np.clip(.55 + (n3 - .3) * 2.0, 0, 1), 0))
    out = mix(out, mix(rock, two("scree", n3), (36 - sl) / 9 + (n2 - .5)), wall)
    ledge = np.clip((h - (tl - 150)) / 200, 0, 1) * np.clip((sl - 28) / 8, 0, 1) * (1 - wall) * 0.8
    out = mix(out, two("ledge", n3 * 1.4 - .2), ledge)
    firn = np.clip((ha - P.snow) / 120, 0, 1) * np.clip((north + .1) * 2 + (ha - P.snow) / 500, 0, 1) * np.clip((50 - sl) / 8, 0, 1) * np.clip((n2 - .36) * 8 + (ha - P.snow) / 400, 0, 1)
    out = mix(out, pal["snow"][0], np.maximum(firn, (lc == 70) * 1.0))
    lake = (lc == 80) & (sl < 8)
    out[lake] = pal["water"][0]
    print("  tree line %.0f m, snow line %.0f m; woods %.0f %%, rock %.0f %%, meadow and fields %.0f %%, built %.0f %%, water %.0f %% of the picture" % (
        tl, P.snow, *(100 * v.mean() for v in ((lc == 10) & ~high, wall > .5, (lc == 30) | (lc == 40), lc == 50, lake))))
    srgb = np.where(out <= .0031308, out * 12.92, 1.055 * np.maximum(out, 1e-6) ** (1 / 2.4) - .055)
    p = [os.path.join(P.dir, "map", "relief_%s.jpg" % k) for k in ("colour", "normal")]
    Image.fromarray(np.uint8(np.clip(srgb * 255 + .5, 0, 255))).save(p[0], quality=84, optimize=True)
    Image.fromarray(np.uint8(np.clip(np.dstack([nx * .5 + .5, ny * .5 + .5, li]) * 255 + .5, 0, 255))).save(p[1], quality=86, subsampling=0, optimize=True)
    print("  textures: %.0f + %.0f kB" % tuple(os.path.getsize(q) / 1024 for q in p))


if __name__ == "__main__":
    P = Place(os.path.abspath(sys.argv[1]))
    print("relief: %.4f, %.4f, from %.1f km to %.0f km" % (P.lat, P.lon, P.edge / 1000, P.rout / 1000))
    net(P)
    textures(P)
    print("credit: Relief: AWS Terrain Tiles (Mapzen / Tilezen). Land cover: ESA WorldCover 2021 (CC BY 4.0, contains modified Copernicus Sentinel data)")
