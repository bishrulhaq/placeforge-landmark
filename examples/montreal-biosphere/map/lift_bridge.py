"""Take the Pont Jacques-Cartier's roads out of the map (the engine would lay them flat on the water) and save its centre
line for neighbours.py, which models it at its real height. Run after every pf map."""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(D, "osm.json")
m = json.load(open(P)); N = "Pont Jacques-Cartier"
s = sorted((r["p"] for r in m["roads"] if r.get("name") == N and r["k"] == "primary" and r.get("bridge")), key=lambda p: p[0][0])
if s:
    line = []
    for p in s: line += p if not line else p[1:]
    json.dump(line, open(os.path.join(D, "jc_bridge.json"), "w"))
for box in (m, m.get("far") or {}):
    if "roads" in box:
        n = len(box["roads"]); box["roads"] = [r for r in box["roads"] if not (r.get("name") == N and (r.get("bridge") or r["k"] == "construction"))]
        print("bridge roads lifted out:", n - len(box["roads"]))
json.dump(m, open(P, "w"), separators=(",", ":"))
