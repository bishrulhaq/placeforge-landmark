"""Run after every `pf web`: three small changes to the built page that the engine has no setting for.
1. The sea goes smoothly from pale turquoise at the beach to deep blue: the distance to land is drawn into one small picture that the
   water's own shader reads (the page's coast sea has one colour only).
2. The page opens under a clear sky.
3. The far skyline of central Dubai is drawn as a pale blue shape, so the haze does not swallow it at 11 km.
Needs shapely, numpy and Pillow."""
import base64, io, json, os
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, box
from shapely.ops import split, unary_union
from PIL import Image

os.chdir(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open("map/osm_full.json"))
coast = max((c["p"] for c in d["coast"]), key=len)
line = [(coast[0][0] + 30000, coast[0][1] + 30000)] + [tuple(q) for q in coast] + [(coast[-1][0] - 30000, coast[-1][1] - 30000)]
R, N = 3000.0, 768
parts = list(split(box(-9000, -9000, 9000, 9000), LineString(line)).geoms)
land = [p for p in parts if p.contains(shapely.Point(1500, -900))][0]
solid = unary_union([land, Polygon(json.load(open("site.json"))["island"])]).simplify(2.0)
xs = (np.arange(N) + 0.5) / N * 2 * R - R
X, Y = np.meshgrid(xs, xs)                                   # row 0 = south, as a texture is read
shapely.prepare(solid)
dist = shapely.distance(shapely.points(X.ravel(), Y.ravel()), solid).reshape(N, N)
img = Image.fromarray((np.clip(dist / 900.0, 0, 1) ** 0.5 * 255).astype(np.uint8)[::-1], "L")
buf = io.BytesIO()
img.save(buf, "PNG", optimize=True)
url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

page = open("web/index.html").read()


def sub(old, new):
    global page
    assert page.count(old) == 1, ("the page has changed, not found once: " + old, page.count(old))
    page = page.replace(old, new)


sub("uniform float uT, uKind, uNight, uReflOn, uRain, uIce, uFoam, uFloe, uMurk, uWy;", "uniform sampler2D uSea; uniform float uT, uKind, uNight, uReflOn, uRain, uIce, uFoam, uFloe, uMurk, uWy;")
sub("const U = { uFoam: { value: SW('foam') ? surf : 0 },", "const U = { uSea: { value: PF_SEA }, uFoam: { value: SW('foam') ? surf : 0 },")
sub("if (uKind < 1.5) pfBody = mix(pfBody, uDeep * 0.7, smoothstep(0.5, 1.0, vary) * 0.4 * dep);",
    "if (uKind < 0.5) pfBody = mix(pfBody, uDeep * 0.7, smoothstep(0.5, 1.0, vary) * 0.4 * dep);\n"
    "            if (uKind > 0.5 && uKind < 1.5) { float s = texture2D(uSea, p / " + str(2 * R) + " + 0.5).r; s = s * s * 900.0;      /* metres from land */\n"
    "              vec3 c = mix(vec3(0.19, 0.60, 0.47), vec3(0.020, 0.36, 0.34), smoothstep(0.0, 110.0, s));\n"
    "              c = mix(c, vec3(0.006, 0.150, 0.215), smoothstep(80.0, 380.0, s)); c = mix(c, uDeep, smoothstep(300.0, 850.0, s));\n"
    "              pfBody = c * (0.95 + 0.10 * vary); }")
sub("function material(info) {", "const PF_SEA = new THREE.TextureLoader().load('" + url + "'); PF_SEA.colorSpace = THREE.NoColorSpace;\n"
    "function material(info) {\n"
    "  if (info.name.startsWith('bk_')) { const m = new THREE.MeshBasicMaterial({ fog: false }), day = new THREE.Color().setRGB(...info.color), dusk = new THREE.Color().setRGB(0.05, 0.05, 0.09);\n"
    "    m.color.copy(day); nightHooks.push(nf => m.color.copy(day).lerp(dusk, nf)); return m; }")
sub("(DIO ? 'clear' : WC ? 'fair' : '') || saved.name ||", "(DIO ? 'clear' : WC ? 'fair' : '') || saved.name || 'clear' ||")
sub("vec3 hor = vec3(0.60, 0.69, 0.76), mid = vec3(0.26, 0.45, 0.74), zen = vec3(0.07, 0.21, 0.58);",
    "vec3 hor = vec3(0.50, 0.66, 0.82), mid = vec3(0.17, 0.40, 0.80), zen = vec3(0.04, 0.16, 0.58);")
open("web/index.html", "w").write(page)
print("finish: sea picture %d KB, %.0f%% water, page %.1f MB" % (len(url) // 1000, 100 * (dist > 0).mean(), len(page) / 1e6))
