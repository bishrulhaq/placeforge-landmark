"""placeforge engine, look: render settings and devices, sky, sun, haze, clouds, the colour grade and the shared
materials (buildings with windows drawn by the shader, ground, water, foliage, roads)."""
import bpy, bmesh, math, sys
from mathutils import Vector
import pf_core as pf
from pf_core import nd, put, M, VM, mix, sep, comb, noise_t, noise4, ramp, maprange, geo, attr, new_mat, principled, simple_mat, arg, cfg


# Weather presets: one word sets clouds, cloud shadows, sun strength, haze (density and colour) and exposure together.
# look.weather = clear | fair | cloudy | dust, in place.json or per render (pf render P look.weather=cloudy). A key given
# on the command line (look.clouds=0.2) still wins over the preset. sun / haze / exp scale or shift the project's own
# values, so a project's tuning carries over to every weather.
WEATHER = {
    "clear": dict(clouds=0.0, vol=0.0, shadows=False, sun=1.0, haze=1.0, exp=0.0, tint=None, glow=None),
    "fair": dict(clouds=0.4, vol=0.0, shadows=False, sun=1.0, haze=1.0, exp=0.0, tint=None, glow=None),
    "scattered": dict(clouds=0.55, vol=0.7, shadows=True, sun=0.95, haze=0.85, exp=0.0, tint=None, glow=None),   # fair-weather cumulus that cast shadows
    "cloudy": dict(clouds=0.9, vol=1.0, shadows=True, sun=0.55, haze=1.4, exp=0.4, tint=(0.80, 0.84, 0.92), glow=None),
    "dust": dict(clouds=0.12, vol=0.0, shadows=False, sun=0.6, haze=3.8, exp=0.5, tint=(0.80, 0.70, 0.56), glow=1.2),
}


# Styles: one word turns the whole finish from a photograph into another look. look.style = photo (default) |
# diorama, in place.json or per render (pf render P look.style=diorama). A key given on the command line still wins.
# diorama = the miniature, toy-city look: clean painted walls (no weathering, no facade photos), saturated colour,
# soft warm sun with soft shadows, round puffy trees, little haze, no lens grain, and a tilt-shift blur that keeps
# a band across the frame sharp and blurs above and below it, so the city reads as a model on a table.
STYLES = {
    "diorama": {
        "look.weather": "clear",
        "look.saturation": 1.45,
        "look.contrast": 3.0,
        "look.sun_angle": 9.0,
        "look.sky_light": {"mul": 1.6},
        "look.haze": {"mul": 0.12},
        "look.haze_glow": {"mul": 0.5},
        "look.exposure": {"add": -0.05},
        "look.photo.look": "punchy",
        "look.photo.grain": 0.0,
        "look.photo.ca": 0.0,
        "look.photo.vignette": 0.08,
        "look.photo.bloom": 0.05,
        "look.photo.warm": 0.06,
        "look.tilt_shift.blur": 0.011,
        "look.tilt_shift.focus": 0.5,
        "look.tilt_shift.band": 0.09,
        "region.weathering": 0.0,
        "region.water": {"mix": [0.020, 0.095, 0.100], "k": 0.7},     # toward a clean model-lake teal
        "region.water_rough": 0.12,
        "region.facades": [],
        "region.trees_style": "puff",
        "region.trees_faceted": True,
    },
    # watercolour = a painted travel-sketch look: the render is broken into soft brush patches (Kuwahara), its edges
    # wobble and darken where pigment pools, washes vary across the sheet, cold-press paper grain shows through, and
    # the picture fades into bare paper at the border. Muted colour, low contrast, light shadows.
    "watercolour": {
        "look.weather": "fair",
        "look.saturation": 1.12,
        "look.contrast": 3.0,
        "look.sun_angle": 6.0,
        "look.sky_light": {"mul": 1.5},
        "look.haze": {"mul": 0.6},
        "look.exposure": {"add": -0.1},
        "look.photo.look": "mh",
        "look.photo.grain": 0.0,
        "look.photo.ca": 0.0,
        "look.photo.vignette": 0.0,
        "look.photo.bloom": 0.02,
        "look.photo.warm": 0.04,
        "look.paint.amount": 1.0,
        "look.paint.size": 0.0065,
        "look.paint.edges": 0.55,
        "look.paint.wobble": 0.0022,
        "look.paint.paper": 0.06,
        "look.paint.border": 0.10,
        "region.weathering": 0.1,
        "region.facades": [],
        "region.water": {"mix": [0.045, 0.110, 0.150], "k": 0.55},
        "region.trees_style": "puff",
    },
}
STYLES["watercolor"] = STYLES["watercolour"]


def apply_style():
    """look.style: a preset of look and region keys (STYLES). It replaces the project's own values for those keys (a
    photoreal project's contrast and grain would undo the look); only a key given on the command line wins over it.
    Runs before the weather, so the style's weather preset is the one applied."""
    name = str(cfg("look.style", "photo")).lower()
    if name in ("photo", "", "none"):
        return
    st = STYLES.get(name)
    if st is None:
        pf.log("style: unknown '%s' (photo, %s): using photo" % (name, ", ".join(STYLES)))
        return
    given = lambda k: k in pf.ARGS or any(a.startswith(k + ".") for a in pf.ARGS)
    for key, v in st.items():
        if given(key):
            continue
        parts = key.split(".")
        d = pf.CFG
        for p_ in parts[:-1]:
            if not isinstance(d.get(p_), dict):
                d[p_] = {}
            d = d[p_]
        old = d.get(parts[-1])
        if isinstance(v, dict) and "mix" in v:
            if isinstance(old, (list, tuple)) and len(old) == 3:
                d[parts[-1]] = [a + (b - a) * v["k"] for a, b in zip(old, v["mix"])]
            else:
                d[parts[-1]] = list(v["mix"])
            continue
        if isinstance(v, dict) and ("mul" in v or "add" in v):
            def f(x):
                return x * v["mul"] if "mul" in v else x + v["add"]
            if old is None:
                continue
            d[parts[-1]] = {k_: f(x) for k_, x in old.items()} if isinstance(old, dict) else f(old)
        else:
            d[parts[-1]] = v
    pf.log("style: %s" % name)


def style_models(colls):
    """Bring downloaded models (cars, buses, people, trains, boats, the helicopter) into the style, so a photoreal car
    does not sit in a painted or toy city. diorama: toy plastic, no metal, a clear coat, colours pushed up.
    watercolour: matte paint, no metal, no gloss, colours a little drained (the paint finish does the rest)."""
    name = str(cfg("look.style", "photo")).lower()
    if name not in ("diorama", "watercolour", "watercolor"):
        return 0
    seen = set()
    for coll in colls:
        if coll is None:
            continue
        for o in coll.all_objects:
            for slot in getattr(o, "material_slots", []):
                m = slot.material
                if not m or m.name in seen or not m.node_tree:
                    continue
                seen.add(m.name)
                for pr in [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]:
                    I = pr.inputs
                    if float(I["Transmission Weight"].default_value) > 0.5 or float(I["Alpha"].default_value) < 0.6:
                        continue                                    # glass and cut-outs stay as they are
                    I["Metallic"].default_value = 0.0
                    sat = 1.35 if name == "diorama" else 0.85
                    if name == "diorama":
                        I["Roughness"].default_value = 0.32
                        if "Coat Weight" in I:
                            I["Coat Weight"].default_value = 0.6
                    else:
                        I["Roughness"].default_value = 1.0
                        I["Specular IOR Level"].default_value = 0.15
                        if "Coat Weight" in I:
                            I["Coat Weight"].default_value = 0.0
                    bc = I["Base Color"]
                    if bc.links:
                        hs = m.node_tree.nodes.new("ShaderNodeHueSaturation")
                        hs.inputs["Saturation"].default_value = sat
                        m.node_tree.links.new(bc.links[0].from_socket, hs.inputs["Color"])
                        m.node_tree.links.new(hs.outputs[0], bc)
                    else:
                        import colorsys
                        h_, s_, v_ = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, x)) for x in bc.default_value[:3]])
                        bc.default_value = (*colorsys.hsv_to_rgb(h_, min(1.0, s_ * sat), v_), 1.0)
    pf.log("style %s: %d model material(s) restyled (vehicles, people, trains, boats, helicopter)" % (name, len(seen)))
    return len(seen)


def apply_weather():
    name = str(cfg("look.weather", "fair")).lower()
    w = WEATHER.get(name)
    if w is None:
        pf.log("weather: unknown '%s' (clear, fair, scattered, cloudy, dust): using fair" % name)
        name, w = "fair", WEATHER["fair"]
    L = pf.CFG.setdefault("look", {})
    L["weather"] = name
    mine = lambda k: ("look." + k) not in pf.ARGS and not any(a.startswith("look.%s." % k) for a in pf.ARGS)

    def scaled(v, f, add=False):
        if isinstance(v, dict):
            return {k: (x + f if add else x * f) for k, x in v.items()}
        return (v + f) if add else v * f

    if mine("clouds"):
        L["clouds"] = w["clouds"]
        if cfg("look.cloud_amount", None) is not None:      # a project's own amount on top of the weather (place.json)
            L["clouds"] = float(cfg("look.cloud_amount"))
    if mine("cloud_volume"):
        L["cloud_volume"] = w["vol"]
    if mine("cloud_shadows"):
        L["cloud_shadows"] = w["shadows"]
    if mine("sun_strength"):
        L["sun_strength"] = scaled(L.get("sun_strength", 6.0), w["sun"])
    if mine("haze"):
        L["haze"] = scaled(L.get("haze", 0.00005), w["haze"])
    if mine("exposure"):
        L["exposure"] = scaled(L.get("exposure", 0.4), w["exp"], add=True)
    if w["tint"] and mine("haze_tint"):
        L["haze_tint"] = list(w["tint"])
        if pf.tod() == "day":
            L["haze_color"] = [c * 0.95 for c in w["tint"]]
    if w["glow"] and mine("haze_glow"):
        L["haze_glow"] = scaled(L.get("haze_glow", 0.6), w["glow"])
    pf.log("weather: %s (clouds %.2f, volumes %.1f, cloud shadows %s)" % (name, L["clouds"], L["cloud_volume"], L["cloud_shadows"]))


