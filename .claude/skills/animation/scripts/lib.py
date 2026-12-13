"""Blender helpers for shot scripts (runs inside bpy). A shot script defines build(S) and uses only these helpers
plus plain bpy. Times are in seconds of SHOT time (0 = first rendered frame of the shot, handles included).

The look defaults here are the measured targets in _shared/style.md: bright mid-key, AgX, shallow DOF, motion blur.
"""
import glob, math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[4]
FPS, FPS_BASE = 30000, 1001
FPSF = FPS / FPS_BASE


def f(t):
    """Shot seconds -> frame number (frames start at 1)."""
    return round(t * FPSF) + 1


# ---------------------------------------------------------------- scene / render
def reset(res=(720, 1280), samples=24):
    """720x1280 renders are upscaled to 1080x1920 by assemble.py: 2.25x fewer pixels; DOF/motion blur hide it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps, sc.render.fps_base = FPS, FPS_BASE
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples, cy.adaptive_threshold = samples, 0.05
    cy.use_denoising, cy.denoiser = True, "OPENIMAGEDENOISE"
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 6, 2, 2
    cy.transmission_bounces, cy.transparent_max_bounces, cy.volume_bounces = 6, 8, 0
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    cy.use_animated_seed = True
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, 0.5
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.world = bpy.data.worlds.new("world")
    return sc


# ---------------------------------------------------------------- assets
def load(name, height=None, length=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Import assets/<name>/*.gltf under one empty, scaled so its bounding box has the given height (z) or longest
    horizontal side (length), origin at the bottom centre. Returns the empty; .get('armature') holds the rig if any."""
    before = set(bpy.data.objects)
    # TEMPERANCE points each bone at its child, so IK effectors (bone tails) sit on the real joints
    bpy.ops.import_scene.gltf(filepath=glob.glob(str(ROOT / "assets" / name / "*.gltf"))[0], bone_heuristic="TEMPERANCE")
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    size = mx - mn
    s = height / size.z if height else (length / max(size.x, size.y) if length else 1.0)
    for o in new:
        if o.parent is root: o.location -= Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    root.scale = (s, s, s)
    root.location, root.rotation_euler = loc, rot
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    root["armature"] = arm.name if arm else ""
    return root


def rig(root):
    return bpy.data.objects[root["armature"]] if root["armature"] else None


def pose(armature, t, bones, interp="BEZIER"):
    """bones: {bone_name_prefix: (x, y, z) degrees}. Keys the rotation at shot time t."""
    for prefix, deg in bones.items():
        pb = next(b for b in armature.pose.bones if b.name.startswith(prefix))
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = [math.radians(d) for d in deg]
        pb.keyframe_insert("rotation_euler", frame=f(t))
    _interp(armature, interp)


# ---------------------------------------------------------------- animation
def keys(obj, path, pairs, interp="BEZIER"):
    """pairs: [(t, value), ...] -> eased keyframes (BEZIER = ease in/out; LINEAR; CONSTANT)."""
    for t, v in pairs:
        setattr(obj, path, v)
        obj.keyframe_insert(path, frame=f(t))
    _interp(obj, interp)


def _interp(obj, interp):
    ad = obj.animation_data
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if interp == "BEZIER": kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _fcurves(action):
    if hasattr(action, "fcurves") and action.fcurves: return action.fcurves
    out = []   # Blender 4.4+ layered actions
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags: out.extend(bag.fcurves)
    return out


def node_key(socket, pairs, owner):
    """Key a shader input (e.g. dissolve amount) over shot time."""
    for t, v in pairs:
        socket.default_value = v
        socket.keyframe_insert("default_value", frame=f(t))
    _interp(owner, "BEZIER")


# ---------------------------------------------------------------- camera
def camera(lens=40, fstop=2.0, sensor=36):
    """Camera aimed at an empty `target` (Track To); depth of field focuses on the target. Move both with keys()."""
    cd = bpy.data.cameras.new("cam"); cd.lens, cd.sensor_width = lens, sensor
    cd.clip_start, cd.clip_end = 0.003, 200   # macro shots sit a few cm from the subject
    cam = bpy.data.objects.new("cam", cd); bpy.context.scene.collection.objects.link(cam)
    tgt = bpy.data.objects.new("target", None); bpy.context.scene.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO"); c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    cd.dof.use_dof, cd.dof.focus_object, cd.dof.aperture_fstop = True, tgt, fstop
    bpy.context.scene.camera = cam
    return cam, tgt


def shake(cam, amount=0.004, speed=0.6):
    """Hand-held drift (noise modifier on location) so no frame is ever dead still."""
    if not (cam.animation_data and cam.animation_data.action):
        cam.keyframe_insert("location", frame=1)
    for fc in _fcurves(cam.animation_data.action):
        if fc.data_path == "location":
            m = fc.modifiers.new("NOISE"); m.scale, m.strength, m.phase = 40 / speed, amount * 2, fc.array_index * 13


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, transmission=0.0, ior=1.45, emission=None, strength=1.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = transmission, ior
    b.inputs["Alpha"].default_value = alpha
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1); b.inputs["Emission Strength"].default_value = strength
    return m


