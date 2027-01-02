"""python3 tools_trees.py P: after pf web, give the photo look's trees varied greens, darker and bluer with distance.
The page has one green for all, so this changes the built web/index.html. Run it again after each pf web."""
import os, sys
os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
html = open('web/index.html', encoding='utf-8').read()
if 'ttTone' not in html:
    flat = 'new THREE.Color(0.75 + 0.6 * r, 0.8 + 0.45 * r, 0.7 + 0.5 * r)'
    old = 'else im.setColorAt(j, col.setRGB(0.75 + 0.6 * r, 0.8 + 0.45 * r, 0.7 + 0.5 * r));'
    assert html.count(old) == 1 and html.count(flat) == 1, 'the tree colour code in the page has changed'
    html = html.replace(old, 'else im.setColorAt(j, col.copy(ttTone(T[i * 5], T[i * 5 + 1], r)));').replace(flat, 'ttTone(T[i * 5], T[i * 5 + 1], r)')
    tone = ('const ttTone = (x, y, r) => { const T4 = [[0.42, 0.50, 0.62], [0.72, 0.68, 0.70], [1.0, 0.82, 0.60], [0.55, 0.66, 0.92]], '
            'p = 0.5 + 0.5 * Math.sin(x * 0.043 + 2.0 * Math.sin(y * 0.031)) * Math.cos(y * 0.037), '
            'k = T4[Math.min(3, Math.floor((0.6 * ((r * 7.31) % 1) + 0.4 * p) * 4))], '
            'f = Math.min(1, Math.max(0, (Math.hypot(x, y) - 150) / 600)), v = 0.85 + 0.3 * r; '
            'return new THREE.Color(k[0] * v * (1 - 0.3 * f), k[1] * v * (1 - 0.18 * f), k[2] * v * (1 + 0.3 * f)); };\n')
    at = html.index('const TREES = [], TREE_UP = new Map()')
    html = html[:at] + tone + html[at:]
    open('web/index.html', 'w', encoding='utf-8').write(html)
    print('trees: tones set')