def scene():
    """Empty scene, Cycles on the best device this machine has: Metal on a Mac, OptiX / CUDA on NVIDIA, HIP on AMD,
    oneAPI on Intel Arc, otherwise the CPU. device=CPU|CUDA|OPTIX|HIP|ONEAPI|METAL forces one."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    apply_style()
    apply_weather()
    sc = bpy.context.scene
    sc.frame_start = sc.frame_end = 1
    r = cfg("render")
    sc.render.resolution_x, sc.render.resolution_y = int(arg("w", r["w"])), int(arg("h", r["h"]))
    sc.render.resolution_percentage = int(arg("pct", 100))
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    want = arg("device")
    kinds = (want.upper(),) if want else (("METAL",) if sys.platform == "darwin" else ("OPTIX", "CUDA", "HIP", "ONEAPI"))
    gpu = False
    for kind in kinds:
        if kind == "CPU":
            break
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except Exception:
            continue
        if any(d.type == kind for d in prefs.devices):
            gpu = True
            break
    for d in prefs.devices:
        d.use = gpu and (d.type != "CPU" or sys.platform == "darwin")
    c = sc.cycles
    c.device = "GPU" if gpu else "CPU"
    pf.log("cycles device:", [(d.name, d.type) for d in prefs.devices if d.use] if gpu else "CPU (no supported GPU found)")
    c.samples = int(arg("samples", r["samples"]))
    c.use_adaptive_sampling = True
    c.adaptive_threshold = float(arg("noise", r["noise"]))
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    try:
        c.denoising_use_gpu = gpu          # on a rented GPU the CPU denoise is the bottleneck
    except Exception:
        pass
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 8, 3, 4, 4
    c.volume_bounces = 2
    c.volume_max_steps = 512
    c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False
    c.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"
    look = {"base": "AgX - Base Contrast", "mh": "AgX - Medium High Contrast", "punchy": "AgX - Punchy", "high": "AgX - High Contrast", "none": "None"}
    try:
        sc.view_settings.look = look.get(str(arg("agx", cfg("look.photo.look") or cfg("look.agx"))), "AgX - Punchy")
    except Exception:
        pass
    sc.view_settings.exposure = float(arg("exp", pf.by_tod("look.exposure", 0.4)))
    finish_render(sc, arg("samples") is None and arg("anim") != "1")
    return sc


def dome_clouds(nt, dx, dy, dz, col, strength, cc):
    """Fair-weather sky painted into the world shader, so it costs nothing per frame and shows from any camera height:
    scattered cumulus with a lit side facing the sun and a greyer base, and thin streaky cirrus above them. Both are
    drawn on planes at fixed altitudes (cumulus 1.8 km, cirrus 8 km), so they shrink toward the horizon and thin out
    into the haze there. cc = look.clouds, 0..1 coverage. `strength` is the background strength they are drawn
    under: colours are divided by it, so a cloud keeps its own brightness (sun-lit white) whatever the sky's."""
    t = pf.tod()
    sd = pf.sun_dir()
    sh = math.hypot(sd.x, sd.y) or 1.0
    sx, sy = sd.x / sh, sd.y / sh
    sunk = float(pf.by_tod("look.sun_strength", 6.0))
    k = sunk * float(cfg("look.cloud_gain", 0.30 if t == "day" else 0.20))     # sun-lit cumulus must read brighter than the blue sky around them
    lit_c = {"day": (1.0, 0.975, 0.94), "sunset": (1.0, 0.52, 0.26)}[t]
    sha_c = {"day": (0.74, 0.78, 0.86), "sunset": (0.55, 0.42, 0.48)}[t]      # cumulus bases are light grey, never darker than the sky
    inv = M(nt, "DIVIDE", k, M(nt, "MAXIMUM", strength, 0.02))
    one = comb(nt, inv, inv, inv)
    tt = M(nt, "MAXIMUM", dz, 0.03)
    ux, uy = M(nt, "MULTIPLY", M(nt, "DIVIDE", dx, tt), 1800.0), M(nt, "MULTIPLY", M(nt, "DIVIDE", dy, tt), 1800.0)
    hz = maprange(nt, dz, 0.02, 0.2)                                    # thin out into the haze at the horizon
    wa = math.radians(90.0 - float(cfg("region.wind_bearing", 240)))
    # cirrus, 8 km up, streaked along the wind
    cx_, cy_ = M(nt, "MULTIPLY", M(nt, "DIVIDE", dx, tt), 8000.0), M(nt, "MULTIPLY", M(nt, "DIVIDE", dy, tt), 8000.0)
    ca, sa = math.cos(wa), math.sin(wa)
    cu = M(nt, "MULTIPLY", M(nt, "ADD", M(nt, "MULTIPLY", cx_, ca), M(nt, "MULTIPLY", cy_, sa)), 1.0 / 7000.0)
    cv = M(nt, "MULTIPLY", M(nt, "SUBTRACT", M(nt, "MULTIPLY", cy_, ca), M(nt, "MULTIPLY", cx_, sa)), 1.0 / 1500.0)
    cn = noise_t(nt, comb(nt, cu, cv, 0.3), 1.0, 6.0, 0.62, 1.2)
    cirrus = M(nt, "MULTIPLY", maprange(nt, cn, 0.60 - 0.12 * cc, 0.80, 0.0, 0.42), hz)
    wisp = mix(nt, maprange(nt, cn, 0.55, 0.85), comb(nt, 0.78, 0.86, 1.0) if t == "day" else comb(nt, 0.8, 0.5, 0.4), comb(nt, 1.0, 0.99, 0.96) if t == "day" else comb(nt, 1.0, 0.6, 0.35))
    col = mix(nt, cirrus, col, mix(nt, 1.0, wisp, one, "MULTIPLY"))
    # cumulus, 1.8 km up: puffs with domain-warped edges, clustered by a coarser noise
    thr = 0.66 - 0.17 * cc

    def field(ox, oy):
        px, py = M(nt, "ADD", ux, ox), M(nt, "ADD", uy, oy)
        fine = noise_t(nt, comb(nt, M(nt, "MULTIPLY", px, 1.0 / 620.0), M(nt, "MULTIPLY", py, 1.0 / 620.0), 0.5), 1.0, 6.0, 0.6, 0.7)
        coarse = noise_t(nt, comb(nt, M(nt, "MULTIPLY", px, 1.0 / 3800.0), M(nt, "MULTIPLY", py, 1.0 / 3800.0), 2.0), 1.0, 3.0, 0.5)
        raw = M(nt, "ADD", M(nt, "MULTIPLY", fine, 0.64), M(nt, "MULTIPLY", coarse, 0.36))
        return M(nt, "ADD", 0.5, M(nt, "MULTIPLY", M(nt, "SUBTRACT", raw, 0.5), 2.4))      # noise sits in a narrow band round 0.5: stretch it

    n0, n1 = field(0.0, 0.0), field(sx * 90.0, sy * 90.0)
    dens = M(nt, "MULTIPLY", maprange(nt, n0, thr, thr + 0.09), hz)
    core = maprange(nt, n0, thr, thr + 0.22)
    litf = maprange(nt, M(nt, "ADD", 0.5, M(nt, "MULTIPLY", M(nt, "SUBTRACT", n0, n1), 7.0)), 0.0, 1.0)
    light = maprange(nt, M(nt, "ADD", M(nt, "ADD", M(nt, "MULTIPLY", litf, 0.62), M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, core), 0.45)), 0.1), 0.55, 1.12)
    cc_col = mix(nt, light, comb(nt, *sha_c), comb(nt, *lit_c))
    cc_col = mix(nt, 1.0, cc_col, one, "MULTIPLY")
    return mix(nt, M(nt, "MULTIPLY", dens, 0.96), col, cc_col)


