"""placeforge engine, entry point. Builds the place and renders, exports or films it.

    blender -b --python pf_scene.py -- project=<dir> [key=value ...]

    build=1                 build only, render nothing (checks the scripts; fine on any machine)
    view=<name>             photo | hero | wide | close | top | street | any view in place.json
    name=<file>             output name in <project>/renders/ (default: the view's name)
    pct=50 samples=64       preview size and quality;  w= h=  the frame
    tod=day|sunset|night    time of day
    fmt=jpg                 write a JPEG instead of a PNG (small previews to pull from a rented machine)
    anim=1 frames=a-b       film frames from film/shots.json into <project>/film/frames/
    anim=1 pick=12,200      single film frames as stills (look-dev of the shots)
    export=web              scene.bin + scene.json for the Three.js viewer in <project>/web/data/
    bake=1                  Cycles lighting baked for the page into <project>/web/bake/ (pf bake; res= r= samples=)
    save=<file.blend>       keep the built scene
    device=CPU|CUDA|OPTIX|HIP|ONEAPI|METAL     force a render device
    look.exposure.day=0.6   any dotted key overrides place.json for this run (how the loop tunes)
"""
import bpy, importlib.util, math, os, random, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pf_core as pf
import pf_look as look
import pf_city as city
import pf_cam as cam
from pf_core import arg, cfg


