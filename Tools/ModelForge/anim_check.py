#!/usr/bin/env python3
"""
IronFront ModelForge - procedural animation self-check (pure Python, no deps).

Two checks, run on the reference skeleton (agent 0):
  1. IK reachability: every 2-bone IK target (legs and arms) in all 18 clips on
     every sampled frame must sit inside the analytic reach range; otherwise the
     solver would silently clamp the limb and the foot/hand would slide.
  2. One-shot seam continuity: the weapon-handling one-shots (Fire, Reload,
     WeaponSwitch, Inspect, HitReaction) must start and end exactly on the
     canonical Aim frame 0 pose, so Mecanim crossfades never pop.

Exit code is non-zero if any check fails. Run from anywhere:
    python3 Tools/ModelForge/anim_check.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import agents
import animations
import rig

# clips that are authored to start and end on clip_aim(0)
SEAM_CLIPS = ("Fire", "Reload", "WeaponSwitch", "Inspect", "HitReaction")
IK_TOLERANCE = 0.002      # metres
ROT_TOLERANCE_DEG = 0.05  # degrees
LOC_TOLERANCE_M = 0.0005  # metres


def check_ik(skel, log=print):
    """Wrap animations._ik2, sample every clip frame and record unreachable targets."""
    original = animations._ik2
    records = []

    def recording(sks, pose, parent_name, upper_name, lower_name, target, pole_dir):
        worlds, _ = rig.fk_world(sks, pose)
        bones = sks["by_name"]
        start = animations.joint_world_head(sks, worlds, sks["index"][upper_name])
        l1 = rig.v_len(rig.v_sub(bones[upper_name]["tail"], bones[upper_name]["head"]))
        l2 = rig.v_len(rig.v_sub(bones[lower_name]["tail"], bones[lower_name]["head"]))
        d = rig.v_len(rig.v_sub(target, start))
        max_d = (l1 + l2) * 0.998
        min_d = abs(l1 - l2) + 0.02
        over = max(0.0, d - max_d)
        under = max(0.0, min_d - d)
        records.append((upper_name, d, max_d, over, under))
        return original(sks, pose, parent_name, upper_name, lower_name, target, pole_dir)

    animations._ik2 = recording
    ok = True
    try:
        for cname, _loop, _dur, frames, _fn in animations.CLIPS:
            worst = {}
            for f in range(frames + 1):
                records.clear()
                animations.sample_clip(skel, cname, f)
                for up, d, mx, over, under in records:
                    err = over - under
                    if abs(err) <= IK_TOLERANCE:
                        continue
                    cur = worst.get(up)
                    if cur is None or abs(err) > abs(cur[0]):
                        worst[up] = (err, f, d, mx)
            if worst:
                ok = False
                parts = ["%s: err=%+.3f m f=%d d=%.3f/%.3f" % (k, v[0], v[1], v[2], v[3])
                         for k, v in sorted(worst.items())]
                log("IK  FAIL  %-12s %s" % (cname, "; ".join(parts)))
            else:
                log("IK  ok    %-12s all targets reachable" % cname)
    finally:
        animations._ik2 = original
    return ok


def _pose_mats(skel, clip, t):
    pose = animations.CLIP_BY_NAME[clip][4](skel, t)
    return animations.pose_local_mats(skel, pose), pose.get("hips_loc", (0.0, 0.0, 0.0))


def check_seams(skel, log=print):
    """Compare one-shot start/end local poses against Aim frame 0."""
    ok = True
    ref_mats, ref_loc = _pose_mats(skel, "Aim", 0.0)
    for clip in SEAM_CLIPS:
        for t in (0.0, 1.0):
            mats, loc = _pose_mats(skel, clip, t)
            worst_deg, worst_bone = 0.0, ""
            for bi, bone in enumerate(skel["bones"]):
                tr = sum(mats[bi][i][k] * ref_mats[bi][i][k] for i in range(3) for k in range(3))
                ang = math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1.0) / 2.0))))
                if ang > worst_deg:
                    worst_deg, worst_bone = ang, bone["name"]
            dloc = max(abs(loc[i] - ref_loc[i]) for i in range(3))
            good = worst_deg <= ROT_TOLERANCE_DEG and dloc <= LOC_TOLERANCE_M
            ok = ok and good
            log("SYNC %s   %-12s t=%.1f  worst rot %.4f deg (%s)  hips_loc diff %.2f mm" % (
                "ok  " if good else "FAIL", clip, t, worst_deg, worst_bone, dloc * 1000.0))
    return ok


def main():
    skel = rig.build_skeleton(agents.AGENTS[0])
    leg = rig.v_len(rig.v_sub(skel["by_name"]["LowerLeg.L"]["tail"], skel["by_name"]["UpperLeg.L"]["head"]))
    print("IronFront animation self-check  /  reference skeleton: %s  /  leg length %.4f m" % (
        agents.AGENTS[0]["name"], leg))
    ik_ok = check_ik(skel)
    sync_ok = check_seams(skel)
    print("RESULT: IK reachability %s  /  one-shot seams %s" % (
        "PASS" if ik_ok else "FAIL", "PASS" if sync_ok else "FAIL"))
    return 0 if (ik_ok and sync_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