def world(sc):
    """Sky. day: the physical sky (or a gradient matched to the reference photo: look.sky = "gradient"), with the light
    it gives the scene set apart from what the camera sees; sunset: the physical sky with the sun's disc; night: a dark
    gradient, stars and a low city glow."""
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    if not bg.outputs[0].links:
        nt.links.new(bg.outputs[0], (nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")).inputs[0])
    sky = nt.nodes.new("ShaderNodeTexSky")
    for kind in ("MULTIPLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = kind
            break
        except TypeError:
            continue
    s = pf.sun_dir()
    sky.sun_elevation = math.asin(max(-1.0, min(1.0, s.z)))
    sky.sun_rotation = math.atan2(s.x, s.y)
    sky.sun_disc = False
    for k, v in (("altitude", 0), ("air_density", 1.0), ("aerosol_density", float(cfg("look.aerosol", 0.5))), ("ozone_density", 1.0)):
        try:
            setattr(sky, k, v)
        except Exception:
            pass
    g = geo(nt)
    d = VM(nt, "SCALE", g.outputs["Incoming"])
    d.node.inputs["Scale"].default_value = -1.0
    dx, dy, dz = sep(nt, d)
    # below the horizon the sky keeps the horizon's colour: the ground is flat and finite, so a high camera sees a
    # sliver of sky under its far edge, and the physical sky is dark there (a hard line across the frame)
    nt.links.new(comb(nt, dx, dy, M(nt, "MAXIMUM", dz, 0.004)), sky.inputs["Vector"])
    t = pf.tod()
    sky.sun_disc = bool(cfg("look.sun_disc", False)) and t != "night"        # a white disc and its round glow, never rays
    if sky.sun_disc:
        try:
            sky.sun_size = math.radians(float(cfg("look.sun_size_deg", 1.1)))
        except Exception:
            pass
    lp = nd(nt, "ShaderNodeLightPath")
    if t == "night":
        gk = float(cfg("look.night_glow", 1.0))       # a big city under haze lights its own sky: 2 to 3 for one
        ng = ramp(nt, dz, [(0.0, tuple(c * gk for c in (0.060, 0.042, 0.035))), (0.10, tuple(c * gk for c in (0.030, 0.028, 0.040))),
                           (0.35, tuple(c * (0.5 + 0.5 * gk) for c in (0.010, 0.013, 0.030))), (1.0, (0.003, 0.005, 0.016))])
        st = nd(nt, "ShaderNodeTexVoronoi", {"Scale": 420.0, "Randomness": 1.0})
        nt.links.new(d, st.inputs["Vector"])
        wn = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        nt.links.new(st.outputs["Position"], wn.inputs["Vector"])
        star = M(nt, "MULTIPLY", M(nt, "MULTIPLY", maprange(nt, st.outputs["Distance"], 0.045, 0.0, 0.0, 1.0), M(nt, "GREATER_THAN", wn.outputs["Value"], 0.82)),
                 maprange(nt, dz, 0.05, 0.3, 0.0, 0.06))
        nt.links.new(mix(nt, 1.0, ng, comb(nt, star, star, star), "ADD"), bg.inputs[0])
        bg.inputs[1].default_value = 1.0
    elif t == "sunset":
        sky.sun_disc = True
        try:
            sky.sun_size = math.radians(1.6)
        except Exception:
            pass
        cc = float(arg("clouds", cfg("look.clouds", 0.0)))
        sunset_col = sky.outputs[0]
        if cc > 0:
            sunset_col = dome_clouds(nt, dx, dy, dz, sunset_col, float(cfg("look.sky_light", 0.5)), cc)
        nt.links.new(sunset_col, bg.inputs[0])
        bg.inputs[1].default_value = float(cfg("look.sky_light", 0.5))
    else:
        if cfg("look.sky") == "gradient":
            col = ramp(nt, dz, [(p, tuple(c)) for p, c in cfg("look.sky_stops")])
        else:
            col = sky.outputs[0]
        sk, sl = float(cfg("look.sky_camera", 0.85)), float(cfg("look.sky_light", 0.5))
        if cfg("look.sky") != "gradient":
            sk, sl = sk * 0.35, sl * 0.35           # the physical sky is far brighter than a hand-set gradient
        # glass and water mirror the sky the camera sees, not the dimmer one that lights the scene
        seen = M(nt, "MAXIMUM", lp.outputs["Is Camera Ray"], M(nt, "MULTIPLY", lp.outputs["Is Glossy Ray"], float(cfg("look.sky_mirror", 1.0))))
        strength = M(nt, "ADD", sl, M(nt, "MULTIPLY", seen, sk - sl))
        cc = float(arg("clouds", cfg("look.clouds", 0.0)))
        if cc > 0:
            col = dome_clouds(nt, dx, dy, dz, col, strength, cc)
        nt.links.new(col, bg.inputs[0])
        nt.links.new(strength, bg.inputs[1])
    return w


def sun_lamp():
    t = pf.tod()
    l = bpy.data.lights.new("sun", "SUN")
    l.energy = float(arg("sunk", pf.by_tod("look.sun_strength", 6.0)))
    l.color = {"day": (1.0, 0.92, 0.80), "sunset": (1.0, 0.48, 0.18), "night": (0.55, 0.66, 1.0)}[t]
    sc_ = pf.by_tod("look.sun_color", None)          # a low sun is warmer than the default day colour: [r, g, b]
    if isinstance(sc_, (list, tuple)) and len(sc_) == 3:
        l.color = tuple(float(c) for c in sc_)
    l.angle = math.radians(float(cfg("look.sun_angle", 0.6)))       # degrees; a bigger sun gives softer shadows (diorama 9)
    o = pf.link_obj(bpy.data.objects.new("sun", l))
    o.rotation_euler = (-pf.sun_dir()).to_track_quat("-Z", "Y").to_euler()
    return o


def haze(reach):
    """A slab of thin scattering air: far things fade and turn blue (aerial perspective). Thickness in metres matters:
    too tall and the low sky goes grey."""
    dens = float(arg("haze", pf.by_tod("look.haze", 0.00005)))
    if dens <= 0:
        return
    t = pf.tod()
    m, nt, out = new_mat("haze")
    s = nd(nt, "ShaderNodeVolumeScatter", {"Color": (tuple(cfg("look.haze_tint")) + (1,)) if (cfg("look.haze_tint") and t == "day") else {"day": (0.78, 0.86, 1.0, 1), "sunset": (1.0, 0.72, 0.42, 1), "night": (0.8, 0.8, 0.85, 1)}[t],
                                           "Density": dens, "Anisotropy": 0.55})
    glow = float(arg("hazeglow", pf.by_tod("look.haze_glow", 0.0)))
    if glow > 0:
        # Real haze is lit from all sides by light scattered many times; with two volume bounces the far haze comes
        # out darker than the sky above it (a dark wall on the horizon). A faint glow of its own stands in for the
        # missing bounces: look.haze_glow is the brightness a kilometre-deep bank of it reaches.
        e = nd(nt, "ShaderNodeEmission", {"Color": pf.rgba(cfg("look.haze_color", {"day": (0.86, 0.84, 0.80), "sunset": (1.0, 0.70, 0.45), "night": (0.3, 0.3, 0.4)}[t])),
                                          "Strength": dens * glow})
        ad = nd(nt, "ShaderNodeAddShader")
        nt.links.new(s.outputs[0], ad.inputs[0])
        nt.links.new(e.outputs[0], ad.inputs[1])
        s = ad
    nt.links.new(s.outputs[0], out.inputs["Volume"])
    top = float(cfg("look.haze_top_m", 800))
    bm = bmesh.new()
    # the slab starts below the ground: a floor lying exactly on the ground plane turns the ground black for any
    # camera above the slab (a top-down view of a tall landmark)
    pf.cube(bm, (0, 0, (top - 60.0) / 2), (reach * 2, reach * 2, top + 60.0))
    pf.mesh_obj("haze", bm, [m])


def cloud_layer(name, z0, z1, reach, cell, patch, cov, dens):
    """A slab of procedural volumetric cloud lit by the sun. cell: puff size (m); patch: size of the cloudy areas (m);
    cov: 0..1 threshold, higher = fewer clouds."""
    m, nt, out = new_mat(name)
    tc = nd(nt, "ShaderNodeTexCoord")
    P = tc.outputs["Object"]
    _, _, pz = sep(nt, P)
    h = maprange(nt, pz, z0, z1)
    prof = M(nt, "SUBTRACT", 1.0, M(nt, "POWER", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", M(nt, "MULTIPLY", h, 2.0), 1.0)), 2.0))
    prof = M(nt, "MULTIPLY", prof, maprange(nt, h, 0.0, 0.35, 0.55, 1.0))
    warp = noise_t(nt, P, 2.0 / patch, 2, 0.5, out="Color")
    off = VM(nt, "SCALE", VM(nt, "SUBTRACT", warp, (0.5, 0.5, 0.5)), None)
    off.node.inputs["Scale"].default_value = cell * 1.5
    big = noise_t(nt, VM(nt, "MULTIPLY", P, (1.0, 1.0, 0.0)), 1.0 / patch, 3, 0.55)
    small = noise_t(nt, VM(nt, "ADD", P, off), 1.0 / cell, 6, 0.58)
    d = M(nt, "ADD", M(nt, "MULTIPLY", big, 0.55), M(nt, "MULTIPLY", small, 0.45))
    d = M(nt, "SUBTRACT", d, M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, prof), 0.3))
    d = maprange(nt, d, cov, cov + 0.08, 0.0, dens)
    v = nd(nt, "ShaderNodeVolumePrincipled", {"Color": (0.97, 0.97, 0.98, 1), "Anisotropy": 0.45})
    nt.links.new(d, v.inputs["Density"])
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    bm = bmesh.new()
    pf.cube(bm, (0, 0, (z0 + z1) / 2), (reach * 2, reach * 2, z1 - z0))
    o = pf.mesh_obj(name, bm, [m])
    o.visible_shadow = bool(cfg("look.cloud_shadows", False))     # a reference photo in full sun: keep cloud shadows off


def clouds(reach):
    """Volumetric clouds, only where look.cloud_volume > 0 (the "cloudy" weather: a broken low deck that throws soft shadows).
    The everyday clouds are painted into the sky (dome_clouds): they cost nothing."""
    c = float(arg("clouds", cfg("look.clouds", 0.35)))
    v = float(cfg("look.cloud_volume", 0.0))
    if c <= 0 or v <= 0 or pf.tod() == "night":
        return
    if str(cfg("look.weather", "fair")).lower() == "scattered":    # fair-weather cumulus: separate heaps 1-2 km apart, flat bases
        cov = float(cfg("look.cloud_cover", 0.50))                # lower = more cloud
        cloud_layer("clouds_low", 900, 1500, reach, 260.0, 1800.0, cov, 0.03)
        return
    cloud_layer("clouds_low", 1100, 1600, reach, 520.0, 6000.0, 0.70 - 0.25 * min(c, 1.0) * v, 0.02)


PHOTO = {"samples_final": 640, "noise_final": 0.01, "filter_px": 1.8, "bloom": 0.04, "ca": 0.004, "vignette": 0.16, "grain": 0.025,
         "look": None, "warm": 0.035}


def photo(key):
    """look.photo.<key>: the finishing of a still. Settable in place.json (look.photo {...}) or on the command line
    (look.photo.grain=0 look.photo.bloom=0.08)."""
    v = cfg("look.photo.%s" % key, None)
    return PHOTO[key] if v is None else v


def finish_render(sc, final):
    """Pixel filter, and for finals the sample count, adaptive threshold and the denoiser's albedo and normal passes."""
    c = sc.cycles
    try:
        c.pixel_filter_type = "BLACKMAN_HARRIS"
        c.filter_width = float(photo("filter_px"))
    except Exception:
        pass
    if final:
        c.samples = int(arg("samples", photo("samples_final")))
        c.adaptive_threshold = float(arg("noise", photo("noise_final")))
        c.adaptive_min_samples = 64
        try:
            c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            c.denoising_prefilter = "ACCURATE"
            c.denoising_quality = "HIGH"
        except Exception:
            pass
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 10, 3, 5, 6, 2
        pf.log("final still: %d samples, adaptive threshold %.3f, pixel filter %.1f px, denoise with albedo and normal" % (c.samples, c.adaptive_threshold, c.filter_width))


def grade(sc):
    """Compositor finish, in the order a lens and a sensor do it: highlight bloom (round only: never streaks, stars or
    ghosts), a hair of chromatic aberration, vignette, film grain; then saturation, warm highlights, contrast.
    Every part is a look.photo key (bloom, ca, vignette, grain, warm). Skipped, with a log line, where this
    Blender's nodes differ."""
    t = pf.tod()
    try:
        ng = bpy.data.node_groups.new("grade", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        go = ng.nodes.new("NodeGroupOutput")
        img = rl.outputs["Image"]
        glares = {"sunset": [("Fog Glow", 4.0, 0.6), ("Bloom", 3.0, 0.4)], "night": [("Bloom", 1.5, 0.3)], "day": []}[t]
        if float(photo("bloom")) > 0:
            glares = glares + [("Bloom", 0.9, float(photo("bloom")))]
        for gtype, thr, k in glares:
            gn = ng.nodes.new("CompositorNodeGlare")
            try:
                gn.inputs["Type"].default_value = gtype
                gn.inputs["Threshold"].default_value = thr
                gn.inputs["Strength"].default_value = k
            except Exception:
                continue
            ng.links.new(img, gn.inputs["Image"])
            img = gn.outputs[0]

        def mixrgb(fac, a, b, blend):
            n = ng.nodes.new("ShaderNodeMix")
            n.data_type = "RGBA"
            n.blend_type = blend
            n.inputs[0].default_value = fac if isinstance(fac, (int, float)) else 1.0
            if not isinstance(fac, (int, float)):
                ng.links.new(fac, n.inputs[0])
            for i, v in ((6, a), (7, b)):
                if isinstance(v, (tuple, list)):
                    n.inputs[i].default_value = tuple(v)
                else:
                    ng.links.new(v, n.inputs[i])
            return n.outputs[2]

        def math(op, a, b=None, clamp=False):
            n = ng.nodes.new("ShaderNodeMath")
            n.operation, n.use_clamp = op, clamp
            for i, v in ((0, a), (1, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    ng.links.new(v, n.inputs[i])
            return n.outputs[0]

        ts = float(arg("tilt", cfg("look.tilt_shift.blur", 0.0)))
        if ts > 0:                       # tilt-shift: a sharp band across the frame, blur growing above and below it
            try:
                px = ts * sc.render.resolution_x * sc.render.resolution_percentage / 100.0
                ic0 = ng.nodes.new("CompositorNodeImageCoordinates")
                ng.links.new(img, ic0.inputs["Image"])
                sy = ng.nodes.new("ShaderNodeSeparateXYZ")
                ng.links.new(ic0.outputs["Normalized"], sy.inputs[0])
                focus = float(cfg("look.tilt_shift.focus", 0.5))           # 0 = bottom row, 1 = top row
                band = float(cfg("look.tilt_shift.band", 0.14))            # half height of the sharp band
                d = math("ABSOLUTE", math("SUBTRACT", sy.outputs["Y"], focus))
                m1 = math("MULTIPLY", math("SUBTRACT", d, band), 1.0 / 0.14, True)
                m2 = math("MULTIPLY", math("SUBTRACT", d, band + 0.12), 1.0 / 0.22, True)
                blurs = []
                for k_ in (0.45, 1.0):
                    bl = ng.nodes.new("CompositorNodeBlur")
                    bl.inputs["Size"].default_value = (px * k_, px * k_)
                    try:
                        bl.inputs["Type"].default_value = "Gaussian"
                    except Exception:
                        pass
                    ng.links.new(img, bl.inputs["Image"])
                    blurs.append(bl.outputs[0])
                img = mixrgb(m1, img, blurs[0], "MIX")
                img = mixrgb(m2, img, blurs[1], "MIX")
                pf.log("tilt-shift: %.0f px blur, sharp band at %.2f +- %.2f of the height" % (px, focus, band))
            except Exception as e:
                pf.log("tilt-shift skipped:", e)
        pa = float(arg("paint", cfg("look.paint.amount", 0.0)))
        if pa > 0:                       # watercolour: wobble, brush patches, pigment at the edges, washes, paper, border
            try:
                W = sc.render.resolution_x * sc.render.resolution_percentage / 100.0
                ic1 = ng.nodes.new("CompositorNodeImageCoordinates")
                ng.links.new(img, ic1.inputs["Image"])
                uv = ic1.outputs["Normalized"]

                def noise(scale, detail=3.0, rough=0.55, w=0.0):
                    n = ng.nodes.new("ShaderNodeTexNoise")
                    n.noise_dimensions = "4D"                                   # W (a seed per layer) exists only in 4D
                    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
                    n.inputs["Roughness"].default_value, n.inputs["W"].default_value = rough, w
                    ng.links.new(uv, n.inputs["Vector"])
                    return n
                wob = float(cfg("look.paint.wobble", 0.0022)) * W * pa       # edges that wander, as a wet brush does
                nw = noise(9.0, 4.0, 0.6)
                dv = ng.nodes.new("ShaderNodeVectorMath")
                dv.operation = "MULTIPLY_ADD"
                ng.links.new(nw.outputs["Color"], dv.inputs[0])
                dv.inputs[1].default_value = (2 * wob, 2 * wob, 0.0)
                dv.inputs[2].default_value = (-wob, -wob, 0.0)
                ds = ng.nodes.new("CompositorNodeDisplace")
                ng.links.new(img, ds.inputs["Image"])
                ng.links.new(dv.outputs[0], ds.inputs["Displacement"])
                try:
                    ds.inputs["Extension X"].default_value = ds.inputs["Extension Y"].default_value = "Extend"
                except Exception:
                    pass
                img = ds.outputs[0]
                kw = ng.nodes.new("CompositorNodeKuwahara")                  # flat brush patches that follow the shapes
                kw.inputs["Size"].default_value = max(2.0, float(cfg("look.paint.size", 0.0065)) * W)
                kw.inputs["Sharpness"].default_value = 0.6
                kw.inputs["Eccentricity"].default_value = 1.4
                ng.links.new(img, kw.inputs["Image"])
                img = kw.outputs[0]
                fl = ng.nodes.new("CompositorNodeFilter")                    # pigment pools along every edge
                fl.inputs["Type"].default_value = "Sobel"
                ng.links.new(img, fl.inputs["Image"])
                eb = ng.nodes.new("CompositorNodeBlur")
                eb.inputs["Size"].default_value = (max(1.0, W / 1200.0),) * 2
                ng.links.new(fl.outputs[0], eb.inputs["Image"])
                bw = ng.nodes.new("ShaderNodeVectorMath")                     # grey pigment, not a coloured emboss
                bw.operation = "DOT_PRODUCT"
                ng.links.new(eb.outputs[0], bw.inputs[0])
                bw.inputs[1].default_value = (0.333, 0.333, 0.333)
                inkv = math("SUBTRACT", 1.0, math("MULTIPLY", bw.outputs["Value"], 0.5, True))
                ik = ng.nodes.new("ShaderNodeCombineXYZ")
                for i_ in range(3):
                    ng.links.new(inkv, ik.inputs[i_])
                ink = ik.outputs[0]
                img = mixrgb(float(cfg("look.paint.edges", 0.55)) * pa, img, mixrgb(1.0, img, ink, "MULTIPLY"), "MIX")
                nwash = noise(2.2, 3.0, 0.6, 3.7)                           # washes: pigment thicker in some patches
                wash = math("ADD", 0.86, math("MULTIPLY", nwash.outputs["Factor"], 0.28))
                wm = ng.nodes.new("ShaderNodeCombineXYZ")
                for i_ in range(3):
                    ng.links.new(wash, wm.inputs[i_])
                img = mixrgb(pa, img, mixrgb(1.0, img, wm.outputs[0], "MULTIPLY"), "MIX")
                paper_c = (0.93, 0.89, 0.80, 1.0)                             # warm cold-press paper, its grain on top
                ng_ = noise(W / 6.0, 2.0, 0.7, 9.1)
                gr = math("ADD", 1.0 - float(cfg("look.paint.paper", 0.06)), math("MULTIPLY", ng_.outputs["Factor"], float(cfg("look.paint.paper", 0.06))))
                gm = ng.nodes.new("ShaderNodeCombineXYZ")
                for i_ in range(3):
                    ng.links.new(gr, gm.inputs[i_])
                img = mixrgb(0.05 * pa, img, paper_c, "MIX")
                img = mixrgb(pa, img, mixrgb(1.0, img, gm.outputs[0], "MULTIPLY"), "MIX")
                bd = float(cfg("look.paint.border", 0.10))
                if bd > 0:                                                    # the painting stops before the sheet does, raggedly
                    sx = ng.nodes.new("ShaderNodeSeparateXYZ")
                    ng.links.new(uv, sx.inputs[0])
                    ex = math("MINIMUM", math("MINIMUM", sx.outputs["X"], math("SUBTRACT", 1.0, sx.outputs["X"])),
                              math("MINIMUM", sx.outputs["Y"], math("SUBTRACT", 1.0, sx.outputs["Y"])))
                    nb_ = noise(6.0, 4.0, 0.65, 5.3)
                    ex = math("ADD", ex, math("MULTIPLY", math("SUBTRACT", nb_.outputs["Factor"], 0.5), bd * 0.9))
                    fade = math("SUBTRACT", 1.0, math("MULTIPLY", math("SUBTRACT", ex, bd * 0.35), 1.0 / (bd * 0.65), True))
                    img = mixrgb(fade, img, paper_c, "MIX")
                pf.log("watercolour: brush %.0f px, edge pigment %.2f, paper %.2f, border %.2f" % (kw.inputs["Size"].default_value, float(cfg("look.paint.edges", 0.55)), float(cfg("look.paint.paper", 0.06)), bd))
            except Exception as e:
                pf.log("watercolour skipped:", e)
        try:
            if float(photo("ca")) > 0:
                ld = ng.nodes.new("CompositorNodeLensdist")
                ld.inputs["Dispersion"].default_value = float(photo("ca"))
                ng.links.new(img, ld.inputs["Image"])
                img = ld.outputs[0]
            ic = ng.nodes.new("CompositorNodeImageCoordinates")
            ng.links.new(img, ic.inputs["Image"])
            if float(photo("vignette")) > 0:                              # darkening that starts a third of the way out
                vm = ng.nodes.new("ShaderNodeVectorMath")
                vm.operation = "DISTANCE"
                ng.links.new(ic.outputs["Normalized"], vm.inputs[0])
                vm.inputs[1].default_value = (0.5, 0.5, 0.0)
                r = vm.outputs["Value"]
                fall = math("POWER", math("MULTIPLY", math("SUBTRACT", r, 0.22, True), 1.0 / 0.5, True), 2.0)
                img = mixrgb(math("MULTIPLY", fall, float(photo("vignette"))), img, (0.0, 0.0, 0.0, 1.0), "MIX")
            if float(photo("grain")) > 0:                                 # luma grain, strongest in the mid-tones
                wn = ng.nodes.new("ShaderNodeTexWhiteNoise")
                ng.links.new(ic.outputs["Pixel"], wn.inputs["Vector"])
                g1 = math("ADD", 1.0, math("MULTIPLY", math("SUBTRACT", wn.outputs["Value"], 0.5), 2.0 * float(photo("grain"))))
                img = mixrgb(1.0, img, g1, "MULTIPLY")
        except Exception as e:
            pf.log("photo finish (aberration / vignette / grain) skipped:", e)
        hs = ng.nodes.new("CompositorNodeHueSat")
        ng.links.new(img, hs.inputs["Image"])
        hs.inputs["Saturation"].default_value = float(arg("sat", cfg("look.saturation", 1.08))) * {"day": 1.0, "sunset": 1.2, "night": 1.15}[t]
        img = hs.outputs[0]
        if t == "day" and float(photo("warm")) > 0:                       # warm highlights, neutral shadows
            try:
                cb = ng.nodes.new("CompositorNodeColorBalance")
                cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
                w = float(photo("warm"))
                next(i for i in cb.inputs if i.name == "Gain" and i.type == "RGBA").default_value = (1.0 + w, 1.0 + w * 0.3, 1.0 - w, 1.0)
                ng.links.new(img, cb.inputs["Image"])
                img = cb.outputs[0]
            except Exception as e:
                pf.log("warm highlights skipped:", e)
        bc = ng.nodes.new("CompositorNodeBrightContrast")
        ng.links.new(img, bc.inputs["Image"])
        bc.inputs["Contrast"].default_value = float(arg("con", cfg("look.contrast", 5.0)))
        ng.links.new(bc.outputs[0], go.inputs[0])
        sc.compositing_node_group = ng
        sc.render.use_compositing = True
    except Exception as e:
        pf.log("grade skipped:", e)


# ---------------------------------------------------------------- materials
# what coated tower glass reflects back (linear RGB): sky blue, teal, silver, dark blue-grey, bronze, blue again
GLASS_TINTS = [(0.42, 0.56, 0.72), (0.30, 0.48, 0.50), (0.62, 0.66, 0.70), (0.20, 0.26, 0.32), (0.50, 0.40, 0.26), (0.36, 0.52, 0.66)]


def _mean_lum(img):
    """Mean luminance of a texture, read from a small copy (so the detail map averages to 1 over the facade)."""
    try:
        import numpy as np
        im = img.copy()
        im.scale(64, 64)
        px = np.empty(64 * 64 * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        px = px.reshape(-1, 4)
        return float(max(1e-3, (px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).mean()))
    except Exception:
        return 0.5


def facade_maps(nt, hc, pz, rnd):
    """Photographed wall surfaces laid on every facade in its own plane (across the facade, up the wall), one per
    building picked by weight from region.facades. Returns (detail multiplier about 1, relief height) or (None, None)
    when no texture is on disk (pf assets fetches them)."""
    have = []
    for f in cfg("region.facades", []) or []:
        d = pf.tex_path(f[0], "diff", "2k")
        if d:
            have.append((d, pf.tex_path(f[0], "disp", "2k"), float(f[1]) if len(f) > 1 else 3.0, float(f[2]) if len(f) > 2 else 1.0))
    if not have:
        return None, None
    tot = sum(h[3] for h in have)
    sel = M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 17.31))
    k = float(cfg("region.facade_strength", 0.8))
    det, hgt, acc = None, None, 0.0
    for dp, hp, size, w in have:
        lo, acc = acc, acc + w / tot
        m_ = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", sel, lo - 1e-4), M(nt, "LESS_THAN", sel, acc + (1e-4 if acc > 0.999 else 0.0)))
        vec = comb(nt, M(nt, "DIVIDE", hc, size), M(nt, "DIVIDE", pz, size), M(nt, "MULTIPLY", rnd, 7.0))
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(dp, check_existing=True)
        nt.links.new(vec, im.inputs["Vector"])
        lum = nd(nt, "ShaderNodeRGBToBW", {"Color": im.outputs["Color"]}).outputs[0]
        rel = M(nt, "MINIMUM", M(nt, "MAXIMUM", M(nt, "DIVIDE", lum, _mean_lum(im.image)), 0.45), 1.6)
        d_ = M(nt, "MULTIPLY", m_, M(nt, "ADD", 1.0, M(nt, "MULTIPLY", M(nt, "SUBTRACT", rel, 1.0), k)))
        det = d_ if det is None else M(nt, "ADD", det, d_)
        if hp:
            hi = nt.nodes.new("ShaderNodeTexImage")
            hi.image = bpy.data.images.load(hp, check_existing=True)
            hi.image.colorspace_settings.name = "Non-Color"
            nt.links.new(vec, hi.inputs["Vector"])
            h_ = M(nt, "MULTIPLY", m_, hi.outputs["Color"])
            hgt = h_ if hgt is None else M(nt, "ADD", hgt, h_)
    return det, hgt


def mat_buildings():
    """Every ordinary building is one mesh with face attributes: col (wall or roof colour), roof (1 on roofs),
    glass (curtain wall), rnd (per building; below 0.05 = shed without windows). The shader draws floors, window
    bays, frames, sills, rain streaks and roof patches from world position, and lights windows at night."""
    m, nt, out = new_mat("buildings")
    g = geo(nt)
    FL = float(cfg("region.floor_m", 3.2))
    wk = float(cfg("region.weathering", 0.6))
    col, roof, glass, rnd = attr(nt, "col", "Color"), attr(nt, "roof"), attr(nt, "glass"), attr(nt, "rnd")
    P, N = g.outputs["Position"], g.outputs["Normal"]
    _, _, pz = sep(nt, P)
    zg = M(nt, "SUBTRACT", pz, attr(nt, "gz"))         # height above the ground at the wall (0 on a flat place)
    _, _, nz = sep(nt, N)
    wall = maprange(nt, M(nt, "ABSOLUTE", nz), 0.6, 0.3)
    tang = VM(nt, "NORMALIZE", VM(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
    hc = VM(nt, "DOT_PRODUCT", P, tang, out=1)
    fz = M(nt, "FRACT", M(nt, "ADD", M(nt, "DIVIDE", pz, FL), M(nt, "MULTIPLY", rnd, 0.7)))
    fh = M(nt, "FRACT", M(nt, "ADD", M(nt, "DIVIDE", hc, 3.4), M(nt, "MULTIPLY", rnd, 13.7)))
    ww = M(nt, "ADD", 0.08, M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 7.3)), 0.16))
    wtop = M(nt, "ADD", 0.82, M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 3.1)), 0.1))
    wv = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", fz, 0.30), M(nt, "LESS_THAN", fz, wtop))
    wh = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", fh, ww), M(nt, "LESS_THAN", fh, M(nt, "SUBTRACT", 1.0, ww)))
    above = M(nt, "GREATER_THAN", zg, 2.8)
    win = M(nt, "MULTIPLY", M(nt, "MULTIPLY", wv, wh), above)
    # curtain walls (glass = 1): a pane grid PW wide and one floor tall; under each floor's vision glass a spandrel
    # band; a mullion between panes. Every tower gets its own tint, band height and style from rnd: ribbon windows
    # between cladding bands, an all-glass skin, or a skin with strong vertical fins.
    PW = 1.5
    gu = M(nt, "ADD", M(nt, "DIVIDE", hc, PW), M(nt, "MULTIPLY", rnd, 3.3))
    gh, gz = M(nt, "FRACT", gu), M(nt, "FRACT", M(nt, "DIVIDE", pz, FL))
    style = M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 11.13))
    sp = M(nt, "LESS_THAN", gz, M(nt, "ADD", 0.18, M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 2.9)), 0.2)))
    mv = M(nt, "LESS_THAN", gh, M(nt, "ADD", 0.035, M(nt, "MULTIPLY", M(nt, "GREATER_THAN", style, 0.7), 0.05)))
    ribbon = M(nt, "LESS_THAN", style, 0.35)
    vis = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, sp), M(nt, "SUBTRACT", 1.0, mv))
    win = M(nt, "ADD", M(nt, "MULTIPLY", win, M(nt, "SUBTRACT", 1.0, glass)), M(nt, "MULTIPLY", vis, glass))
    has_win = M(nt, "GREATER_THAN", rnd, 0.05)
    not_roof = M(nt, "SUBTRACT", 1.0, roof)
    win = M(nt, "MULTIPLY", M(nt, "MULTIPLY", win, wall), M(nt, "MULTIPLY", has_win, not_roof), clamp=True)
    wv2 = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", fz, 0.25), M(nt, "LESS_THAN", fz, M(nt, "ADD", wtop, 0.035)))
    wh2 = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", fh, M(nt, "SUBTRACT", ww, 0.035)), M(nt, "LESS_THAN", fh, M(nt, "SUBTRACT", 1.035, ww)))
    frame = M(nt, "MULTIPLY", M(nt, "MULTIPLY", M(nt, "MULTIPLY", wv2, wh2), above),
              M(nt, "MULTIPLY", M(nt, "MULTIPLY", wall, has_win), M(nt, "MULTIPLY", not_roof, M(nt, "SUBTRACT", 1.0, glass))))
    frame = M(nt, "SUBTRACT", frame, win, clamp=True)
    reveal = M(nt, "MULTIPLY", win, M(nt, "LESS_THAN", M(nt, "SUBTRACT", wtop, fz), 0.06))
    streak = noise_t(nt, VM(nt, "MULTIPLY", P, (0.25, 0.25, 0.035)), 1.0, 5, 0.6)
    dirt = maprange(nt, streak, 0.45, 0.75, 1.0, 1.0 - 0.6 * wk)
    patch = maprange(nt, noise_t(nt, P, 0.35, 4, 0.6), 0.3, 0.7, 1.0 - 0.7 * wk, 1.05)
    slab = M(nt, "LESS_THAN", fz, 0.07)
    ground_dirt = maprange(nt, zg, 0.0, 2.5, 1.0 - 0.6 * wk, 1.0)
    sill = maprange(nt, noise_t(nt, VM(nt, "MULTIPLY", P, (0.6, 0.6, 0.12)), 1.5, 3, 0.5), 0.5, 0.8, 1.0, 1.0 - 0.4 * wk)
    shade = M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "MULTIPLY", dirt, ground_dirt), sill), M(nt, "MULTIPLY", slab, 0.18))
    under = M(nt, "MULTIPLY", M(nt, "MULTIPLY", wh, M(nt, "LESS_THAN", fz, 0.30)), M(nt, "MULTIPLY", above, has_win))
    shade = M(nt, "MULTIPLY", shade, M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", under, maprange(nt, fz, 0.0, 0.3, 0.05, 0.35 * wk))))
    fdet, fhgt = facade_maps(nt, hc, pz, rnd)
    if fdet is not None:                                         # photographed stone, concrete or brick over the colour
        shade = M(nt, "MULTIPLY", shade, M(nt, "ADD", 1.0, M(nt, "MULTIPLY", M(nt, "MULTIPLY", wall, not_roof), M(nt, "SUBTRACT", fdet, 1.0))))
    gk = float(cfg("region.grime", 0.5))
    if gk > 0:                                                   # contact grime: dark where surfaces meet (wall foot,
        ao = nd(nt, "ShaderNodeAmbientOcclusion", samples=4)      # parapet corners, setbacks), the clean-CG giveaway
        ao.inputs["Distance"].default_value = 1.6
        grime = maprange(nt, ao.outputs["AO"], 0.15, 1.0, 1.0 - 0.55 * gk, 1.0)
        shade = M(nt, "MULTIPLY", shade, grime)
        patch = M(nt, "MULTIPLY", patch, grime)
    wc = mix(nt, 1.0, col, shade, "MULTIPLY")
    wc = mix(nt, M(nt, "MULTIPLY", frame, 0.75), wc, (0.80, 0.79, 0.75, 1))
    rc = mix(nt, 1.0, col, patch, "MULTIPLY")
    base = mix(nt, roof, wc, rc)
    shed = M(nt, "SUBTRACT", 1.0, has_win)                       # sheds: sheet cladding seams, rust, big dark doors
    seam = M(nt, "MULTIPLY", M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", hc, 0.9)), 0.1), shed)
    base = mix(nt, M(nt, "MULTIPLY", seam, 0.32), base, (0.0, 0.0, 0.0, 1))
    rust = M(nt, "MULTIPLY", maprange(nt, noise_t(nt, VM(nt, "MULTIPLY", P, (0.12, 0.12, 0.5)), 1.0, 4, 0.6), 0.52, 0.78, 0.0, 0.9 * wk), shed)
    base = mix(nt, rust, base, (0.22, 0.10, 0.05, 1))
    dfr = M(nt, "FRACT", M(nt, "DIVIDE", hc, 24.0))
    door = M(nt, "MULTIPLY", M(nt, "MULTIPLY", M(nt, "GREATER_THAN", dfr, 0.42), M(nt, "LESS_THAN", dfr, 0.60)),
             M(nt, "MULTIPLY", M(nt, "LESS_THAN", pz, 4.6), M(nt, "MULTIPLY", wall, M(nt, "MULTIPLY", shed, not_roof))))
    base = mix(nt, door, base, (0.06, 0.07, 0.08, 1))
    wnorm = None
    if fhgt is not None:
        bmp = nd(nt, "ShaderNodeBump", {"Distance": 0.02})
        put(nt, bmp.inputs["Strength"], M(nt, "MULTIPLY", M(nt, "MULTIPLY", wall, not_roof), 0.6))
        nt.links.new(fhgt, bmp.inputs["Height"])
        wnorm = bmp.outputs[0]
    wallb = principled(nt, base, 0.85, normal=wnorm)
    wn = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    cell = comb(nt, M(nt, "FLOOR", M(nt, "DIVIDE", hc, 3.4)), M(nt, "FLOOR", M(nt, "DIVIDE", pz, FL)), M(nt, "MULTIPLY", rnd, 97.0))
    nt.links.new(cell, wn.inputs["Vector"])
    gcol = mix(nt, wn.outputs["Value"], (0.05, 0.06, 0.065, 1), (0.16, 0.18, 0.19, 1))
    gcol = mix(nt, M(nt, "MULTIPLY", reveal, 0.8), gcol, (0.01, 0.01, 0.012, 1))
    gl = principled(nt, gcol, M(nt, "ADD", 0.03, M(nt, "MULTIPLY", wn.outputs["Value"], 0.15)), 0.0, spec=0.9)
    ms = nd(nt, "ShaderNodeMixShader")
    put(nt, ms.inputs[0], win)
    nt.links.new(wallb.outputs[0], ms.inputs[1])
    nt.links.new(gl.outputs[0], ms.inputs[2])
    # the curtain wall itself: coated glass is a tinted mirror of the sky and the towers opposite. Each pane sits a
    # hair out of plane (what breaks a real facade's reflection into a quilt), a few have blinds down.
    wg = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    nt.links.new(comb(nt, M(nt, "FLOOR", gu), M(nt, "FLOOR", M(nt, "DIVIDE", pz, FL)), M(nt, "ADD", M(nt, "MULTIPLY", rnd, 97.0), 31.0)), wg.inputs["Vector"])
    pr = wg.outputs["Value"]
    tint = ramp(nt, M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 5.71)), [(i / (len(GLASS_TINTS) - 1), c) for i, c in enumerate(GLASS_TINTS)])
    blind = M(nt, "GREATER_THAN", pr, 0.88)
    pane = mix(nt, 1.0, tint, maprange(nt, pr, 0.0, 1.0, 0.82, 1.12), "MULTIPLY")
    pane = mix(nt, M(nt, "MULTIPLY", blind, 0.4), pane, (0.62, 0.61, 0.57, 1))
    spc = mix(nt, ribbon, mix(nt, 1.0, tint, (0.5, 0.5, 0.5, 1), "MULTIPLY"), mix(nt, 0.5, col, (0.66, 0.66, 0.64, 1)))
    cwc = mix(nt, mv, mix(nt, sp, pane, spc), mix(nt, 0.5, mix(nt, 1.0, tint, (0.6, 0.6, 0.6, 1), "MULTIPLY"), (0.50, 0.52, 0.55, 1)))
    cmetal = M(nt, "SUBTRACT", 0.85, M(nt, "MULTIPLY", sp, M(nt, "ADD", 0.15, M(nt, "MULTIPLY", ribbon, 0.70))))
    cmetal = M(nt, "MAXIMUM", M(nt, "MULTIPLY", cmetal, M(nt, "SUBTRACT", 1.0, mv)), M(nt, "MULTIPLY", mv, 0.9))
    crough = M(nt, "ADD", M(nt, "ADD", 0.02, M(nt, "MULTIPLY", pr, 0.035)), M(nt, "MULTIPLY", blind, 0.25))
    crough = M(nt, "ADD", crough, M(nt, "MULTIPLY", sp, M(nt, "ADD", 0.10, M(nt, "MULTIPLY", ribbon, 0.45))))
    crough = M(nt, "MAXIMUM", crough, M(nt, "MULTIPLY", mv, 0.35))
    tilt = VM(nt, "SCALE", VM(nt, "SUBTRACT", wg.outputs["Color"], (0.5, 0.5, 0.5)), None)
    tilt.node.inputs["Scale"].default_value = float(cfg("region.glass_ripple", 0.03))
    cw = principled(nt, cwc, crough, cmetal, spec=0.6, normal=VM(nt, "NORMALIZE", VM(nt, "ADD", N, tilt)))
    ms2 = nd(nt, "ShaderNodeMixShader")
    put(nt, ms2.inputs[0], M(nt, "MULTIPLY", M(nt, "MULTIPLY", glass, wall), M(nt, "MULTIPLY", has_win, not_roof), clamp=True))
    nt.links.new(ms.outputs[0], ms2.inputs[1])
    nt.links.new(cw.outputs[0], ms2.inputs[2])
    nt.links.new(ms2.outputs[0], out.inputs[0])
    if pf.tod() == "night":
        # how many windows are lit differs from building to building (3% to 30%), and so does each window's
        # brightness: an even quarter at full power reads as a white checkerboard. An office tower also keeps a few
        # whole floors on, dim and cool.
        wl = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        nt.links.new(VM(nt, "ADD", cell, (0.0, 0.0, 13.0)), wl.inputs["Vector"])
        lit = M(nt, "GREATER_THAN", wl.outputs["Value"], M(nt, "ADD", 0.70, M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", rnd, 23.7)), 0.27)))
        wc_ = ramp(nt, wl.outputs["Color"], [(0.0, (1.0, 0.55, 0.24)), (0.6, (1.0, 0.72, 0.42)), (0.92, (0.85, 0.88, 0.95)), (1.0, (0.60, 0.74, 1.0))])
        bright = maprange(nt, sep(nt, wl.outputs["Color"])[1], 0.0, 1.0, 0.18, 1.0)
        fl = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        nt.links.new(comb(nt, 7.0, M(nt, "FLOOR", M(nt, "DIVIDE", pz, FL)), M(nt, "MULTIPLY", rnd, 53.0)), fl.inputs["Vector"])
        floor_on = M(nt, "MULTIPLY", M(nt, "MULTIPLY", glass, M(nt, "GREATER_THAN", fl.outputs["Value"], 0.91)), M(nt, "SUBTRACT", 1.0, lit))
        k = float(cfg("look.window_light", 1.0))
        power = M(nt, "MULTIPLY", win, M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "MULTIPLY", lit, bright), 0.9 * k), M(nt, "MULTIPLY", floor_on, 0.22 * k)))
        pf.add_emission(m, mix(nt, floor_on, wc_, (0.80, 0.90, 1.0, 1)), power)
    return m


