"""Shape the Giza plateau ground. The elevation tiles (SRTM, 30 m) carry the pyramids and the village as bumps and smooth the
plateau edge into a gentle ramp. This script (run after `pf terrain`) rebuilds terrain.json from terrain_raw.json:
  1. every height is moved so that Khufu's base is 0 (median raw ground 160 m round Khufu = REF);
  2. the escarpment that drops from the plateau to the Nile valley (east and north) is steepened into a real scarp with a
     flat valley floor (about 44 m below Khufu's base: plateau about 60 m, valley about 17 m above sea level);
  3. cliffs mapped in OSM (natural=cliff: the Sphinx quarry rim, Menkaure's quarry, the southern scarps) are cut: the low
     side drops by a few metres;
  4. rock benches, wadis and wind-blown dunes are added (dunes only south and west, where the sand is);
  5. flat pads go under the monuments (Khafre 10 m above Khufu: Wikipedia; Menkaure about 14 m: the raw tiles put the south-west
     plateau 13 m up), and the Sphinx is set into its quarried hollow, open to the east.
Pad heights and the Sphinx floor go to pads.json (landmark.py and neighbours.py read it). Always starts from terrain_raw.json."""
import json, math, os, shutil
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
raw, dst = os.path.join(D, "terrain_raw.json"), os.path.join(D, "terrain.json")
if not os.path.exists(raw):
    shutil.copy(dst, raw)
t = json.load(open(raw))
REF = -39.0
VALLEY = -44.0
PADS = {                      # name: (cx, cy, half x, half y, height over Khufu's base, blend m)
    "khufu":    (4.8, 22.4, 135.0, 135.0, 0.0, 70.0),
    "queens":   (197.0, -95.0, 40.0, 90.0, 0.0, 50.0),
    "khafre":   (-368.8, -351.3, 125.0, 125.0, 10.0, 80.0),
    "menkaure": (-590.0, -775.0, 95.0, 130.0, 14.0, 70.0),
}
SPHINX_FLOOR = -41.5         # the quarried hollow: floor, 8 to 10 m under the rock rim behind it
SPHINX = dict(x0=282.0, x1=395.0, y0=-478.0, y1=-384.0)


def rng_field(nx, ny, step, x0, y0, wave, seed):
    """Value noise on the grid: smooth random, wavelength `wave` metres, -1 to 1."""
    r = np.random.RandomState(seed)
    gx, gy = int((nx * step) / wave) + 3, int((ny * step) / wave) + 3
    lat = r.uniform(-1, 1, (gy, gx))
    xs = (np.arange(nx) * step) / wave
    ys = (np.arange(ny) * step) / wave
    i0, j0 = xs.astype(int), ys.astype(int)
    fx, fy = xs - i0, ys - j0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = lat[j0][:, i0] * (1 - fx)[None, :] + lat[j0][:, i0 + 1] * fx[None, :]
    b = lat[j0 + 1][:, i0] * (1 - fx)[None, :] + lat[j0 + 1][:, i0 + 1] * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


# cliff lines from the raw OSM extract (metres east, north of the pin)
def cliffs():
    p = os.path.join(D, "osm_raw.json")
    if not os.path.exists(p):
        return []
    els = json.load(open(p))["elements"]
    nodes = {e["id"]: e for e in els if e["type"] == "node"}
    lat0, lon0 = 29.97917, 31.13417
    out = []
    for e in els:
        tg = e.get("tags") or {}
        if e["type"] == "way" and tg.get("natural") == "cliff" and not tg.get("barrier"):
            pts = [((nodes[i]["lon"] - lon0) * 111320 * math.cos(math.radians(lat0)), (nodes[i]["lat"] - lat0) * 110574) for i in e.get("nodes", []) if i in nodes]
            if len(pts) > 1:
                out.append(pts)
    return out


