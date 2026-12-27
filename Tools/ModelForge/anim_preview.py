#!/usr/bin/env python3
"""
IronFront ModelForge animation preview pipeline (pure Python).

Renders posed frames of the rigged, skinned agents (24-bone skeleton, FK+IK
procedural clips from animations.py) with a held rifle for weapon clips, then
composes labeled frame strips and showcase sheets.

Outputs:
  Docs/Previews/Animations/frames/<Clip>_<frame>.png   cached raw frames (300x380)
  Docs/Previews/Animations/<Clip>.png                  single-clip 6-frame strip
  Docs/Previews/Animations/anim_movement.png           Idle/Walk/Run/Sprint/Jump/Fall
  Docs/Previews/Animations/anim_combat.png             CrouchIdle/CrouchWalk/Aim/Fire/Reload/HitReaction
  Docs/Previews/Animations/anim_actions.png            WeaponSwitch/Inspect/Bandage/Victory/Defeat/Death
  Docs/Previews/Animations/posed/<Agent>.png           posed roster portraits
  Docs/Previews/contact_agents_posed.png               posed 10-agent roster sheet

Usage:
  python3 Tools/ModelForge/anim_preview.py                 # all clips + posed roster + sheets
  python3 Tools/ModelForge/anim_preview.py --clips         # clips only
  python3 Tools/ModelForge/anim_preview.py --posed         # posed roster only
  python3 Tools/ModelForge/anim_preview.py --sheets        # recompose sheets from cached frames
  python3 Tools/ModelForge/anim_preview.py --only Aim Reload Run
  python3 Tools/ModelForge/anim_preview.py --jobs 8 --no-render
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
PREV_DIR = os.path.join(ROOT, "Docs", "Previews")
ANIM_DIR = os.path.join(PREV_DIR, "Animations")
FRAMES_DIR = os.path.join(ANIM_DIR, "frames")
POSED_DIR = os.path.join(ANIM_DIR, "posed")

FRAME_W, FRAME_H = 300, 380
BG = dict(bg_tint=(16, 19, 26), bg_glow=(36, 46, 62))

HERO_AGENT = "Viper"
HERO_WEAPON = "M4A1"

# fixed camera rigs (world-space bounds) so frames line up across a strip
VIEWS = {
    "STAND":  dict(bounds=((-0.82, -0.05, -0.62), (0.82, 2.12, 1.14)), yaw=32.0, pitch=5.0),
    "HIGH":   dict(bounds=((-0.88, -0.05, -0.68), (0.92, 2.62, 1.14)), yaw=32.0, pitch=6.0),
    "CROUCH": dict(bounds=((-0.82, -0.05, -0.70), (0.82, 1.88, 1.06)), yaw=35.0, pitch=7.0),
    "FLOOR":  dict(bounds=((-1.05, -0.04, -1.38), (1.05, 2.02, 1.12)), yaw=42.0, pitch=17.0),
}

# clip -> (sample frames over 0..frames, view, sheet group)
STRIPS = {
    "Idle":         ([0, 10, 20, 30, 40, 50], "STAND", "movement"),
    "Walk":         ([0, 5, 10, 15, 20, 25], "STAND", "movement"),
    "Run":          ([0, 4, 7, 11, 14, 18], "STAND", "movement"),
    "Sprint":       ([0, 3, 6, 9, 12, 15], "STAND", "movement"),
    "Jump":         ([0, 4, 8, 12, 19, 24], "HIGH", "movement"),
    "Fall":         ([0, 6, 12, 18, 24, 28], "HIGH", "movement"),
    "CrouchIdle":   ([0, 10, 20, 30, 40, 50], "CROUCH", "combat"),
    "CrouchWalk":   ([0, 5, 11, 16, 22, 28], "CROUCH", "combat"),
    "Aim":          ([0, 10, 20, 30, 40, 50], "STAND", "combat"),
    "Fire":         ([0, 1, 2, 3, 4, 9], "STAND", "combat"),
    "Reload":       ([0, 10, 19, 29, 35, 60], "STAND", "combat"),
    "HitReaction":  ([0, 2, 4, 6, 9, 13], "STAND", "combat"),
    "WeaponSwitch": ([0, 4, 8, 11, 17, 24], "STAND", "actions"),
    "Inspect":      ([0, 8, 16, 24, 36, 48], "STAND", "actions"),
    "Bandage":      ([0, 8, 16, 24, 40, 54], "STAND", "actions"),
    "Victory":      ([0, 8, 15, 22, 37, 45], "HIGH", "actions"),
    "Defeat":       ([0, 8, 16, 26, 36, 45], "STAND", "actions"),
    "Death":        ([0, 6, 12, 20, 30, 45], "FLOOR", "actions"),
}

SHEETS = [
    ("anim_movement.png", "ANIMATION SET  /  LOCOMOTION", "VIPER  /  24-BONE SKELETON  /  FK + IK PROCEDURAL CLIPS",
     ["Idle", "Walk", "Run", "Sprint", "Jump", "Fall"]),
    ("anim_combat.png", "ANIMATION SET  /  COMBAT", "VIPER  /  M4A1 RIFLE  /  TWO-HAND IK WEAPON HOLD",
     ["CrouchIdle", "CrouchWalk", "Aim", "Fire", "Reload", "HitReaction"]),
    ("anim_actions.png", "ANIMATION SET  /  ACTIONS & OUTCOMES", "VIPER  /  M4A1 RIFLE  /  WEAPON-SWITCH - INSPECT - BANDAGE - DEATH",
     ["WeaponSwitch", "Inspect", "Bandage", "Victory", "Defeat", "Death"]),
]


# ---------------------------------------------------------------------------
# posed roster
# ---------------------------------------------------------------------------
ROSTER = [
    # agent, clip, weapon, frame, caption-action
    ("Viper",  "Aim",     "M4A1", 0),
    ("Ghost",  "Inspect", "MP5",  8),
    ("Ranger", "Reload",  "M4",   20),
    ("Falcon", "Aim",     "M110", 10),
    ("Titan",  "Aim",     "M4A1", 20),
    ("Shadow", "WeaponSwitch", "MP7", 6),
    ("Rogue",  "Reload",  "AKR",  20),
    ("Nomad",  "Aim",     "AKR",  10),
    ("Hunter", "CrouchIdle", "AWM", 0),
    ("Reaper", "Aim",     "AKR",  30),
]


# ---------------------------------------------------------------------------
# geometry assembly
# ---------------------------------------------------------------------------
def _find_style(name):
    import agents
    for st in agents.AGENTS:
        if st["name"] == name:
            return st
    raise KeyError(name)


def _build_weapon(wid):
    import generate_all as ga
    for w in ga.WEAPONS:
        if w[0] == wid:
            return w[4]()
    raise KeyError(wid)


def _clip_t(clip, frame):
    import animations
    name, loop, dur, frames, fn = animations.CLIP_BY_NAME[clip]
    t = (frame % frames) / float(frames) if loop else min(1.0, frame / float(frames))
    return t


def weapon_extra(clip, frame, weapon_id, wm=None):
    """Transformed weapon (verts, faces) for weapon clips, else None."""
    import animations, rig
    if not weapon_id:
        return None
    t = _clip_t(clip, frame)
    wx = animations.weapon_xform(clip, t)
    if wx is None:
        return None
    wpos, wrot = wx
    Rm = animations.euler_mat(wrot)
    if wm is None:
        wm = _build_weapon(weapon_id)
    wv = []
    for p in wm.verts:
        q = rig.m3_vec(Rm, p)
        wv.append((q[0] + wpos[0], q[1] + wpos[1], q[2] + wpos[2]))
    return [(wv, wm.faces)]


def posed_mesh(agent_name, clip, frame, weapon_id=None, skel=None, weights=None, base_mb=None, wm=None):
    """Return a skinned MeshBuilder with an optional attached weapon."""
    import agents, rig, animations
    style = _find_style(agent_name)
    if base_mb is None:
        base_mb = agents.build_agent(style)
    if skel is None:
        skel = rig.build_skeleton(style)
    if weights is None:
        weights = rig.compute_weights(base_mb, skel)
    pose = animations.sample_clip(skel, clip, frame)
    extra = weapon_extra(clip, frame, weapon_id, wm=wm)
    return rig.skinned_mesh(base_mb, weights, skel, pose, extra=extra)


# ---------------------------------------------------------------------------
# parallel jobs (module-level for ProcessPoolExecutor)
# ---------------------------------------------------------------------------
def _job_clip(clip):
    import render
    t0 = time.time()
    frames, view, _grp = STRIPS[clip]
    v = VIEWS[view]
    style = _find_style(HERO_AGENT)
    import agents, rig
    mb = agents.build_agent(style)
    sk = rig.build_skeleton(style)
    weights = rig.compute_weights(mb, sk)
    use_weapon = clip in __import__("animations").WEAPON_CLIPS
    wm = _build_weapon(HERO_WEAPON) if use_weapon else None
    os.makedirs(FRAMES_DIR, exist_ok=True)
    for fr in frames:
        sm = posed_mesh(HERO_AGENT, clip, fr, HERO_WEAPON if use_weapon else None,
                        skel=sk, weights=weights, base_mb=mb, wm=wm)
        out = os.path.join(FRAMES_DIR, "%s_%03d.png" % (clip, fr))
        render.render_mesh(sm, out, width=FRAME_W, height=FRAME_H, yaw=v["yaw"], pitch=v["pitch"],
                           fov_y=22.0, margin=1.0, floor_y=0.0, floor_shadow=True,
                           fit_bounds=v["bounds"], **BG)
    return clip, round(time.time() - t0, 1)


def _job_posed(entry):
    import render
    t0 = time.time()
    name, clip, weapon_id, frame = entry
    sm = posed_mesh(name, clip, frame, weapon_id)
    os.makedirs(POSED_DIR, exist_ok=True)
    out = os.path.join(POSED_DIR, name + ".png")
    render.render_mesh(sm, out, width=400, height=520, yaw=28.0, pitch=4.5, fov_y=22.0,
                       margin=1.02, floor_y=0.0, floor_shadow=True,
                       fit_bounds=((-0.86, -0.05, -0.72), (0.86, 2.20, 1.18)), **BG)
    return name, round(time.time() - t0, 1)


# ---------------------------------------------------------------------------
# strip / sheet composition
# ---------------------------------------------------------------------------
def _clip_meta(clip):
    import animations
    name, loop, dur, frames, fn = animations.CLIP_BY_NAME[clip]
    kind = "LOOP" if loop else "ONE-SHOT"
    return "%s  /  %.1f S  /  %d FPS  /  %d FRAMES" % (kind, dur, round(frames / dur), frames)


def _frame_caption(clip, frame):
    import animations
    name, loop, dur, frames, fn = animations.CLIP_BY_NAME[clip]
    t = _clip_t(clip, frame) * dur
    return "F %02d  /  %.2f S" % (frame, t)


def _row_metrics():
    margin, gap, row_h = 20, 6, 46
    w = 2 * margin + 6 * FRAME_W + 5 * gap
    return margin, gap, row_h, w


def compose_rows(rows, out_path, title, subtitle):
    """rows: list of (clip, [(frame_png_path, caption), ...]). Writes a labeled strip sheet."""
    import sheet as sh
    from render import read_png, write_png
    margin, gap, row_h, W = _row_metrics()
    header_h = 100
    rows_gap = 16
    H = header_h + sum(row_h + FRAME_H + rows_gap for _ in rows) + 14
    buf = bytearray(W * H * 3)
    bg = (11, 14, 20)
    for i in range(W * H):
        buf[i * 3], buf[i * 3 + 1], buf[i * 3 + 2] = bg
    accent = (86, 196, 236)
    # header band
    sh.fill_rect(buf, W, H, 0, 0, W, header_h - 12, (15, 19, 28))
    sh.fill_rect(buf, W, H, 0, header_h - 14, W, header_h - 12, accent)
    sh.fill_rect(buf, W, H, margin, 26, margin + 7, header_h - 34, accent)
    sh.draw_text(buf, W, H, margin + 22, 25, title, (236, 241, 248), scale=4)
    if subtitle:
        sw = sh.text_width(subtitle, 2)
        sh.draw_text(buf, W, H, max(margin, W - margin - sw), 42, subtitle, (132, 152, 176), scale=2)
    y = header_h
    dim = (150, 190, 214)
    for clip, items in rows:
        # clip title bar
        sh.fill_rect(buf, W, H, margin, y + 8, margin + 5, y + 34, accent)
        sh.draw_text(buf, W, H, margin + 16, y + 9, clip.upper(), (238, 243, 250), scale=3)
        meta = _clip_meta(clip)
        mw = sh.text_width(meta, 2)
        sh.draw_text(buf, W, H, W - margin - mw, y + 15, meta, dim, scale=2)
        fy = y + row_h
        for i, (path, caption) in enumerate(items):
            iw, ih, rgb = read_png(path)
            ox = margin + i * (FRAME_W + gap)
            sh.fill_rect(buf, W, H, ox - 1, fy - 1, ox + iw + 1, fy + ih + 1, (32, 40, 54))
            sh.blit(buf, W, H, rgb, iw, ih, ox, fy)
            # caption plate top-left
            cw = sh.text_width(caption, 2)
            sh.fill_rect(buf, W, H, ox, fy, ox + cw + 20, fy + 26, (8, 11, 17), alpha=0.78)
            sh.fill_rect(buf, W, H, ox, fy, ox + 3, fy + 26, accent)
            sh.draw_text(buf, W, H, ox + 11, fy + 6, caption, (236, 242, 250), scale=2)
        y += row_h + FRAME_H + rows_gap
    write_png(out_path, W, H, buf)
    return out_path


def build_sheets(log=print):
    made = []
    # individual clip strips + frames existing check
    for clip, (frames, view, grp) in STRIPS.items():
        items = []
        ok = True
        for fr in frames:
            p = os.path.join(FRAMES_DIR, "%s_%03d.png" % (clip, fr))
            if not os.path.exists(p):
                ok = False
                break
            items.append((p, _frame_caption(clip, fr)))
        if not ok:
            log("skip", clip, "(missing frames)")
            continue
        out = os.path.join(ANIM_DIR, clip + ".png")
        compose_rows([(clip, items)], out, "ANIMATION  /  " + clip.upper(), _clip_meta(clip))
        made.append(out)
    for fname, title, subtitle, clips in SHEETS:
        rows = []
        ok = True
        for clip in clips:
            frames = STRIPS[clip][0]
            items = []
            for fr in frames:
                p = os.path.join(FRAMES_DIR, "%s_%03d.png" % (clip, fr))
                if not os.path.exists(p):
                    ok = False
                    break
                items.append((p, _frame_caption(clip, fr)))
            if not ok:
                break
            rows.append((clip, items))
        if not ok:
            log("skip", fname, "(missing frames)")
            continue
        out = os.path.join(ANIM_DIR, fname)
        compose_rows(rows, out, title, subtitle)
        made.append(out)
        log("sheet", fname)
    # posed roster sheet
    import sheet as sh
    items = []
    ok = True
    for name, clip, weapon_id, frame in ROSTER:
        p = os.path.join(POSED_DIR, name + ".png")
        if not os.path.exists(p):
            ok = False
            break
        team = _find_style(name)["team"]
        items.append({
            "path": p,
            "label": "%s / %s" % (name, team),
            "sub": "%s / %s" % (clip.upper(), weapon_id.upper()),
        })
    if ok and items:
        out = os.path.join(PREV_DIR, "contact_agents_posed.png")
        sh.compose_sheet(items, 5, out, title="POSED AGENT ROSTER",
                         subtitle="CT  /  T  /  24-BONE RIGS  /  SKINNED + HELD WEAPONS  /  UNITY IMPORT UNTESTED")
        made.append(out)
        log("sheet", "contact_agents_posed.png")
    return made


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Render IronFront rigged-agent animation previews")
    ap.add_argument("--clips", action="store_true", help="render clip frames + sheets")
    ap.add_argument("--posed", action="store_true", help="render posed roster portraits + sheet")
    ap.add_argument("--sheets", action="store_true", help="only recompose sheets from cached frames")
    ap.add_argument("--only", nargs="+", default=None, help="render only these clip names")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(argv)
    t0 = time.time()
    do_all = not (args.clips or args.posed or args.sheets or args.only)
    os.makedirs(FRAMES_DIR, exist_ok=True)
    if not args.no_render and not args.sheets:
        clips = args.only if args.only else (list(STRIPS.keys()) if (do_all or args.clips) else [])
        clips = [c for c in clips if c in STRIPS]
        unknown = [c for c in (args.only or []) if c not in STRIPS and c not in [r[0] for r in ROSTER]]
        if unknown:
            print("unknown ids:", ", ".join(unknown))
        if clips:
            if args.jobs <= 1:
                for c in clips:
                    print("rendered", _job_clip(c), flush=True)
            else:
                with ProcessPoolExecutor(max_workers=args.jobs) as ex:
                    for r in ex.map(_job_clip, clips):
                        print("rendered", r, flush=True)
        do_posed = do_all or args.posed or (args.only and any(o in [r[0] for r in ROSTER] for o in args.only))
        if do_posed:
            entries = ROSTER
            if args.only and not do_all and any(o in [r[0] for r in ROSTER] for o in args.only):
                entries = [r for r in ROSTER if r[0] in args.only]
            if args.jobs <= 1:
                for e in entries:
                    print("posed", _job_posed(e), flush=True)
            else:
                with ProcessPoolExecutor(max_workers=args.jobs) as ex:
                    for r in ex.map(_job_posed, entries):
                        print("posed", r, flush=True)
    if not args.no_render:
        build_sheets()
    print("total %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