def mat_ground(city_r, far_r):
    """Bare land under everything: earth and worn grass near; far away a mosaic of roofs and tree tops, so the land
    beyond the built radius does not read as an empty plain."""
    m, nt, out = new_mat("ground")
    g = geo(nt)
    P = g.outputs["Position"]
    n1, n2 = noise_t(nt, P, 0.02, 6, 0.6), noise_t(nt, P, 0.15, 4, 0.6)
    gr = cfg("region.ground", None)         # [dark, light]: bare land where the default earth and worn grass is wrong (desert)
    if gr:
        d0, d1 = tuple(gr[0]), tuple(gr[1])
        lerp = lambda t: tuple(a + (b - a) * t for a, b in zip(d0, d1))
        stops = [(0.3, d0), (0.45, lerp(0.4)), (0.6, lerp(0.75)), (0.75, d1)]
        far_stops = [(0.0, lerp(0.2)), (0.3, lerp(0.6)), (0.45, (0.5, 0.48, 0.44)), (0.6, (0.62, 0.6, 0.56)), (0.75, lerp(1.0)), (0.9, (0.45, 0.45, 0.47))]
    else:
        stops = [(0.3, (0.06, 0.09, 0.025)), (0.45, (0.13, 0.12, 0.07)), (0.6, (0.19, 0.16, 0.11)), (0.75, (0.24, 0.22, 0.18))]
        far_stops = [(0.0, (0.04, 0.08, 0.02)), (0.3, (0.05, 0.09, 0.03)), (0.45, (0.5, 0.48, 0.44)),
                     (0.6, (0.62, 0.6, 0.56)), (0.75, (0.35, 0.12, 0.07)), (0.9, (0.45, 0.45, 0.47))]
    soil = ramp(nt, M(nt, "ADD", M(nt, "MULTIPLY", n1, 0.7), M(nt, "MULTIPLY", n2, 0.3)), stops)
    vor = nd(nt, "ShaderNodeTexVoronoi", {"Scale": 0.045})
    nt.links.new(P, vor.inputs["Vector"])
    far = ramp(nt, vor.outputs["Color"], far_stops)
    dist = VM(nt, "LENGTH", VM(nt, "MULTIPLY", P, (1.0, 1.0, 0.0)), out=1)
    c = mix(nt, maprange(nt, dist, far_r * 0.9, far_r * 1.3), soil, far)
    p = principled(nt, c, 0.9)
    nt.links.new(p.outputs[0], out.inputs[0])
    return m


