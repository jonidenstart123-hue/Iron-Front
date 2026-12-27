#!/usr/bin/env python3
"""
IronFront ModelForge - full export entry point.

Builds every original procedural model and exports OBJ + MTL into the Unity project:
  Assets/_Project/Models/Generated/Agents/<Name>/<Name>.obj|.mtl   (10 agents)
  Assets/_Project/Models/Generated/Weapons/<Name>/<Name>.obj|.mtl  (22 weapons)
  Assets/_Project/Models/Generated/manifest.json                   (stats, bounds, materials)

Run from anywhere:  python3 Tools/ModelForge/generate_all.py
Pure Python 3 standard library only. No Blender / numpy / Pillow required.
"""
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT_ROOT = os.path.join(ROOT, "Assets", "_Project", "Models", "Generated")

import mesh
import agents
import rig
import animations
import glb
import lod
import weapons_rifles as wr
import weapons_pistols as wp
import weapons_smgs as wsm
import weapons_snipers as wsn
import weapons_melee as wm
import weapons_grenades as wg

# ---------------------------------------------------------------------------
# Model registry (IDs match Assets/_Project/Scripts/Core/GameIds.cs)
# ---------------------------------------------------------------------------
WEAPONS = [
    # (id, display_name, class, subclass/notes, builder)
    ("AKR", "AKR", "AssaultRifle", "7.62 assault rifle, wood furniture, curved mag", wr.build_akr),
    ("M4", "M4", "AssaultRifle", "5.56 carbine, carry handle, collapsible stock", wr.build_m4),
    ("M4A1", "M4A1", "AssaultRifle", "suppressed carbine, holo sight, vertical foregrip, laser", wr.build_m4a1),
    ("FAMAS", "FAMAS", "AssaultRifle", "bullpup rifle, carry handle, integrated bipod", wr.build_famas),
    ("DesertEagle", "Desert Eagle", "Pistol", "large-caliber semi-auto pistol, rail + brake", wp.build_deserteagle),
    ("USP", "USP", "Pistol", "compact polymer-frame pistol, threaded barrel", wp.build_usp),
    ("G22", "G22", "Pistol", "service polymer pistol, boxy slide", wp.build_g22),
    ("P350", "P350", "Pistol", "two-tone pistol with micro red-dot optic", wp.build_p350),
    ("UMP45", "UMP45", "SMG", ".45 SMG, skeleton folding stock", wsm.build_ump45),
    ("MP5", "MP5", "SMG", "9mm SMG, cocking tube, curved magazine, fixed stock", wsm.build_mp5),
    ("MP7", "MP7", "SMG", "compact PDW, folded foregrip, extended sliding stock", wsm.build_mp7),
    ("P90", "P90", "SMG", "bullpup PDW, top-mounted horizontal magazine", wsm.build_p90),
    ("AWM", "AWM", "Sniper", "bolt-action magnum sniper, olive thumbhole chassis, big brake", wsn.build_awm),
    ("M40", "M40", "Sniper", "bolt-action sniper, walnut stock, classic scope", wsn.build_m40),
    ("M110", "M110", "Sniper", "semi-auto precision rifle, tan chassis, suppressor, bipod", wsn.build_m110),
    ("Karambit", "Karambit", "Knife", "hooked talon blade, finger ring, curved handle", wm.build_karambit),
    ("Butterfly", "Butterfly", "Knife", "balisong, two-tone handles, clip-point blade", wm.build_butterfly),
    ("M9", "M9 Bayonet", "Knife", "bayonet, sawback spine, muzzle ring, ribbed grip", wm.build_m9),
    ("Kunai", "Kunai", "Knife", "diamond-section blade, wrapped handle, pommel ring", wm.build_kunai),
    ("FragGrenade", "Frag Grenade", "Grenade", "segmented fragmentation body, spoon, pin ring", wg.build_frag),
    ("SmokeGrenade", "Smoke Grenade", "Grenade", "canister, cyan ID band, spoon, pin ring", wg.build_smoke),
    ("FlashGrenade", "Flash Grenade", "Grenade", "perforated flashbang body, hazard bands, spoon, pin ring", wg.build_flash),
]

AGENT_EXTRA = {
    "Viper": "CT pointman / heavy vest, visor helmet",
    "Ghost": "CT recon / hood, goggles, light rig",
    "Ranger": "CT rifleman / boonie hat, backpack, bedroll",
    "Falcon": "CT marksman / cap + headset, compact pack",
    "Titan": "CT anchor / heavy helmet + pauldrons, bulk armor",
    "Shadow": "T infiltrator / balaclava, compact rig",
    "Rogue": "T assault / beanie, hoodie, chest rig",
    "Nomad": "T scout / wrapped headgear, backpack, bedroll",
    "Hunter": "T marksman / wide-brim hat, optics, poncho",
    "Reaper": "T heavy / skull mask, long coat, heavy vest",
}

