"""Run after every `pf web`: python3 tools/page_fix.py (from the project folder).
Two things the viewer has no setting for: it ignores place.json `look.weather`, and the night sky over a big city is a
warm brown where the photos of the harbour show a deep blue-black."""
import os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "index.html")
s = open(f, encoding="utf-8").read()
SKY = (("vec3 hor = vec3(0.60, 0.69, 0.76), mid = vec3(0.26, 0.45, 0.74), zen = vec3(0.07, 0.21, 0.58);",
        "vec3 hor = vec3(0.34, 0.55, 0.81), mid = vec3(0.11, 0.30, 0.71), zen = vec3(0.028, 0.12, 0.48);"),
       ("outgoingLight += sky * F * 0.8 * (1.0 - 0.92 * pfPan);", "outgoingLight += sky * F * mix(0.17, 0.8, uNight) * (1.0 - 0.92 * pfPan);"))
for old, new in SKY + (("|| (META.weather && META.weather.preset) ||", "|| (typeof META.weather === 'string' ? META.weather : META.weather && META.weather.preset) ||"),
                 ("vec3(0.060, 0.042, 0.035), uSkyG), vec3(0.004, 0.006, 0.018)", "vec3(0.014, 0.019, 0.038), uSkyG), vec3(0.002, 0.004, 0.016)"),
                 ("C(0.060, 0.042, 0.035), skyU.uSkyG.value)", "C(0.014, 0.019, 0.038), skyU.uSkyG.value)")):
    assert old in s or new in s, "the viewer changed, not found: " + old
    s = s.replace(old, new)
open(f, "w", encoding="utf-8").write(s)
print("page fixed")
