"""Run after `pf map`: drop waterways the map marks as tunnels (ditches and moats covered over long ago). Traffic drives on them."""
import json, os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "osm.json")
d = json.load(open(f))
for part in (d, d.get("far") or {}):
    part["waterways"] = [w for w in part.get("waterways", []) if not w.get("tunnel")]
# and the narrow ornamental basin in the housing block to the north, which the map lays across a driveway
for part in (d, d.get("far") or {}):
    part["water"] = [w for w in part.get("water", []) if not (w.get("p") and min(q[1] for q in w["p"]) > 550 and max(q[1] for q in w["p"]) < 800 and min(q[0] for q in w["p"]) > -420 and max(q[0] for q in w["p"]) < -340)]
json.dump(d, open(f, "w"), separators=(",", ":"))
