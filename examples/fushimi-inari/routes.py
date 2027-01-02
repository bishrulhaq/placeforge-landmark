"""The torii paths, as mapped in OpenStreetMap (metres east and north of the pin), smoothed and resampled."""
import math

# Senbon Torii: the two rows side by side (OSM ways 260121328 and 377968455, named Senbon Torii on the map)
SENBON_OUT = [(190, -18), (198, -29), (213, -52), (219, -59), (225, -64), (237, -69), (250, -70)]
SENBON_BACK = [(250, -70), (250, -67), (242, -68), (235, -66), (228, -57), (221, -45), (210, -36), (197, -23), (190, -18)]
# the path behind the main halls up to the fork (OSM ways 105449724 and 260121354)
APPROACH = [(117, 18), (118, 9), (119, 2), (124, 2), (143, 3), (155, 0), (170, -7), (186, -15)]
# from the Okusha up the hill towards Yotsutsuji (mapped footways)
MOUNTAIN = [(250, -70), (253, -31), (261, -41), (266, -43), (280, -45), (288, -49), (298, -50), (309, -56), (314, -57), (329, -48), (332, -48), (357, -61),
            (364, -63), (370, -67), (376, -72), (383, -77), (401, -88), (439, -99), (484, -111), (507, -105), (538, -95), (550, -94), (568, -89), (575, -89),
            (599, -102), (606, -103), (630, -108), (637, -109), (656, -111), (677, -128), (687, -134), (699, -150)]


def smooth(pts, step=0.25):
    """Catmull-Rom through the mapped points, then points every `step` metres."""
    P = [pts[0]] + pts + [pts[-1]]
    fine = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(4, int(math.dist(p1, p2) * 4))
        for k in range(n):
            t = k / n
            fine.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t +
                                     (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    fine.append(pts[-1])
    out, carry = [fine[0]], 0.0
    for a, b in zip(fine, fine[1:]):
        d = math.dist(a, b)
        while carry + d >= step:
            t = (step - carry) / d
            a = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append(a)
            d, carry = math.dist(a, b), 0.0
        carry += d
    return out


def at(line, s, step=0.25):
    """(x, y, heading) at s metres along a smoothed line."""
    i = max(0, min(len(line) - 2, int(s / step)))
    a, b = line[i], line[i + 1]
    t = max(0.0, min(1.0, s / step - i))
    j, k = max(0, i - 2), min(len(line) - 1, i + 3)
    h = math.atan2(line[k][1] - line[j][1], line[k][0] - line[j][0])
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h


def near(line, x, y):
    return min(math.hypot(x - a, y - b) for a, b in line)


ROWS = {"out": smooth(SENBON_OUT), "back": smooth(SENBON_BACK[::-1]), "approach": smooth(APPROACH), "mountain": smooth(MOUNTAIN)}
