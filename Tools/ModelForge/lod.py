#!/usr/bin/env python3
"""
IronFront ModelForge - weapon LOD generator (pure Python, stdlib only).

Produces two lower-detail versions of every generated weapon using grid-based
vertex clustering with material preservation:
    <Id>_LOD1.obj / .mtl   target ~52% of LOD0 triangles (mid distance)
    <Id>_LOD2.obj / .mtl   target ~22% of LOD0 triangles (far distance)

Files land next to the LOD0 mesh in Assets/_Project/Models/Generated/Weapons/<Id>/
and a stats manifest is written to Assets/_Project/Models/Generated/lod_manifest.json.
WeaponPrefabSetup.cs (Unity menu) reads the same folder layout to build LODGroups.

Usage:
  python3 Tools/ModelForge/lod.py              # rebuild all 44 LOD meshes + manifest
  python3 Tools/ModelForge/lod.py --check      # validate manifest + OBJ files on disk
  python3 Tools/ModelForge/lod.py --previews   # also render Docs/Previews/LOD/lod_compare.png
"""
import argparse
import datetime
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT_ROOT = os.path.join(ROOT, "Assets", "_Project", "Models", "Generated")
LOD_MANIFEST = os.path.join(OUT_ROOT, "lod_manifest.json")
PREV_DIR = os.path.join(ROOT, "Docs", "Previews", "LOD")

TARGETS = {1: 0.52, 2: 0.22}           # requested triangle ratio vs LOD0
TRANSITION_HEIGHTS = [0.55, 0.22, 0.06]  # LODGroup screen-relative heights (LOD0, LOD1, LOD2)
CELL_SEARCH = (5, 150)                 # grid resolution bounds searched per target


def vertex_cluster(mb, cells):
    """Cluster mesh vertices on a uniform grid. Returns a new MeshBuilder (or None if collapsed)."""
    from mesh import MeshBuilder
    if not mb.verts or not mb.faces:
        return None
    lo, hi = mb.bounds()
    ext = [max(1e-6, hi[i] - lo[i]) for i in range(3)]
    cell = max(ext) / float(max(1, cells))
    inv = 1.0 / cell

    # grid cell -> [sum_x, sum_y, sum_z, count]
    agg = {}
    vkey = []
    for p in mb.verts:
        k = (int((p[0] - lo[0]) * inv), int((p[1] - lo[1]) * inv), int((p[2] - lo[2]) * inv))
        vkey.append(k)
        a = agg.get(k)
        if a is None:
            agg[k] = [p[0], p[1], p[2], 1]
        else:
            a[0] += p[0]; a[1] += p[1]; a[2] += p[2]; a[3] += 1

    key_to_new = {}
    new_verts = []
    for k, a in agg.items():
        key_to_new[k] = len(new_verts)
        n = a[3]
        new_verts.append((a[0] / n, a[1] / n, a[2] / n))

    new_faces = []
    seen = set()
    for a, b, c, mat in mb.faces:
        ia = key_to_new[vkey[a]]; ib = key_to_new[vkey[b]]; ic = key_to_new[vkey[c]]
        if ia == ib or ib == ic or ia == ic:
            continue
        # consistent winding: rotate so the smallest index is first, then use as dedupe key
        tri = (ia, ib, ic)
        m = min(tri)
        if m == ia:
            rot = tri
        elif m == ib:
            rot = (ib, ic, ia)
        else:
            rot = (ic, ia, ib)
        key = (mat, rot)
        if key in seen:
            continue
        seen.add(key)
        new_faces.append((ia, ib, ic, mat))

    if not new_faces:
        return None

    # compact away clusters no surviving face references
    used = {}
    remap = {}
    for a, b, c, _ in new_faces:
        for i in (a, b, c):
            if i not in used:
                used[i] = len(remap)
                remap[i] = used[i]
    verts = [new_verts[i] for i in sorted(used, key=lambda i: used[i])]
    faces = [(remap[a], remap[b], remap[c], mat) for a, b, c, mat in new_faces]

    out = MeshBuilder(mb.name + "_LOD")
    out.verts = verts
    out.faces = faces
    return out


