"""Maha Wizaya Pagoda (1980s) across the road to the south-east, on its mapped place. Its height is not
published in what I read: 45 m here is an estimate, and the shape is simple on purpose."""
import bmesh, json, math, os
from mathutils import Vector as V
import pf_core as pf
from kit22 import *


def build(mp):
    x, y = 291.0, -385.0
    g = pf.gz(x, y) if pf.TERRAIN else 0.0
    gold = mat("nb_gold", (0.95, 0.58, 0.09), 0.32, 0.7, (1.0, 0.43, 0.03), 0.3)
    white = mat("nb_white", (0.78, 0.76, 0.70), 0.7, 0.0, (1.0, 0.86, 0.62), 0.2)
    green = mat("nb_green", (0.035, 0.17, 0.095), 0.55)
    b = bmesh.new()
    a0, a1 = 22.5, 382.5
    lathe(b, [(44, g - 2), (44, g + 5), (41, g + 5.4)], x, y, 8, 1, False, a0, a1)
    lathe(b, [(45, g + 5), (33, g + 9)], x, y, 8, 2, False, a0, a1)
    lathe(b, [(31, g + 7), (31, g + 13), (25, g + 13.5), (25, g + 16), (20, g + 16.5), (20, g + 18)], x, y, 8, 0, False, a0, a1)
    lathe(b, [(19, g + 18), (16, g + 20), (14.5, g + 24), (12, g + 27.5), (9, g + 29), (7, g + 30), (5.5, g + 31), (4, g + 34), (3, g + 35),
              (2.4, g + 38), (2.8, g + 39), (1.2, g + 41.5), (2.0, g + 42), (0.4, g + 43.5), (0.05, g + 45)], x, y, 32, 0, True)
    pf.mesh_obj("nb_maha_wizaya", b, [gold, white, green])

    footbridges()


def footbridges():
    """The small mapped footbridges over the water: plain timber decks at the heights place.json "decks" gives."""
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))
    wood = mat("nb_plank", (0.17, 0.08, 0.035), 0.8)
    b = bmesh.new()
    for deck in d.get("decks", []):
        line = [V(q) for q in deck["line"]]
        for a, c in zip(line, line[1:]):
            t = V((c.x - a.x, c.y - a.y, 0)).normalized()
            o = V((-t.y, t.x, 0)) * 1.5
            p, q = a - t * 0.8, c + t * 0.8
            top = [p - o, q - o, q + o, p + o]
            loft(b, [[v + V((0, 0, -0.35)) for v in top], [v + V((0, 0, -0.06)) for v in top]], 0)
    pf.mesh_obj("nb_footbridges", b, [wood])
