"""python3 tools_relief.py P: after pf relief, mend bad height tiles (a false needle 7 km high about 15 km east)."""
import os, shutil, sys
import numpy as np
os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
d = dict(np.load('map/relief.npz'))
v, f = d['v'], d['f']
near = [set() for _ in range(len(v))]
for a, b, c in f:
    near[a] |= {b, c}; near[b] |= {a, c}; near[c] |= {a, b}
fixed = 0
for _ in range(20):
    bad = [i for i in range(len(v)) if near[i] and v[i, 2] - np.median(v[list(near[i]), 2]) > 500]
    if not bad:
        break
    for i in bad:
        v[i, 2] = np.median(v[list(near[i]), 2])
    fixed += len(bad)
np.savez_compressed('map/relief.npz', **d)
print('relief: %d bad points mended, highest now %.0f m over the pin' % (fixed, v[:, 2].max()))