def water(name="water", tint=(1, 1, 1), ior=1.33):
    """Clear liquid/glass material. Objects using it must go through clear(obj), or they block the lights."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    glass = N.new("ShaderNodeBsdfGlass"); glass.inputs["Color"].default_value = (*tint, 1)
    glass.inputs["IOR"].default_value, glass.inputs["Roughness"].default_value = ior, 0.02
    N.remove(N["Principled BSDF"]); nt.links.new(glass.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def clear(obj):
    """Clear objects (water, droplets, bubbles, glass) cast no shadow. Cycles renders without caustics, so a
    refracting surface between a light and a subject would otherwise leave the subject black (e.g. underwater)."""
    obj.visible_shadow = False
    return obj


def recolor(root, color, rough=None):
    """Tint every material under an imported asset (e.g. make a basin red)."""
    for o in root.children_recursive:
        for s in getattr(o, "material_slots", []):
            if not s.material or not s.material.use_nodes: continue
            b = s.material.node_tree.nodes.get("Principled BSDF")
            if not b: continue
            for l in list(b.inputs["Base Color"].links): s.material.node_tree.links.remove(l)
            b.inputs["Base Color"].default_value = (*color, 1)
            if rough is not None: b.inputs["Roughness"].default_value = rough


def assign(obj, m):
    obj.data.materials.clear(); obj.data.materials.append(m)


def hex_rgb(h):
    """sRGB hex -> linear RGB tuple (materials are linear)."""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ---------------------------------------------------------------- primitives
def add(kind, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), material=None, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=loc, rotation=rot, **kw)
    o = bpy.context.active_object; o.name, o.scale = name, scale
    if material: assign(o, material)
    return o


def smooth(o):
    for p in o.data.polygons: p.use_smooth = True


# ---------------------------------------------------------------- environments
def world_color(color, strength=1.0):
    w = bpy.context.scene.world; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1); bg.inputs["Strength"].default_value = strength


def sky(sun_elev=50, sun_rot=30, strength=0.6):
    """Clear daylight: physical sky + matching sun (outdoor scenes)."""
    w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree
    sk = nt.nodes.new("ShaderNodeTexSky")
    sk.sun_elevation, sk.sun_rotation = math.radians(sun_elev), math.radians(sun_rot)
    nt.links.new(sk.outputs[0], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = strength
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy, sun.angle = 4.0, math.radians(2)
    o = bpy.data.objects.new("sun", sun); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - sun_elev), 0, math.radians(sun_rot + 180))
    return o


def area(name, loc, target=(0, 0, 1), power=300, size=2.0, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy, ld.size, ld.color = power, size, color
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


def studio(center=(0, 0, 1), key=700, fill=250, rim=350):
    """Bright soft three-point light around `center` (people and props in the void)."""
    c = Vector(center)
    area("key", c + Vector((-2.2, -2.6, 1.8)), center, key, 2.5)
    area("fill", c + Vector((2.6, -2.2, 0.6)), center, fill, 3.0)
    area("rim", c + Vector((1.2, 2.4, 2.0)), center, rim, 1.5, (0.85, 0.92, 1.0))


def grid_room(size=14, height=8, line=0.012, cell=0.6):
    """The blue holodeck void: curved cove (floor sweeping into the back wall) with glowing cyan grid lines."""
    m = bpy.data.materials.new("grid"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    out = N["Material Output"]; bsdf = N["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*hex_rgb("#1A44A6"), 1)
    bsdf.inputs["Roughness"].default_value = 0.35
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    lines = []
    for axis in ("X", "Y", "Z"):
        md = N.new("ShaderNodeMath"); md.operation = "PINGPONG"; md.inputs[1].default_value = cell / 2
        nt.links.new(sep.outputs[axis], md.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = line
        nt.links.new(md.outputs[0], lt.inputs[0]); lines.append(lt)
    mx1 = N.new("ShaderNodeMath"); mx1.operation = "MAXIMUM"; nt.links.new(lines[0].outputs[0], mx1.inputs[0])
    nt.links.new(lines[1].outputs[0], mx1.inputs[1])
    mx2 = N.new("ShaderNodeMath"); mx2.operation = "MAXIMUM"; nt.links.new(mx1.outputs[0], mx2.inputs[0])
    nt.links.new(lines[2].outputs[0], mx2.inputs[1])
    bsdf.inputs["Emission Color"].default_value = (*hex_rgb("#3FD0FF"), 1)
    glow = N.new("ShaderNodeMath"); glow.operation = "MULTIPLY"; glow.inputs[1].default_value = 2.5
    nt.links.new(mx2.outputs[0], glow.inputs[0]); nt.links.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
    # cove: a plane extruded up a quarter circle at the back
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object; o.name = "grid_room"
    import bmesh
    bm = bmesh.new(); r = 2.5   # profile in (y, z): flat floor, quarter-circle cove of radius r, vertical wall
    prof = [(-size, 0.0)] + [(r * math.sin(a), r - r * math.cos(a)) for a in [i * math.pi / 16 for i in range(9)]]
    prof.append((r, height))
    verts = [[bm.verts.new((x, y + 3, z)) for (y, z) in prof] for x in (-size, size)]
    for i in range(len(prof) - 1):
        bm.faces.new((verts[0][i], verts[1][i], verts[1][i + 1], verts[0][i + 1]))
    bm.to_mesh(o.data); bm.free(); assign(o, m); smooth(o)
    world_color(hex_rgb("#2A5BC0"), 0.6)
    o["material"] = m.name
    return o
