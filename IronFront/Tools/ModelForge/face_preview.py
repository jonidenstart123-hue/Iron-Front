#!/usr/bin/env python3
"""
IronFront ModelForge close-up renderer for the Ranger hero face.

Ranger is the project's single fully sculpted face (see agents.build_ranger_face):
layered eyes, sculpted lids/brows, full nose, cheekbones, lips, chin, ears,
stubble and an old cheek scar. This script renders the head (with boonie hat)
from four angles and composes a labelled sheet.

Outputs (relative to project root):
  Docs/Previews/Faces/Ranger_face_front.png
  Docs/Previews/Faces/Ranger_face_threequarter.png
  Docs/Previews/Faces/Ranger_face_profile.png
  Docs/Previews/Faces/Ranger_face_threequarter_r.png
  Docs/Previews/Faces/ranger_face_sheet.png

Usage:
  python3 Tools/ModelForge/face_preview.py            # 4 views + sheet
  python3 Tools/ModelForge/face_preview.py --jobs 4
  python3 Tools/ModelForge/face_preview.py --no-sheet
"""
import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT_DIR = os.path.join(ROOT, "Docs", "Previews", "Faces")

WIDTH, HEIGHT = 560, 640
BG = dict(bg_tint=(16, 19, 26), bg_glow=(36, 46, 62))

VIEWS = [
    # file suffix, label, sublabel, yaw, pitch
    ("front", "FRONT", "0 DEG", 0.0, 2.0),
    ("threequarter", "3/4 LEFT", "-32 DEG", -32.0, 4.0),
    ("profile", "PROFILE", "84 DEG", 84.0, 2.0),
    ("threequarter_r", "3/4 RIGHT", "34 DEG", 34.0, 6.0),
]


def build_ranger_head():
    import agents
    from mesh import MeshBuilder
    style = next(s for s in agents.AGENTS if s["name"] == "Ranger")
    P = agents.register_agent_materials(style)
    mb = MeshBuilder("Agent_Ranger_Head")
    agents.build_head(mb, style, P, style["bulk"])
    return mb


def _render_view(args):
    suffix, yaw, pitch = args
    import render
    t0 = time.time()
    mb = build_ranger_head()
    out = os.path.join(OUT_DIR, f"Ranger_face_{suffix}.png")
    render.render_mesh(
        mb, out, width=WIDTH, height=HEIGHT, yaw=yaw, pitch=pitch,
        fov_y=22.0, margin=1.04, floor_shadow=False, **BG,
    )
    return suffix, len(mb.verts), len(mb.faces), round(time.time() - t0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--no-sheet", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    jobs = [(suffix, yaw, pitch) for suffix, _, _, yaw, pitch in VIEWS]
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        for suffix, nv, nt, secs in ex.map(_render_view, jobs):
            print(f"  rendered Ranger_face_{suffix}.png  (head {nv} verts / {nt} tris, {secs}s)")
    if not args.no_sheet:
        import sheet
        items = []
        for suffix, label, sub, _, _ in VIEWS:
            items.append({
                "path": os.path.join(OUT_DIR, f"Ranger_face_{suffix}.png"),
                "label": label,
                "sub": sub,
            })
        out = os.path.join(OUT_DIR, "ranger_face_sheet.png")
        sheet.compose_sheet(
            items, 2, out,
            title="RANGER - HERO FACE",
            subtitle="ORIGINAL PROCEDURAL SCULPT / CT / 10 AGENTS, 1 DETAILED FACE",
        )
        print(f"  composed {os.path.relpath(out, ROOT)}")
    print(f"face preview done in {round(time.time() - t0, 1)}s")


if __name__ == "__main__":
    main()
