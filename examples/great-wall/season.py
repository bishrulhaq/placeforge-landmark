"""Run after pf web: puts the far hills and the ground in the same season as the near woods.

The viewer drapes one summer satellite colour over the far country and its seasons barely change it, so in winter
the far ridges stayed bright green behind bare near slopes. This edits the built page only (web/index.html):
in the winter and bare seasons green ground turns the brown-grey of leaf litter and bare woods, near and far;
in autumn the far woods turn olive and rust. Summer is untouched.
"""
import os
import sys

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "index.html")
MARK = "c = mix(c, rock, pfRock);"
ADD = """
            { float pg = smoothstep(0.80, 1.10, c.g / max(c.r, 1e-3)), pl = dot(c, vec3(0.3, 0.6, 0.1));
              float pa = vnoise(vec3(gp * 0.035, 14.0)) * 0.6 + vnoise(vec3(gp * 0.6, 15.0)) * 0.4;
              if (uBar > 0.002) { float pk = vnoise(vec3(gp * 2.6, 16.0)), pf2 = 1.0 - smoothstep(0.15, 0.9, gw);
                vec3 br = (pl * 0.9 + 0.012) * mix(vec3(1.55, 1.00, 0.66), vec3(1.22, 1.04, 0.86), pa) * (0.72 + 0.56 * pa) * (1.0 + (pk - 0.5) * 0.9 * pf2);
                c = mix(c, br, uBar * pg); }
              if (uAut > 0.002) c = mix(c, pl * mix(vec3(1.9, 0.95, 0.30), vec3(1.15, 1.08, 0.45), pa), uAut * pg * 0.6); }"""


def main():
    s = open(PAGE, encoding="utf-8").read()
    if "float pg = smoothstep(0.80, 1.10" in s:
        return print("season: already applied")
    if s.count(MARK) != 1:
        sys.exit("season: the viewer's season shader has changed (marker found %d times)" % s.count(MARK))
    open(PAGE, "w", encoding="utf-8").write(s.replace(MARK, MARK + ADD))
    print("season: far hills and ground follow the season")


if __name__ == "__main__":
    main()
