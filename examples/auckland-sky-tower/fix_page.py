"""python3 fix_page.py PROJECT: after pf web, open the page in clear weather and push the haze back so far land shows."""
import os, sys

f = os.path.join(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)), "web", "index.html")
s = open(f, encoding="utf-8").read()
s = s.replace('"weather":"clear",', '"weather":{"preset":"clear"},').replace("FAR * 2.2", "FAR * 5.0").replace("hor = vec3(0.60, 0.69, 0.76), mid = vec3(0.26, 0.45, 0.74)", "hor = vec3(0.47, 0.65, 0.86), mid = vec3(0.16, 0.39, 0.80)")
open(f, "w", encoding="utf-8").write(s)
