"""Solve the Sydney Opera House shells from the west elevation photo cc_38 (Dietmar Rabich, 2019, CC BY-SA 4.0).

Each half shell is a spherical triangle on a sphere of radius 75.2 m (Wikipedia: "sections of a sphere of 75.2 metres
radius"), standing on its pedestal (the pole: Lewis 1973, "Each centre line passes through the pole of the sphere ...
ribs and tile lids radiate from the podium"), cut at the top by the hall's centre plane (the ridge). Its two sides are
great circles through the pedestal: the leading edge (to the tip T) and the back edge (to the back corner K).

Photo -> metres: cc_38 is a near side-on view from the west. Scale k = 0.1367 m/px, from the highest point (67 m above
sea, Wikipedia) 490 px over the water line (row 852). s = metres along the hall axis, north positive, 0 at the podium
outline's south reference (u frame of place.json notes: s = 94.6 - (x - 340) * k, x = 340 is the north end of the
Concert Hall podium at u = 94.6 m in the OpenStreetMap outline); z = metres above the project ground (3 m above sea).

For every shell: unknown sphere centre C = (s, v, z) for the half on the +v side, its pedestal at lateral offset w.
Fit: |C - T| = R, |C - Pd| = R (weighted), and every ridge silhouette point (s, 0, z) at distance R from C.
Writes shells.json (read by landmark.py)."""
import json, math, os
import numpy as np
from scipy.optimize import least_squares

R = 75.2
K_ = 0.1367
HERE = os.path.dirname(os.path.abspath(__file__))
sil = [tuple(map(int, l.split())) for l in open(os.path.join(HERE, 'cc_38_silhouette.txt'))]

def m(x, y):
    return 94.6 - (x - 340) * K_, (852 - y) * K_ - 3.0

# photo readings (full-size cc_38 pixels), see MEASURE.md
SHELLS = {
  # name: tip T, pedestal Pd, back corner K (None = hidden, set on the ridge at s = k_s), ridge columns, w guess, facing
  'A1': dict(T=(378, 522), P=(578, 705), K=None, k_s=48.0, cols=(385, 550), w=26.0, face=+1),
  'A2': dict(T=(555, 462), P=(735, 745), K=None, k_s=30.0, cols=(560, 630), w=22.0, face=+1),
  'A3': dict(T=(684, 362), P=(870, 757), K=(975, 600), cols=(690, 965), w=None, face=+1),
  'A4': dict(T=(1208, 574), P=(1155, 757), K=(975, 600), cols=(990, 1200), w=None, face=-1),
  'R1': dict(T=(1208, 656), P=(1305, 758), K=(1320, 684), cols=(1215, 1315), w=None, face=+1),
  'R2': dict(T=(1505, 658), P=(1405, 775), K=(1320, 684), cols=(1335, 1500), w=None, face=-1),
}

out = {}
for name, d in SHELLS.items():
    T = m(*d['T']); P = m(*d['P'])
    pts = np.array([m(x, y) for x, y in sil if d['cols'][0] <= x <= d['cols'][1]])
    Kp = m(*d['K']) if d['K'] else None

    def res(q):
        cs, cv, cz = q[:3]
        w = d['w'] if d['w'] is not None else q[3]
        C = np.array([cs, cv, cz])
        r = [10 * (np.linalg.norm(C - [T[0], 0, T[1]]) - R), 10 * (np.linalg.norm(C - [P[0], w, P[1]]) - R)]
        if Kp:
            r.append(10 * (np.linalg.norm(C - [Kp[0], 0, Kp[1]]) - R))
        r += list(np.linalg.norm(C[None] - np.c_[pts[:, 0], np.zeros(len(pts)), pts[:, 1]], axis=1) - R)
        if d['w'] is None:
            r.append(0.0 * q[3])
        return r
    best = None
    for cv0 in (-20, -40, -60):
        q0 = [T[0] + 10 * d['face'], cv0, 0.0] + ([] if d['w'] is not None else [18.0])
        s = least_squares(res, q0)
        if s.x[1] < 0 and (d['w'] is not None or s.x[3] > 0) and (best is None or s.cost < best.cost):
            best = s
    cs, cv, cz = best.x[:3]
    w = d['w'] if d['w'] is not None else best.x[3]
    C = np.array([cs, cv, cz])
    if Kp is None:      # hidden back corner: on the ridge circle at s = k_s
        rr = math.sqrt(R * R - cv * cv)
        kz = cz + math.sqrt(max(rr * rr - (d['k_s'] - cs) ** 2, 0))
        Kp = (d['k_s'], kz)
    rmax = float(np.abs(np.array(res(best.x))[2:]).max())
    out[name] = dict(C=[round(float(cs), 3), round(float(cv), 3), round(float(cz), 3)], w=round(float(w), 3),
                     T=[round(T[0], 3), round(T[1], 3)], P=[round(P[0], 3), round(P[1], 3)], K=[round(Kp[0], 3), round(Kp[1], 3)],
                     face=d['face'], fit_max_m=round(rmax, 2), n_ridge_pts=len(pts))
    print(name, out[name])
json.dump(out, open(os.path.join(HERE, 'shells.json'), 'w'), indent=1)
