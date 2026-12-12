"""pf heights <project> [--source auto|plateau|file|overture] [--file city.geojson] [--reuse] [--force]

Measured building heights for the mapped footprints that have none. OpenStreetMap carries a height for few
buildings; the engine guesses the rest from their kind and area. This fills them from a surveyed source instead,
so the streets round the landmark stand at their real heights.

Sources:
  plateau    Japan: Project PLATEAU, the national 3D city model (MLIT). One measured height per building (the
             median of the aerial survey's points on its roof) and its storeys. Read from the LOD1 3D Tiles; no
             account. Credit "Project PLATEAU, MLIT Japan" (CC BY 4.0).
  file       Anywhere: a GeoJSON file of buildings you downloaded (a city's open data, 3D BAG, a PLATEAU or
             GlobalBuildingAtlas export). Any of these properties is read as the height in metres: height,
             measuredHeight, bldg:measuredHeight, building:height, h, HEIGHT, hoogte, h_dak_max, b3_h_max;
             storeys from num_floors, building:levels, levels, storeysAboveGround.
  overture   Anywhere, opt-in and slow (minutes): Overture Maps buildings through the `overturemaps` package,
             installed on first use into ~/.cache/placeforge/overture-venv. Outside North America and Europe it
             adds little beyond what OpenStreetMap already has.
  auto       plateau inside Japan; elsewhere it says which file to look for.

What it writes:
  map/heights.json   the source's buildings as [x, y, height_m, storeys, area_m2] in metres east / north of the pin
  map/osm.json       "h" (and "lv") on every building the source covers and the map does not, with "hsrc"

A height the map itself carries is kept (--force lets the source win). `pf map` applies map/heights.json again by
itself after a refetch. Then: pf neighbours <project> shows what is still unmapped.
"""
import json, math, os, struct, subprocess, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "placeforge-heights/1.0"}
CATALOG = "https://api.plateauview.mlit.go.jp/datacatalog/plateau-datasets"
REVGEO = "https://mreversegeocoder.gsi.go.jp/reverse-geocoder/LonLatToAddress?lat=%.6f&lon=%.6f"
CACHE = os.path.expanduser("~/.cache/placeforge")
H_KEYS = ("height", "measuredHeight", "bldg:measuredHeight", "building:height", "h", "HEIGHT", "Height", "hoogte",
          "h_dak_max", "b3_h_max", "b3_h_dak_max", "height_m")
LV_KEYS = ("num_floors", "building:levels", "levels", "storeysAboveGround", "bldg:storeysAboveGround", "b3_bouwlagen")


def opt(args, k, d=None, flag=False):
    if flag:
        return k in args
    return args[args.index(k) + 1] if k in args and args.index(k) + 1 < len(args) else d


