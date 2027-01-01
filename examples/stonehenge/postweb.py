"""Run after `pf web stonehenge`: adds to web/index.html what the engine cannot draw.

Sarsen skin (warm grey, soft lichen on the weather side, speckle, streaks), mown and worn turf with contact shade round each
stone, a bank and ditch that read, shadows that touch their stones, moonlight on the stones, dark wet grass in rain.
It edits the built page only, and stops with an error if the page no longer has the lines it changes.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stones_plan import STONES

CEN = (1.5, -1.9)
PAGE = os.path.join(HERE, "web", "index.html")
# lintels are off the ground: no shade under their outline
LINTELS = {"101", "102", "105", "107", "122", "130", "152", "154", "158"}
FEET = [[[round(x + CEN[0], 2), round(y + CEN[1], 2)] for x, y in p] for k, p in STONES.items() if k not in LINTELS]

JS = r"""
// ---------------- Stonehenge (postweb.py)
const SH_CEN = [%CEN%], SH_HALF = 75.0, SH_FEET = %FEET%;
const shU = (() => { const N = 2048, cv = document.createElement('canvas'); cv.width = cv.height = N;
  const x = cv.getContext('2d'), k = N / (2 * SH_HALF); x.fillStyle = '#000'; x.fillRect(0, 0, N, N); x.globalCompositeOperation = 'lighter'; x.lineJoin = x.lineCap = 'round';
  for (const P of SH_FEET) { x.beginPath(); P.forEach(([e, n], i) => x[i ? 'lineTo' : 'moveTo']((e - SH_CEN[0] + SH_HALF) * k, (SH_HALF - n + SH_CEN[1]) * k)); x.closePath();
    for (const w of [1.1, 0.75, 0.45, 0.2]) { x.strokeStyle = 'rgb(56,0,0)'; x.lineWidth = w * k; x.stroke(); }
    for (const w of [3.2, 2.2, 1.4, 0.8]) { x.strokeStyle = 'rgb(0,46,0)'; x.lineWidth = w * k; x.stroke(); } }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.NoColorSpace; t.anisotropy = 8; return { value: t }; })();
const SH_TURF = `uniform sampler2D uSh;
vec3 shTurf(vec2 p, vec3 tint) {
  float fw = length(fwidth(p)), fine = 1.0 - smoothstep(0.08, 0.5, fw), mid = 1.0 - smoothstep(0.5, 2.0, fw);
  vec2 q = p - vec2(${SH_CEN[0].toFixed(2)}, ${SH_CEN[1].toFixed(2)});
  float n1 = fbm(vec3(p * 0.06, 1.0)), n2 = fbm(vec3(p * 0.22, 4.0)), n3 = fbm(vec3(p * 0.9, 9.0));
  vec3 c = tint * (0.80 + 0.40 * smoothstep(0.28, 0.72, n1));
  c = mix(c, tint * vec3(1.55, 1.25, 1.25), smoothstep(0.52, 0.74, n2) * 0.55);
  c = mix(c, tint * vec3(0.62, 0.72, 0.65), smoothstep(0.55, 0.75, fbm(vec3(p * 0.13, 12.0))) * 0.5);
  float band = smoothstep(0.35, 0.65, abs(fract(dot(q, vec2(0.76, -0.65)) / 4.4) - 0.5) * 2.0);
  c *= 1.0 + (band - 0.5) * 0.13 * (1.0 - smoothstep(0.8, 2.5, fw));
  c *= 1.0 + (n3 - 0.5) * 0.35 * mid + (vnoise(vec3(p * 9.0, 2.0)) - 0.5) * 0.34 * fine;
  vec2 u = q / ${(2 * SH_HALF).toFixed(1)} + 0.5;
  vec3 s = max(abs(q.x), abs(q.y)) < ${SH_HALF.toFixed(1)} ? texture2D(uSh, u).rgb : vec3(0.0);
  float r = length(q), tread = smoothstep(0.50, 0.70, fbm(vec3(p * 0.16, 21.0)) + 0.10 * (n3 - 0.5)) * (1.0 - smoothstep(22.0, 44.0, r));
  float worn = clamp(tread * 0.85 + s.g * smoothstep(0.35, 0.65, n3) * 0.9, 0.0, 1.0);
  c = mix(c, vec3(0.215, 0.205, 0.095) * (0.85 + 0.3 * n3), worn * 0.75);
  c *= 1.0 - 0.55 * smoothstep(0.05, 0.85, s.r);
  return c; }`;
const SH_NOSHINE = `#include <lights_fragment_end>
  reflectedLight.indirectSpecular *= 1.0 - 0.92 * uWet; reflectedLight.directSpecular *= 1.0 - 0.92 * uWet;
  reflectedLight.directDiffuse *= 1.0 - 0.24 * uWet; reflectedLight.indirectDiffuse *= 1.0 - 0.24 * uWet;`;