def make_lod(mb, target_ratio):
    """Find the grid resolution that gets closest (at or just under) the requested ratio."""
    tris0 = len(mb.faces)
    target = max(8, int(round(tris0 * target_ratio)))
    lo_c, hi_c = CELL_SEARCH
    best = None
    best_cells = lo_c
    # binary search: tri count grows with cell count; keep the largest grid under the target
    while lo_c <= hi_c:
        mid = (lo_c + hi_c) // 2
        cand = vertex_cluster(mb, mid)
        nt = len(cand.faces) if cand is not None else 0
        if nt <= target:
            if cand is not None and (best is None or nt > len(best.faces)):
                best = cand
                best_cells = mid
            lo_c = mid + 1
        else:
            hi_c = mid - 1
    if best is None:
        best = vertex_cluster(mb, CELL_SEARCH[0])
        best_cells = CELL_SEARCH[0]
    return best, best_cells


def make_lods(mb):
    """Return [(lod1_mb, cells1), (lod2_mb, cells2)]."""
    out = []
    for level in (1, 2):
        lod, cells = make_lod(mb, TARGETS[level])
        if lod is None:
            raise RuntimeError(f"LOD{level} generation collapsed mesh {mb.name}")
        lod.name = f"{mb.name}_LOD{level}"
        out.append((lod, cells))
    return out


