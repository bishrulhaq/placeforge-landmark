"""Run after `pf web`: python3 web_extras.py
The page flies one hot-air balloon by itself (two in the diorama look). At Bagan many fly on a dry-season morning, so
the weather "Fair" gets a light morning haze, and this raises the number, lets them fly at several heights and gives them the colours seen in the photos.
Five of them start in the sky of the hero view. It also adds a thin low mist between the trees (seen from above only, photo look only) and the
line of the far western hills, drawn from map/skyline.json (made by skyline.py)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "web", "index.html")
SKY = json.load(open(os.path.join(HERE, "map", "skyline.json")))["angle_deg"]

# five balloons where the hero view looks: [x, y, height] in metres, set from its camera (distance, place across the frame, angle up)
CAM, TO = (357.0, 372.0, 125.0), (-11.0, 4.0)
L = ((TO[0] - CAM[0]) ** 2 + (TO[1] - CAM[1]) ** 2) ** 0.5
FX, FY = (TO[0] - CAM[0]) / L, (TO[1] - CAM[1]) / L
AT = []
for dist, across, up in ((820, -0.36, 0.9), (1350, 0.10, 1.1), (640, 0.55, -0.4), (1100, 0.84, 1.0), (1900, -0.08, 0.0)):
    side = dist * 0.28 * across
    AT.append([round(CAM[0] + FX * dist + FY * side), round(CAM[1] + FY * dist - FX * side), round(CAM[2] + dist * up * 0.01746)])
HERO = "bl.forEach((b, k) => { const p = %s[k]; if (p) { b.s0 = p[0] * windDir.x + p[1] * windDir.y; b.c0 = -p[0] * windDir.y + p[1] * windDir.x; b.alt = p[2]; } });\n    " % json.dumps(AT)

LAND = """const tick = [];
// Bagan: the far hills on the horizon and a thin morning mist between the trees
if (!TOY) {
  const SKY = %s, R = 14000, pos = [], col = [], idx = [];
  for (let i = 0; i <= SKY.length; i++) { const a = i / SKY.length * 6.283185, h = R * Math.tan(SKY[i %% SKY.length] * 0.017453) + 25, x = R * Math.cos(a), y = R * Math.sin(a);
    pos.push(x, y, -30, x, y, h * 0.35, x, y, h); col.push(1, 1, 1, 0, 1, 1, 1, 0.75, 1, 1, 1, 0.95);
    if (i) for (const j of [0, 1]) { const q = (i - 1) * 3 + j; idx.push(q, q + 3, q + 4, q, q + 4, q + 1); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4)); g.setIndex(idx);
  const hm = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, fog: false, side: THREE.DoubleSide });
  const hills = new THREE.Mesh(g, hm); hills.frustumCulled = false; hills.renderOrder = -2; ZUP.add(hills);
  const N = 1024, SPAN = 6000, cv = document.createElement('canvas'); cv.width = cv.height = N;
  const cx = cv.getContext('2d'), im = cx.createImageData(N, N);
  const hash = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); };
  const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j; u *= u * (3 - 2 * u); v *= v * (3 - 2 * v);
    return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v; };
  const step = (a, b, v) => { const t = Math.min(Math.max((v - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const x = (i / N - 0.5) * SPAN, y = (0.5 - j / N) * SPAN;
    const n = 0.6 * noise(x / 320, y / 140) + 0.4 * noise(x / 90 + 7, y / 60);
    const a = step(0.46, 0.80, n) * step(170, 420, Math.hypot(x + 11, y - 4)) * (1 - step(SPAN * 0.36, SPAN * 0.5, Math.hypot(x, y)));
    const k = (j * N + i) * 4; im.data[k] = im.data[k + 1] = im.data[k + 2] = Math.round(255 * a); im.data[k + 3] = 255; }
  cx.putImageData(im, 0, 0);
  const tex = new THREE.CanvasTexture(cv), mist = [];
  for (const [z, o, du] of [[4.0, 0.34, 0], [7.5, 0.22, 0.013], [11.0, 0.12, -0.017]]) {
    const t = du ? tex.clone() : tex; t.offset.set(du, du * 0.6);
    const m = new THREE.MeshBasicMaterial({ color: 0xffffff, alphaMap: t, transparent: true, depthWrite: false, opacity: o });
    const p = new THREE.Mesh(new THREE.PlaneGeometry(SPAN, SPAN), m); p.position.z = z; p.renderOrder = -1; ZUP.add(p); mist.push([p, m, o]); }
  tick.push(() => {
    hm.color.setRGB(HOR[0] * 0.62, HOR[1] * 0.74, HOR[2] * 0.96);
    const k = THREE.MathUtils.smoothstep(camera.position.y, 25, 90);
    for (const [p, m, o] of mist) { m.color.setRGB(HOR[0] * 1.06, HOR[1] * 1.06, HOR[2] * 1.08); m.opacity = o * k; p.visible = k > 0.01; } });
}
""" % json.dumps(SKY, separators=(",", ":"))
s = open(F, encoding="utf-8").read()
# the trees stand a little in the ground (done here: a height sent for each of 60,000 trees would add a megabyte to the page)
SINK = "for (let i = 0; i < D.trees.length / 5; i++) { const s = { 0: 2.1, 1: 1.6, 6: 5.4 }[Math.round(D.trees[i * 5 + 3])]; if (s) TREE_UP.set(i, GZ(D.trees[i * 5], D.trees[i * 5 + 1]) - s * D.trees[i * 5 + 2]); }\n"

EDITS = [("buildMasks(D.buf, D.trees);", SINK + "buildMasks(D.buf, D.trees);"),
         ("const tick = [];\n", LAND),
         ("const RW = RG * 1.1, st = { d: 0, t: null };", HERO + "const RW = RG * 1.1, st = { d: 0, t: null };"),
         ("fair:   { cover: 0.50, cirrus: 0.45, haze: 0.06, sun: 0.97, fill: 1.08, fog: 1.00, soft: 1.8 }", "fair:   { cover: 0.16, cirrus: 0.30, haze: 0.34, sun: 1.05, fill: 1.05, fog: 0.80, soft: 2.0 }"),      # a light dry-season morning haze
         ("const nB = DIO ? 2 : 1;", "const nB = 24;"),
         ("alt: Math.max(300 + 200 * rr(k, 33), maxTop + 55)", "alt: Math.max(70 + 250 * rr(k, 33), maxTop + 12)"),
         ("d = RG * (0.1 + 0.5 * rr(k, 32))", "d = RG * (0.07 + 0.42 * rr(k, 32))"),
         ("const seed = [...(META.name || '')]", "looks.splice(0, 4, (g, r) => r > 6 && r < 9 ? YELLOW : [0.23, 0.012, 0.028], (g, r) => r > 6 && r < 9 ? WHITE : [0.23, 0.012, 0.028], (g, r) => (r < 5 ? YELLOW : r < 7 ? ORANGE : [0.23, 0.012, 0.028]), (g, r) => g % 4 < 2 ? RED : YELLOW);\n    const seed = [...(META.name || '')]")]
for old, new in EDITS:
    if new in s:
        continue
    if old not in s:
        raise SystemExit("web_extras: not found in the page: " + old)
    s = s.replace(old, new, 1)
open(F, "w", encoding="utf-8").write(s)
print("web_extras: balloons, mist and hills set")
