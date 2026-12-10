"""Named camera set-ups and render entry points for the MARROW film and stills.

    blender -b build/marrow_hero.blend --python render/shots.py -- still <shot> [--res WxH] [--spp N] [--out dir]
    blender -b build/marrow_hero.blend --python render/shots.py -- orbit <name> --frames 0:59 [...]
    blender -b build/marrow_hero.blend --python render/shots.py -- list

Every still also writes a 16-bit depth map (<shot>_z.png, metres mapped to 0..1 over [near, far]) so
the editor can add true parallax drift to a single rendered frame.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bpy
from mathutils import Vector

import marrow_scene as ms

C = ms.CENTER


def S(x, s, n=0.0):
    return ms.show(x, s, n)


# name: dict(loc, target (mm), lens, fstop, lights=dict(scale per light), hide=[collections/objects], world)
SHOTS = {
    # --- wide heroes
    "hero_front": dict(loc=ms.orbit(-27, 12, 1260), tgt=C + Vector((0, -10, -4)), lens=50, fstop=10.0),
    # the site banner: same view as hero_front, pulled back and aimed to the machine's left so the title has room
    "hero_wide": dict(loc=ms.orbit(-27, 12, 1400, C + Vector((-187, 85, -4))), tgt=C + Vector((-187, 85, -4)), lens=50, fstop=10.0),
    "hero_low": dict(loc=ms.orbit(-40, 2, 1150), tgt=C + Vector((-6, 0, 6)), lens=45, fstop=9.0),
    "hero_right": dict(loc=ms.orbit(34, 15, 1260), tgt=C + Vector((8, -10, -4)), lens=50, fstop=10.0),
    "rear_ribs": dict(loc=ms.orbit(150, 11, 1220), tgt=C + Vector((0, 30, 4)), lens=50, fstop=10.0),
    "side_profile": dict(loc=ms.orbit(-90, 3, 1500), tgt=C + Vector((0, 0, 0)), lens=65, fstop=11.0),
    "top_down": dict(loc=ms.orbit(-14, 56, 1250), tgt=C + Vector((0, -20, 0)), lens=50, fstop=10.0),
    # --- medium
    "board": dict(loc=S(-190, 340, 420), tgt=S(-48, 262, 10), lens=70, fstop=6.3),
    "gpu": dict(loc=S(200, 10, 400), tgt=S(-10, 88, 10), lens=70, fstop=6.3),
    "heart": dict(loc=S(300, 320, 260), tgt=S(90, 250, 22), lens=85, fstop=5.0),
    # --- macro
    "macro_skin": dict(loc=S(-205, 6, 96), tgt=S(-84, 70, 14), lens=90, fstop=5.6),
    "macro_ports": dict(loc=S(-190, 170, 190), tgt=S(-52, 262, 32), lens=90, fstop=6.3),
    "macro_knuckle": dict(loc=Vector((-170, 420, 300)), tgt=Vector((0, 292, 272)), lens=100, fstop=3.5),
    "macro_tube": dict(loc=S(120, 30, 190), tgt=S(-34, 86, 46), lens=90, fstop=5.6),
    # --- V2 (build/marrow_v2_hero.blend)
    "v2_hero": dict(loc=ms.orbit(-27, 12, 1300), tgt=C + Vector((0, -10, 8)), lens=50, fstop=10.0),
    # the site hero and README banner for V2 (the default build): hero_wide's framing, raised for V2's taller crown
    "v2_hero_wide": dict(loc=ms.orbit(-27, 12, 1400, C + Vector((-187, 85, 6))), tgt=C + Vector((-187, 85, 6)), lens=50, fstop=10.0),
    "v2_hero_right": dict(loc=ms.orbit(34, 15, 1300), tgt=C + Vector((8, -10, 8)), lens=50, fstop=10.0),
    "v2_rear": dict(loc=ms.orbit(150, 11, 1260), tgt=C + Vector((0, 30, 10)), lens=50, fstop=10.0),
    # the frame as frosted glass, the coolant in it lit: everything that is not frame, organ or sleeve hidden
    "v2_ghost": dict(loc=ms.orbit(-38, 16, 1240), tgt=C + Vector((4, 10, 12)), lens=50, fstop=12.0, ghost=True,
                     hide=("gpu_4090", "itx_board", "psu_atx", "radiator_240", "fan_120", "riser", "cable_", "ddc_pump", "scr_")),
    "v2_ghost_rear": dict(loc=ms.orbit(140, 18, 1240), tgt=C + Vector((0, 20, 12)), lens=50, fstop=12.0, ghost=True,
                          hide=("gpu_4090", "itx_board", "psu_atx", "radiator_240", "fan_120", "riser", "cable_", "ddc_pump", "scr_")),
    # macro: the 4090's hilum, two clear sleeves into the frame terminals above the card's top edge
    "v2_hilum": dict(loc=Vector((210, -130, 285)), tgt=Vector((42, 86, 180)), lens=100, fstop=5.6),
    # macro: the rear vertebra (J4) under radiator B, two M5 screws across the canal
    "v2_vertebra": dict(loc=Vector((150, 560, 170)), tgt=Vector((0, 294.5, 100)), lens=105, fstop=5.6),
}


def apply_shot(name, cam=None):
    sh = SHOTS[name]
    cam = cam or bpy.context.scene.camera
    cam.data.lens = sh["lens"]
    ms.aim(cam, sh["loc"], sh["tgt"], fstop=sh.get("fstop"))
    return sh


def setup_depth_output(path_stem, near, far):
    """Compositor: write normalised depth alongside the beauty frame."""
    sc = bpy.context.scene
    sc.view_layers[0].use_pass_z = True
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], comp.inputs["Image"])
    mr = nt.nodes.new("CompositorNodeMapRange")
    mr.inputs["From Min"].default_value = near
    mr.inputs["From Max"].default_value = far
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    mr.use_clamp = True
    nt.links.new(rl.outputs["Depth"], mr.inputs["Value"])
    fo = nt.nodes.new("CompositorNodeOutputFile")
    fo.base_path = str(pathlib.Path(path_stem).parent)
    fo.format.file_format = "PNG"
    fo.format.color_mode = "BW"
    fo.format.color_depth = "16"
    fo.format.color_management = "OVERRIDE"
    fo.format.view_settings.view_transform = "Raw"
    fo.file_slots[0].path = pathlib.Path(path_stem).name + "_z_"
    nt.links.new(mr.outputs["Value"], fo.inputs[0])
    return fo


def show_only(prefixes):
    """Hide everything under the root except objects whose name starts with one of prefixes (None = show all)."""
    root = bpy.data.objects["MARROW_ROOT"]
    for o in root.children_recursive:
        top = o
        while top.parent is not None and top.parent != root:
            top = top.parent
        vis = prefixes is None or any(top.name.startswith(p) for p in prefixes)
        o.hide_render = not vis


VARIANTS = {"frame_only": ("hero_front", ("frame_",)),
            "v2_frame": ("v2_hero", ("frame2_",)),       # the V2 manifold frame on its own, from the hero view
            "v3_frame": ("v3_hero", ("frame3_",))}
# V3 (build/marrow_v3_hero.blend) uses the V2 framings; v3_heart looks at the pump top printed into the frame
for _k in [k for k in SHOTS if k.startswith("v2_")]:
    SHOTS["v3_" + _k[3:]] = dict(SHOTS[_k])
SHOTS["v3_heart"] = dict(loc=S(420, 380, 520), tgt=S(70, 250, 0), lens=60, fstop=8.0)
SHOTS["v3_heart_ghost"] = dict(loc=S(420, 380, 520), tgt=S(70, 250, 0), lens=60, fstop=10.0, ghost=True,
                               hide=("gpu_4090", "itx_board", "psu_atx", "radiator_240", "fan_120", "riser", "cable_", "ddc_pump", "scr_"))


_SAVED_MATS = {}


def v2_look(sh):
    """Per-shot V2 dressing: hide listed parts; 'ghost' swaps the frame to frosted glass and shows the coolant."""
    root = bpy.data.objects["MARROW_ROOT"]
    ghost = sh.get("ghost", False)
    hide = sh.get("hide", ())
    for o in root.children_recursive:
        top = o
        while top.parent is not None and top.parent != root:
            top = top.parent
        if any(top.name.startswith(p) for p in hide):
            o.hide_render = True
        if o.name.startswith("marrow_"):
            o.hide_render = not ghost
        if o.name.startswith(("frame2_", "frame3_")) and o.type == "MESH":
            if o.name not in _SAVED_MATS:
                _SAVED_MATS[o.name] = o.data.materials[0]
            gm = bpy.data.materials.get("MAT_frame_ghost") or ms.mat_ghost()
            mm = bpy.data.materials.get("MAT_marrow")
            if mm is not None:                       # the marrow glows a little brighter in the ghost shots
                mm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.8
            o.data.materials[0] = gm if ghost else _SAVED_MATS[o.name]
    fl = bpy.data.objects.get("floor")
    if fl is not None and "floor" in hide:
        fl.hide_render = True


def render_still(name, out_dir, res=(1920, 1080), spp=96, depth=True, threads=4, exposure=0.0):
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_name = name
    if name in VARIANTS:
        name, only = VARIANTS[name]
        show_only(only)
    else:
        show_only(None)
    if bpy.data.objects.get("frame2_lower") is not None or bpy.data.objects.get("frame3_lower") is not None:
        v2_look(SHOTS[name])
    sc = ms.render_settings(res=res, spp=spp, threads=threads, exposure=exposure)
    sh = apply_shot(name)
    cam = sc.camera
    d = (Vector(sh["tgt"]) - Vector(sh["loc"])).length * ms.MM
    near, far = max(d * 0.35, 0.02), d * 2.6
    if depth:
        setup_depth_output(out_dir / out_name, near, far)
    sc.frame_set(1)
    ms.render_still(out_dir / f"{out_name}.png")
    (out_dir / f"{out_name}.json").write_text(__import__("json").dumps(dict(
        near=near, far=far, focus=d, lens=sh["lens"], sensor=36.0, res=list(res))))


def render_orbit(name, out_dir, frames, total, res=(1280, 720), spp=48, az0=-39.0, az1=-15.0, el=12.0, dist=1260.0,
                 lens=50.0, threads=4, tgt=None, exposure=0.0, push=60.0, side=0.0):
    """A slow real camera arc around the machine (frames are cross-blended by the film editor, so keep the
    step between frames near a pixel: about 0.3 degrees)."""
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    show_only(None)
    sc = ms.render_settings(res=res, spp=spp, threads=threads, exposure=exposure)
    sc.use_nodes = False
    sc.render.use_persistent_data = True              # only the camera moves: keep the BVH between frames
    cam = sc.camera
    cam.data.lens = lens
    tgt = C + Vector((0, -10, -4)) if tgt is None else tgt
    for f in frames:
        t = f / max(total - 1, 1)
        e = 0.4 * t + 0.6 * t * t * (3 - 2 * t)       # gentle ease in/out
        az = az0 + (az1 - az0) * e
        loc = ms.orbit(az, el + 1.5 * math.sin(math.pi * t), dist - push * e, tgt)
        view = (tgt - loc).normalized()
        right = view.cross(Vector((0, 0, 1))).normalized()
        ms.aim(cam, loc, tgt - right * side, fstop=10.0)      # side > 0: look left of the pivot, the machine sits right of centre
        ms.render_still(out_dir / f"{name}_{f:04d}.png")
        print("RENDERED", f, flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    mode = argv[0]
    opts = dict(res="1920x1080", spp="96", out=str(ms.BUILD / "stills"), frames="0:0", total="60", threads="4", exposure="0")
    names = []
    i = 1
    while i < len(argv):
        if argv[i].startswith("--"):
            opts[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            names.append(argv[i])
            i += 1
    res = tuple(int(v) for v in opts["res"].split("x"))
    if mode == "list":
        print("SHOTS", " ".join(SHOTS))
    elif mode == "still":
        for n in names:
            render_still(n, opts["out"], res=res, spp=int(opts["spp"]), threads=int(opts["threads"]), exposure=float(opts["exposure"]))
    elif mode == "orbit":
        a, b = [int(v) for v in opts["frames"].split(":")]
        kw = {k: float(opts[k]) for k in ("az0", "az1", "el", "dist", "lens", "push", "side") if k in opts}
        render_orbit(names[0] if names else "orbit", opts["out"], range(a, b + 1), int(opts["total"]), res=res, spp=int(opts["spp"]),
                     threads=int(opts["threads"]), exposure=float(opts["exposure"]), **kw)


if __name__ == "__main__":
    main()