def get(url, timeout=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def num(v):
    try:
        v = float(str(v).replace("m", "").strip())
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def inside(poly, x, y):
    c, n = False, len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


# ---------------------------------------------------------------- sources -> rows [x, y, h, lv, area]
def plateau(lat0, lon0, reach, to_xy):
    """Every PLATEAU LOD1 building within `reach` metres of the pin."""
    ky, kx = 110574.0, 111320.0 * math.cos(math.radians(lat0))
    codes = set()
    for dx, dy in [(0, 0)] + [(reach * math.cos(a * math.pi / 4), reach * math.sin(a * math.pi / 4)) for a in range(8)]:
        try:
            r = json.loads(get(REVGEO % (lat0 + dy / ky, lon0 + dx / kx), 30)).get("results") or {}
            if r.get("muniCd"):
                codes.add(str(r["muniCd"]).zfill(5))
        except Exception as e:
            print("  reverse geocoder:", e)
    if not codes:
        raise SystemExit("heights: the pin is not in a Japanese municipality the GSI geocoder knows; use --source file")
    cat_p = os.path.join(CACHE, "plateau_catalog.json")
    if not os.path.exists(cat_p) or time.time() - os.path.getmtime(cat_p) > 30 * 86400:
        os.makedirs(CACHE, exist_ok=True)
        print("  fetching the PLATEAU catalogue (about 10 MB, kept for 30 days)", flush=True)
        open(cat_p, "wb").write(get(CATALOG, 180))
    cat = json.load(open(cat_p))
    sets = [d for d in cat.get("datasets", []) if isinstance(d, dict) and d.get("type_en") == "bldg" and str(d.get("lod")) == "1"
            and d.get("format") == "3D Tiles" and (d.get("ward_code") in codes or (not d.get("ward_code") and d.get("city_code") in codes))]
    if not sets:
        raise SystemExit("heights: PLATEAU has no building model for municipality %s yet; use --source file" % ", ".join(sorted(codes)))
    la, lo = math.radians(lat0), math.radians(lon0)
    dla, dlo = reach / 110574.0 * math.pi / 180, reach / (111320.0 * math.cos(la)) * math.pi / 180
    box = (lo - dlo, la - dla, lo + dlo, la + dla)
    rows, seen = [], set()
    for d in sets:
        base = d["url"].rsplit("/", 1)[0] + "/"
        ts = json.loads(get(d["url"]))
        leaves = []

        def walk(n):
            w, s, e, nn = n["boundingVolume"]["region"][:4]
            if e < box[0] or w > box[2] or nn < box[1] or s > box[3]:
                return
            kids = n.get("children") or []
            c = n.get("content") or {}
            if not kids and (c.get("uri") or c.get("url")):
                leaves.append(c.get("uri") or c.get("url"))
            for k in kids:
                walk(k)

        walk(ts["root"])
        print("  %s %s: %d tile(s)" % (d.get("city", ""), d.get("ward") or "", len(leaves)), flush=True)
        for u in leaves:
            raw = get(urllib.parse.urljoin(base, u))
            if raw[:4] != b"b3dm":
                continue
            ftj, ftb, btj, btb = struct.unpack("<IIII", raw[12:28])
            ft = json.loads(raw[28:28 + ftj] or b"{}")
            nb = int(ft.get("BATCH_LENGTH") or 0)
            o = 28 + ftj + ftb
            bt, bb = json.loads(raw[o:o + btj] or b"{}"), raw[o + btj:o + btj + btb]

            def col(key):
                """One batch-table column: a JSON array, or a typed array in the binary body."""
                v = bt.get(key)
                if isinstance(v, dict) and "byteOffset" in v:
                    f, w = {"FLOAT": ("f", 4), "DOUBLE": ("d", 8), "INT": ("i", 4), "UNSIGNED_INT": ("I", 4), "SHORT": ("h", 2),
                            "UNSIGNED_SHORT": ("H", 2), "BYTE": ("b", 1), "UNSIGNED_BYTE": ("B", 1)}.get(v.get("componentType"), (None, 0))
                    if not f or v.get("type", "SCALAR") != "SCALAR":
                        return [None] * nb
                    return list(struct.unpack_from("<%d%s" % (nb, f), bb, v["byteOffset"]))
                return v if isinstance(v, list) else [None] * nb

            hs, xs, ys = col("bldg:measuredHeight"), col("_x"), col("_y")
            lv, ids = col("bldg:storeysAboveGround"), col("gml_id")
            b = [col(k) for k in ("_xmin", "_xmax", "_ymin", "_ymax")]
            for i in range(min(len(hs), len(xs), len(ys))):
                h = num(hs[i])
                if h is None or h <= 0 or xs[i] is None or (ids[i] and ids[i] in seen):
                    continue
                seen.add(ids[i])
                x, y = to_xy(float(xs[i]), float(ys[i]))
                if abs(x) > reach or abs(y) > reach:
                    continue
                ar = 0.0
                if None not in (b[0][i], b[1][i], b[2][i], b[3][i]):
                    ar = abs((b[1][i] - b[0][i]) * kx * (b[3][i] - b[2][i]) * ky)
                s = num(lv[i]) or 0
                rows.append([round(x, 1), round(y, 1), round(h, 1), int(s) if 0 < s < 200 else 0, round(ar, 0)])
    return rows, "Building heights: Project PLATEAU, MLIT Japan (CC BY 4.0)"


def ring_of(g):
    t, c = g.get("type"), g.get("coordinates")
    if t == "Polygon":
        return c[0]
    if t == "MultiPolygon":
        return max((p[0] for p in c), key=len)
    if t == "Point":
        return [c]
    return None


def geojson(path, reach, to_xy):
    d = json.load(open(path))
    rows = []
    for f in d.get("features", []):
        p, g = f.get("properties") or {}, f.get("geometry") or {}
        h = next((num(p[k]) for k in H_KEYS if num(p.get(k)) is not None), None)
        lv = next((num(p[k]) for k in LV_KEYS if num(p.get(k)) is not None), None)
        ring = ring_of(g)
        if not ring or (not h and not lv) or (h is not None and h <= 0 and not lv):
            continue
        pts = [to_xy(q[0], q[1]) for q in ring]
        x, y = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        if abs(x) > reach or abs(y) > reach:
            continue
        rows.append([round(x, 1), round(y, 1), round(h or 0, 1), int(lv or 0), round(area(pts), 0) if len(pts) > 2 else 0])
    return rows


def overture(lat0, lon0, reach, to_xy, proj):
    venv = os.path.join(CACHE, "overture-venv")
    exe = os.path.join(venv, "bin", "overturemaps")
    if not os.path.exists(exe):
        print("  installing the overturemaps package into", venv, flush=True)
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run([sys.executable, "-m", "venv", venv], check=True)
        subprocess.run([os.path.join(venv, "bin", "pip"), "-q", "install", "overturemaps"], check=True)
    dla, dlo = reach / 110574.0, reach / (111320.0 * math.cos(math.radians(lat0)))
    out = os.path.join(proj, "map", "overture_buildings.geojson")
    print("  downloading Overture buildings (this takes minutes)", flush=True)
    subprocess.run([exe, "download", "--bbox=%.6f,%.6f,%.6f,%.6f" % (lon0 - dlo, lat0 - dla, lon0 + dlo, lat0 + dla),
                    "-f", "geojson", "--type=building", "-o", out], check=True)
    return geojson(out, reach, to_xy), "Building heights: Overture Maps Foundation (ODbL / CDLA)"


# ---------------------------------------------------------------- apply to the map
class Grid:
    def __init__(self, rows, cell=40.0):
        self.c, self.g = cell, {}
        for r in rows:
            self.g.setdefault((int(r[0] // cell), int(r[1] // cell)), []).append(r)

    def box(self, x0, y0, x1, y1):
        for i in range(int(x0 // self.c), int(x1 // self.c) + 1):
            for j in range(int(y0 // self.c), int(y1 // self.c) + 1):
                for r in self.g.get((i, j), ()):
                    if x0 <= r[0] <= x1 and y0 <= r[1] <= y1:
                        yield r


def pick(rows):
    """One height for a footprint from the source buildings inside it: the area-weighted median (a source often
    splits one mapped footprint into parts; the median keeps a small tall part from lifting the whole block)."""
    hs = sorted((r for r in rows if r[2] > 0), key=lambda r: r[2])
    lv = max((r[3] for r in rows), default=0)
    if not hs:
        return None, lv
    tot, acc = sum(max(r[4], 1.0) for r in hs), 0.0
    for r in hs:
        acc += max(r[4], 1.0)
        if acc >= tot / 2:
            return r[2], lv
    return hs[-1][2], lv


def apply(osm, rows, tag, force=False):
    """Heights onto the near footprints and the far ring. Returns (near filled, near total, far filled, far total)."""
    G = Grid(rows)
    n = fn = 0
    for b in osm.get("buildings", []):
        if b.get("part") or (b.get("h") and not (force or b.get("hsrc"))):       # storeys alone are an estimate: a measured height wins
            continue
        p = b["p"]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        hit = [r for r in G.box(min(xs), min(ys), max(xs), max(ys)) if inside(p, r[0], r[1])]
        if not hit:
            cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
            near = sorted(G.box(cx - 6, cy - 6, cx + 6, cy + 6), key=lambda r: math.hypot(r[0] - cx, r[1] - cy))
            hit = near[:1]
        h, lv = pick(hit)
        if h:
            b["h"], b["hsrc"] = h, tag
            n += 1
        if lv and not b.get("lv"):
            b["lv"] = lv
            b.setdefault("hsrc", tag)
    far = (osm.get("far") or {}).get("buildings") or []
    for r in far:
        if (r[5] or r[6]) and not force:
            continue
        x, y, w, d, a = r[:5]
        c, s = math.cos(a), math.sin(a)
        m = max(w, d) / 2
        hit = [q for q in G.box(x - m, y - m, x + m, y + m)
               if abs((q[0] - x) * c + (q[1] - y) * s) <= w / 2 and abs(-(q[0] - x) * s + (q[1] - y) * c) <= d / 2]
        h, lv = pick(hit)
        if h:
            r[5] = h
            fn += 1
    return n, sum(1 for b in osm.get("buildings", []) if not b.get("part")), fn, len(far)


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        raise SystemExit(__doc__)
    proj = os.path.abspath(a[0])
    P = json.load(open(os.path.join(proj, "place.json")))
    lat0, lon0 = float(P["lat"]), float(P["lon"])
    osm_p, hp = os.path.join(proj, "map", "osm.json"), os.path.join(proj, "map", "heights.json")
    if not os.path.exists(osm_p):
        raise SystemExit("heights: no map yet. Run: pf map " + a[0])
    osm = json.load(open(osm_p))
    reach = float((osm.get("meta") or {}).get("far_radius_m") or 0) or float(P.get("radius_m", 800)) * 1.1
    ky, kx = 110574.0, 111320.0 * math.cos(math.radians(lat0))
    to_xy = lambda lon, lat: ((lon - lon0) * kx, (lat - lat0) * ky)
    src = opt(a, "--source", "file" if opt(a, "--file") else "auto")
    if opt(a, "--reuse", flag=True) and os.path.exists(hp):
        saved = json.load(open(hp))
        rows, credit, src = saved["rows"], saved.get("attribution", ""), saved.get("source", "file")
        dx, dy = to_xy(saved.get("lon", lon0), saved.get("lat", lat0))     # the pin moved since: shift the rows with it
        if abs(dx) > 0.05 or abs(dy) > 0.05:
            rows = [[r[0] + dx, r[1] + dy] + r[2:] for r in rows]
    else:
        if src == "auto":
            if 24.0 <= lat0 <= 46.0 and 122.5 <= lon0 <= 146.0:
                src = "plateau"
            else:
                raise SystemExit("heights: no automatic source here yet. Download the city's building heights as GeoJSON "
                                 "(open data portal, 3D BAG, GlobalBuildingAtlas) and run: pf heights %s --file <it>\n"
                                 "or try --source overture (slow; mostly North America and Europe)." % a[0])
        print("heights: %s, out to %.0f m" % (src, reach), flush=True)
        if src == "plateau":
            rows, credit = plateau(lat0, lon0, reach, to_xy)
        elif src == "overture":
            rows, credit = overture(lat0, lon0, reach, to_xy, proj)
        elif src == "file":
            f = opt(a, "--file")
            if not f:
                raise SystemExit("heights: --source file needs --file <buildings.geojson>")
            rows, credit = geojson(f, reach, to_xy), opt(a, "--credit", "Building heights: " + os.path.basename(f))
        else:
            raise SystemExit("heights: unknown source " + src)
        json.dump({"source": src, "lat": lat0, "lon": lon0, "attribution": credit, "fetched": time.strftime("%Y-%m-%d"), "rows": rows},
                  open(hp, "w"), separators=(",", ":"))
    if not rows:
        raise SystemExit("heights: the source has no buildings with a height inside %.0f m" % reach)
    before = sum(1 for b in osm["buildings"] if not b.get("part") and b.get("h") and not b.get("hsrc"))
    n, tot, fn, ftot = apply(osm, rows, src, opt(a, "--force", flag=True))
    osm.setdefault("meta", {})["heights"] = {"source": src, "attribution": credit, "near": n, "far": fn}
    json.dump(osm, open(osm_p, "w"), separators=(",", ":"))
    print("heights: %d source buildings. Near: %d of %d footprints had a mapped height, %d more now measured, %d still guessed."
          % (len(rows), before, tot, n, max(0, tot - before - n)))
    if ftot:
        print("         Far ring: %d of %d now measured." % (fn, ftot))
    print("credit wherever the result is shown:", credit)
    print("next: pf neighbours %s   (then pf build / pf web)" % a[0])


if __name__ == "__main__":
    main()
