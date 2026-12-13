"""Shared set for the bleach scenes: grid room, table, red tub with liquid, man, bleach bottle, tweezers + $1 bill."""
import math
import bpy
from mathutils import Vector

TABLE_H, TUB_D = 0.70, 0.52
LIQ_TOP = TABLE_H + 0.18
HAND = (-0.09, 0.035, 0.065)        # right wrist relative to the bill pivot (where the tweezers are held)


def bill_material(S, root):
    """Bill print over a blank paper; `amount` 0 = full ink, 1 = ink gone (noise-threshold dissolve) -> socket."""
    mesh = next(o for o in root.children_recursive if o.type == "MESH")
    m = mesh.material_slots[0].material; nt = m.node_tree; N = nt.nodes
    bsdf = N["Principled BSDF"]; tex = next(n for n in N if n.type == "TEX_IMAGE")
    paper = N.new("ShaderNodeRGB"); paper.outputs[0].default_value = (*S.hex_rgb("#C9CCB6"), 1)
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 9; noise.inputs["Detail"].default_value = 8
    amt = N.new("ShaderNodeValue"); amt.outputs[0].default_value = 0.0
    # mask = smoothstep(noise - (1.4*amount - 0.2)) : patches clear first, edges stay soft
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"; mul.inputs[1].default_value = 1.4; mul.inputs[2].default_value = -0.2
    nt.links.new(amt.outputs[0], mul.inputs[0])
    nt.links.new(noise.outputs["Fac"], sub.inputs[0]); nt.links.new(mul.outputs[0], sub.inputs[1])
    ramp = N.new("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = -0.02; ramp.inputs["From Max"].default_value = 0.08
    nt.links.new(sub.outputs[0], ramp.inputs["Value"])
    ghost = N.new("ShaderNodeMix"); ghost.data_type = "RGBA"; ghost.inputs["Factor"].default_value = 0.10
    nt.links.new(paper.outputs[0], ghost.inputs["A"]); nt.links.new(tex.outputs["Color"], ghost.inputs["B"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(ramp.outputs[0], mix.inputs["Factor"])
    nt.links.new(ghost.outputs["Result"], mix.inputs["A"]); nt.links.new(tex.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    # paper relief: fine fibres + soft crinkle (wet paper), strongest once the ink is gone
    fib = N.new("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 420; fib.inputs["Detail"].default_value = 6
    cr = N.new("ShaderNodeTexNoise"); cr.inputs["Scale"].default_value = 14; cr.inputs["Detail"].default_value = 3
    add = N.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = 3.0
    nt.links.new(cr.outputs["Fac"], add.inputs[0]); nt.links.new(fib.outputs["Fac"], add.inputs[2])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.9; bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(add.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.55
    m.use_backface_culling = False
    return amt.outputs[0], m


def build_set(S, man=True, ink=0.0, wet=None):
    """wet: droplets on the bill (default: once the ink is gone and the bill is out of the liquid)."""
    room = S.grid_room()
    S.studio(center=(0, 0, 1.1), key=900, fill=350, rim=500)
    table = S.add("cylinder", "pedestal", loc=(0, 0, TABLE_H / 2), radius=0.2, depth=TABLE_H, vertices=48,
                  material=bpy.data.materials[room["material"]])
    tub = S.load("basin", length=TUB_D, loc=(0, 0, TABLE_H))
    S.recolor(tub, S.hex_rgb("#C8232C"), rough=0.25)
    water = S.mat("bleach", S.hex_rgb("#F2F4F0"), rough=0.02, transmission=1.0, ior=1.33)
    vol = water.node_tree.nodes.new("ShaderNodeVolumeAbsorption")
    # the liquid is ONE surface (a disc at the waterline): refracts seen from above and from below, and never
    # encloses the camera or the bill (a closed glass volume around them blocks the light -> black underwater)
    liq = S.add("circle", "liquid", loc=(0, 0, LIQ_TOP), vertices=96, radius=TUB_D * 0.455, fill_type="NGON",
                material=water)
    S.clear(liq)
    S.smooth(liq)
    bottle = S.load("bleach_bottle", height=0.30, loc=(-0.48, -0.30, TABLE_H), rot=(0, 0, math.radians(-25)))
    # bill hangs portrait, held at its top edge by tweezers
    bill = S.load("bill_1usd", length=0.156, loc=(0.0, -0.02, 0.0))
    bill.rotation_euler = (math.radians(90), math.radians(90), 0)       # plane -> vertical, long side up
    pivot = bpy.data.objects.new("bill_pivot", None); bpy.context.scene.collection.objects.link(pivot)
    bill.parent = pivot; bill.location = (0, 0, -0.078)                 # pivot = top edge centre
    # tweezers span from the hand (pivot + HAND) to the bill's top edge (pivot origin)
    tw = S.load("tweezers", length=0.125)
    tw.parent = pivot; tw.location = Vector(HAND) / 2
    tw.rotation_euler = (-Vector(HAND)).to_track_quat("X", "Z").to_euler()
    S.recolor(tw, S.hex_rgb("#C9CDD2"), rough=0.2)
    for o in tw.children_recursive:
        for s in getattr(o, "material_slots", []):
            if s.material: s.material.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    amount, _ = bill_material(S, bill)
    amount.default_value = ink
    if wet if wet is not None else ink >= 1.0: droplets(S, pivot)
    out = {"tub": tub, "liquid": liq, "bill": pivot, "ink": amount, "bottle": bottle, "table": table}
    if man:
        guy = S.load("man_eric", height=1.80, loc=(0, 0.34, 0), rot=(0, 0, 0))
        out["man"] = guy
    return out


def arm_ik(S, man, side, target_loc, parent=None):
    """Put the hand of `side` ('l'/'r') at target_loc with a 2-bone IK; returns the target empty (animate it).
    With `parent`, target_loc is relative to it and the hand follows it (e.g. the bill it holds)."""
    arm = S.rig(man)
    tgt = bpy.data.objects.new(f"hand_{side}", None); bpy.context.scene.collection.objects.link(tgt)
    tgt.parent = parent; tgt.location = target_loc
    pb = next(b for b in arm.pose.bones if b.name.startswith(f"lowerarm_{side}"))
    c = pb.constraints.new("IK"); c.target, c.chain_count = tgt, 2                     # forearm tail = wrist
    return tgt


def droplets(S, pivot, n=40, seed=5):
    """Wet look: flattened clear beads on the front face of the bill (only once it has been in the liquid)."""
    import random
    rnd = random.Random(seed); m = S.water("drop", ior=1.33)
    for i in range(n):
        r = rnd.uniform(0.0008, 0.0024)
        d = S.add("uv_sphere", f"drop{i}", radius=r, segments=12, ring_count=6, material=m,
                  loc=(rnd.uniform(-0.03, 0.03), -0.0008, -rnd.uniform(0.005, 0.15)), scale=(1, 0.45, 1.15))
        S.smooth(d); S.clear(d); d.parent = pivot


def bubbles(S, n=14, seed=3, x=0.12, z0=None, rise=0.25, dur=4.0):
    import random
    rnd = random.Random(seed); z0 = z0 or TABLE_H + 0.03
    glass = S.water("bubble", ior=1.0 / 1.33)
    for i in range(n):
        r = rnd.uniform(0.002, 0.006)
        b = S.add("uv_sphere", f"bubble{i}", loc=(rnd.uniform(-x, x), rnd.uniform(-0.12, 0.06), z0), radius=r,
                  segments=16, ring_count=8, material=glass)
        S.smooth(b); S.clear(b)
        t0 = rnd.uniform(-dur, dur)
        S.keys(b, "location", [(max(0, t0), (b.location.x, b.location.y, z0 + rise * max(0, -t0) / dur)),
                               (dur, (b.location.x + rnd.uniform(-0.01, 0.01), b.location.y,
                                      z0 + rise * (dur - t0) / dur))], interp="LINEAR")