UNITY_IMPORT_HINTS = {
    "units": "meters (1 Blender-free source unit = 1 Unity unit)",
    "scaleFactor": 1.0,
    "useFileScale": True,
    "readWriteEnabled": False,
    "meshCompression": "Off while editing, Low/Medium for release",
    "normals": "Import (smooth normals embedded as vn)",
    "tangents": "None (no UVs / normal maps in generated meshes)",
    "uvs": "None (flat material colors; add UVs before texturing)",
    "materials": "Named slots in MTL + manifest; map to URP/Lit materials using base_color_srgb, metallic, roughness",
    "skinning": "OBJ files are the static bind-pose mesh. Rigged + animated agents ship as GLB (glTF 2.0) alongside each OBJ: 24-joint skin, <=4 weights/vertex, 18 baked clips. Unity 2022.3 needs a glTF importer (e.g. Unity glTFast package) or Blender round-trip; not verified in Unity yet.",
    "lods": "Every weapon also ships <Id>_LOD1.obj/.mtl and <Id>_LOD2.obj/.mtl (vertex-clustered, same materials/pivot) next to LOD0; stats in lod_manifest.json. WeaponPrefabSetup builds a 3-level LODGroup from them.",
    "coordinate_note": "Source axes: Y up, +Z forward/muzzle, +X right. GLB keeps the same axes (glTF convention). Unity's OBJ importer flips X (left-handed conversion).",
}


def hex_color(col):
    r, g, b = [max(0, min(255, int(round(c * 255)))) for c in col]
    return "#{:02x}{:02x}{:02x}".format(r, g, b)


def mat_info(m):
    d = mesh.MATERIALS.get(m, {"color": [0.5, 0.5, 0.5], "metallic": 0.0, "roughness": 0.7})
    return {
        "base_color_srgb": [round(c, 4) for c in d["color"]],
        "base_color_hex": hex_color(d["color"]),
        "metallic": d["metallic"],
        "roughness": d["roughness"],
    }


def export_model(mb, folder, name, used_mats):
    out_dir = os.path.join(OUT_ROOT, folder, name)
    os.makedirs(out_dir, exist_ok=True)
    obj_path = os.path.join(out_dir, name + ".obj")
    info = mb.export_obj(obj_path)
    lo, hi = mb.bounds()
    rel_base = "Assets/_Project/Models/Generated/{}/{}".format(folder, name)
    return {
        "obj": rel_base + "/" + name + ".obj",
        "mtl": rel_base + "/" + name + ".mtl",
        "verts": info["verts"],
        "tris": info["tris"],
        "bounds_min": [round(v, 4) for v in lo],
        "bounds_max": [round(v, 4) for v in hi],
        "size_m": [round(hi[i] - lo[i], 4) for i in range(3)],
        "materials": {m: mat_info(m) for m in used_mats},
    }