def load_landmark():
    p = os.path.join(pf.PROJECT, cfg("landmark.script", "landmark.py"))
    if not os.path.exists(p):
        pf.log("no landmark.py: the map's own footprint stands in for the landmark")
        return None
    spec = importlib.util.spec_from_file_location("landmark", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def render_still(sc, name):
    out = os.path.join(pf.PROJECT, "renders")
    os.makedirs(out, exist_ok=True)
    jpg = arg("fmt") == "jpg"
    sc.render.image_settings.file_format = "JPEG" if jpg else "PNG"
    if jpg:
        sc.render.image_settings.quality = 92
    else:
        sc.render.image_settings.color_depth = "8"
    sc.render.filepath = os.path.join(out, name + (".jpg" if jpg else ".png"))
    bpy.ops.render.render(write_still=True)
    pf.log("SAVED", sc.render.filepath)


def main():
    t0 = time.time()
    if not arg("project"):
        raise SystemExit(__doc__)
    pf.init(arg("project"))
    anim = arg("anim") == "1"
    shots = fps = None
    if anim:
        shots, fps = cam.load_shots()
        f0 = int((arg("frames") or arg("pick", "1")).replace("-", ",").split(",")[0])
        pf.ARGS["tod"] = next((s.get("tod", "day") for s in shots if s["a"] <= f0 <= s["b"]), "day")
    pf.log("place:", cfg("name"), "| time of day:", pf.tod())
    if arg("bake") == "1":                         # pf bake: remember which faces of the city mesh belong to which box / footprint
        import pf_bake
        pf_bake.install()
    sc = look.scene()
    look.world(sc)
    look.sun_lamp()
    lm = load_landmark()
    mp, B, trees = city.build(int(arg("seed", 1)), getattr(lm, "KEEP_OUT", ()))
    H = float(cfg("landmark.height_m", 0) or 0)
    if lm:
        before = set(bpy.data.objects)
        info = lm.build(mp) or {}
        H = float(info.get("height", H) or H)
        pf.MEASURES = dict(getattr(lm, "MEASURES", None) or {}, **(info.get("measures") or {}))
        # light effects (beams, flash cards: object property pf_fx) are not structure: no height check, no flight clearance
        pf.LANDMARK = [o for o in bpy.data.objects if o not in before and o.type == "MESH" and not o.get("pf_fx")]
    nbp = os.path.join(pf.PROJECT, "neighbours.py")
    if os.path.exists(nbp):                        # the named buildings nearby, modelled by hand like the landmark
        spec = importlib.util.spec_from_file_location("neighbours", nbp)
        nbm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(nbm)
        before = set(bpy.data.objects)
        nbm.build(mp)
        pf.NEIGHBOURS = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        pf.log("neighbours: %d hand-modelled object(s)" % len(pf.NEIGHBOURS))
    import pf_relief                               # hills and mountains past the terrain grid (pf relief P made the data)
    pf_relief.build()
    if H <= 0:                                    # no model, no stated height: the tallest mapped thing at the pin
        H = max([b.get("h", 0) or 0 for b in mp.buildings if city.inside(b["p"], 0.0, 0.0)] + [30.0])
    rng = random.Random(7)
    trees = city.finish(mp, B, trees, rng)
    pf.TREES_AT = trees
    reach = max(mp.FR * 4.0, 25000.0)
    look.haze(max(reach, 60000.0))              # far enough to be opaque at its edge; a box as big as the ground shows a hard line at the horizon
    look.clouds(reach)
    look.toy_clouds(H, mp.R, shots[-1]["b"] if shots else 0, [(sum(q[0] for q in b["p"]) / len(b["p"]), sum(q[1] for q in b["p"]) / len(b["p"]), b.get("h", 0) or 0) for b in mp.buildings if not city.inside(b["p"], 0.0, 0.0)])       # diorama: faceted white puffs above the city (look.toy_clouds)
    if arg("grade", "1") == "1":
        look.grade(sc)
    life = None
    if arg("life", "1") == "1":
        try:
            import pf_life
            life = pf_life.build(mp, rng, H)
            look.style_models([bpy.data.collections.get(n) for n in ("life", "life_protos")])
        except Exception as e:
            pf.log("life skipped:", repr(e))
    pf.log("built in %.1f s" % (time.time() - t0))
    import pf_checks                               # the silent failures of earlier places, stopped before a render
    pf_checks.run(mp, life, H)
    if arg("inspect") == "1":                     # pf inspect: geometry checks of every modelled building, nothing rendered (engine/pf_inspect.py)
        import pf_inspect
        pf_inspect.run(mp)
        return
    if arg("bake") == "1":                         # Cycles lighting baked once for the web page (engine/pf_bake.py)
        import pf_bake
        pf_bake.run(sc, mp, B, trees, H)
        return
    if arg("export") == "web":
        import pf_export
        pf_export.export(mp, B, trees, H, life)
        return
    for o in bpy.data.objects:                     # things that stand only part of the year (pf.only_in)
        if o.get("pf_season") and cfg("look.season", "summer") not in str(o["pf_season"]).split(","):
            o.hide_render = True
    c = cam.camera(sc, mp, H) if not anim else None
    if c is not None:
        look.frame_toy_clouds(sc, c, pf.LANDMARK)        # still: clouds fully in frame (6% margin) or fully out, none over the landmark
    poses = None
    if anim:
        c = bpy.data.cameras.new("cam")
        c.sensor_width, c.clip_start, c.clip_end = 36.0, 0.5, 200000
        o = pf.link_obj(bpy.data.objects.new("cam", c))
        sc.camera = o
        poses = cam.animate(sc, o, shots, fps)
        c = o

    state = {"base": None, "exp": sc.view_settings.exposure}

    def shot_exposure(f):
        """A shot may carry "exposure": stops added to the scene's (a look up into shadowed steel against the sky)."""
        if poses and shots:
            i = poses.get("shot", {}).get(f)
            sc.view_settings.exposure = state["exp"] + (float(shots[i].get("exposure", 0.0)) if i is not None else 0.0)

    def update(f):
        """Everything that moves, placed for frame f (frames render one at a time, in any order, on any machine).
        f may be fractional: the motion blur keys sample the shutter round the frame being rendered."""
        t = (f - 1) / float(fps or 24)
        if poses:
            cam.set_frame(c, poses, f, state["base"])
        for sock, fn in pf.TIMED:
            sock.default_value = fn(t)
        pf.jets_update(t)
        pf.movers_update(t)
        if life:
            life.update(f, t)
        if lm and hasattr(lm, "update"):
            lm.update(f, t)

    blur = None
    if anim and cfg("film.motion_blur", True) not in (False, 0, "0", "false"):
        # Motion blur from keys, not from a Python frame handler (a handler called inside a Cycles render deadlocks).
        # Before each frame every mover gets three keys, at the shutter's open, middle and close; Cycles reads the
        # curves between them. Movers are found by moving the clock and seeing what moved: cars, trains, people,
        # boats, the helicopter and its rotors, head lamps and the camera.
        sh = float(cfg("film.shutter", 0.5))
        sc.render.use_motion_blur = True
        sc.render.motion_blur_shutter = sh
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
        objs = [o for o in bpy.data.objects if o.type in ("MESH", "EMPTY", "CAMERA", "LIGHT")]

        def pose_of(o):
            return (tuple(o.location), tuple(o.rotation_euler), tuple(o.rotation_quaternion), tuple(o.scale))

        f0 = shots[0]["a"]
        update(f0)
        p0 = [pose_of(o) for o in objs]
        update(f0 + max(2, int(fps or 24)))
        moving = [o for o, p in zip(objs, p0) if pose_of(o) != p]
        for o in moving:
            if o.type == "MESH" and hasattr(o, "cycles"):
                o.cycles.use_deform_motion = False      # people swap pose meshes: object motion only

        def blur(f):
            for o in moving:
                o.animation_data_clear()
            if poses:
                c.data.animation_data_clear()
            for ff in (f - sh / 2, f + sh / 2, f):
                update(ff)
                for o in moving:
                    o.keyframe_insert("location", frame=ff)
                    o.keyframe_insert("rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler", frame=ff)
                if poses:
                    c.data.keyframe_insert("lens", frame=ff)
        pf.log("film: motion blur on, shutter %.2f of a frame, %d moving object(s)" % (sh, len(moving)))

    if arg("save"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("save")))
        pf.log("SAVED", arg("save"))
    if arg("build") == "1":
        if anim:
            for s in shots:
                update(s["a"])
                update(s["b"])
            pf.log("film: %d shots, %d frames, %.1f s at %d fps: per-frame update ok" % (len(shots), shots[-1]["b"], shots[-1]["b"] / fps, fps))
        pf.log("BUILD OK")
        return
    if anim:
        if arg("frames"):
            a, b = (int(x) for x in arg("frames").split("-"))
            out = os.path.join(pf.PROJECT, "film", "frames")
            os.makedirs(out, exist_ok=True)
            sc.render.image_settings.file_format = "PNG"
            sc.render.image_settings.color_depth = "8"
            sc.render.use_persistent_data = True
            for f in range(a, b + 1):
                fp = os.path.join(out, "f%05d.png" % f)
                if os.path.exists(fp):          # another process has claimed it
                    continue
                open(fp, "w").close()
                state["base"] = f
                shot_exposure(f)
                if blur:
                    blur(f)
                sc.frame_set(f)
                update(f)
                sc.render.filepath = fp
                bpy.ops.render.render(write_still=True)
                pf.log("SAVED", fp)
            pf.log("FRAMES DONE %d-%d" % (a, b))
        else:
            for f in (int(x) for x in arg("pick", "1").split(",")):
                state["base"] = f
                shot_exposure(f)
                if blur:
                    blur(f)
                sc.frame_set(f)
                update(f)
                render_still(sc, arg("name", "film") + "_f%05d" % f)
    else:
        update(1)
        render_still(sc, arg("name", arg("view") or ("photo" if cam.photo_pose() else "hero")))
    pf.log("total %.1f s" % (time.time() - t0))


main()
