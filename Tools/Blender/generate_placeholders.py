"""
IronFront placeholder asset generator for Blender (3.6+ / 4.x).

Builds ORIGINAL procedural blockout models for:
- 10 agents (Viper, Ghost, Ranger, Falcon, Titan, Shadow, Rogue, Nomad, Hunter, Reaper)
  with a basic humanoid armature and rigid vertex groups.
- All required weapons / knives / grenades.

These are STARTER BLOCKOUTS, not final art. Export FBX into Unity and improve/replace
with sculpted models per Docs/ASSET_SPECS.md.

Headless usage:
    blender -b -P Tools/Blender/generate_placeholders.py -- --out Assets/_Project/Models/Generated
"""

import bpy
import math
import os
import sys
import json
from mathutils import Vector

# ----------------------------------------------------------------------------
# Args
# ----------------------------------------------------------------------------
def parse_out_dir():
    argv = sys.argv
    out = None
    if "--" in argv:
        args = argv[argv.index("--") + 1:]
        for i, a in enumerate(args):
            if a == "--out" and i + 1 < len(args):
                out = args[i + 1]
    if out is None:
        # Default next to this script: <project>/Assets/_Project/Models/Generated
        here = os.path.dirname(os.path.abspath(__file__))
        out = os.path.abspath(os.path.join(here, "..", "..", "Assets", "_Project", "Models", "Generated"))
    return os.path.abspath(out)

OUT_DIR = parse_out_dir()
AGENT_DIR = os.path.join(OUT_DIR, "Agents")
WEAPON_DIR = os.path.join(OUT_DIR, "Weapons")
os.makedirs(AGENT_DIR, exist_ok=True)
os.makedirs(WEAPON_DIR, exist_ok=True)

MANIFEST = {"agents": [], "weapons": [], "note": "Procedural placeholder blockouts; not final art."}

# ----------------------------------------------------------------------------
# Scene / material helpers
# ----------------------------------------------------------------------------
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.cameras, bpy.data.lights):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


_MAT_CACHE = {}