def run_all(log=print):
    t0 = time.time()
    os.makedirs(OUT_ROOT, exist_ok=True)

    # ---- agents ----
    agent_entries = []
    for style in agents.AGENTS:
        name = style["name"]
        mb = agents.build_agent(style)
        used = []
        for _, _, _, m in mb.faces:
            if m not in used:
                used.append(m)
        entry = export_model(mb, "Agents", name, used)
        skel = rig.build_skeleton(style)
        weights = rig.compute_weights(mb, skel)
        baked = glb.bake_all(skel)
        glb_path = os.path.join(OUT_ROOT, "Agents", name, name + ".glb")
        glb_info = glb.write_agent_glb(style, mb, weights, glb_path, baked=baked)
        glb_rep = glb.validate_glb(glb_path)
        if not glb_rep["ok"]:
            raise RuntimeError("GLB validation failed for {}: {}".format(name, glb_rep["errors"]))
        used_joints = set()
        for wl in weights:
            for bn, _ in wl:
                used_joints.add(bn)
        entry.update({
            "id": name,
            "team": style["team"],
            "headgear": style["headgear"],
            "vest": style["vest"],
            "summary": AGENT_EXTRA.get(name, ""),
            "height_m": round(entry["bounds_max"][1] - entry["bounds_min"][1], 3),
            "facing": "+Z",
            "origin": "between the feet (ground level)",
            "glb": "Assets/_Project/Models/Generated/Agents/{0}/{0}.glb".format(name),
            "glb_bytes": glb_info["bytes"],
            "rig": {
                "format": "glTF 2.0 binary (skinned, animated)",
                "joints": glb_info["joints"],
                "max_influences": max(len(w) for w in weights),
                "weighted_joints": len(used_joints),
                "skeleton": [{"name": bn["name"], "parent": bn["parent"]} for bn in skel["bones"]],
                "clips": [{"name": c["name"], "loop": c["loop"], "duration_s": c["duration"], "fps": round(c["fps"], 2)} for c in baked],
                "sockets": ["RightHand", "LeftHand", "Head", "Back", "Muzzle"],
                "validated": True,
            },
        })
        agent_entries.append(entry)
        log("Agent  {:<8} verts={:5d} tris={:5d} height={:.2f}m mats={} | rig {} joints, {} clips, glb {:.2f} MB".format(
            name, entry["verts"], entry["tris"], entry["height_m"], len(used), glb_info["joints"],
            len(baked), glb_info["bytes"] / 1048576.0))

    # ---- weapons ----
    weapon_entries = []
    lod_entries = []
    for wid, dname, cls, note, builder in WEAPONS:
        mb = builder()
        used = []
        for _, _, _, m in mb.faces:
            if m not in used:
                used.append(m)
        entry = export_model(mb, "Weapons", wid, used)
        lod_entry = lod.export_weapon_lods(wid, cls, mb)
        lod_entries.append(lod_entry)
        entry.update({
            "id": wid,
            "display_name": dname,
            "class": cls,
            "summary": note,
            "length_m": round(entry["bounds_max"][2] - entry["bounds_min"][2], 3),
            "forward_axis": "+Z (muzzle)",
            "origin": "near grip/trigger area; weapon rests along Z at Y=0",
            "lods": lod_entry["lods"],
        })
        weapon_entries.append(entry)
        log("Weapon {:<12} verts={:5d} tris={:5d} -> LOD1 {:5d} / LOD2 {:5d} length={:.2f}m mats={} ({})".format(
            wid, entry["verts"], entry["tris"], lod_entry["lods"][1]["tris"], lod_entry["lods"][2]["tris"],
            entry["length_m"], len(used), cls))

    lod_manifest = lod.write_manifest(lod_entries, log=log)

    manifest = {
        "generator": "IronFront ModelForge (pure-Python procedural mesh generator)",
        "version": 2,
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "project": "IronFront",
        "license_note": "Original procedurally generated geometry by this project's tooling. No third-party or copied game assets.",
        "quality_note": (
            "Stylized low/medium-poly game-ready assets: hard-surface weapons with layered details and "
            "procedurally modelled humanoids with articulated hands, layered gear and shaped anatomy. "
            "Agents ship rigged (24-bone humanoid skeleton, <=4 skin weights per vertex) with 18 baked procedural animation "
            "clips in GLB (glTF 2.0). Weapons ship two vertex-clustered LOD meshes (LOD1 ~52%, LOD2 ~22% of LOD0 triangles). "
            "Ranger has the single detailed hero face. Not sculpted AAA assets; no UVs/PBR textures/agent LODs yet. Unity import/playback is not verified in this environment."
        ),
        "axes": "Y up, +Z forward/muzzle, +X right (right-handed source)",
        "units": "meters",
        "unity_import_hints": UNITY_IMPORT_HINTS,
        "totals": {
            "agents": len(agent_entries),
            "weapons": len(weapon_entries),
            "agent_verts": sum(a["verts"] for a in agent_entries),
            "agent_tris": sum(a["tris"] for a in agent_entries),
            "weapon_verts": sum(w["verts"] for w in weapon_entries),
            "weapon_tris": sum(w["tris"] for w in weapon_entries),
            "weapon_lod1_tris": lod_manifest["totals"]["lod1_tris"],
            "weapon_lod2_tris": lod_manifest["totals"]["lod2_tris"],
        },
        "lod_manifest": "Assets/_Project/Models/Generated/lod_manifest.json",
        "lod_totals": lod_manifest["totals"],
        "agents": agent_entries,
        "weapons": weapon_entries,
    }
    manifest_path = os.path.join(OUT_ROOT, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    palette_path = os.path.join(OUT_ROOT, "materials_palette.json")
    mesh.save_materials_manifest(palette_path)
    # Array-based copy for Unity's JsonUtility (which cannot parse dictionaries).
    flat_path = os.path.join(OUT_ROOT, "materials_palette_flat.json")
    flat = {"entries": [
        {
            "name": name,
            "color": list(mat["color"]),
            "metallic": mat["metallic"],
            "roughness": mat["roughness"],
        }
        for name, mat in sorted(mesh.MATERIALS.items())
    ]}
    with open(flat_path, "w", encoding="utf-8") as f:
        json.dump(flat, f, indent=1)
    log("Manifest: {}  palette: {}  flat palette: {}  total time {:.2f}s".format(
        manifest_path, palette_path, flat_path, time.time() - t0))
    return manifest


if __name__ == "__main__":
    run_all()
