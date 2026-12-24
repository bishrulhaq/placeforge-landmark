#!/usr/bin/env python3
"""The clocks' arithmetic, in the engine (Python) and in the page (JavaScript), against the same cases.

    python3 tools/test_moving.py

No Blender needed: bpy is stubbed. The page's functions are cut out of viewer/template.html between the
<pf-clock-math> marks and run with node (skipped, and said so, when node is not installed)."""
import datetime, json, math, os, shutil, subprocess, sys, types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name in ("bpy", "bmesh", "mathutils"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["mathutils"].Vector = sys.modules["mathutils"].Matrix = None
sys.path.insert(0, os.path.join(ROOT, "engine"))
import pf_core as pf

# (zone, longitude, UTC instant, local time there)
ZONES = [("Europe/London", -0.12, "2026-06-21T09:10:00", "10:10:00"),       # summer time, +1
         ("Europe/London", -0.12, "2026-12-24T15:30:00", "15:30:00"),       # winter, +0
         ("Europe/London", -0.12, "2026-03-29T00:59:59", "00:59:59"),       # the last second before the clocks go forward
         ("Europe/London", -0.12, "2026-03-29T01:00:00", "02:00:00"),
         ("Asia/Colombo", 79.86, "2026-12-24T15:30:00", "21:00:00"),        # a half-hour zone
         ("Asia/Colombo", 79.86, "2026-06-21T23:47:30", "05:17:30"),
         (None, 79.86, "2026-12-24T15:30:00", "20:30:00")]                   # no zone: 79.86 / 15 -> +5 h
# (local time, step, hour, minute, second hand in degrees clockwise from 12)
HANDS = [("10:10:00", 2.0, 305.0, 60.0, 0.0), ("15:30:00", 2.0, 105.0, 180.0, 0.0), ("21:00:00", 0.0, 270.0, 0.0, 0.0),
         ("00:00:01", 2.0, 1 / 120, 0.0, 6.0), ("05:17:30", 0.0, 158.75, 105.0, 180.0)]
# (date, lat, lon, sun height, bearing): the page and the film must put the dials at the same time for the same sun
SUNS = [("2026-06-21", 51.5, -0.12, 35.0, 215.0), ("2026-12-24", 51.5, -0.12, 35.0, 215.0), ("2026-06-21", 51.5, -0.12, -6.0, 262.0),
        ("2026-03-20", 6.93, 79.86, 20.0, 110.0)]
# (points, width): a stepped cascade with a ledge, a thin Otowa-like stream
FALLS = [([[0, 0, 40], [1, -2, 30], [1, -5, 29.8], [2, -6, 14], [2, -7, 0]], [2.0, 2.5, 3.0, 4.0, 6.0]),
         ([[0, 0, 4.5], [0, -0.7, 0.2]], 0.15)]
# rides: (path, settings): a closed loop, a shuttle with ramps, a one-way flight with a pause, a boat tied up
SQUARE = [(0, 0, 0), (40, 0, 1), (40, 30, 0), (0, 30, 2), (0, 0, 0)]
RIDES = [(SQUARE, {"mode": "loop", "speed": 1.3, "s0": 77.0, "bob": (0.02, 2.7, 1.1)}),
         ([(0, 0, 5), (100, 50, 45), (260, 80, 140)], {"mode": "shuttle", "speed": 10.0, "ramp": 8.0, "dwell": 30.0, "s0": 118.0, "yaw": 0.4}),
         (SQUARE[:4], {"mode": "once", "speed": 10.5, "s0": 3.0, "dwell": 40.0}),
         ([(5, 5, 0), (4, 5, 0)], {"mode": "loop", "speed": 0.0})]
TIMES = [0.0, 3.3, 12.0, 29.9, 47.0, 61.5, 118.0, 300.0, 1234.5]


def ride_record(path, kw):
    cum = [0.0]
    for a, b in zip(path, path[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    return dict({"mode": "loop", "speed": 1.0, "s0": 0.0, "ramp": 1.0, "dwell": 0.0, "yaw": None, "bob": (0, 1, 0)}, path=path, cum=cum, len=cum[-1], **kw)


def seconds(hms):
    h, m, s = (int(x) for x in hms.split(":"))
    return h * 3600 + m * 60 + s


def utc(text):
    return datetime.datetime.fromisoformat(text).replace(tzinfo=datetime.timezone.utc)


def main():
    bad = []

    def check(what, got, want, tol):
        if abs(got - want) > tol:
            bad.append("%s: got %s, want %s" % (what, got, want))

    pf.log = lambda *a: None
    for tz, lon, at, local in ZONES:
        pf.CFG = {"timezone": tz, "lon": lon}
        check("python %s %s" % (tz, at), pf.local_seconds(utc(at)), seconds(local), 0.5)
    for local, step, h, m, s in HANDS:
        a = pf.hand_angles(seconds(local), step)
        for k, want in zip("hms", (h, m, s)):
            check("python %s hand at %s" % (k, local), a[k], want, 0.01)
    suns = []
    for date, lat, lon, el, bearing in SUNS:
        t = pf.sun_time(datetime.date.fromisoformat(date), lat, lon, el, bearing)
        suns.append(t.timestamp() * 1000)
    # known from the almanac: London, 21 June, the sun stands 0 degrees high near 20:13 UTC (21:13 local, refraction apart)
    check("python sunset London 21 June (UTC hours)", (pf.sun_time(datetime.date(2026, 6, 21), 51.5, -0.12, -0.83, 270.0)
          - utc("2026-06-21T00:00:00")).total_seconds() / 3600, 20 + 21 / 60, 0.1)

    node = shutil.which("node")
    if node:
        html = open(os.path.join(ROOT, "viewer", "template.html")).read()
        js = html.split("// <pf-clock-math>", 1)[1].split("// </pf-clock-math>", 1)[0]
        js = js.split("\n", 1)[1] + """
const Z = %s, H = %s, S = %s, sec = x => x.split(':').reduce((a, b) => a * 60 + +b, 0);
console.warn = () => {};
console.log(JSON.stringify({
  zones: Z.map(([tz, lon, at]) => { const ms = Date.parse(at + 'Z'); return ((ms / 1000 + zoneOffset(tz, lon, ms)) %% 86400 + 86400) %% 86400; }),
  hands: H.map(([at, step]) => ['h', 'm', 's'].map(k => handAngle(k, sec(at), step))),
  suns: S.map(([d, lat, lon, el, b]) => sunTime(Date.parse(d + 'T12:00:00Z'), lat, lon, el, b)),
  heights: S.map(([d, lat, lon, el, b]) => sunHeight(sunTime(Date.parse(d + 'T12:00:00Z'), lat, lon, el, b), lat, lon)) }));
""" % (json.dumps(ZONES), json.dumps(HANDS), json.dumps(SUNS))
        got = json.loads(subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout)
        for (tz, lon, at, local), g in zip(ZONES, got["zones"]):
            check("page %s %s" % (tz, at), g, seconds(local), 0.5)
        for (local, step, *want), g in zip(HANDS, got["hands"]):
            for k, w, x in zip("hms", want, g):
                check("page %s hand at %s" % (k, local), x, w, 0.01)
        for case, a, b, h in zip(SUNS, suns, got["suns"], got["heights"]):
            check("page and film sun time %s (ms)" % (case,), b, a, 1000)
            if case[0] != "2026-12-24":                    # 35 degrees is above London's winter noon: clamped
                check("page sun height there %s" % (case,), h, case[3], 0.3)
    falls = 0
    if node:                                                # the fall's shape and mist: film and page must agree
        fsrc = html.split("// <pf-fall-shape>", 1)[1].split("// </pf-fall-shape>", 1)[0].split("\n", 1)[1]
        for pts, w in FALLS:
            falls += 1
            rows, V, F, mist, tube = pf.fall_sheet(pts, w)
            puff = pf.mist_puff(mist[-1], 3, 7.5) if mist else []
            code = fsrc + "const s = fallSheet(%s, %s); console.log(JSON.stringify([s.pos, s.flow, s.idx.length, s.mist.map(m => [m.R, m.n]), s.mist.length ? mistPuff(s.mist[s.mist.length - 1], 3, 7.5, %s) : []]));" % (
                json.dumps(pts), json.dumps(w), json.dumps(pf.WIND_TO))
            pos, flow, nidx, jm, jp = json.loads(subprocess.run([node, "-e", code], capture_output=True, text=True, check=True).stdout)
            want = [c for v in V for c in v[0]]
            check("fall vertices", len(pos), len(want), 0)
            check("fall triangles", nidx, 3 * len(F), 0)
            check("fall shape (m)", max(abs(a - b) for a, b in zip(pos, want)), 0.0, 1e-6)
            check("fall streak time (s)", max(abs(a - b) for a, b in zip(flow[1::4], (v[3] for v in V))), 0.0, 1e-6)
            check("mist sources", len(jm), len(mist), 0)
            check("mist puff", max([abs(a - b) for a, b in zip(jp, puff)] or [0.0]), 0.0, 1e-6)
    if node:                                                # rides: the film and the page put each rider in one place
        rsrc = html.split("// <pf-ride-shape>", 1)[1].split("// </pf-ride-shape>", 1)[0].split("\n", 1)[1]
        for path, kw in RIDES:
            r = ride_record(path, kw)
            page = {"path": [c for p in path for c in p], "mode": r["mode"], "v": r["speed"], "s0": r["s0"], "ramp": r["ramp"], "dwell": r["dwell"], "yaw": r["yaw"], "bob": r["bob"]}
            code = rsrc + "const r = rideInit(%s); console.log(JSON.stringify(%s.map(t => rideState(r, t))));" % (json.dumps(page), json.dumps(TIMES))
            got = json.loads(subprocess.run([node, "-e", code], capture_output=True, text=True, check=True).stdout)
            for t, g in zip(TIMES, got):
                w = pf.ride_state(r, t)
                check("ride %s shown at %s" % (r["mode"], t), int(g is None), int(w is None), 0)
                if g and w:
                    check("ride %s at %s (m, rad)" % (r["mode"], t), max(abs(a - b) for a, b in zip(g, w)), 0.0, 1e-6)
    # a shuttle waits at its stations and never jumps
    sh = ride_record(*RIDES[1])
    sh["s0"] = 0.0
    run = sh["len"] / 10.0 + 8.0
    check("shuttle at the far station", pf.ride_travelled(sh, run + 15.0), sh["len"], 1e-6)
    check("shuttle back home", pf.ride_travelled(sh, 2 * run + 45.0), 0.0, 1e-6)
    steps = [pf.ride_travelled(sh, i * 0.1) for i in range(int(2 * (run + 30.0) * 10) + 50)]
    check("shuttle never jumps (m per 0.1 s)", max(abs(b - a) for a, b in zip(steps, steps[1:])), 1.0, 0.001)
    # thin and low: a round cord and no mist
    tube, mist = pf.fall_sheet(*FALLS[1])[4], pf.fall_sheet(*FALLS[1])[3]
    check("thin stream is a cord", int(tube), 1, 0)
    check("thin low stream has no mist", len(mist), 0, 0)
    for b in bad:
        print("FAIL", b)
    print("moving: %d zone, %d hand, %d sun, %d fall, %d ride cases; %s; %s" % (len(ZONES), len(HANDS), len(SUNS), falls, len(RIDES),
          "python and page" if node else "python only (no node: page NOT tested)", "%d failed" % len(bad) if bad else "all pass"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