CL = cliffs()
n_cells = 0
for key in ("fine", "coarse"):
    g = t[key]
    nx, ny, st = g["nx"], g["ny"], g["step"]
    z = (np.array(g["z"], dtype=np.float64).reshape(ny, nx) - REF)
    X = g["x0"] + np.arange(nx) * st
    Y = g["y0"] + np.arange(ny) * st
    XX, YY = np.meshgrid(X, Y)
    # 2. escarpment: between the valley floor (-44) and the plateau (-4) the height follows a steepened S-curve
    u = np.clip((z - VALLEY) / 38.0, 0.0, 1.0)
    s = 0.5 + 0.5 * np.tanh(2.6 * (u - 0.5)) / np.tanh(1.3)
    s = np.clip(s, 0, 1)
    zs = np.where((z > VALLEY) & (z < VALLEY + 38.0), VALLEY + 38.0 * s, z)
    zs = np.where(z <= VALLEY + 1.5, VALLEY + (z - VALLEY) * 0.2, zs)         # a flat valley floor
    z = zs
    # rock benches on the scarp: a few metres of stepped faces
    band = smooth(-42.0, -36.0, z) * (1 - smooth(-12.0, -4.0, z))
    z = z + band * 1.1 * np.sin(z * 0.9 + rng_field(nx, ny, st, g["x0"], g["y0"], 60.0, 3) * 2.5)
    # 3. mapped cliffs: lower the side that is already lower
    for pts in CL:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            lo_x, hi_x = min(ax, bx) - 14, max(ax, bx) + 14
            lo_y, hi_y = min(ay, by) - 14, max(ay, by) + 14
            if hi_x < X[0] or lo_x > X[-1] or hi_y < Y[0] or lo_y > Y[-1]:
                continue
            i0, i1 = max(0, int((lo_x - X[0]) / st)), min(nx, int((hi_x - X[0]) / st) + 2)
            j0, j1 = max(0, int((lo_y - Y[0]) / st)), min(ny, int((hi_y - Y[0]) / st) + 2)
            sx, sy = XX[j0:j1, i0:i1], YY[j0:j1, i0:i1]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy or 1.0
            tt = np.clip(((sx - ax) * dx + (sy - ay) * dy) / L2, 0, 1)
            px, py = ax + tt * dx, ay + tt * dy
            side = (sx - px) * (-dy) + (sy - py) * dx           # which side of the line
            d = np.hypot(sx - px, sy - py)
            sub = z[j0:j1, i0:i1]
            # the lower side is the one with lower mean height: test both
            m_pos = sub[(side > 0) & (d < 25)].mean() if ((side > 0) & (d < 25)).any() else 0
            m_neg = sub[(side < 0) & (d < 25)].mean() if ((side < 0) & (d < 25)).any() else 0
            lowside = side > 0 if m_pos < m_neg else side < 0
            cut = lowside * (1 - smooth(0, 14.0, d)) * 5.0 * (0.7 + 0.3 * smooth(0.0, 4.0, d))
            z[j0:j1, i0:i1] = sub - cut
    # 4. outcrops everywhere on the rock; dunes and ripples south and west
    rock = smooth(-42.0, -33.0, z)               # 0 on the valley floor
    z = z + rock * (0.9 * rng_field(nx, ny, st, g["x0"], g["y0"], 45.0, 11) + 0.45 * rng_field(nx, ny, st, g["x0"], g["y0"], 18.0, 12))
    wadi = np.abs(rng_field(nx, ny, st, g["x0"], g["y0"], 170.0, 21))
    z = z - rock * 1.6 * (1 - smooth(0.0, 0.13, wadi))            # shallow wadis
    dune_zone = smooth(-300.0, -700.0, YY) + smooth(-200.0, -800.0, XX) - smooth(-300.0, -700.0, YY) * smooth(-200.0, -800.0, XX)
    dune_zone = np.clip(dune_zone, 0, 1) * rock
    dn = rng_field(nx, ny, st, g["x0"], g["y0"], 120.0, 31) * 0.6 + rng_field(nx, ny, st, g["x0"], g["y0"], 55.0, 32) * 0.4
    z = z + dune_zone * 2.4 * np.maximum(dn, -0.2)
    # 5. pads under the monuments and the Sphinx hollow
    for nme, (cx, cy, hx, hy, zz, bl) in PADS.items():
        gap = np.hypot(np.maximum(np.abs(XX - cx) - hx, 0.0), np.maximum(np.abs(YY - cy) - hy, 0.0))
        k = smooth(0.0, bl, gap)
        z = np.where(gap < bl, zz * (1 - k) + z * k, z)
        n_cells += int((gap < bl).sum())
    sp = SPHINX
    gapx = np.maximum(np.maximum(sp["x0"] - XX, XX - sp["x1"]), 0)
    gapy = np.maximum(np.maximum(sp["y0"] - YY, YY - sp["y1"]), 0)
    gap = np.hypot(gapx, gapy)
    # the floor runs out into the surrounding ground over 40 m on every side (a steep 9 m wall here showed as a straight seam
    # right across the Sphinx views): no rim wall, the ground simply climbs from the floor to the plateau
    k = smooth(0.0, 40.0, gap)
    z = np.where(gap < 40.0, SPHINX_FLOOR * (1 - k) + z * k, z)
    z = np.where(gap == 0, SPHINX_FLOOR, z)
    g["z"] = [round(float(v), 2) for v in z.ravel()]
t["pin_m"] = round(t.get("pin_m", 0) + REF, 2)
json.dump(t, open(dst, "w"), separators=(",", ":"))
pads = {k: v[4] for k, v in PADS.items()}
pads["sphinx"] = SPHINX_FLOOR
json.dump(pads, open(os.path.join(D, "pads.json"), "w"))
print("shaped %d cells; pads %s" % (n_cells, pads))

if os.environ.get("HILLSHADE"):
    from PIL import Image
    g = t["fine"]
    z = np.array(g["z"]).reshape(g["ny"], g["nx"])
    gy, gx = np.gradient(z, 5.0)
    sh = np.clip(0.5 + 0.5 * (gx * -0.6 + gy * 0.6) / 1.0, 0, 1)
    col = np.clip((z + 50) / 70.0, 0, 1)
    im = np.stack([sh * (0.5 + 0.5 * col), sh * (0.45 + 0.4 * col), sh * (0.3 + 0.2 * col)], -1)
    Image.fromarray((im[::-1] * 255).astype("uint8")).resize((1000, 1000)).save(os.environ["HILLSHADE"])