def make_mat(name, color, metallic=0.0, roughness=0.6):
    key = (name, tuple(color), metallic, roughness)
    if key in _MAT_CACHE and _MAT_CACHE[key].name in bpy.data.materials:
        return _MAT_CACHE[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    _MAT_CACHE[key] = m
    return m


def rgba(hexv):
    return (((hexv >> 16) & 255) / 255.0, ((hexv >> 8) & 255) / 255.0, (hexv & 255) / 255.0)


def add_vgroup(obj, name):
    vg = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')


def bevel(obj, width=0.008, segments=2):
    try:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = width
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(40)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception:
        pass


def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def tag(obj, group, mat, smooth_it=True, bevel_it=False):
    obj.data.materials.append(mat)
    if smooth_it:
        smooth(obj)
    if bevel_it:
        bevel(obj)
    if group:
        add_vgroup(obj, group)
    return obj


def box(size, loc, mat, group=None, rot=(0, 0, 0), bv=True, name="Part"):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return tag(o, group, mat, smooth_it=False, bevel_it=bv)


def cyl(radius, depth, loc, mat, group=None, rot=(0, 0, 0), verts=16, name="Cyl"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    return tag(o, group, mat, smooth_it=True)


def sphere(radius, loc, scale, mat, group=None, name="Sphere"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return tag(o, group, mat, smooth_it=True)


def cone(r1, r2, depth, loc, mat, group=None, rot=(0, 0, 0), name="Cone"):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    return tag(o, group, mat, smooth_it=True)


def join_objects(objs, name):
    objs = [o for o in objs if o and o.name in bpy.data.objects]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return joined


def export_fbx(objs, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        bake_space_transform=True,
        axis_forward='-Z',
        axis_up='Y',
        mesh_smooth_type='FACE',
        add_leaf_bones=False,
        bake_anim=False,
    )


# ----------------------------------------------------------------------------
# Agents
# ----------------------------------------------------------------------------
AGENTS = [
    ("Viper", "CT", 0x4a7aa8, 0x2f6f8f),
    ("Ghost", "CT", 0x55606b, 0x9fb3c8),
    ("Ranger", "CT", 0x4f6b4a, 0xa9b56a),
    ("Falcon", "CT", 0x5f7d95, 0xd7a43a),
    ("Titan", "CT", 0x3f4a55, 0xb0703a),
    ("Shadow", "T", 0x3a3340, 0x8e4b8e),
    ("Rogue", "T", 0x6a3a3a, 0xd35a5a),
    ("Nomad", "T", 0x6e5a3a, 0xd7b05a),
    ("Hunter", "T", 0x3f5a45, 0x7acf8f),
    ("Reaper", "T", 0x4a2f3a, 0xd45a8a),
]


def build_agent(name, team, base_hex, accent_hex):
    clear_scene()
    cloth = make_mat(f"M_{name}_Cloth", rgba(base_hex), 0.0, 0.82)
    gear = make_mat(f"M_{name}_Gear", rgba(0x23282e), 0.05, 0.68)
    armor = make_mat(f"M_{name}_Armor", rgba(0x3a424b), 0.15, 0.55)
    accent = make_mat(f"M_{name}_Accent", rgba(accent_hex), 0.1, 0.5)
    skin = make_mat(f"M_{name}_Skin", (0.55, 0.40, 0.31), 0.0, 0.65)
    boot = make_mat(f"M_{name}_Boot", (0.09, 0.09, 0.10), 0.05, 0.75)
    glove = make_mat(f"M_{name}_Glove", (0.12, 0.13, 0.15), 0.02, 0.8)

    parts = []

    # Torso / pelvis
    parts.append(sphere(0.21, (0, 0, 1.28), (0.95, 0.62, 1.05), cloth, "Chest", "Torso"))
    parts.append(sphere(0.19, (0, 0, 1.02), (0.95, 0.65, 0.72), cloth, "Hips", "Pelvis"))
    parts.append(sphere(0.205, (0, -0.035, 1.31), (0.96, 0.55, 0.82), armor, "Chest", "VestFront"))
    parts.append(sphere(0.21, (0, 0.04, 1.32), (0.95, 0.52, 0.85), armor, "Chest", "VestBack"))
    # pouches on vest
    for x in (-0.11, 0.0, 0.11):
        parts.append(box((0.085, 0.055, 0.12), (x, -0.185, 1.13), gear, "Spine", name="Pouch"))
    parts.append(box((0.42, 0.2, 0.055), (0, 0, 0.98), gear, "Hips", name="Belt"))
    parts.append(box((0.07, 0.06, 0.09), (0.16, -0.1, 0.96), accent, "Hips", name="BeltPouch"))

    # Neck / head
    parts.append(cyl(0.062, 0.12, (0, 0, 1.56), skin, "Neck", name="Neck"))
    parts.append(sphere(0.115, (0, -0.005, 1.69), (0.9, 1.0, 1.15), skin, "Head", "Head"))
    # face mask / balaclava lower part
    parts.append(sphere(0.116, (0, -0.02, 1.655), (0.9, 0.94, 0.62), gear, "Head", "Mask"))
    # helmet / headgear
    parts.append(sphere(0.135, (0, 0.005, 1.72), (0.98, 1.02, 0.72), armor, "Head", "Helmet"))
    parts.append(box((0.19, 0.03, 0.035), (0, -0.12, 1.72), gear, "Head", name="HelmetBand"))
    # eyes hint
    for sx in (-0.045, 0.045):
        parts.append(sphere(0.018, (sx, -0.105, 1.70), (1.2, 0.5, 0.7), gear, "Head", "EyeLens"))

    # Arms
    for side, s in (("L", 1), ("R", -1)):
        sx = s * 0.245
        parts.append(sphere(0.105, (sx, 0, 1.43), (0.95, 0.9, 0.8), armor, f"Shoulder.{side}", f"ShoulderPad.{side}"))
        parts.append(sphere(0.085, (s * 0.31, 0, 1.30), (0.85, 0.85, 1.55), cloth, f"UpperArm.{side}", f"UpperArm.{side}"))
        parts.append(sphere(0.07, (s * 0.345, 0.0, 1.07), (0.88, 0.88, 1.55), cloth, f"LowerArm.{side}", f"LowerArm.{side}"))
        parts.append(box((0.085, 0.09, 0.09), (s * 0.36, 0, 0.93), glove, f"LowerArm.{side}", name=f"GloveCuff.{side}"))
        parts.append(sphere(0.062, (s * 0.36, -0.005, 0.86), (0.8, 0.62, 1.05), glove, f"Hand.{side}", f"Hand.{side}"))
        # fingers (simple grouped blockout)
        for fi in range(4):
            fy = -0.035 + fi * 0.023
            parts.append(box((0.04, 0.018, 0.085), (s * 0.36, fy - 0.028, 0.795), glove, f"Hand.{side}", name=f"Fingers.{side}"))
        parts.append(box((0.025, 0.035, 0.07), (s * 0.325, -0.055, 0.87), glove, f"Hand.{side}", rot=(0.2, 0, s * 0.5), name=f"Thumb.{side}"))

    # Legs / feet
    for side, s in (("L", 1), ("R", -1)):
        lx = s * 0.105
        parts.append(sphere(0.11, (lx, 0, 0.78), (0.9, 0.9, 1.55), cloth, f"UpperLeg.{side}", f"Thigh.{side}"))
        parts.append(box((0.145, 0.13, 0.13), (lx, -0.035, 0.57), gear, f"UpperLeg.{side}", name=f"KneePouch.{side}"))
        parts.append(sphere(0.085, (lx, 0, 0.34), (0.92, 0.9, 1.65), cloth, f"LowerLeg.{side}", f"Shin.{side}"))
        parts.append(box((0.14, 0.13, 0.1), (lx, 0.0, 0.44), armor, f"LowerLeg.{side}", name=f"KneePad.{side}"))
        parts.append(box((0.15, 0.26, 0.11), (lx, -0.055, 0.065), boot, f"Foot.{side}", name=f"Boot.{side}"))
        parts.append(box((0.14, 0.13, 0.18), (lx, 0.005, 0.15), boot, f"LowerLeg.{side}", name=f"BootShaft.{side}"))

    # Team marker patch
    parts.append(box((0.07, 0.03, 0.06), (-0.2, -0.145, 1.38), accent, "Chest", name="TeamPatch"))
    # backpack / radio for some silhouette variety
    parts.append(box((0.26, 0.12, 0.3), (0, 0.16, 1.28), gear, "Chest", name="Backpack"))
    parts.append(cyl(0.012, 0.16, (0.12, 0.2, 1.48), armor, "Chest", name="RadioAntenna"))

    body = join_objects(parts, f"Agent_{name}_Body")

    # Armature
    arm_data = bpy.data.armatures.new(f"Agent_{name}_Rig")
    arm_obj = bpy.data.objects.new(f"Agent_{name}_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(bname, head, tail, parent=None):
        b = arm_data.edit_bones.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = arm_data.edit_bones[parent]
        return b

    bone("Hips", (0, 0, 0.95), (0, 0, 1.08))
    bone("Spine", (0, 0, 1.08), (0, 0, 1.25), "Hips")
    bone("Chest", (0, 0, 1.25), (0, 0, 1.46), "Spine")
    bone("Neck", (0, 0, 1.46), (0, 0, 1.56), "Chest")
    bone("Head", (0, 0, 1.56), (0, 0, 1.82), "Neck")
    for side, s in (("L", 1), ("R", -1)):
        bone(f"Shoulder.{side}", (s * 0.06, 0, 1.43), (s * 0.22, 0, 1.43), "Chest")
        bone(f"UpperArm.{side}", (s * 0.22, 0, 1.43), (s * 0.32, 0, 1.17), f"Shoulder.{side}")
        bone(f"LowerArm.{side}", (s * 0.32, 0, 1.17), (s * 0.355, 0, 0.93), f"UpperArm.{side}")
        bone(f"Hand.{side}", (s * 0.355, 0, 0.93), (s * 0.36, 0, 0.78), f"LowerArm.{side}")
        bone(f"UpperLeg.{side}", (s * 0.105, 0, 0.95), (s * 0.105, 0, 0.50), "Hips")
        bone(f"LowerLeg.{side}", (s * 0.105, 0, 0.50), (s * 0.105, 0, 0.10), f"UpperLeg.{side}")
        bone(f"Foot.{side}", (s * 0.105, 0, 0.10), (s * 0.105, -0.18, 0.05), f"LowerLeg.{side}")

    bpy.ops.object.mode_set(mode='OBJECT')

    # Bind mesh with rigid vertex groups (blockout skinning)
    body.parent = arm_obj
    mod = body.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj

    arm_obj["agent"] = name
    arm_obj["team"] = team
    body["is_placeholder"] = True
    export_fbx([arm_obj, body], os.path.join(AGENT_DIR, f"Agent_{name}.fbx"))
    MANIFEST["agents"].append(f"Agents/Agent_{name}.fbx")


# ----------------------------------------------------------------------------
# Weapons
# ----------------------------------------------------------------------------
WEAPON_SPECS = [
    ("AKR", "ar"), ("M4", "ar"), ("M4A1", "ar"), ("FAMAS", "ar"),
    ("DesertEagle", "pistol"), ("USP", "pistol"), ("G22", "pistol"), ("P350", "pistol"),
    ("UMP45", "smg"), ("MP5", "smg"), ("MP7", "smg"), ("P90", "smg"),
    ("AWM", "sniper"), ("M40", "sniper"), ("M110", "sniper"),
    ("Karambit", "knife"), ("Butterfly", "knife"), ("M9", "knife"), ("Kunai", "knife"),
    ("FragGrenade", "frag"), ("SmokeGrenade", "smoke"), ("FlashGrenade", "flash"),
]


def build_weapon(wid, kind):
    clear_scene()
    steel = make_mat("M_Weapon_Steel", (0.16, 0.18, 0.20), 0.85, 0.32)
    dark = make_mat("M_Weapon_Dark", (0.045, 0.05, 0.055), 0.45, 0.5)
    poly = make_mat("M_Weapon_Polymer", (0.07, 0.08, 0.085), 0.05, 0.72)
    wood = make_mat("M_Weapon_Wood", (0.28, 0.15, 0.07), 0.0, 0.65)
    tan = make_mat("M_Weapon_Tan", (0.36, 0.29, 0.18), 0.05, 0.7)
    green = make_mat("M_Grenade_Green", (0.19, 0.25, 0.15), 0.15, 0.6)
    grey = make_mat("M_Grenade_Smoke", (0.34, 0.36, 0.38), 0.3, 0.55)
    yellow = make_mat("M_Flash_Yellow", (0.5, 0.4, 0.12), 0.2, 0.5)

    p = []

    if kind == "ar":
        woodf = wood if wid == "AKR" else (tan if wid == "FAMAS" else poly)
        p.append(box((0.055, 0.085, 0.44), (0, 0.18, 0), dark))                    # receiver
        p.append(box((0.048, 0.06, 0.2), (0, 0.2, -0.3), woodf))                  # handguard
        p.append(cyl(0.012, 0.38, (0, 0.2, -0.58), steel, rot=(math.pi / 2, 0, 0)))  # barrel
        p.append(cyl(0.02, 0.065, (0, 0.2, -0.78), steel, rot=(math.pi / 2, 0, 0)))  # muzzle
        p.append(box((0.042, 0.075, 0.22), (0, 0.145, 0.42), woodf))                # stock
        p.append(box((0.04, 0.065, 0.04), (0, 0.11, 0.54), dark))                   # buttpad
        p.append(box((0.04, 0.05, 0.14), (0, 0.12, -0.03), dark, rot=(0.3, 0, 0)))  # grip
        p.append(box((0.036, 0.085, 0.2), (0, 0.1, -0.16), dark, rot=(-0.25, 0, 0))) # magazine
        p.append(box((0.03, 0.035, 0.3), (0, 0.245, 0.05), steel))                 # top rail
        p.append(box((0.025, 0.05, 0.035), (0, 0.24, 0.3), dark))                  # rear sight
        p.append(box((0.022, 0.05, 0.045), (0, 0.245, -0.32), dark))               # front sight
        if wid == "AKR":
            p.append(box((0.035, 0.09, 0.14), (0, 0.1, -0.2), wood, rot=(0.15, 0, 0)))
        if wid == "FAMAS":
            p.append(box((0.035, 0.08, 0.26), (0, 0.26, 0.12), tan))               # carry handle
            p.append(box((0.036, 0.085, 0.22), (0, 0.1, 0.27), tan))               # bullpup mag area
        if wid in ("M4", "M4A1"):
            p.append(box((0.034, 0.045, 0.12), (0, 0.28, 0.02), dark))             # optic
            p.append(box((0.05, 0.06, 0.08), (0, 0.2, -0.42), poly))               # vert grip

    elif kind == "pistol":
        tanf = tan if wid == "P350" else (poly if wid in ("G22", "USP") else dark)
        p.append(box((0.034, 0.045, 0.22), (0, 0.23, 0), tanf))                    # slide
        p.append(box((0.036, 0.04, 0.2), (0, 0.2, 0.01), dark))                    # frame
        p.append(box((0.034, 0.05, 0.13), (0, 0.15, 0.06), poly, rot=(0.28, 0, 0))) # grip
        p.append(cyl(0.011, 0.12, (0, 0.23, -0.15), steel, rot=(math.pi / 2, 0, 0))) # barrel
        p.append(box((0.02, 0.035, 0.04), (0, 0.21, -0.085), dark))                # trigger guard
        p.append(box((0.012, 0.02, 0.03), (0, 0.268, -0.075), dark))               # rear sight
        p.append(box((0.01, 0.016, 0.018), (0, 0.268, -0.2), dark))                # front sight
        if wid == "DesertEagle":
            p.append(box((0.038, 0.047, 0.25), (0, 0.255, 0.0), steel))            # heavy slide

    elif kind == "smg":
        p.append(box((0.055, 0.075, 0.3), (0, 0.19, 0), dark))                     # receiver
        p.append(cyl(0.014, 0.22, (0, 0.19, -0.26), steel, rot=(math.pi / 2, 0, 0))) # barrel
        p.append(box((0.036, 0.045, 0.11), (0, 0.1, -0.04), poly, rot=(-0.2, 0, 0))) # mag
        p.append(box((0.04, 0.05, 0.11), (0, 0.1, 0.12), poly, rot=(0.3, 0, 0)))    # grip
        p.append(box((0.035, 0.075, 0.15), (0, 0.14, 0.32), poly))                 # stock
        p.append(box((0.028, 0.03, 0.25), (0, 0.24, 0.02), steel))                 # rail
        p.append(cyl(0.019, 0.075, (0, 0.19, -0.39), steel, rot=(math.pi / 2, 0, 0))) # suppressor hint
        if wid == "P90":
            p.append(box((0.07, 0.1, 0.5), (0, 0.15, 0.0), poly))                  # bullpup shell
            p.append(box((0.04, 0.09, 0.2), (0, 0.24, 0.08), poly))                # mag on top
            p.append(box((0.03, 0.04, 0.12), (0, 0.19, 0.3), dark))                # stock
            p.append(box((0.03, 0.06, 0.06), (0, 0.13, 0.0), dark))                # grip
        if wid == "MP5":
            p.append(cyl(0.016, 0.12, (0, 0.19, 0.33), dark, rot=(math.pi / 2, 0, 0)))

    elif kind == "sniper":
        p.append(box((0.055, 0.08, 0.5), (0, 0.18, 0), dark))                      # body
        p.append(cyl(0.012, 0.65, (0, 0.2, -0.6), steel, rot=(math.pi / 2, 0, 0)))  # long barrel
        p.append(cyl(0.022, 0.08, (0, 0.2, -0.96), steel, rot=(math.pi / 2, 0, 0))) # muzzle brake
        p.append(box((0.045, 0.085, 0.3), (0, 0.12, 0.36), poly if wid != "M40" else wood)) # stock
        p.append(box((0.04, 0.06, 0.16), (0, 0.13, 0.2), poly))                    # cheek rest
        p.append(box((0.04, 0.05, 0.13), (0, 0.1, -0.02), dark, rot=(0.3, 0, 0)))  # grip
        p.append(box((0.036, 0.07, 0.13), (0, 0.1, -0.14), dark))                  # magazine
        p.append(cyl(0.026, 0.34, (0, 0.3, 0.0), dark, rot=(math.pi / 2, 0, 0)))   # scope tube
        p.append(cyl(0.036, 0.07, (0, 0.3, -0.18), dark, rot=(math.pi / 2, 0, 0))) # scope objective
        p.append(cyl(0.032, 0.06, (0, 0.3, 0.18), dark, rot=(math.pi / 2, 0, 0)))  # scope eyepiece
        p.append(box((0.02, 0.06, 0.05), (0, 0.25, 0.03), dark))                   # scope mount
        p.append(box((0.03, 0.05, 0.18), (0, 0.15, -0.36), dark))                  # forend
        if wid == "M110":
            p.append(box((0.04, 0.06, 0.2), (0, 0.13, -0.32), tan))
        if wid == "AWM":
            p.append(box((0.04, 0.06, 0.16), (0, 0.13, -0.36), green))

    elif kind == "knife":
        if wid == "Karambit":
            p.append(cyl(0.018, 0.13, (0, 0.12, 0.1), poly, rot=(math.pi / 2, 0, 0)))
            # curved blade made of angled segments
            p.append(box((0.022, 0.01, 0.15), (0.02, 0.12, -0.02), steel, rot=(0, 0, 0.5)))
            p.append(box((0.022, 0.01, 0.11), (0.075, 0.12, -0.1), steel, rot=(0, 0, 1.0)))
            p.append(box((0.022, 0.01, 0.06), (0.1, 0.12, -0.18), steel, rot=(0, 0, 0.4)))
            bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.007, location=(0, 0.12, 0.18), rotation=(math.pi / 2, 0, 0))
            ring = bpy.context.active_object
            ring.data.materials.append(steel)
            p.append(ring)
        elif wid == "Butterfly":
            p.append(box((0.02, 0.012, 0.2), (0, 0.12, -0.24), steel))
            p.append(box((0.016, 0.02, 0.22), (0.028, 0.12, 0.06), dark, rot=(0, 0, 0.02)))
            p.append(box((0.016, 0.02, 0.22), (-0.028, 0.12, 0.06), dark, rot=(0, 0, -0.02)))
            p.append(cyl(0.01, 0.04, (0, 0.12, 0.08), steel))
        elif wid == "Kunai":
            p.append(cone(0.035, 0.004, 0.24, (0, 0.12, -0.2), steel, rot=(math.pi / 2, 0, 0)))
            p.append(cyl(0.016, 0.16, (0, 0.12, 0.06), poly, rot=(math.pi / 2, 0, 0)))
            p.append(cyl(0.026, 0.035, (0, 0.12, 0.16), steel, rot=(math.pi / 2, 0, 0)))
            p.append(bpy.context.collection.objects.active) if False else None
        else:  # M9 Bayonet
            p.append(box((0.026, 0.012, 0.3), (0, 0.12, -0.24), steel))
            p.append(cone(0.026, 0.002, 0.07, (0, 0.12, -0.43), steel, rot=(math.pi / 2, 0, 0)))
            p.append(box((0.04, 0.02, 0.025), (0, 0.12, -0.08), dark))
            p.append(cyl(0.02, 0.15, (0, 0.12, 0.06), poly, rot=(math.pi / 2, 0, 0)))
            p.append(box((0.028, 0.03, 0.025), (0, 0.12, -0.015), dark))

    elif kind in ("frag", "smoke", "flash"):
        if kind == "frag":
            body = sphere(0.045, (0, 0.09, 0), (1.0, 1.25, 1.0), green)
            p.append(body)
            p.append(box((0.02, 0.02, 0.045), (0, 0.16, 0), steel))
            p.append(cyl(0.01, 0.035, (0.018, 0.17, 0), steel, rot=(0.4, 0, 0.6)))
        else:
            mat = grey if kind == "smoke" else yellow
            p.append(cyl(0.042, 0.16, (0, 0.1, 0), mat))
            p.append(cyl(0.03, 0.05, (0, 0.2, 0), steel))
            p.append(box((0.02, 0.02, 0.05), (0, 0.24, 0), dark))
            p.append(cyl(0.01, 0.04, (0.02, 0.24, 0), steel, rot=(0.5, 0, 0.5)))
            p.append(cyl(0.043, 0.025, (0, 0.12, 0), dark))

    # join
    obj = join_objects(p, f"Weapon_{wid}")
    obj["is_placeholder"] = True
    obj["weapon_id"] = wid

    # orient so Unity sees the weapon pointing forward (-Z forward convention after FBX)
    export_fbx([obj], os.path.join(WEAPON_DIR, f"Weapon_{wid}.fbx"))
    MANIFEST["weapons"].append(f"Weapons/Weapon_{wid}.fbx")


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    print(f"[IronFront] Output dir: {OUT_DIR}")
    for name, team, base, accent in AGENTS:
        print(f"[IronFront] Building agent {name} ({team})")
        build_agent(name, team, base, accent)
    for wid, kind in WEAPON_SPECS:
        print(f"[IronFront] Building weapon {wid} ({kind})")
        build_weapon(wid, kind)

    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(MANIFEST, f, indent=2, ensure_ascii=False)

    print(f"[IronFront] Done. Agents={len(MANIFEST['agents'])} Weapons={len(MANIFEST['weapons'])}")


if __name__ == "__main__":
    main()
