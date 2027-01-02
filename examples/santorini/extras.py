"""Run after pf web. The page's sky is a pale desert sky under fair-weather cloud. Santorini in summer is a clear deep blue,
and white lime wash needs the full sun, so this changes three lines of the exported page: the weather it opens in
and the three sky colours. Everything stays selectable in the menu."""
import os

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "index.html")
s = open(F, encoding="utf-8").read()
for old, new in (("META.look.weather) || 'fair'", "META.look.weather) || 'clear'"),
                 ("vec3 hor = vec3(0.60, 0.69, 0.76), mid = vec3(0.26, 0.45, 0.74), zen = vec3(0.07, 0.21, 0.58);",
                  "vec3 hor = vec3(0.46, 0.66, 0.90), mid = vec3(0.13, 0.36, 0.80), zen = vec3(0.03, 0.14, 0.56);"),
                 ("new THREE.Color().setRGB(0.60, 0.69, 0.76)", "new THREE.Color().setRGB(0.46, 0.66, 0.90)")):
    if old in s:
        s = s.replace(old, new)
    elif new not in s:
        raise SystemExit("extras: the page no longer holds: " + old)
open(F, "w", encoding="utf-8").write(s)
print("extras: clear sky")