function shGrass(m, tint) {
  m.onBeforeCompile = sh => { sh.uniforms.uSh = shU; worldVaryings(sh, '', SH_TURF); matte(sh);
    sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
      diffuseColor.rgb = shTurf(vec2(vW.x, -vW.z), vec3(${tint.join(', ')}));`).replace('#include <lights_fragment_end>', SH_NOSHINE); };
  m.customProgramCacheKey = () => 'shgrass' + tint.join();
}
// round soft dots, one at most to a cell: pits in the stone and crusts of lichen. amount = share of cells that have one
const SH_DOTS = `float shDots(vec3 p, float amount) { vec3 b = floor(p - 0.5); float v = 0.0;
  for (int n = 0; n < 8; n++) { vec3 c = b + vec3(n & 1, (n >> 1) & 1, (n >> 2) & 1);
    if (hash3(c + 5.0) > amount) continue;
    vec3 o = c + 0.5 + 0.7 * (vec3(hash3(c), hash3(c + 17.0), hash3(c + 41.0)) - 0.5); float r = 0.24 + 0.40 * hash3(c + 9.0);
    v = max(v, 1.0 - smoothstep(0.45 * r, r, length(p - o))); }
  return v; }\n`;
function shStone(m, blue) {
  m.onBeforeCompile = sh => { sh.uniforms.uShN = nightU; worldVaryings(sh); matte(sh);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uShN; float shH;').replace('void main() {', SH_DOTS + 'void main() {').replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition), r1 = cross(dy, normal), r2 = cross(normal, dx); float det = dot(dx, r1);
        if (abs(det) > 1e-12) normal = normalize(abs(det) * normal - 0.75 * sign(det) * (dFdx(shH) * r1 + dFdy(shH) * r2)); }`).replace('#include <color_fragment>', `#include <color_fragment>
      { vec3 N = normalize(vNw), P = vW; float fw = length(fwidth(P));
        float fine = 1.0 - smoothstep(0.025, 0.14, fw), mid = 1.0 - smoothstep(0.12, 0.6, fw), steep = 1.0 - smoothstep(0.5, 0.85, abs(N.y));
        float n1 = fbm(P * 0.55), n2 = fbm(P * 1.7 + 7.0), n3 = vnoise(P * 6.0 + 3.0);
        vec3 c = diffuseColor.rgb * vec3(1.13, 1.13, 1.08) * (0.92 + 0.16 * n1) * (0.97 + 0.06 * n2);
        float weather = smoothstep(-0.5, 0.9, dot(vec2(N.x, -N.z), vec2(-0.707, -0.707)));
        float high = smoothstep(1.4, 4.2, P.y);
        mat3 T = mat3(0.00, 0.80, 0.60, -0.80, 0.36, -0.48, -0.60, -0.48, 0.64);      // turned, so the noise shows no grid
        vec3 wp = T * P + 0.35 * vec3(fbm(T * P * 2.3), fbm(T * P * 2.3 + 11.0), fbm(T * P * 2.3 + 23.0));
        float dense = 0.40 * weather + 0.32 * high + 0.25 * smoothstep(0.4, 0.9, N.y);
        float patchy = fbm(wp * 0.8 + 41.0);
        float s1 = smoothstep(0.60, 0.80, fbm(wp * 1.15) + 0.20 * dense), pale = smoothstep(0.58, 0.80, fbm(wp * 1.7 + 77.0));
        float amount = clamp(0.40 + 0.8 * dense + 3.2 * (patchy - 0.46), 0.03, 0.97);
        float sp1 = shDots(wp * 9.0, amount), sp2 = shDots(wp * 19.0 + 7.0, amount), sp3 = shDots(wp * 4.2 + 19.0, amount * 0.45);
        c = mix(c, c * vec3(1.02, 1.06, 0.60), clamp(0.18 + 0.28 * weather + 0.18 * high + 0.5 * s1, 0.0, 1.0) * ${blue ? '0.35' : '0.9'});
        c = mix(c, c * vec3(1.20, 1.20, 1.18), pale * 0.55 * (1.0 - s1));
        c *= 1.0 - 0.20 * smoothstep(0.56, 0.82, fbm(wp * 2.6 + 131.0)) * (0.4 + 0.6 * high);      // grey weathering
        float crust = clamp(sp1 * 0.85 * mid + sp2 * 0.75 * mid + sp3 * 0.5, 0.0, 1.0);
        c = mix(c, c * vec3(0.52, 0.59, 0.34), crust * ${blue ? '0.3' : '0.8'});
        float st = vnoise(vec3(P.x * 3.4, P.y * 0.28, P.z * 3.4)) * 0.65 + vnoise(vec3(P.x * 8.0, P.y * 0.6, P.z * 8.0) + 5.0) * 0.35;
        c *= 1.0 - steep * mid * (0.24 * smoothstep(0.54, 0.74, st) - 0.07 * smoothstep(0.46, 0.26, st));
        // pits: round hollows, drawn into the normal and darkened
        float pit = shDots(T * P * 5.0 + 3.0, 0.08), pit2 = shDots(T * P * 11.0 + 29.0, 0.16);
        shH = (vnoise(T * P * 8.0) * 0.010 + vnoise(T * P * 18.0) * 0.005 * fine - pit * 0.02 - pit2 * 0.007 * fine) * (1.0 - smoothstep(0.08, 0.35, fw));
        c *= 1.0 - mid * (0.30 * pit + 0.22 * pit2 * fine);
        c *= 1.0 + (vnoise(P * 21.0) - 0.5) * 0.16 * fine;
        diffuseColor.rgb = c; }`).replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      totalEmissiveRadiance += diffuseColor.rgb * vec3(0.62, 0.72, 0.95) * uShN * (0.23 + 0.22 * max(dot(normalize(vNw), vec3(-0.35, 0.5, 0.79)), 0.0));`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      reflectedLight.directDiffuse *= 1.0 - 0.44 * uWet; reflectedLight.indirectDiffuse *= 1.0 - 0.44 * uWet;`); };
  m.customProgramCacheKey = () => 'shstone' + blue;
}
"""

EDITS = [
    # the skin of the stones and the banks, before the seasons are added on top
    ("  if (info.rock) rockShader(m, info.rock);\n",
     "  if (info.rock) rockShader(m, info.rock);\n"
     "  if (/^sh_(sarsen|blue)/.test(info.name)) shStone(m, /^sh_blue/.test(info.name));\n"
     "  if (info.name === 'sh_foot_tuft') m.onBeforeCompile = sh => { sh.uniforms.uShN = nightU; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\\nuniform float uShN;')"
     ".replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\\ntotalEmissiveRadiance += diffuseColor.rgb * uShN * 0.22;'); };\n"
     "  if (/^sh_(bank|ditch)/.test(info.name)) shGrass(m, /dry/.test(info.name) ? [0.17, 0.215, 0.062] : /ditch/.test(info.name) ? [0.064, 0.122, 0.022] : [0.145, 0.235, 0.048]);\n"),
    # the lawn: the ground mesh near the stones, shaded as level so that terrain facets do not draw straight lines across it
    ("        vec4 mk = pfMask(p); diffuseColor.rgb *= 1.0 - 0.35 * smoothstep(0.1, 0.8, mk.b); }`); };\n",
     "        vec4 mk = pfMask(p); diffuseColor.rgb *= 1.0 - 0.35 * smoothstep(0.1, 0.8, mk.b); }\n"
     "      diffuseColor.rgb = mix(shTurf(p, vec3(0.108, 0.198, 0.032)), diffuseColor.rgb, smoothstep(62.0, 140.0, length(p)));`)\n"
     "      .replace('#include <lights_fragment_end>', SH_NOSHINE)\n"
     "      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n"
     "      normal = normalize(mix((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz, normal, smoothstep(90.0, 200.0, length(vec2(vW.x, vW.z)))));`);\n"
     "    sh.uniforms.uSh = shU; sh.fragmentShader = sh.fragmentShader.replace('void main() {', SH_TURF + '\\nvoid main() {'); };\n"),
    # the engine tests the ground for depth 0.4 m low, which showed the buried feet of the stones: they seemed to hover
    ("const SINK = 0.4;", "const SINK = 0.05;"),
    # wet days are grey and dim: less exposure and no glow round the bright sky, so nothing turns pale in rain
    ("renderer.toneMappingExposure = 1.15 + 0.15 * nf;", "renderer.toneMappingExposure = (1.15 + 0.15 * nf) * (wx.name === 'rain' ? 0.68 : 1); if (bloom) bloom.strength = wx.name === 'rain' ? 0.0 : 0.2;"),
    # shadows that touch what casts them
    ("sun.shadow.normalBias = 0.6;", "sun.shadow.normalBias = 0.07;"),
    ("sun.shadow.intensity = 1; sun.shadow.radius = 4;", "sun.shadow.intensity = 0; sun.shadow.radius = 1.5;"),
    ("r = Math.min(SR, Math.max(160, dd * 0.8 + 120))", "r = Math.min(SR, Math.max(80, dd * 0.8 + 45))"),
    ("function rockShader(m, R) {", "%JS%\nfunction rockShader(m, R) {"),
]


def main():
    s = open(PAGE, encoding="utf-8").read()
    if "Stonehenge (postweb.py)" in s:
        sys.exit("postweb: this page is already done; run pf web first")
    js = JS.replace("%CEN%", "%s, %s" % CEN).replace("%FEET%", json.dumps(FEET, separators=(",", ":")))
    for old, new in EDITS:
        if s.count(old) != 1:
            sys.exit("postweb: expected one %r, found %d" % (old[:60], s.count(old)))
        s = s.replace(old, new.replace("%JS%", js))
    open(PAGE, "w", encoding="utf-8").write(s)
    print("postweb: done, page %.1f MB" % (os.path.getsize(PAGE) / 1e6))


if __name__ == "__main__":
    main()
