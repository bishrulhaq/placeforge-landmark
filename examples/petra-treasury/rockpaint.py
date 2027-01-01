"""Run after `pf web`. Swaps the viewer's rock drawing, in this page only, for Petra's banded sandstone, and softens the moon shadows.
Colour is worked out for every pixel from its place in the world, so no patch or face edges show."""
import math, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import canyon as C

page = pathlib.Path(__file__).parent / "web" / "index.html"
SHADER = r"""function rockShader(m, R) {
  m.onBeforeCompile = sh => { worldVaryings(sh, '', PF_ROCK); matte(sh);
    sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
      { vec3 P = vec3(vW.x, vW.y, -vW.z); float fw = length(fwidth(vW));
        float u = dot(P.xz, vec2(RX, RY)), o = dot(P.xz, vec2(NX, NY));
        float wp = fbm(vW * vec3(0.035, 0.02, 0.035)), wq = fbm(vW * vec3(0.13, 0.09, 0.13) + 7.0);
        float s = vW.y + 0.10 * P.x - 0.06 * P.z + 12.0 * (wp - 0.5) + 4.5 * (wq - 0.5) + 2.2 * (fbm(vW * vec3(0.45, 0.25, 0.45) + 3.0) - 0.5);      // tilted, wavy beds
        float a = vnoise(vec3(s * 0.17, 1.3, 2.7)), b = vnoise(vec3(s * 0.43, 8.1, 4.2)), d = vnoise(vec3(s * 1.35, 3.3, 9.4));
        vec3 c = vec3(0.47, 0.150, 0.100);                                                     // rose
        c = mix(c, vec3(0.62, 0.235, 0.075), smoothstep(0.38, 0.66, a));                       // orange
        c = mix(c, vec3(0.64, 0.390, 0.225), smoothstep(0.52, 0.82, b));                       // cream
        c = mix(c, vec3(0.215, 0.125, 0.140), smoothstep(0.52, 0.82, vnoise(vec3(s * 0.29, 5.0, 1.0))) * 0.75);   // grey violet
        float thin = 1.0 - smoothstep(0.25, 0.9, fw);
        c *= 1.0 + (d - 0.5) * 0.42 * thin + (wq - 0.5) * 0.28;
        float l1 = vnoise(vec3(s * 2.4, 6.6, 0.4)), l2 = vnoise(vec3(s * 1.05, 2.2, 7.7)), near1 = 1.0 - smoothstep(0.12, 0.6, fw);
        c *= 1.0 - 0.20 * smoothstep(0.60, 0.76, l1) * near1 - 0.14 * smoothstep(0.62, 0.72, l2) * thin;      // thin dark beds
        c = mix(c, vec3(0.66, 0.43, 0.27), 0.3 * smoothstep(0.66, 0.78, vnoise(vec3(s * 1.7, 9.0, 3.0))) * thin);   // thin pale ones
        float mo = fbm(vW * vec3(0.9, 0.55, 0.9) + 11.0);
        c *= 1.0 + (mo - 0.5) * 0.55 * (1.0 - smoothstep(0.3, 1.2, fw));
        float by = (1.0 - smoothstep(17.0, 38.0, abs(u))) * (1.0 - smoothstep(12.0, 22.0, o)) * smoothstep(-16.0, -6.0, o);      // the weathered face round the Treasury
        vec3 worn = mix(vec3(0.265, 0.138, 0.095), vec3(0.45, 0.225, 0.130), smoothstep(0.3, 0.75, a)) * (0.88 + 0.24 * wp);
        c = mix(c, worn, 0.84 * by);
        c *= 1.0 + (vnoise(vec3(vW.x * 2.1, vW.y * 0.12, vW.z * 2.1)) - 0.5) * 0.30 * by * (1.0 - smoothstep(0.15, 0.6, fw));
        float st = vnoise(vec3(vW.x * 0.34, vW.y * 0.011, vW.z * 0.34) + 9.0) * 0.6 + vnoise(vec3(vW.x * 1.25, vW.y * 0.05, vW.z * 1.25)) * 0.4;
        c = mix(c, vec3(0.075, 0.048, 0.048), smoothstep(0.46, 0.76, st) * smoothstep(2.0, 36.0, vW.y) * (0.52 + 0.22 * by));   // water stains from the top
        float sq = smoothstep(34.0, 48.0, P.x); c = mix(c, c * vec3(0.40, 0.33, 0.33), sq);
        float pit = vnoise(vW * vec3(3.2, 6.0, 3.2)) * 0.6 + vnoise(vW * vec3(9.0, 14.0, 9.0)) * 0.4;
        c *= 1.0 + (pit - 0.5) * 0.24 * (1.0 - smoothstep(0.04, 0.2, fw));                                         // the Siq: dark, varnished walls
        float g = vnoise(vW * 2.4);
        c *= 1.0 + (g - 0.5) * 0.14 * (1.0 - smoothstep(0.08, 0.35, fw));
        pfRockM = 0.0; pfRockT = vec3(0.0);
        pfRockH = (fbm(vW * vec3(0.30, 0.16, 0.30)) * 1.6 + d * 0.30 * thin + smoothstep(0.55, 0.75, l2) * 0.22 * thin + mo * 0.40 * near1 + b * 0.35 + vnoise(vW * vec3(1.6, 3.4, 1.6)) * 0.16 * (1.0 - smoothstep(0.08, 0.3, fw))) * (1.0 - 0.7 * by);
        diffuseColor.rgb = c; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { float kb = 1.0 - smoothstep(0.6, 3.0, length(fwidth(vW)));
        vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition), r1 = cross(dy, normal), r2 = cross(normal, dx); float det = dot(dx, r1);
        vec3 gr = sign(det) * (dFdx(pfRockH) * r1 + dFdy(pfRockH) * r2);
        if (abs(det) > 1e-12) normal = normalize(abs(det) * normal - 0.75 * kb * gr); }`); };
  m.customProgramCacheKey = () => 'petrarock';
}
"""
for k, v in (("RX", C.R[0]), ("RY", C.R[1]), ("NX", C.N[0]), ("NY", C.N[1])):
    SHADER = SHADER.replace(k, "%.5f" % v)
t = page.read_text()
if "'petrarock'" in t:
    sys.exit("already painted")
t, n = re.subn(r"function rockShader\(m, R\) \{.*?(?=// Clear glazing)", lambda _: SHADER, t, count=1, flags=re.S)
moon = "sun.shadow.intensity = 1; sun.shadow.radius = 4;"
assert n == 1 and t.count(moon) == 1, "the viewer has changed: look at rockpaint.py"
page.write_text(t.replace(moon, "sun.shadow.intensity = 0.5; sun.shadow.radius = 11;"))
print("rockpaint: ok")
