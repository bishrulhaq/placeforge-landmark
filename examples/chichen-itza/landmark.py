"""El Castillo (Temple of Kukulcan), Chichen Itza. Base 55.3 m, 24 m to the platform, temple 6 m (Wikipedia); nine terraces, four stairs of 91 steps."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

B, HP, HT = 55.3, 24.0, 6.0
H = HP + HT
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 21)), tuple(P.get("centre", (0.0, 0.0)))        # the north stair faces 21 degrees east of north
KEEP_OUT = [(AT[0], AT[1], 62.0)]


def build(mp):
    stone = mat("cz_stone", (0.50, 0.465, 0.385), 0.9, 0.0, (1.0, 0.74, 0.44), 0.15)
    panel = mat("cz_panel", (0.345, 0.32, 0.265), 0.95, 0.0, (1.0, 0.72, 0.42), 0.11)
    step = mat("cz_step", (0.47, 0.42, 0.325), 0.9, 0.0, (1.0, 0.78, 0.50), 0.21)
    dark = mat("cz_dark", (0.05, 0.045, 0.04), 0.9)
    b = bmesh.new()
    T = 19.6                                                       # platform on top
    n = 9
    hs = [2.95 - 0.07 * i for i in range(n)]
    k = HP / sum(hs)
    z = 0.0
    half = lambda i: B / 2 - (B - T) / 2 * i / n
    zs = [0.0]
    for i in range(n):
        h = hs[i] * k
        w0 = half(i)
        batter = 0.62
        c = 2.2                                                    # rounded corners, in four cuts
        def ring(w, zz):
            pts = []
            for q in range(4):
                for j in range(5):
                    a = math.radians(90 * q + 22.5 * j)
                    cx, cy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[q]
                    pts.append(V((cx * (w - c) + c * math.cos(a), cy * (w - c) + c * math.sin(a), zz)))
            return pts
        loft(b, [ring(w0, z - (0.6 if i == 0 else 0)), ring(w0 - batter, z + h * 0.90), ring(w0 - batter + 0.22, z + h * 0.90), ring(w0 - batter + 0.22, z + h)], 0)
        # sunken panels on every terrace face, fewer as it climbs
        m = max(2, 6 - i // 2)                                         # each side of the stair
        for face in range(4):
            a = math.radians(90 * face)
            rx, ry = math.cos(a), math.sin(a)
            for s in (-1, 1):
                u0, u1 = 6.2, w0 - batter - 1.6
                if (face, s) in ((3, 1), (0, -1)):                 # the south-east corner was never restored: loose rubble where the facing stones are gone
                    ragged = u0 + 1.2 + 2.2 * (0.5 + 0.5 * math.sin(i * 2.3 + face))
                    cut = 8
                    for q in range(cut):
                        ua, ub = ragged + (w0 - batter - 2.3 - ragged) * q / cut, ragged + (w0 - batter - 2.3 - ragged) * (q + 1) / cut
                        dip = [h * (0.86 - 0.16 * (0.5 + 0.5 * math.sin((q + e) * 1.9 + i * 1.3))) for e in (0, 1)]
                        d = lambda zz: w0 - batter * (zz - z) / (h * 0.90) + 0.10
                        vs = [b.verts.new((rx * d(zz) - ry * s * uu, ry * d(zz) + rx * s * uu, zz)) for uu, zz in ((ua, z + 0.05), (ub, z + 0.05), (ub, z + dip[1]), (ua, z + dip[0]))][::s]
                        b.faces.new(vs).material_index = 4
                    u1 = ragged - 0.4
                    if u1 - u0 < 1.5:
                        continue
                for j in range(m):
                    u = s * (u0 + (u1 - u0) * (j + 0.5) / m)
                    pw = (u1 - u0) / m * 0.62
                    if pw < 0.25:
                        continue
                    d = lambda zz: w0 - batter * (zz - z) / (h * 0.90) + 0.05
                    lo, hi = z + h * (0.10 if j % 2 else 0.30), z + h * 0.70
                    q = [(u - pw / 2, lo), (u + pw / 2, lo), (u + pw / 2, hi), (u - pw / 2, hi)]
                    vs = [b.verts.new((rx * d(zz) - ry * uu, ry * d(zz) + rx * uu, zz)) for uu, zz in q]
                    b.faces.new(vs).material_index = 1
        z += h
        zs.append(z)
    # stairs: 91 steps a side between plain balustrades
    foot, top = B / 2 + 4.4, T / 2 + 1.9                          # clear of every terrace edge
    N = 91
    for face in range(4):
        a = math.radians(90 * face)
        rx, ry = math.cos(a), math.sin(a)
        at = lambda d, u, zz: V((rx * d - ry * u, ry * d + rx * u, zz))
        prof = []
        for i in range(N):
            d0, d1 = foot + (top - foot) * i / N, foot + (top - foot) * (i + 1) / N
            prof += [(d0, HP * i / N), (d0, HP * (i + 1) / N)]
        prof += [(top, HP + 0.03), (top - 1.2, HP + 0.03)]
        A = [[b.verts.new(at(d, u, zz)) for d, zz in prof] for u in (-4.45, 4.45)]
        for i in range(len(prof) - 1):
            b.faces.new((A[0][i], A[1][i], A[1][i + 1], A[0][i + 1])).material_index = 2
        for s in (-1, 1):
            u0, u1 = s * 4.45, s * 5.55
            u0, u1 = min(u0, u1), max(u0, u1)
            side = [(foot + 1.0, -0.4), (foot + 1.0, 0.9), (top - 0.2, HP + 0.7), (top - 0.2, HP - 3), (foot - 6, -0.4)]
            loft(b, [[at(d, u0, zz) for d, zz in side], [at(d, u1, zz) for d, zz in side]], 0)
            if face == 1:                                          # serpent heads at the foot of the north stair
                c = (u0 + u1) / 2
                loft(b, [[at(foot + 0.9, c + v, zz) for v, zz in ((-0.65, 0), (0.65, 0), (0.6, 1.5), (-0.6, 1.5))],
                         [at(foot + 3.0, c + v, zz) for v, zz in ((-0.5, 0.0), (0.5, 0.0), (0.45, 0.75), (-0.45, 0.75))]], 0)
                loft(b, [[at(foot + 0.9, c + v, zz) for v, zz in ((-0.6, 1.3), (0.6, 1.3), (0.55, 2.1), (-0.55, 2.1))],
                         [at(foot + 2.9, c + v, zz) for v, zz in ((-0.45, 1.25), (0.45, 1.25), (0.4, 1.75), (-0.4, 1.75))]], 0)
    # temple: battered foot, plain wall, sunken frieze, cornices; three doors with two columns to the north, one on the other sides
    lx, ly = 13.4, 16.5
    lo_t = len(b.faces)
    loft(b, [rect(0, 0, lx + 1.2, ly + 1.2, HP), rect(0, 0, lx + 0.6, ly + 0.6, HP + 0.9)], 0)
    loft(b, [rect(0, 0, lx, ly, HP + 0.9), rect(0, 0, lx - 0.2, ly - 0.2, HP + 3.5)], 0)
    loft(b, [rect(0, 0, lx + 0.5, ly + 0.5, HP + 3.5), rect(0, 0, lx + 0.5, ly + 0.5, HP + 3.8)], 0)
    loft(b, [rect(0, 0, lx - 0.1, ly - 0.1, HP + 3.8), rect(0, 0, lx - 0.1, ly - 0.1, HP + 5.1)], 0)
    loft(b, [rect(0, 0, lx + 0.7, ly + 0.7, HP + 5.1), rect(0, 0, lx + 0.7, ly + 0.7, HP + 5.5)], 0)
    loft(b, [rect(0, 0, lx - 0.6, ly - 0.6, HP + 5.5), rect(0, 0, lx - 0.6, ly - 0.6, HP + 6.0)], 0)
    box(b, -3.0, ly / 2 - 0.2, 3.0, ly / 2 + 0.34, HP + 0.05, HP + 3.0, 3)
    for u in (-1.0, 1.0):
        prism(b, (u, ly / 2 + 0.5, HP), (u, ly / 2 + 0.5, HP + 3.1), 0.36, n=12, mat=0)
    box(b, -1.0, -ly / 2 - 0.34, 1.0, -ly / 2 + 0.2, HP + 0.05, HP + 2.8, 3)
    for s in (-1, 1):
        box(b, min(s * (lx / 2 - 0.2), s * (lx / 2 + 0.34)), -1.0, max(s * (lx / 2 - 0.2), s * (lx / 2 + 0.34)), 1.0, HP + 0.05, HP + 2.8, 3)
        for v in (-4.6, 4.6):
            box(b, min(s * (lx / 2 - 0.2), s * (lx / 2 + 0.05)), v - 1.6, max(s * (lx / 2 - 0.2), s * (lx / 2 + 0.05)), v + 1.6, HP + 4.0, HP + 4.9, 1)
    done("cz_castillo", b, [stone, panel, step, dark, mat("cz_rubble", (0.33, 0.305, 0.255), 0.95, 0.0, (1.0, 0.74, 0.44), 0.13)], BEAR, AT)
    # the other mapped ruins on the plaza: their real outlines as stepped stone platforms, heights by eye
    d = bmesh.new()
    here = os.path.dirname(os.path.abspath(__file__))
    for q in json.load(open(os.path.join(here, "map", "osm.json")))["buildings"]:
        c = V((sum(p[0] for p in q["p"]) / len(q["p"]), sum(p[1] for p in q["p"]) / len(q["p"]), 0))
        if q.get("name") == "Templo de Kukulk\u00e1n" or not (c.length < 262 and c.y > -60 and c.x > -200):
            continue
        h = {"Templo de los Guerreros": 11, "Templo de los Jaguares": 8, "Templo de las Grandes Mesas": 6, "Plataforma de Venus": 4}.get(q.get("name"), 3)
        ring = [V((p[0], p[1], 0)) for p in q["p"]]
        if sum(p.x * r.y - r.x * p.y for p, r in zip(ring, ring[1:] + ring[:1])) < 0:
            ring.reverse()
        n = max(1, round(h / 2.5))
        for k in range(n):
            loft(d, [[c + (p - c) * (1 - 0.12 * k) + V((0, 0, z)) for p in ring] for z in ((-0.4 if k == 0 else h * k / n), h * (k + 1) / n)], 0 if k % 2 == 0 else 1)
    done("cz_ruins", d, [stone, panel, step, dark])
    return {"height": H}