def mat_lawn(name="grass"):
    """An irrigated lawn: lush and slightly dry patches that follow the sprinklers, mowing stripes (strong on some
    lawns, faint on others), fine blade variation and a blade-scale bump. The name starts with "grass" so the web page
    shades it green as well."""
    m, nt, out = new_mat(name)
    P = geo(nt).outputs["Position"]
    px, py, _ = sep(nt, P)
    a = math.radians(32.0)
    u = M(nt, "ADD", M(nt, "MULTIPLY", px, math.cos(a)), M(nt, "MULTIPLY", py, math.sin(a)))
    lush = maprange(nt, noise_t(nt, P, 0.03, 4, 0.55), 0.32, 0.72)
    base = ramp(nt, lush, [(0.0, (0.15, 0.15, 0.06)), (0.35, (0.085, 0.14, 0.038)), (0.7, (0.052, 0.12, 0.030)), (1.0, (0.040, 0.10, 0.026))])   # olive, not neon
    stripe = M(nt, "SUBTRACT", M(nt, "MULTIPLY", M(nt, "LESS_THAN", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", M(nt, "FRACT", M(nt, "DIVIDE", u, 6.0)), 0.5)), 0.25), 2.0), 1.0)
    strength = maprange(nt, noise_t(nt, P, 0.013, 2, 0.5), 0.45, 0.70, 0.0, 0.07)       # faint: only kept sports lawns show stripes from the air
    mow = M(nt, "ADD", 1.0, M(nt, "MULTIPLY", stripe, strength))
    blade = maprange(nt, noise_t(nt, P, 22.0, 3, 0.6), 0.3, 0.7, 0.82, 1.18)
    patch = maprange(nt, noise_t(nt, P, 0.35, 3, 0.55), 0.3, 0.7, 0.88, 1.12)
    c = mix(nt, 1.0, base, M(nt, "MULTIPLY", M(nt, "MULTIPLY", mow, blade), patch), "MULTIPLY")
    worn = maprange(nt, noise_t(nt, P, 0.09, 4, 0.6), 0.58, 0.74, 0.0, 0.55)              # worn and dry patches: bare soil shows
    c = mix(nt, worn, c, (0.17, 0.13, 0.08, 1))
    d = pf.tex_path("leafy_grass", "diff")
    if d:                                                  # the photographed grass adds close-up structure only
        mp = nd(nt, "ShaderNodeMapping")
        nt.links.new(P, mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (1.0 / 3.5,) * 3
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(d, check_existing=True)
        nt.links.new(mp.outputs[0], im.inputs["Vector"])
        grain = maprange(nt, nd(nt, "ShaderNodeRGBToBW", {"Color": im.outputs["Color"]}).outputs[0], 0.1, 0.8, 0.72, 1.28)
        c = mix(nt, 1.0, c, grain, "MULTIPLY")
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.6, "Distance": 0.03})
    nt.links.new(noise_t(nt, P, 40.0, 3, 0.6), b.inputs["Height"])
    p = principled(nt, c, 0.9, spec=0.2, normal=b.outputs[0])
    if "Sheen Weight" in p.inputs:
        p.inputs["Sheen Weight"].default_value = 0.35
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = (0.075, 0.26, 0.04, 1)
    return m


def mat_shrub():
    """Clipped hedges and shrub beds: dark glossy green with clumps of lighter new growth. Named "grass_shrub" so the
    page shades it green."""
    m, nt, out = new_mat("grass_shrub")
    P = geo(nt).outputs["Position"]
    new_growth = maprange(nt, noise_t(nt, P, 1.8, 4, 0.6), 0.4, 0.75)
    c = ramp(nt, new_growth, [(0.0, (0.030, 0.120, 0.025)), (0.6, (0.055, 0.185, 0.035)), (1.0, (0.10, 0.25, 0.05))])
    vor = nd(nt, "ShaderNodeTexVoronoi", {"Scale": 7.0, "Randomness": 1.0})
    nt.links.new(P, vor.inputs["Vector"])
    leafy = maprange(nt, vor.outputs["Distance"], 0.0, 0.6, 1.0, 0.0)
    c = mix(nt, 1.0, c, M(nt, "ADD", 0.7, M(nt, "MULTIPLY", leafy, 0.4)), "MULTIPLY")
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.8, "Distance": 0.15})
    nt.links.new(M(nt, "ADD", leafy, M(nt, "MULTIPLY", noise_t(nt, P, 14.0, 3, 0.6), 0.5)), b.inputs["Height"])
    p = principled(nt, c, 0.6, spec=0.4, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = (0.06, 0.19, 0.035, 1)
    return m


def mat_water(name, color, rough=0.05, wave=1.0, spec=0.5):
    """Wind on open water: wavelets in four scales (down to fine ripples) that drift with time in a film, calm streaks
    and cat's paws, murk drifting in blooms, broad deeper patches. Dark looking down, lighter green-teal at grazing
    angles (a Fresnel tint on top of the real specular), a mirror at the horizon."""
    m, nt, out = new_mat(name)
    g = geo(nt)
    P = g.outputs["Position"]
    a = math.radians(90.0 - float(cfg("region.wind_bearing", 240)))
    ca, sa = math.cos(a), math.sin(a)
    px, py, pz = sep(nt, P)
    u = M(nt, "ADD", M(nt, "MULTIPLY", px, ca), M(nt, "MULTIPLY", py, sa))
    v = M(nt, "SUBTRACT", M(nt, "MULTIPLY", py, ca), M(nt, "MULTIPLY", px, sa))
    W = comb(nt, u, M(nt, "MULTIPLY", v, 0.38), pz)
    patch = maprange(nt, noise4(nt, P, 0.006, 3, 0.55, 0.03), 0.35, 0.68, 0.22, 1.0)
    rip, chop, swell = noise4(nt, W, 2.2, 6, 0.62, 0.9), noise4(nt, W, 0.55, 4, 0.55, 0.45, 0.3), noise4(nt, W, 0.09, 2, 0.5, 0.12)
    fine = noise4(nt, W, 9.0, 4, 0.6, 1.4, 0.2)
    hgt = M(nt, "MULTIPLY", M(nt, "ADD", M(nt, "ADD", M(nt, "ADD", M(nt, "MULTIPLY", rip, 0.35), M(nt, "MULTIPLY", chop, 0.45)), M(nt, "MULTIPLY", swell, 0.5)),
                                          M(nt, "MULTIPLY", fine, 0.16)), patch)
    b = nd(nt, "ShaderNodeBump", {"Strength": min(wave, 1.0), "Distance": 0.04 * max(wave, 1.0)})
    nt.links.new(hgt, b.inputs["Height"])
    bloom = maprange(nt, noise4(nt, P, 0.012, 4, 0.6, 0.01, 0.4), 0.3, 0.72, 0.0, 1.0)
    col = mix(nt, M(nt, "MULTIPLY", bloom, 0.8), pf.rgba(color), (color[0] * 1.35, color[1] * 1.1, color[2] * 0.75, 1))
    col = mix(nt, M(nt, "MULTIPLY", maprange(nt, noise_t(nt, P, 0.09, 3, 0.6), 0.55, 0.75, 0.0, 1.0), 0.35), col,
              (color[0] * 0.75, color[1] * 0.85, color[2] * 0.9, 1))
    deep = maprange(nt, noise_t(nt, P, 0.004, 3, 0.55), 0.35, 0.65, 0.0, 1.0)             # broad deeper water: darker still
    col = mix(nt, M(nt, "MULTIPLY", deep, 0.45), col, (color[0] * 0.45, color[1] * 0.5, color[2] * 0.5, 1))
    fr = nd(nt, "ShaderNodeFresnel", {"IOR": 1.333})                                        # grazing: the shallow, lighter body colour
    col = mix(nt, M(nt, "MULTIPLY", maprange(nt, fr.outputs[0], 0.03, 0.6), 0.5), col, (color[0] * 2.2 + 0.015, color[1] * 1.7 + 0.04, color[2] * 1.5 + 0.03, 1))
    p = principled(nt, col, M(nt, "ADD", rough * 0.3, M(nt, "MULTIPLY", patch, rough)), spec=spec, normal=b.outputs[0])
    p.inputs["IOR"].default_value = 1.333
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = pf.rgba(color)
    return m


def mat_embankment(z0=0.0):
    """Concrete with a dark wet band and algae stain at the waterline (the water stands at z0), streaks above."""
    m, nt, out = new_mat("embankment")
    g = geo(nt)
    P = g.outputs["Position"]
    _, _, pz = sep(nt, P)
    wl = maprange(nt, M(nt, "ADD", pz, M(nt, "MULTIPLY", noise_t(nt, P, 1.5, 3, 0.6), 0.25)), z0 + 0.55, z0 + 0.25, 0.0, 1.0)
    streak = maprange(nt, noise_t(nt, VM(nt, "MULTIPLY", P, (3.0, 3.0, 0.25)), 1.0, 4, 0.6), 0.45, 0.7, 0.0, 1.0)
    c = pf.cfg("region.quay_color", None) or (0.42, 0.41, 0.38)          # the wall's stone; streaks are two thirds of it
    base = mix(nt, M(nt, "MULTIPLY", streak, 0.5), (*c, 1), (*(0.67 * x for x in c), 1))
    hb = nd(nt, "ShaderNodeBump", {"Strength": 0.25, "Distance": 0.02})
    nt.links.new(noise_t(nt, P, 6.0, 4, 0.6), hb.inputs["Height"])
    p = principled(nt, mix(nt, wl, base, (0.07, 0.09, 0.04, 1)), M(nt, "SUBTRACT", 0.88, M(nt, "MULTIPLY", wl, 0.45)), spec=0.4, normal=hb.outputs[0])
    pf.viewer_color(m, tuple(0.78 * x for x in c), 0.9)
    nt.links.new(p.outputs[0], out.inputs[0])
    return m


LEAF_GREENS = [(0.0, (0.050, 0.100, 0.020)), (0.3, (0.080, 0.150, 0.030)), (0.6, (0.115, 0.190, 0.040)), (0.85, (0.15, 0.21, 0.05)), (1.0, (0.19, 0.22, 0.07))]


def mat_leaves(name="leaves", greens=None):
    """Canopy: a green per tree, light and dark clumps inside a crown, a leaf-clump bump, light shining through.
    Albedo is kept high enough to look sunlit: dark crowns read as holes."""
    m, nt, out = new_mat(name)
    oi = nd(nt, "ShaderNodeObjectInfo")
    O = nd(nt, "ShaderNodeTexCoord").outputs["Object"]
    base = ramp(nt, oi.outputs["Random"], greens or LEAF_GREENS)
    vor = nd(nt, "ShaderNodeTexVoronoi", {"Scale": 1.4, "Randomness": 1.0})
    nt.links.new(O, vor.inputs["Vector"])
    clump = maprange(nt, vor.outputs["Distance"], 0.0, 0.7, 1.0, 0.0)
    var = maprange(nt, noise_t(nt, O, 0.6, 3, 0.6), 0.3, 0.7, 0.65, 1.25)
    c = mix(nt, 1.0, base, M(nt, "MULTIPLY", var, M(nt, "ADD", 0.75, M(nt, "MULTIPLY", clump, 0.35))), "MULTIPLY")
    b = nd(nt, "ShaderNodeBump", {"Strength": 1.0, "Distance": 0.35})
    nt.links.new(M(nt, "ADD", clump, M(nt, "MULTIPLY", noise_t(nt, O, 6.0, 3, 0.6), 0.5)), b.inputs["Height"])
    p = principled(nt, c, 0.7, spec=0.35, normal=b.outputs[0])
    tr = nd(nt, "ShaderNodeBsdfTranslucent")
    put(nt, tr.inputs["Color"], mix(nt, 1.0, c, (1.6, 1.9, 0.9, 1), "MULTIPLY"))
    nt.links.new(b.outputs[0], tr.inputs["Normal"])
    ms = nd(nt, "ShaderNodeMixShader", {"Fac": 0.22})
    nt.links.new(p.outputs[0], ms.inputs[1])
    nt.links.new(tr.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs[0])
    m.diffuse_color = (0.1, 0.17, 0.035, 1)
    return m


TOY_GREENS = [(0.0, (0.060, 0.200, 0.035)), (0.35, (0.100, 0.270, 0.040)), (0.7, (0.160, 0.330, 0.050)), (1.0, (0.230, 0.360, 0.060))]
# the web page's diorama crowns (viewer DGREEN / DACC, ?accent 0.18): mostly greens, a share of autumn / pink colours
DIO_GREENS = [(0.10, 0.30, 0.045), (0.06, 0.24, 0.035), (0.16, 0.36, 0.05), (0.08, 0.20, 0.03), (0.13, 0.33, 0.07)]
DIO_ACCENTS = [(0.62, 0.44, 0.04), (0.66, 0.20, 0.03), (0.48, 0.07, 0.04), (0.22, 0.15, 0.34), (0.62, 0.24, 0.30)]


def mat_leaves_toy(name="leaves_toy", greens=None, accent=None):
    """Diorama canopy: flat-shaded faceted crowns, one colour per tree picked from the Object Info random of each
    instance (so the scatter stays one cheap instanced object): a share `accent` (default region.tree_accent 0.18)
    takes an autumn / pink colour, the rest one of the greens; same palettes as the web page. `greens` = a custom
    list of (pos, rgb) ramp stops: the old smooth green ramp, no accents (conifers, palms)."""
    m, nt, out = new_mat(name)
    oi = nd(nt, "ShaderNodeObjectInfo")
    if greens is not None:
        c = ramp(nt, oi.outputs["Random"], greens)
    else:
        acc = float(cfg("region.tree_accent", 0.18)) if accent is None else float(accent)
        n = nt.nodes.new("ShaderNodeValToRGB")
        n.color_ramp.interpolation = "CONSTANT"
        e = n.color_ramp.elements
        stops = []
        for i, col in enumerate(DIO_GREENS):
            stops.append(((1.0 - acc) * i / len(DIO_GREENS), col))
        if acc > 0:
            for i, col in enumerate(DIO_ACCENTS):
                stops.append(((1.0 - acc) + acc * i / len(DIO_ACCENTS), col))
        e[0].position, e[0].color = 0.0, (*stops[0][1], 1)
        e[1].position, e[1].color = stops[1][0], (*stops[1][1], 1)
        for pos, col in stops[2:]:
            k = e.new(pos)
            k.color = (*col, 1)
        put(nt, n.inputs[0], oi.outputs["Random"])
        c = n.outputs[0]
    p = principled(nt, c, 0.6, spec=0.25)
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = (0.12, 0.30, 0.05, 1)
    return m


def toy_clouds(H, extent, frames=0, blds=()):
    """Diorama clouds (look.toy_clouds = how many, default 8 in diorama, 0 otherwise; the web page's toyClouds): soft
    puffy low-poly white clusters floating above the tallest building, matte, casting soft shadows. They drift slowly
    along one wind line over `frames` film frames (keyframed, deterministic seed, looping there and back)."""
    import random, bmesh
    from mathutils import Matrix
    style = str(cfg("look.style", "photo")).lower()
    n = int(float(cfg("look.toy_clouds", 8 if style == "diorama" else 0)))
    if n <= 0:
        return 0
    m, nt, out = new_mat("toy_cloud")
    p = principled(nt, (0.97, 0.98, 1.0), 0.9, spec=0.1)
    try:
        p.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        p.inputs["Emission Strength"].default_value = 0.18
    except Exception:
        pass
    lp = nd(nt, "ShaderNodeLightPath")                  # a shadow ray sees the cloud as part transparent: soft, light toy shadows
    tp = nd(nt, "ShaderNodeBsdfTransparent")
    mx = nd(nt, "ShaderNodeMixShader")
    put(nt, mx.inputs[0], M(nt, "MULTIPLY", lp.outputs["Is Shadow Ray"], float(cfg("look.toy_cloud_shadow", 0.75))))   # 0 = full shadow, 1 = none
    nt.links.new(p.outputs[0], mx.inputs[1])
    nt.links.new(tp.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    m.diffuse_color = (1, 1, 1, 1)
    rng = random.Random(1234)
    rg = float(extent)
    # base height: the page's formula (a bit under the landmark's top, so the clouds show in an oblique view); the clouds
    # stay 0.28 R or more away from the landmark, and never below the tallest other building plus the cloud's size
    top = float(cfg("look.toy_cloud_height", 0)) or max(160.0, min(H * 0.8, 420.0))
    blds = list(blds)                       # (x, y, h) of every building but the landmark: a cloud rises above those under it
    size = max(1.0, rg / 800.0)
    v = (cfg("views", {}) or {}).get(str(arg("view", "") or "").split(",")[0]) or {}
    to = v.get("to") or [0, 0, 0]
    cx, cy = float(to[0]), float(to[1])
    fr = v.get("from") or [cx - 1.0, cy - 1.0, 0]
    dist = max(math.hypot(fr[0] - cx, fr[1] - cy), 1.0)
    dx, dy = (fr[0] - cx) / dist, (fr[1] - cy) / dist
    dist = min(dist, 0.6 * rg)              # a cloud near the view, not out of the map
    objs = []
    for c in range(n):
        S = (9 + 13 * rng.random()) * size
        a = rng.random() * 6.283
        d = rg * (0.28 + 0.62 * rng.random())
        x, y, z = math.cos(a) * d, math.sin(a) * d, top * (1.0 + 0.45 * rng.random())
        if c % 2 == 0:                      # every other cloud in front of the view's camera, off to the sides of its sight line,
            t = 0.12 + 0.38 * rng.random()  # so a close, high view has some in it (and none across the landmark)
            side = (1 if c % 4 == 0 else -1) * (0.22 + 0.25 * rng.random()) * dist
            x, y = cx + dx * t * dist - dy * side, cy + dy * t * dist + dx * side
            z = top * (0.55 + 0.3 * rng.random())
        lim = 90.0 + 1.5 * S                # never over the landmark itself
        if math.hypot(x, y) < lim:
            f = lim / max(math.hypot(x, y), 1.0)
            x, y = x * f, y * f
        reach_ = 2.0 * S + 25.0
        under = max([h for bx, by, h in blds if abs(bx - x) < reach_ and abs(by - y) < reach_] + [0.0])
        z = max(z, under + 1.2 * S + 25.0)
        bm = bmesh.new()
        k = 4 + int(rng.random() * 4)
        for i in range(k):
            t = (i / (k - 1) - 0.5) * 2
            r = S * (0.55 + 0.45 * (1 - abs(t))) * (0.85 + 0.3 * rng.random())
            mx = Matrix.Translation((t * S * 1.25, (rng.random() - 0.5) * S * 0.6, r * 0.25)) @ Matrix.Diagonal((1, 1, 0.78, 1))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=mx)
        o = pf.mesh_obj("toy_cloud_%d" % c, bm, [m], smooth=False, loc=(x, y, z))
        o.rotation_euler[2] = rng.random() * 6.283
        o.visible_shadow = True
        o["pf_r"] = S * 2.0
        objs.append(o)
    wx, wy = 0.94, 0.33
    if frames and frames > 1:    # film: the drift is keyframed, the still framing below does not apply
        for i, o in enumerate(objs):
            x0, y0 = o.location.x, o.location.y
            for f, ph in ((1, 0.0), (max(2, frames // 2), 1.0), (frames, 0.0)):
                w = math.sin(ph * math.pi / 2 + i * 1.7) * rg * 0.06
                o.location.x, o.location.y = x0 + wx * w, y0 + wy * w
                o.keyframe_insert("location", frame=f)
            o.location.x, o.location.y = x0, y0
    pf.log("toy clouds: %d above %.0f m" % (n, top), [tuple(round(q) for q in o.location) for o in objs])
    return n


def frame_toy_clouds(sc, cam, landmark=(), margin=0.06):
    """A still: every toy cloud must sit fully inside the frame (margin of the frame size on each side) or fully outside
    it; one cut by the edge, one overlapping the landmark's silhouette or one overlapping another cloud is removed."""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    from mathutils import Vector
    cl = [o for o in bpy.data.objects if o.name.startswith("toy_cloud_")]
    if not cl:
        return 0
    bpy.context.view_layer.update()
    mw = cam.matrix_world
    right, up = mw.to_3x3() @ Vector((1, 0, 0)), mw.to_3x3() @ Vector((0, 1, 0))

    def rect(pts):
        q = [w2c(sc, cam, p) for p in pts]
        if any(v.z <= 0 for v in q):
            return None                                     # behind the camera: out of the picture
        return (min(v.x for v in q), min(v.y for v in q), max(v.x for v in q), max(v.y for v in q))

    def over(a, b, pad=0.0):
        return a[0] - pad < b[2] and a[2] + pad > b[0] and a[1] - pad < b[3] and a[3] + pad > b[1]

    lm = []
    for o in landmark:
        if getattr(o, "bound_box", None):
            r = rect([o.matrix_world @ Vector(c) for c in o.bound_box])
            if r:
                lm.append(r)
    kept, gone = [], 0
    for o in cl:
        R = float(o.get("pf_r", 20.0)) * 1.15
        c = o.matrix_world.translation
        r = rect([c + right * sx * R + up * sy * R for sx in (-1, 0, 1) for sy in (-1, 0, 1)])
        ok = True
        if r is not None:
            inside = r[0] >= margin and r[1] >= margin and r[2] <= 1 - margin and r[3] <= 1 - margin
            outside = r[2] < 0 or r[0] > 1 or r[3] < 0 or r[1] > 1
            ok = inside or outside
            if ok and inside and (any(over(r, b, 0.03) for b in lm) or any(over(r, k, 0.03) for k in kept)):
                ok = False
            if ok and inside:
                kept.append(r)
        if not ok:
            bpy.data.objects.remove(o, do_unlink=True)
            gone += 1
    pf.log("toy clouds: %d in frame or outside it, %d removed (cut by the edge or over the landmark / another cloud)" % (len(cl) - gone, gone))
    return gone


def mat_leaf_cards():
    """Leaf sprays: each small card shows a handful of leaves cut out of it. Close up, clumps alone read as green
    boulders; the cards give a crown its leafy, broken edge."""
    m, nt, out = new_mat("leaf_cards")
    oi = nd(nt, "ShaderNodeObjectInfo")
    tc = nd(nt, "ShaderNodeTexCoord")
    uv = tc.outputs["UV"]
    base = ramp(nt, oi.outputs["Random"], [(p, tuple(min(1.0, x * 1.08) for x in c)) for p, c in LEAF_GREENS])
    vor = nd(nt, "ShaderNodeTexVoronoi", {"Scale": 4.2, "Randomness": 0.9})
    mp = nd(nt, "ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (3.7, 3.7, 3.7)
    nt.links.new(VM(nt, "ADD", uv, mp.outputs[0]), vor.inputs["Vector"])
    leaf = M(nt, "LESS_THAN", vor.outputs["Distance"], 0.36)
    ux, uy, _ = sep(nt, uv)
    rad = M(nt, "SQRT", M(nt, "ADD", M(nt, "POWER", M(nt, "SUBTRACT", ux, 0.5), 2.0), M(nt, "POWER", M(nt, "SUBTRACT", uy, 0.5), 2.0)))
    alpha = M(nt, "MULTIPLY", leaf, M(nt, "LESS_THAN", rad, 0.48))
    c = mix(nt, 1.0, base, maprange(nt, noise_t(nt, tc.outputs["Object"], 0.9, 3, 0.6), 0.3, 0.7, 0.7, 1.3), "MULTIPLY")
    p = principled(nt, c, 0.55, spec=0.4)
    tr = nd(nt, "ShaderNodeBsdfTranslucent")
    put(nt, tr.inputs["Color"], mix(nt, 1.0, c, (1.7, 2.0, 0.9, 1), "MULTIPLY"))
    ms = nd(nt, "ShaderNodeMixShader", {"Fac": 0.35})
    nt.links.new(p.outputs[0], ms.inputs[1])
    nt.links.new(tr.outputs[0], ms.inputs[2])
    tp = nd(nt, "ShaderNodeBsdfTransparent")
    cut = nd(nt, "ShaderNodeMixShader")
    nt.links.new(alpha, cut.inputs[0])
    nt.links.new(tp.outputs[0], cut.inputs[1])
    nt.links.new(ms.outputs[0], cut.inputs[2])
    nt.links.new(cut.outputs[0], out.inputs[0])
    m.diffuse_color = (0.11, 0.19, 0.04, 1)
    return m


def mat_glass(name="glass", color=(0.10, 0.14, 0.16), mullion=3.0, rough=0.06):
    """Curtain-wall glass for a landmark: dark reflective panes with a thin frame every `mullion` metres."""
    m, nt, out = new_mat(name)
    g = geo(nt)
    P, N = g.outputs["Position"], g.outputs["Normal"]
    _, _, pz = sep(nt, P)
    tang = VM(nt, "NORMALIZE", VM(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
    hc = VM(nt, "DOT_PRODUCT", P, tang, out=1)
    fr = M(nt, "MAXIMUM", M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", hc, mullion)), 0.04),
           M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", pz, mullion * 1.2)), 0.04))
    p = principled(nt, mix(nt, fr, pf.rgba(color), (0.55, 0.56, 0.57, 1)), M(nt, "ADD", rough, M(nt, "MULTIPLY", fr, 0.4)), 0.0, spec=0.9)
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = pf.rgba(color)
    pf.viewer_facade(m, floor=mullion * 1.2, panel=mullion, sill=0.04, fin=0.02, spandrel=(0.55, 0.56, 0.57), fin_color=(0.55, 0.56, 0.57), vary=0.10)
    return m
