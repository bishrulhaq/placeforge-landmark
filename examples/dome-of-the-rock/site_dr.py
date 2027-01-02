"""Shared places and heights for landmark.py and neighbours.py (metres east and north of the pin)."""
import math
import pf_core as pf

C = (-8.0, -2.5)            # centre of the shrine, from the mapped octagon
NORTH = 351.0               # compass bearing of its north face, from the mapped octagon
PLAT = 4.0                  # the raised platform above the esplanade
SIDE = 20.59                # one side of the octagon (Creswell)
APO = SIDE / 2 / math.tan(math.radians(22.5))
# the esplanade and the Western Wall Plaza, from the map
ESPL = [(155, 244), (-157, 211), (-153, 193), (-126, 42), (-97, -121), (-90, -158), (-72, -262), (-71, -264), (206, -217)]
PLAZA = [(-172, -204), (-167, -231), (-146, -221), (-134, -253), (-128, -251), (-135, -197), (-121, -179), (-92, -172), (-97, -121), (-119, -126), (-179, -145)]
PLAZA_Z = -14.0
# the platform's edge, simplified from the mapped outline
PLATFORM = [(75, -54), (76, -64), (55, -69), (55, -56), (42, -58), (13, -65), (-1, -66), (-18, -69), (-47, -70), (-52, -65), (-56, -55), (-62, -25),
            (-42, -22), (-44, -8), (-65, -12), (-68, 8), (-71, 22), (-82, 71), (-80, 73), (-64, 74), (-66, 91), (-53, 93), (-29, 94), (-2, 99), (30, 103), (71, 108),
            (71, 59), (73, 18), (75, -22)]


def inside(poly, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


def edge_dist(poly, x, y):
    best = 1e9
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def flatten():
    """The open elevation tiles are coarse and smear the walls of the esplanade into slopes. Make the esplanade and the
    Western Wall Plaza level, and keep the real hills round them (lifted 6 m, as the pin sits on the raised rock)."""
    T = pf.TERRAIN
    if not T or T.get("pf_dome"):
        return
    T["pf_dome"] = True
    for k in ("fine", "coarse"):
        g = T.get(k)
        if not g:
            continue
        z = g["z"]
        for j in range(g["ny"]):
            y = g["y0"] + j * g["step"]
            for i in range(g["nx"]):
                x = g["x0"] + i * g["step"]
                v = float(z[j, i]) + 6.0
                if abs(x) < 320 and -360 < y < 360:
                    behind = -180.0 < y < -121.5 and -1.0 < x - (-96.4 + 5.7 * (-121.4 - y) / 36.8 if y > -158.2 else -90.7 + 4.5 * (-158.2 - y) / 21.5) < 5.5
                    if inside(PLAZA, x, y) or behind:
                        v = PLAZA_Z
                    elif inside(ESPL, x, y):
                        v = 0.0
                    else:
                        d = edge_dist(ESPL, x, y)
                        if -222 <= y < -176 and x < -70:
                            v = min(v, -min(12.0, 2.5 * d))
                        elif y < -222 or x > 158 + max(0, y) * -0.02 and y < 260 and x > 150:
                            v = min(v, -min(11.0, 2.0 * d))        # the walls stand free above the ground to the south and east
                        else:
                            v *= min(1.0, d / 30.0)
                        dp = edge_dist(PLAZA, x, y)
                        if dp < 12.0:
                            v = PLAZA_Z + (v - PLAZA_Z) * dp / 12.0
                z[j, i] = v
        g["dry"] = z.copy()