def rel_path(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def export_weapon_lods(wid, cls, mb):
    """Export <wid>_LOD1/_LOD2 OBJ+MTL next to LOD0 and return the manifest entry."""
    base_dir = os.path.join(OUT_ROOT, "Weapons", wid)
    tris0 = len(mb.faces)
    lods = [{
        "level": 0, "cells": None, "verts": len(mb.verts), "tris": tris0, "ratio": 1.0,
        "obj": rel_path(os.path.join(base_dir, wid + ".obj")),
        "mtl": rel_path(os.path.join(base_dir, wid + ".mtl")),
    }]
    for level, (lod, cells) in zip((1, 2), make_lods(mb)):
        name = f"{wid}_LOD{level}"
        info = lod.export_obj(os.path.join(base_dir, name + ".obj"))
        lods.append({
            "level": level, "cells": cells, "verts": info["verts"], "tris": info["tris"],
            "ratio": round(info["tris"] / float(tris0), 4) if tris0 else 0.0,
            "obj": rel_path(info["obj"]), "mtl": rel_path(info["mtl"]),
        })
    return {"id": wid, "class": cls, "lods": lods}


def build_manifest(weapon_entries):
    totals = {
        "weapons": len(weapon_entries),
        "lod_meshes": sum(len(w["lods"]) - 1 for w in weapon_entries),
        "lod0_verts": sum(w["lods"][0]["verts"] for w in weapon_entries),
        "lod0_tris": sum(w["lods"][0]["tris"] for w in weapon_entries),
        "lod1_verts": sum(w["lods"][1]["verts"] for w in weapon_entries),
        "lod1_tris": sum(w["lods"][1]["tris"] for w in weapon_entries),
        "lod2_verts": sum(w["lods"][2]["verts"] for w in weapon_entries),
        "lod2_tris": sum(w["lods"][2]["tris"] for w in weapon_entries),
    }
    t0, t1, t2 = totals["lod0_tris"], totals["lod1_tris"], totals["lod2_tris"]
    totals["lod1_ratio"] = round(t1 / float(t0), 4) if t0 else 0.0
    totals["lod2_ratio"] = round(t2 / float(t0), 4) if t0 else 0.0
    totals["lod1_reduction_pct"] = round(100.0 * (1.0 - t1 / float(t0)), 2) if t0 else 0.0
    totals["lod2_reduction_pct"] = round(100.0 * (1.0 - t2 / float(t0)), 2) if t0 else 0.0
    return {
        "generator": "IronFront ModelForge lod.py (pure-Python vertex clustering)",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": "Uniform-grid vertex clustering with material + winding preservation; degenerate and duplicate triangles removed; "
                  "grid resolution binary-searched per weapon for the target triangle ratio.",
        "targets": {"lod1_ratio": TARGETS[1], "lod2_ratio": TARGETS[2]},
        "suggested_lodgroup_transition_heights": TRANSITION_HEIGHTS,
        "note": "Weapons only (static meshes). Agents are skinned GLB assets with a single mesh; "
                "bot population is limited by settings instead. Unity import/LOD switching is not verified in this environment.",
        "totals": totals,
        "weapons": weapon_entries,
    }


def write_manifest(weapon_entries, log=print):
    manifest = build_manifest(weapon_entries)
    with open(LOD_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    t = manifest["totals"]
    log("LOD manifest: {} | LOD0 {} tris -> LOD1 {} ({:.1f}% saved) -> LOD2 {} ({:.1f}% saved)".format(
        rel_path(LOD_MANIFEST), t["lod0_tris"], t["lod1_tris"], t["lod1_reduction_pct"],
        t["lod2_tris"], t["lod2_reduction_pct"]))
    return manifest


# ---------------------------------------------------------------------------
# validation (reads the written OBJ files back from disk)
# ---------------------------------------------------------------------------
def read_obj(path):
    verts = 0
    normals = 0
    faces = 0
    mats = []
    cur = None
    bad = []
    idx_err = 0
    with open(path, "r", encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            if line.startswith("v "):
                parts = line.split()
                if len(parts) != 4 or not all(_is_float(x) for x in parts[1:]):
                    bad.append(f"{ln}: bad vertex")
                verts += 1
            elif line.startswith("vn "):
                normals += 1
            elif line.startswith("usemtl "):
                cur = line.split(None, 1)[1].strip()
                if cur not in mats:
                    mats.append(cur)
            elif line.startswith("f "):
                parts = line.split()[1:]
                if len(parts) != 3:
                    bad.append(f"{ln}: non-triangle face")
                for tok in parts:
                    a = tok.split("/")
                    if len(a) != 3 or a[1] != "" or a[0] != a[2]:
                        bad.append(f"{ln}: bad face token {tok}")
                        break
                    try:
                        vi = int(a[0])
                    except ValueError:
                        bad.append(f"{ln}: non-integer index")
                        break
                    if vi < 1 or vi > verts:
                        idx_err += 1
                if cur is None:
                    bad.append(f"{ln}: face before usemtl")
                faces += 1
    return {"verts": verts, "normals": normals, "faces": faces, "mats": mats, "problems": bad, "index_errors": idx_err}


def _is_float(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def check_manifest(log=print):
    problems = []
    if not os.path.exists(LOD_MANIFEST):
        return ["missing lod_manifest.json (run lod.py)"]
    with open(LOD_MANIFEST, "r", encoding="utf-8") as f:
        m = json.load(f)
    weapons = m.get("weapons", [])
    if len(weapons) != 22:
        problems.append(f"expected 22 weapons, found {len(weapons)}")
    for w in weapons:
        lods = w["lods"]
        if [l["level"] for l in lods] != [0, 1, 2]:
            problems.append(f"{w['id']}: unexpected LOD levels")
            continue
        t = [l["tris"] for l in lods]
        if not (t[0] > t[1] > t[2] > 0):
            problems.append(f"{w['id']}: triangle counts not strictly decreasing: {t}")
        prev_mats = None
        for l in lods:
            p = os.path.join(ROOT, l["obj"])
            if not os.path.exists(p):
                problems.append(f"{w['id']} LOD{l['level']}: missing {l['obj']}")
                continue
            r = read_obj(p)
            if r["problems"]:
                problems.append(f"{w['id']} LOD{l['level']}: {len(r['problems'])} OBJ problems ({r['problems'][0]})")
            if r["index_errors"]:
                problems.append(f"{w['id']} LOD{l['level']}: {r['index_errors']} out-of-range face indices")
            if r["verts"] != l["verts"] or r["faces"] != l["tris"]:
                problems.append(f"{w['id']} LOD{l['level']}: manifest/OBJ mismatch ({l['verts']}/{l['tris']} vs {r['verts']}/{r['faces']})")
            if r["normals"] != r["verts"]:
                problems.append(f"{w['id']} LOD{l['level']}: normals {r['normals']} != verts {r['verts']}")
            if not os.path.exists(os.path.join(ROOT, l["mtl"])):
                problems.append(f"{w['id']} LOD{l['level']}: missing MTL {l['mtl']}")
            if prev_mats is not None:
                extra = [x for x in r["mats"] if x not in prev_mats]
                if extra:
                    problems.append(f"{w['id']} LOD{l['level']}: materials not present in LOD{l['level'] - 1}: {extra}")
            prev_mats = r["mats"]
    log(f"LOD check: {len(weapons)} weapons, {len(weapons) * 3} meshes, {len(problems)} problems")
    for p in problems[:30]:
        log("  ! " + p)
    return problems


# ---------------------------------------------------------------------------
# optional preview comparison
# ---------------------------------------------------------------------------
def _render_lod_job(args):
    wid, level, obj_path, out_path = args
    import render
    from mesh import MeshBuilder, MATERIALS
    # load materials from palette so the renderer knows the colors
    pal = os.path.join(OUT_ROOT, "materials_palette.json")
    with open(pal, "r", encoding="utf-8") as f:
        data = json.load(f)
    for name, md in data.items():
        MATERIALS.setdefault(name, {"color": md["color"], "metallic": md["metallic"], "roughness": md["roughness"]})
    mb = MeshBuilder(f"{wid}_LOD{level}")
    nv = 0
    cur_mat = None
    with open(obj_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                mb.verts.append((float(p[1]), float(p[2]), float(p[3])))
                nv += 1
            elif line.startswith("usemtl "):
                cur_mat = line.split(None, 1)[1].strip()
            elif line.startswith("f "):
                parts = line.split()[1:]
                ids = [int(tok.split("/")[0]) - 1 for tok in parts]
                mb.faces.append((ids[0], ids[1], ids[2], cur_mat))
    render.render_mesh(mb, out_path, width=440, height=270, yaw=42, pitch=10, fov_y=24, margin=1.08,
                       bg_tint=(16, 19, 26), bg_glow=(36, 46, 62), floor_shadow=False)
    return wid, level, out_path, len(mb.verts), len(mb.faces)


def render_previews(manifest, jobs=4, log=print):
    os.makedirs(PREV_DIR, exist_ok=True)
    picks = ["AKR", "M4A1", "AWM", "P350"]
    by_id = {w["id"]: w for w in manifest["weapons"]}
    tasks = []
    for wid in picks:
        for l in by_id[wid]["lods"]:
            tasks.append((wid, l["level"], os.path.join(ROOT, l["obj"]),
                          os.path.join(PREV_DIR, f"{wid}_LOD{l['level']}.png")))
    with ProcessPoolExecutor(max_workers=max(1, jobs)) as ex:
        for wid, level, out_path, nv, nt in ex.map(_render_lod_job, tasks):
            log(f"  LOD preview {wid} LOD{level}: {nv} verts / {nt} tris")
    import sheet
    # 4 weapons x 3 LODs -> one row per weapon
    rows = []
    for wid in picks:
        entry = {"path": os.path.join(PREV_DIR, f"{wid}_LOD0.png"), "label": f"{wid}  LOD0", "sub": f"{by_id[wid]['lods'][0]['tris']} TRIS"}
        items = [entry]
        for l in by_id[wid]["lods"][1:]:
            items.append({"path": os.path.join(PREV_DIR, f"{wid}_LOD{l['level']}.png"),
                          "label": f"{wid}  LOD{l['level']}",
                          "sub": f"{l['tris']} TRIS ({int(round(l['ratio'] * 100))}%)"})
        rows.extend(items)
    out = os.path.join(PREV_DIR, "lod_compare.png")
    sheet.compose_sheet(rows, 3, out, title="WEAPON LODS - VERTEX CLUSTERING",
                        subtitle="LOD0 / LOD1 (~52%) / LOD2 (~22%)", label_scale=2, sub_scale=2)
    log(f"  composed {rel_path(out)}")


def _cmd_build(args):
    import generate_all as ga
    t0 = __import__("time").time()
    entries = []
    for wid, dname, cls, note, builder in ga.WEAPONS:
        mb = builder()
        e = export_weapon_lods(wid, cls, mb)
        entries.append(e)
    manifest = write_manifest(entries)
    if args.check:
        problems = check_manifest()
        if problems:
            raise SystemExit(1)
    if args.previews:
        render_previews(manifest, jobs=args.jobs)
    print(f"lod.py done in {round(__import__('time').time() - t0, 1)}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate generated OBJ/MTL + manifest")
    ap.add_argument("--previews", action="store_true", help="render Docs/Previews/LOD/lod_compare.png")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    if args.previews:
        with open(LOD_MANIFEST, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        render_previews(manifest, jobs=args.jobs)
        if args.check:
            problems = check_manifest()
            if problems:
                raise SystemExit(1)
        return
    _cmd_build(args)


if __name__ == "__main__":
    main()
