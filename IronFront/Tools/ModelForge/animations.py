"""
IronFront ModelForge animation system (pure Python).

Procedural humanoid animation clips for the 24-bone rig in rig.py:
  Idle, Walk, Run, Sprint, Jump, Fall, CrouchIdle, CrouchWalk, Aim, Fire,
  Reload, WeaponSwitch, Inspect, HitReaction, Death, Victory, Defeat, Bandage.

Pose = {bone_name: euler(rx,ry,rz) degrees or 3x3 local rotation matrix}
      + 'hips_loc': (dx,dy,dz) offset in root space.
Legs are planted with analytic 2-bone IK; arms use analytic 2-bone IK for
weapon-handling poses and FK for locomotion swings.

All clips are in-place (Root not animated); game code moves the character.
"""
import math

import rig
from rig import (I3, clamp, smoothstep, v_add, v_sub, v_mul, v_dot, v_len,
                 m3_mul, m3_vec, m3_transpose, rot_x, rot_y, rot_z, euler_mat,
                 quat_to_m3)

TAU = 2.0 * math.pi


# ---------------------------------------------------------------------------
# small vector / matrix helpers
# ---------------------------------------------------------------------------
def vnorm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-12:
        return (0.0, 0.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def vlerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def rot_axis(axis, deg):
    x, y, z = vnorm(axis)
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    C = 1.0 - c
    return (
        (c + x * x * C, x * y * C - z * s, x * z * C + y * s),
        (y * x * C + z * s, c + y * y * C, y * z * C - x * s),
        (z * x * C - y * s, z * y * C + x * s, c + z * z * C),
    )


def rot_between(a, b):
    """Minimal rotation matrix taking unit-ish vector a onto b."""
    a = vnorm(a)
    b = vnorm(b)
    d = v_dot(a, b)
    if d > 1.0 - 1e-9:
        return I3
    v = vcross(a, b)
    if d < -1.0 + 1e-7:
        # opposite: 180 deg around any axis perpendicular to a
        axis = vcross(a, (1.0, 0.0, 0.0))
        if v_len(axis) < 1e-4:
            axis = vcross(a, (0.0, 1.0, 0.0))
        return rot_axis(axis, 180.0)
    K = ((0.0, -v[2], v[1]), (v[2], 0.0, -v[0]), (-v[1], v[0], 0.0))
    K2 = m3_mul(K, K)
    f = 1.0 / (1.0 + d)
    return tuple(
        tuple(I3[i][j] + K[i][j] + K2[i][j] * f for j in range(3))
        for i in range(3)
    )


def joint_world_head(skel, worlds, idx):
    bn = skel["bones"][idx]
    par = bn["parent"]
    if par is None:
        return bn["head"]
    pi = skel["index"][par]
    Rp, tp = worlds[pi]
    d = v_sub(bn["head"], skel["bones"][pi]["head"])
    return v_add(tp, m3_vec(Rp, d))


def _ik2(skel, pose, parent_name, upper_name, lower_name, target, pole_dir):
    """Generic 2-bone IK. Returns (R_upper_world, R_lower_world, world_positions)."""
    bones = skel["by_name"]
    worlds, _ = rig.fk_world(skel, pose)
    ui = skel["index"][upper_name]
    S = joint_world_head(skel, worlds, ui)
    h_u, t_u, t_l = bones[upper_name]["head"], bones[upper_name]["tail"], bones[lower_name]["tail"]
    L1 = v_len(v_sub(t_u, h_u))
    L2 = v_len(v_sub(t_l, t_u))
    u0 = vnorm(v_sub(t_u, h_u))
    f0 = vnorm(v_sub(t_l, t_u))
    T = target
    d = v_len(v_sub(T, S))
    max_d = (L1 + L2) * 0.998
    min_d = abs(L1 - L2) + 0.02
    if d > max_d:
        T = v_add(S, v_mul(vnorm(v_sub(T, S)), max_d))
        d = max_d
    elif d < min_d:
        T = v_add(S, v_mul(vnorm(v_sub(T, S)), min_d))
        d = min_d
    n = vnorm(v_sub(T, S))
    a = (L1 * L1 - L2 * L2 + d * d) / (2.0 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    pole = v_sub(pole_dir, v_mul(n, v_dot(pole_dir, n)))
    if v_len(pole) < 1e-5:
        pole = vcross(n, (0.0, 1.0, 0.0))
    pole = vnorm(pole)
    E = v_add(v_add(S, v_mul(n, a)), v_mul(pole, h))
    d1 = vnorm(v_sub(E, S))
    d2 = vnorm(v_sub(T, E))
    R_up_w = rot_between(u0, d1)
    f_mid = m3_vec(R_up_w, f0)
    R_fix = rot_between(f_mid, d2)
    R_low_w = m3_mul(R_fix, R_up_w)
    R_par = worlds[skel["index"][parent_name]][0]
    pose[upper_name] = m3_mul(m3_transpose(R_par), R_up_w)
    pose[lower_name] = m3_mul(m3_transpose(R_up_w), R_low_w)
    return R_up_w, R_low_w, (S, E, T)


def solve_arm_ik(skel, pose, side, target, pole=None, hand_world=None, hand_local=None, fingers_curl=38.0):
    """Place wrist at world-space `target`. side: 'L' or 'R'.

    pole: vector hint (world) for elbow direction, default down/out/back.
    hand_world: optional desired world rotation matrix for the hand.
    hand_local: optional local rotation for the hand (default: keep neutral grip).
    fingers_curl: Fingers bone curl in degrees (0..70) toward palm.
    """
    s = 1 if side == "R" else -1
    if pole is None:
        pole = (s * 0.75, -1.0, -0.35)
    up, low = "UpperArm." + side, "LowerArm." + side
    R_up_w, R_low_w, _ = _ik2(skel, pose, "Shoulder." + side, up, low, target, pole)
    hd, fg = "Hand." + side, "Fingers." + side
    if hand_world is not None:
        pose[hd] = m3_mul(m3_transpose(R_low_w), hand_world)
    elif hand_local is not None:
        pose[hd] = hand_local
    else:
        pose[hd] = I3
    # curl toward palm (palm faces inward: -s*X)
    pose[fg] = rot_z(-s * fingers_curl)


def solve_leg_ik(skel, pose, side, ankle, knee_hint=None, foot_pitch=0.0, foot_yaw=0.0, foot_roll=0.0, toe=0.0):
    """Plant ankle at world-space `ankle`; keep foot flat (world) plus pitch/yaw/roll."""
    s = 1 if side == "R" else -1
    if knee_hint is None:
        knee_hint = (s * 0.18, 0.0, 1.0)
    up, low, ft, toe_b = "UpperLeg." + side, "LowerLeg." + side, "Foot." + side, "Toe." + side
    R_up_w, R_low_w, _ = _ik2(skel, pose, "Hips", up, low, ankle, knee_hint)
    foot_w = euler_mat((foot_pitch, foot_yaw, foot_roll))
    pose[ft] = m3_mul(m3_transpose(R_low_w), foot_w)
    pose[toe_b] = (toe, 0.0, 0.0)


# ---------------------------------------------------------------------------
# rifle hold: hand targets derived from a weapon transform
# ---------------------------------------------------------------------------
GRIP_LOCAL = (0.0, -0.095, -0.066)      # pistol grip centre in weapon local space
SUPPORT_LOCAL = (0.0, -0.035, 0.252)    # handguard support point
R_GRIP_OFFSET = (0.014, 0.050, -0.015)  # right wrist offset from grip (weapon space)
L_SUPPORT_OFFSET = (-0.050, -0.040, -0.011)  # left wrist offset from support point
L_HAND_BASE = rot_z(90.0)               # left palm turned up, fingers wrap to the right
R_ELBOW_POLE = (0.95, -1.0, -0.35)
L_ELBOW_POLE = (-0.85, -1.0, 0.10)


def slerp_m3(A, B, u):
    """Spherical interpolation between two rotation matrices."""
    if u <= 0.0:
        return A
    if u >= 1.0:
        return B
    qa = rig.m3_to_quat(A)
    qb = rig.m3_to_quat(B)
    d = qa[0] * qb[0] + qa[1] * qb[1] + qa[2] * qb[2] + qa[3] * qb[3]
    if d < 0.0:
        qb = (-qb[0], -qb[1], -qb[2], -qb[3])
        d = -d
    if d > 0.9995:
        q = tuple(qa[i] + (qb[i] - qa[i]) * u for i in range(4))
    else:
        th = math.acos(clamp(d, -1.0, 1.0))
        sth = math.sin(th)
        wa = math.sin((1.0 - u) * th) / sth
        wb = math.sin(u * th) / sth
        q = tuple(qa[i] * wa + qb[i] * wb for i in range(4))
    q = rig.quat_normalize(q)
    return quat_to_m3(q)


def grip_wrist(wpos, wrot, offset=R_GRIP_OFFSET, rlocal=GRIP_LOCAL):
    Rm = euler_mat(wrot) if (wrot and len(wrot) == 3 and isinstance(wrot[0], (int, float))) else wrot
    return v_add(wpos, m3_vec(Rm, v_add(rlocal, offset))), Rm


def support_wrist(wpos, wrot, offset=L_SUPPORT_OFFSET, slocal=SUPPORT_LOCAL):
    Rm = euler_mat(wrot) if (wrot and len(wrot) == 3 and isinstance(wrot[0], (int, float))) else wrot
    return v_add(wpos, m3_vec(Rm, v_add(slocal, offset))), Rm


def arm_hold_weapon(skel, pose, wpos, wrot, right=True, left=True, r_curl=58.0, l_curl=46.0,
                    r_pole=R_ELBOW_POLE, l_pole=L_ELBOW_POLE, r_blend=None, l_blend=None):
    """IK both arms onto the weapon. wrot is euler degrees or a 3x3 matrix.
    r_blend / l_blend: optional (wrist_target, hand_world, curl) override targets to blend toward.
    """
    Rm = euler_mat(wrot) if (wrot and len(wrot) == 3 and isinstance(wrot[0], (int, float))) else wrot
    if right:
        wr, _ = grip_wrist(wpos, Rm)
        hw = Rm
        if r_blend is not None:
            u, tw, hwb, cw = r_blend
            wr = vlerp(wr, tw, u)
            hw = slerp_m3(hw, hwb, u)
            curl = r_curl + (cw - r_curl) * u
        else:
            curl = r_curl
        solve_arm_ik(skel, pose, "R", wr, pole=r_pole, hand_world=hw, fingers_curl=curl)
    if left:
        wl, _ = support_wrist(wpos, Rm)
        hw = m3_mul(Rm, L_HAND_BASE)
        if l_blend is not None:
            u, tw, hwb, cw = l_blend
            wl = vlerp(wl, tw, u)
            hw = slerp_m3(hw, hwb, u)
            curl = l_curl + (cw - l_curl) * u
        else:
            curl = l_curl
        solve_arm_ik(skel, pose, "L", wl, pole=l_pole, hand_world=hw, fingers_curl=curl)


# ---- weapon transforms used by clips AND by preview weapon attachment ----
# Weapon-local helper points (origin = pistol grip, +Z = muzzle, matches the generated OBJ/GLB).
MAG_GRIP_LOCAL = (0.028, -0.150, 0.050)   # right-hand wrist target under the magazine well


def w_aim(t):
    # shouldered hold with a slow breathing figure-8 (roll/yaw stay tiny)
    br = math.sin(TAU * t)
    br2 = math.sin(TAU * 2.0 * t + 0.35)
    pos = (0.050 + 0.0026 * br, 1.378 + 0.0028 * br2 + 0.0010 * br, 0.288 + 0.0016 * math.sin(TAU * t + 0.9))
    rot = (-0.5 + 0.6 * br2, 0.7 * br, 0.5 * math.sin(TAU * t + 0.5))
    return pos, rot


def w_crouch(t):
    br = math.sin(TAU * t)
    pos = (0.085 + 0.003 * br, 1.105 + 0.0035 * math.sin(TAU * 2 * t + 0.4), 0.268 + 0.002 * math.cos(TAU * t))
    rot = (19.0 + 0.5 * br, -14.0, 4.0 + 0.4 * math.sin(TAU * t + 0.7))
    return pos, rot


def w_crouch_walk(t):
    s2 = math.sin(TAU * t)
    c = math.cos(TAU * t)
    pos = (0.085 + 0.010 * c, 1.105 + 0.006 * math.cos(2.0 * TAU * (t - 0.33)), 0.268)
    rot = (19.0, -14.0 + 2.2 * s2, 4.0 + 2.2 * s2)
    return pos, rot


def w_fire(t):
    k = _recoil_k(t)
    p0, r0 = w_aim(0.0)
    pos = (p0[0] - 0.003 * k, p0[1] + 0.011 * k, p0[2] - 0.058 * k)
    rot = (r0[0] - 6.5 * k, r0[1] + 1.6 * k, r0[2] + 1.8 * k)
    return pos, rot


def _recoil_k(t):
    if t <= 0.0 or t >= 1.0:
        return 0.0
    if t < 0.10:
        return 1.0 - (1.0 - t / 0.10) ** 2.2
    u = (t - 0.10) / 0.90
    return max(0.0, math.exp(-4.6 * u) * (1.0 - u) ** 0.7)


def _reload_beats(t):
    """tilt: rifle pulled in and canted; bend: torso/head drop to the belt/mag;
    seat: short jolt when the magazine locks home."""
    tilt = pulse(t, 0.03, 0.20, 0.80, 0.96)
    bend = pulse(t, 0.05, 0.20, 0.78, 0.93)
    seat = pulse(t, 0.545, 0.580, 0.590, 0.67)
    return tilt, bend, seat


def w_reload(t):
    tilt, bend, seat = _reload_beats(t)
    p0, r0 = w_aim(0.0)
    pos = (p0[0] - 0.005 * tilt, p0[1] - 0.104 * tilt + 0.006 * seat, p0[2] - 0.097 * tilt)
    rot = (r0[0] - 24.0 * tilt - 1.2 * seat, r0[1] - 7.0 * tilt, r0[2] + 22.0 * tilt + 1.0 * seat)
    return pos, rot


def w_inspect(t):
    k = pulse(t, 0.03, 0.22, 0.78, 0.98)
    sw = math.sin(TAU * t)
    tilt = 0.5 - 0.5 * math.cos(TAU * t)
    p0, r0 = w_aim(0.0)
    pos = (p0[0] + 0.004 * k + 0.008 * sw * k, p0[1] + 0.050 * k + 0.005 * (tilt - 0.5) * k,
           p0[2] - 0.030 * k)
    rot = (r0[0] - 9.0 * tilt * k - 3.0 * sw * k, r0[1] + 16.0 * sw * k, r0[2] + 8.0 * tilt * k + 28.0 * sw * k)
    return pos, rot


def _switch_beats(t):
    dip = pulse(t, 0.02, 0.22, 0.60, 0.88)       # rifle drops to the right hip, muzzle down
    reach = pulse(t, 0.13, 0.30, 0.46, 0.66)     # left hand lets go and checks the left hip
    lift = pulse(t, 0.72, 0.84, 0.86, 1.0)       # small overshoot as the rifle snaps back up
    return dip, reach, lift


def w_switch(t):
    dip, reach, lift = _switch_beats(t)
    p0, r0 = w_aim(0.0)
    pos = (p0[0] + 0.060 * dip + 0.006 * reach, p0[1] - 0.215 * dip + 0.024 * lift,
           p0[2] - 0.055 * dip + 0.010 * lift)
    rot = (r0[0] + 34.0 * dip - 3.5 * lift, r0[1] - 15.0 * dip, r0[2] - 20.0 * dip + 1.5 * lift)
    return pos, rot


def _hit_k(t):
    if t <= 0.0 or t >= 0.82:
        return 0.0
    u = t / 0.82
    return math.sin(math.pi * u) ** 0.75


def w_hit(t):
    # shouldered rifle is jolted up/right and back into the shoulder, then recovers
    k = _hit_k(t)
    p0, r0 = w_aim(0.0)
    pos = (p0[0] + 0.012 * k, p0[1] + 0.042 * k, p0[2] - 0.056 * k)
    rot = (r0[0] - 15.0 * k, r0[1] - 9.0 * k, r0[2] + 11.0 * k)
    return pos, rot


def w_victory(t):
    # raised high in the right hand, clear of the face, and pumped twice per loop
    pump = 0.5 - 0.5 * math.cos(TAU * t * 2.0)
    br = math.sin(TAU * t)
    pos = (0.392 - 0.014 * pump + 0.006 * br, 1.592 + 0.104 * pump, 0.122 - 0.010 * pump)
    rot = (-47.0 - 5.0 * pump + 0.8 * br, 24.0 - 2.0 * pump, -12.0 + 1.5 * br)
    return pos, rot


WEAPON_CLIPS = {"Aim", "Fire", "CrouchIdle", "CrouchWalk", "Reload", "WeaponSwitch", "Inspect",
                "HitReaction", "Victory"}
_WEAPON_FN = {"Aim": w_aim, "Fire": w_fire, "CrouchIdle": w_crouch, "CrouchWalk": w_crouch_walk,
              "Reload": w_reload, "WeaponSwitch": w_switch, "Inspect": w_inspect,
              "HitReaction": w_hit, "Victory": w_victory}


def weapon_xform(clip_name, t):
    """World (pos, rot_euler_deg) of the held rifle for a clip at time t, or None."""
    fn = _WEAPON_FN.get(clip_name)
    if fn is None:
        return None
    return fn(t)


# ---------------------------------------------------------------------------
# shared pose pieces
# ---------------------------------------------------------------------------
def ankle_rest(skel, side):
    return skel["by_name"]["Foot." + side]["head"]


def pulse(t, a, b, c, d):
    """Smooth 0 -> 1 (a..b), hold 1 (b..c), 1 -> 0 (c..d)."""
    return smoothstep(a, b, t) * (1.0 - smoothstep(c, d, t))


def _add_rot(pose, bone, dx=0.0, dy=0.0, dz=0.0):
    """Add a small Euler delta to a bone pose entry (tuple angles or matrix)."""
    cur = pose.get(bone, (0.0, 0.0, 0.0))
    if isinstance(cur, tuple) and len(cur) == 3 and isinstance(cur[0], (int, float)):
        pose[bone] = (cur[0] + dx, cur[1] + dy, cur[2] + dz)
    else:
        pose[bone] = m3_mul(rig.rot_value(cur), euler_mat((dx, dy, dz)))


def _add_loc(pose, dx=0.0, dy=0.0, dz=0.0):
    cur = pose.get("hips_loc", (0.0, 0.0, 0.0))
    pose["hips_loc"] = (cur[0] + dx, cur[1] + dy, cur[2] + dz)


def _bez2(p0, p1, p2, u):
    """Quadratic Bezier through control point p1 (keeps hand paths off the torso)."""
    a = 1.0 - u
    return (a * a * p0[0] + 2.0 * a * u * p1[0] + u * u * p2[0],
            a * a * p0[1] + 2.0 * a * u * p1[1] + u * u * p2[1],
            a * a * p0[2] + 2.0 * a * u * p1[2] + u * u * p2[2])


def _key_mix(keys, t):
    """Pose-to-pose interpolation of (time, pos, rot, curl) keys with per-segment
    smoothstep ease. Returns (pos, rot_matrix, curl). Keys must be sorted by time."""
    first, last = keys[0], keys[-1]
    if t <= first[0]:
        return first[1], rig.rot_value(first[2]), first[3]
    if t >= last[0]:
        return last[1], rig.rot_value(last[2]), last[3]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            u = u * u * (3.0 - 2.0 * u)
            pos = vlerp(a[1], b[1], u)
            rot = slerp_m3(rig.rot_value(a[2]), rig.rot_value(b[2]), u)
            curl = a[3] + (b[3] - a[3]) * u
            return pos, rot, curl
    return last[1], rig.rot_value(last[2]), last[3]


def stand_legs(skel, pose, spread=0.0, stagger=0.0, drop=0.0, pitch=(0.0, 0.0),
               yaw=(0.0, 0.0), knee_out=0.0):
    """Feet planted on the floor. stagger>0: left foot forward, right foot back."""
    for side, s, i in (("L", -1, 0), ("R", 1, 1)):
        a = ankle_rest(skel, side)
        z = 0.006 + (stagger if side == "L" else -stagger)
        x = a[0] + s * spread
        solve_leg_ik(skel, pose, side, (x, a[1], z), foot_pitch=pitch[i], foot_yaw=yaw[i],
                     knee_hint=(s * (0.18 + knee_out), 0.0, 1.0))


def relaxed_arm(pose, side, swing=0.0, elbow=14.0, out=-10.0, curl=30.0, twist=0.0,
                wrist_pitch=0.0, wrist_yaw=0.0, elbow_out=0.0):
    """FK relaxed arm. swing>0 = upper arm forward of vertical; out is abduction
    on top of the ~17 deg A-pose (negative brings the arm closer to the body);
    elbow_out>0 swings the forearm slightly away from the body."""
    s = 1 if side == "R" else -1
    pose["UpperArm." + side] = (-swing + 1.0, twist, s * out)
    pose["LowerArm." + side] = (-elbow, 0.0, s * elbow_out)
    pose["Hand." + side] = (wrist_pitch, s * wrist_yaw, 0.0)
    pose["Fingers." + side] = rot_z(-s * curl)


def hold_ready_arms(skel, pose, t=0.0, sway=0.0):
    """Low-ready rifle hold: both hands in front of the torso (no weapon visually
    attached in bare clip, arms shaped as if gripping a rifle at waist/chest)."""
    # world-space wrist targets in front of the body
    z = 0.015 * sway
    R_t = (0.085, 1.085 + z, 0.235 + 0.010 * sway)
    L_t = (-0.045, 1.195 + z, 0.405 + 0.010 * sway)
    solve_arm_ik(skel, pose, "R", R_t, pole=(0.85, -1.0, -0.15), fingers_curl=46.0)
    solve_arm_ik(skel, pose, "L", L_t, pole=(-0.95, -1.0, -0.10), fingers_curl=42.0)
    pose["Hand.R"] = euler_mat((-52.0, -22.0, 18.0))
    pose["Hand.L"] = euler_mat((-58.0, 24.0, -18.0))


def aim_torso(skel, pose, recoil=0.0, t=0.0, breath=1.0):
    """Shouldered-rifle torso: chest opens to the right, head comes back on target.
    recoil>0 kicks the upper body back; breath adds a slow breathing cycle."""
    br = math.sin(TAU * t) * breath
    pose["Hips"] = (2.5 + 2.0 * recoil, 6.0 - 0.8 * recoil, 0.0)
    pose["Spine"] = (3.0 - 3.0 * recoil + 0.5 * br, 6.0, 0.0)
    pose["Chest"] = (2.2 - 4.4 * recoil + 0.9 * math.sin(TAU * t + 0.6) * breath, 8.0 + 1.2 * recoil, 0.0)
    pose["Neck"] = (-1.3 + 2.0 * recoil, -7.0, 0.0)
    pose["Head"] = (-2.8 + 3.4 * recoil, -9.0, 0.0)
    # stock shoulder is driven back by the kick, support shoulder follows
    pose["Shoulder.R"] = (0.0, 2.6 * recoil, 0.6 * br)
    pose["Shoulder.L"] = (0.0, -1.6 * recoil, -0.6 * br)


# ---- shared aim anchor: every weapon-handling one-shot starts and ends here ----
AIM_DROP = -0.055 + 0.003 * math.sin(0.35)   # pelvis drop at the aim anchor


def _aim_stance(skel, pose):
    """Bladed rifle stance: left foot forward and square, right foot back with the
    heel eased and the toe turned out; knees track slightly over the toes."""
    stand_legs(skel, pose, spread=0.035, stagger=0.11, pitch=(0.0, 6.0), yaw=(-7.0, 13.0))
    aR = ankle_rest(skel, "R")
    solve_leg_ik(skel, pose, "R", (aR[0] + 0.040, aR[1] + _heel_rise(12.0), aR[2] - 0.11),
                 knee_hint=(0.26, 0.0, 1.0), foot_pitch=12.0, foot_yaw=13.0)


def _aim_base(skel):
    """Exact pose of clip_aim at t=0 without the arms: chest set, breath neutral."""
    pose = {}
    pose["hips_loc"] = (0.0, AIM_DROP, 0.0)
    aim_torso(skel, pose, recoil=0.0, t=0.0, breath=1.0)
    _aim_stance(skel, pose)
    return pose


# ---------------------------------------------------------------------------
# foot trajectory for locomotion
# ---------------------------------------------------------------------------
FOOT_DROP, FOOT_FWD = 0.088, 0.099     # ankle -> ball of foot (down, forward)


def _heel_rise(pitch_deg):
    """Ankle lift that keeps the ball of the foot on the floor while pitching toe-down."""
    r = math.radians(pitch_deg)
    return FOOT_FWD * math.sin(r) - FOOT_DROP * (1.0 - math.cos(r))


def _foot_cycle(ph, stride, lift, duty, toe_off=26.0, heel_strike=-12.0, lift_pow=1.15,
                kick=0.0, bias=0.0):
    """Returns (dz, lift_y, foot_pitch, toe_bend). ph in [0,1): 0 = heel strike.
    Stance: heel roll -> flat foot -> heel rise with toes kept flat (toe_bend).
    Swing: forward sweep (with optional back 'kick' for runs), lift and heel strike prep."""
    ph = ph % 1.0
    if ph < duty:
        u = ph / duty
        dz = bias + stride * (0.5 - u)
        pitch = heel_strike * (1.0 - smoothstep(0.0, 0.20, u)) + toe_off * smoothstep(0.66, 1.0, u)
        if pitch >= 0.0:
            dy = _heel_rise(pitch)
            toe = -pitch * 0.95
        else:
            dy = 0.055 * math.sin(math.radians(-pitch))
            toe = 0.0
        return dz, dy, pitch, toe
    u = (ph - duty) / (1.0 - duty)
    e = 0.42 * u + 0.58 * (u * u * (3.0 - 2.0 * u))
    dz = bias + stride * (-0.5 + e) - kick * math.sin(math.pi * u) * (1.0 - u) ** 0.55
    s = math.sin(math.pi * u)
    dy = lift * (s ** lift_pow) + _heel_rise(toe_off) * (1.0 - smoothstep(0.0, 0.28, u))
    pitch = heel_strike * smoothstep(0.60, 1.0, u) + toe_off * (1.0 - smoothstep(0.0, 0.45, u))
    toe = -max(0.0, pitch) * 0.35
    return dz, dy, pitch, toe


def locomotion_pose(skel, t, stride, lift, duty, hip_drop, bob, sway, lean_spine, lean_chest,
                    arm_swing, elbow_base, elbow_amp, torso_twist, arm_out, foot_x=0.0,
                    hips_rx=0.0, bob_phase=0.0, toe_off=26.0, heel_strike=-12.0,
                    wrist_curl=36.0, arm_bias=0.0, lift_pow=1.15, hip_roll=2.0,
                    kick=0.0, stride_bias=0.0, arm_in=0.0, shoulder_swing=0.0, elbow_back=0.0,
                    arm_lag=0.035, head_level=0.65, toe_out=4.0, knee_out=0.0):
    """Symmetric in-place locomotion cycle. t in [0,1): left foot heel strike at t=0.
    Pelvis yaw/lateral sway/twist drive the gait; shoulders, elbows and hands lag a little
    behind the upper-arm swing for overlapping motion."""
    pose = {}
    c = math.cos(TAU * t)
    s2 = math.sin(TAU * t)
    c_lag = math.cos(TAU * (t - arm_lag))
    bobv = -hip_drop + bob * math.cos(2.0 * TAU * (t - bob_phase))
    pose["hips_loc"] = (-sway * s2, bobv, 0.0)
    pose["Hips"] = (hips_rx, 6.5 * c, hip_roll * s2)
    pose["Spine"] = (lean_spine + 0.4 * bob, -0.44 * torso_twist * c, -0.55 * hip_roll * s2)
    pose["Chest"] = (lean_chest, -0.58 * torso_twist * c, -0.15 * hip_roll * s2)
    lean_total = hips_rx + lean_spine + lean_chest
    pose["Neck"] = (-head_level * 0.42 * lean_total, 0.36 * torso_twist * c, 0.25 * hip_roll * s2)
    pose["Head"] = (-head_level * 0.58 * lean_total, 0.32 * torso_twist * c + 0.7 * math.sin(TAU * t + 0.9),
                    0.15 * hip_roll * s2)
    for side, s, ph in (("L", -1, t), ("R", 1, t + 0.5)):
        a = ankle_rest(skel, side)
        dz, dy, pitch, toe = _foot_cycle(ph, stride, lift, duty, toe_off=toe_off, heel_strike=heel_strike,
                                         lift_pow=lift_pow, kick=kick, bias=stride_bias)
        ax = a[0] + s * foot_x * 0.5
        solve_leg_ik(skel, pose, side, (ax, a[1] + dy, a[2] + dz), foot_pitch=pitch, foot_yaw=s * toe_out,
                     toe=toe, knee_hint=(s * (0.18 + knee_out), 0.0, 1.0))
    for side, s in (("R", 1), ("L", -1)):
        fwd = c if side == "R" else -c
        fwd_lag = c_lag if side == "R" else -c_lag
        sw = arm_bias + arm_swing * fwd
        # shoulder girdle: rotates with the swing, shrugs slightly on the forward drive
        pose["Shoulder." + side] = (0.0, -s * shoulder_swing * fwd, s * 0.8 * max(0.0, fwd))
        # upper arm: swing, forward-only inward wrap, slight adduction
        pose["UpperArm." + side] = (-(sw) + 2.0, -s * arm_in * (0.5 + 0.5 * fwd), s * (arm_out + 1.2 * fwd))
        # elbow: more flexed on the forward swing, lags the shoulder a little
        elbow = (elbow_base + elbow_amp * max(0.0, fwd_lag) + elbow_back * max(0.0, -fwd_lag)
                 + 0.22 * arm_swing * max(0.0, -fwd_lag))
        pose["LowerArm." + side] = (-elbow, 0.0, 0.0)
        pose["Hand." + side] = (-4.0 - 5.0 * fwd_lag, -s * 4.0, 0.0)
        pose["Fingers." + side] = rot_z(-s * (wrist_curl + 6.0 * max(0.0, fwd_lag)))
    return pose


# ---------------------------------------------------------------------------
# Clips
# ---------------------------------------------------------------------------
def clip_idle(skel, t):
    # 2.0 s loop: quiet breathing + slow weight shift, relaxed staggered stance, soft arms
    pose = {}
    br = math.sin(TAU * t)                       # inhale > 0
    sw = math.sin(TAU * t - 0.9)                 # weight shift lags the breath
    pose["hips_loc"] = (-0.016 * sw, -0.026 + 0.004 * br - 0.002 * math.sin(TAU * 2 * t + 0.4), 0.002)
    pose["Hips"] = (2.0, 1.5 * sw + 1.0 * br, -2.6 * sw)
    pose["Spine"] = (1.0 - 0.9 * br, -1.2 * sw, 1.3 * sw)
    pose["Chest"] = (0.4 - 1.6 * br, -0.8 * sw, 0.9 * sw)
    pose["Neck"] = (-0.8 + 0.9 * br, 2.8 * math.sin(TAU * t + 0.5) - 1.0 * sw, -0.9 * sw)
    pose["Head"] = (-1.2 + 0.5 * br, 5.0 * math.sin(TAU * t + 0.5) - 0.8 * sw, -1.4 * sw + 0.8 * br)
    pose["Shoulder.R"] = (0.0, 0.0, 1.6 * br)
    pose["Shoulder.L"] = (0.0, 0.0, -1.6 * br)
    aL, aR = ankle_rest(skel, "L"), ankle_rest(skel, "R")
    solve_leg_ik(skel, pose, "L", (aL[0] - 0.012, aL[1], aL[2] + 0.034), knee_hint=(-0.30, 0.0, 1.0),
                 foot_yaw=-7.0)
    solve_leg_ik(skel, pose, "R", (aR[0] + 0.024, aR[1], aR[2] - 0.030), knee_hint=(0.34, 0.0, 1.0),
                 foot_yaw=11.0)
    # arms hang easy with soft elbows; they drift slightly with the weight shift and breath
    relaxed_arm(pose, "L", swing=2.5 - 1.8 * sw + 0.9 * br, elbow=16.0 + 2.0 * br, out=-10.5 + 0.8 * sw,
                curl=31.0 + 2.0 * br, twist=-4.0, wrist_pitch=-5.0, wrist_yaw=8.0, elbow_out=1.5)
    relaxed_arm(pose, "R", swing=3.5 + 1.8 * sw + 0.9 * br, elbow=18.0 + 2.0 * br, out=-11.5 - 0.8 * sw,
                curl=33.0 + 2.0 * br, twist=-3.0, wrist_pitch=-4.0, wrist_yaw=9.0, elbow_out=1.5)
    return pose


def clip_walk(skel, t):
    # 1.0 s, 2 steps: heel strike at t=0, body vaults over the stance leg, relaxed arm swing
    return locomotion_pose(skel, t, stride=0.58, lift=0.075, duty=0.62, hip_drop=0.036,
                           bob=0.018, sway=0.020, lean_spine=4.0, lean_chest=2.5,
                           arm_swing=26.0, elbow_base=14.0, elbow_amp=22.0,
                           torso_twist=13.0, arm_out=-9.5, bob_phase=0.27, toe_off=24.0,
                           heel_strike=-10.0, wrist_curl=30.0, hip_roll=2.6, kick=0.02,
                           stride_bias=-0.015, arm_in=5.0, shoulder_swing=3.5, elbow_back=2.0,
                           head_level=0.62, toe_out=5.0, knee_out=0.04)


def clip_run(skel, t):
    # 0.7 s, 2 steps: flight phases, forward lean, driving arms, heel kick behind
    return locomotion_pose(skel, t, stride=0.70, lift=0.20, duty=0.38, hip_drop=0.085,
                           bob=0.034, sway=0.014, lean_spine=11.0, lean_chest=7.0,
                           arm_swing=44.0, elbow_base=72.0, elbow_amp=28.0,
                           torso_twist=21.0, arm_out=-7.0, hips_rx=4.0, bob_phase=0.44,
                           toe_off=36.0, heel_strike=-6.0, wrist_curl=52.0, arm_bias=8.0,
                           lift_pow=1.0, hip_roll=3.0, kick=0.15, stride_bias=-0.03,
                           arm_in=8.0, shoulder_swing=5.0, elbow_back=4.0, arm_lag=0.04,
                           head_level=0.78, toe_out=3.0)


def clip_sprint(skel, t):
    # 0.6 s, 2 steps: long stride, deep forward lean, hard arm pump, tall heel kick
    return locomotion_pose(skel, t, stride=0.80, lift=0.25, duty=0.34, hip_drop=0.110,
                           bob=0.042, sway=0.012, lean_spine=15.0, lean_chest=9.0,
                           arm_swing=56.0, elbow_base=78.0, elbow_amp=28.0,
                           torso_twist=25.0, arm_out=-6.0, hips_rx=6.0, bob_phase=0.42,
                           toe_off=40.0, heel_strike=-4.0, wrist_curl=56.0, arm_bias=10.0,
                           lift_pow=1.0, hip_roll=3.4, kick=0.22, stride_bias=-0.03,
                           arm_in=10.0, shoulder_swing=6.5, elbow_back=2.0, arm_lag=0.04,
                           head_level=0.85, toe_out=2.0)


def clip_crouch_idle(skel, t):
    pose = {}
    br = math.sin(TAU * t)
    pose["hips_loc"] = (0.004 * br, -0.335 + 0.006 * br, 0.015)
    pose["Hips"] = (10.0, 6.0, 0.0)
    stand_legs(skel, pose, spread=0.045, stagger=0.115, pitch=(0.0, 14.0))
    aR = ankle_rest(skel, "R")
    solve_leg_ik(skel, pose, "R", (aR[0] + 0.045, aR[1] + 0.032, aR[2] - 0.115), foot_pitch=18.0)
    pose["Spine"] = (15.0 + 0.6 * br, -2.0, 0.0)
    pose["Chest"] = (9.0 + 0.8 * br, -3.0, 0.0)
    pose["Neck"] = (-7.0, -3.0, 0.0)
    pose["Head"] = (-13.0, -4.0, 0.0)
    wpos, wrot = w_crouch(t)
    arm_hold_weapon(skel, pose, wpos, wrot, r_pole=(0.9, -1.0, -0.15), l_pole=(-0.7, -1.0, 0.15))
    return pose


def clip_crouch_walk(skel, t):
    # 1.1 s, 2 low steps: wide low stance, level head, steady rifle, body vaults at mid-stance
    pose = {}
    c = math.cos(TAU * t)
    s2 = math.sin(TAU * t)
    stride, lift, duty = 0.52, 0.085, 0.66
    bob_c = math.cos(2.0 * TAU * (t - 0.33))
    pose["hips_loc"] = (-0.022 * s2, -0.326 + 0.010 * bob_c, 0.015)
    pose["Hips"] = (12.0, 7.0 * c, 2.4 * s2)
    pose["Spine"] = (16.0 + 0.5 * bob_c, -5.0 * c, -1.4 * s2)
    pose["Chest"] = (10.0, -6.0 * c, -0.6 * s2)
    pose["Neck"] = (-7.0, 3.0 * c, 0.8 * s2)
    pose["Head"] = (-14.0 + 0.5 * bob_c, 3.0 * c + 0.8 * math.sin(TAU * t + 0.8), 0.6 * s2)
    for side, s, ph in (("L", -1, t), ("R", 1, t + 0.5)):
        a = ankle_rest(skel, side)
        dz, dy, pitch, toe = _foot_cycle(ph, stride, lift, duty, toe_off=18.0, heel_strike=-5.0,
                                         bias=-0.01, kick=0.02)
        solve_leg_ik(skel, pose, side, (a[0] + s * 0.050, a[1] + dy, a[2] + 0.015 + dz),
                     knee_hint=(s * 0.42, 0.0, 1.0), foot_pitch=pitch, foot_yaw=s * 8.0, toe=toe)
    wpos, wrot = w_crouch_walk(t)
    arm_hold_weapon(skel, pose, wpos, wrot, r_pole=(0.9, -1.0, -0.15), l_pole=(-0.7, -1.0, 0.15))
    return pose


def clip_aim(skel, t):
    # 2.0 s loop: shouldered hold on the aim anchor, slow breathing, tiny weight sway
    pose = _aim_base(skel)
    br = math.sin(TAU * t)
    pose["hips_loc"] = (0.0025 * br,
                        AIM_DROP + 0.003 * (math.sin(TAU * 2.0 * t + 0.35) - math.sin(0.35)), 0.0)
    aim_torso(skel, pose, recoil=0.0, t=t, breath=1.0)
    _aim_stance(skel, pose)
    wpos, wrot = w_aim(t)
    arm_hold_weapon(skel, pose, wpos, wrot)
    return pose


def clip_fire(skel, t):
    # 0.3 s: one crisp shot — rifle and torso kick up/back, muzzle climbs, settle to aim
    k = _recoil_k(t)
    pose = _aim_base(skel)
    _add_loc(pose, 0.0, -0.010 * k, -0.020 * k)
    _add_rot(pose, "Hips", 0.8 * k, 0.0, 1.2 * k)
    _add_rot(pose, "Spine", 0.0, -2.0 * k, 0.0)
    _add_rot(pose, "Chest", 0.0, -2.5 * k, 1.5 * k)
    _add_rot(pose, "Neck", 1.0 * k, 0.0, 0.0)
    _add_rot(pose, "Head", -1.5 * k, 0.0, 0.0)
    _add_rot(pose, "Shoulder.R", 0.0, 2.4 * k, 0.0)
    _add_rot(pose, "Shoulder.L", 0.0, -1.4 * k, 0.0)
    _aim_stance(skel, pose)
    wpos, wrot = w_fire(t)
    arm_hold_weapon(skel, pose, wpos, wrot)
    return pose


def clip_jump(skel, t):
    # 0.8 s in-place hop: load down (0-0.18), explosive launch + tucked airborne arc
    # (0.18-0.72), knee-bent landing absorb and recover to standing (0.72-1.0)
    load = pulse(t, 0.0, 0.15, 0.16, 0.32)
    air = pulse(t, 0.21, 0.37, 0.55, 0.71)
    land = pulse(t, 0.70, 0.80, 0.82, 1.0)
    pose = {}
    pose["hips_loc"] = (0.0, -0.030 - 0.150 * load - 0.130 * land + 0.212 * air, 0.0)
    pose["Hips"] = (17.0 * load + 4.0 * air + 15.0 * land, 0.0, 0.0)
    pose["Spine"] = (13.0 * load + 2.0 * air - 4.0 * air * air + 11.0 * land, 0.0, 0.0)
    pose["Chest"] = (6.0 * load + 3.0 * land, 0.0, 0.0)
    pose["Neck"] = (-5.0 * load - 2.0 * air - 4.0 * land, 0.0, 0.0)
    pose["Head"] = (-15.0 * load - 6.0 * air - 12.0 * land, 0.0, 0.0)
    for side, s in (("L", -1), ("R", 1)):
        a = ankle_rest(skel, side)
        lift = 0.212 * air + (0.165 if side == "L" else 0.075) * air
        tuck = (0.115 if side == "L" else -0.045) * air
        pitch = 32.0 * air + 4.0 * load + 3.0 * land
        solve_leg_ik(skel, pose, side, (a[0] + s * 0.028, a[1] + lift, a[2] + tuck),
                     knee_hint=(s * (0.22 + 0.14 * load + 0.10 * land), 0.0, 1.0),
                     foot_pitch=pitch, foot_yaw=s * 7.0)
        # arms: swing back and down on the load, drive up and forward in the air
        # (lead arm higher), come forward-down to balance the landing, settle
        if side == "L":
            fwd = -26.0 * load + 68.0 * air + 34.0 * land
            elbow = 14.0 + 34.0 * load + 52.0 * air + 30.0 * land
            out = -5.0 + 12.0 * air + 4.0 * land
            twist = 6.0 * air
        else:
            fwd = -20.0 * load + 44.0 * air + 22.0 * land
            elbow = 14.0 + 28.0 * load + 62.0 * air + 24.0 * land
            out = -6.0 + 8.0 * air + 3.0 * land
            twist = 5.0 * air
        pose["UpperArm." + side] = (-(fwd) + 2.0, -s * twist, s * out)
        pose["LowerArm." + side] = (-elbow, 0.0, 0.0)
        pose["Hand." + side] = (-6.0 - 6.0 * air, 0.0, 0.0)
        pose["Fingers." + side] = rot_z(-s * (34.0 + 10.0 * air - 6.0 * land))
    return pose


def clip_fall(skel, t):
    # 1.0 s loop: airborne, torso pitched slightly forward, lead knee tucked high,
    # trailing leg bent and wider; limbs drift and pedal gently in the air stream
    # while the head keeps looking down at the landing spot.
    pose = {}
    s1 = math.sin(TAU * t)
    c1 = math.cos(TAU * t)
    s2 = math.sin(TAU * t + 1.35)
    c2 = math.cos(TAU * t + 1.35)
    pose["hips_loc"] = (0.012 * s1, 0.215 + 0.016 * s2, 0.012 * c2)
    pose["Hips"] = (-4.0 + 2.5 * s1, 3.0 * s2, 2.2 * c1)
    pose["Spine"] = (8.0 + 1.8 * s2, -2.5 * s1, -1.0 * c1)
    pose["Chest"] = (5.0 + 1.2 * s1, -2.0 * s2, 0.6 * c2)
    pose["Neck"] = (-4.0 - 1.0 * s2, 1.5 * s1, 0.0)
    pose["Head"] = (-9.0 + 2.0 * s2, 3.5 * s1, 1.5 * c1)
    pose["Shoulder.R"] = (0.0, 0.0, 2.5 + 1.5 * s1)
    pose["Shoulder.L"] = (0.0, 0.0, -2.5 + 1.5 * s2)
    # legs: left knee driven up and forward, right leg lower, wider and slightly back
    aL, aR = ankle_rest(skel, "L"), ankle_rest(skel, "R")
    solve_leg_ik(skel, pose, "L",
                 (aL[0] - 0.045 - 0.012 * s1, aL[1] + 0.330 + 0.028 * s2, aL[2] - 0.160 - 0.040 * c1),
                 knee_hint=(-0.40, 0.15, 1.0), foot_pitch=36.0 + 8.0 * s2, foot_yaw=-8.0)
    solve_leg_ik(skel, pose, "R",
                 (aR[0] + 0.085 + 0.015 * s1, aR[1] + 0.305 - 0.028 * s2, aR[2] - 0.030 + 0.048 * s2),
                 knee_hint=(0.52, 0.15, 1.0), foot_pitch=30.0 - 6.0 * s1, foot_yaw=10.0)
    # arms: left arm high and wide, right arm lower with more elbow bend, palms open
    Lt = (-0.445 - 0.032 * s1, 1.805 + 0.034 * s2, 0.105 + 0.046 * c1)
    Rt = (0.455 + 0.030 * s1, 1.545 - 0.038 * s2, 0.170 + 0.044 * s2)
    solve_arm_ik(skel, pose, "L", Lt, pole=(-1.0, -0.45, -0.25), fingers_curl=24.0 + 4.0 * s1)
    solve_arm_ik(skel, pose, "R", Rt, pole=(1.0, -0.80, -0.35), fingers_curl=28.0 - 4.0 * s2)
    pose["Hand.L"] = euler_mat((-8.0 + 8.0 * s1, 10.0 * s1, -14.0 + 6.0 * c1))
    pose["Hand.R"] = euler_mat((-12.0 + 6.0 * s2, -8.0 * s2, 10.0 - 5.0 * s2))
    return pose


def clip_hit_reaction(skel, t):
    # 0.5 s: sharp flinch — body twists back-left and drops, rifle jolts up into the
    # shoulder and climbs, then everything recovers into the aim anchor
    k = _hit_k(t)
    pose = _aim_base(skel)
    _add_loc(pose, 0.035 * k, -0.030 * k, -0.055 * k)
    _add_rot(pose, "Hips", -5.0 * k, -7.0 * k, 4.0 * k)
    _add_rot(pose, "Spine", -9.0 * k, 9.0 * k, -5.0 * k)
    _add_rot(pose, "Chest", -8.0 * k, 7.0 * k, -4.0 * k)
    _add_rot(pose, "Neck", 6.0 * k, -5.0 * k, 3.0 * k)
    _add_rot(pose, "Head", 12.0 * k, -9.0 * k, 6.0 * k)
    _add_rot(pose, "Shoulder.R", 0.0, 4.0 * k, 3.0 * k)
    _add_rot(pose, "Shoulder.L", 0.0, 3.0 * k, -2.0 * k)
    _aim_stance(skel, pose)
    wpos, wrot = w_hit(t)
    arm_hold_weapon(skel, pose, wpos, wrot)
    return pose


def clip_death(skel, t):
    # 1.5 s one-shot: the hit snaps the chest back and flings the arms open; the knees
    # buckle and the body drops backwards onto the floor, the chest and head bounce
    # once, the left leg slides out straight while the right foot stays planted with
    # the knee up, and the arms come to rest spread out on the floor
    stag = pulse(t, 0.0, 0.08, 0.14, 0.44)                 # impact recoil
    drop = smoothstep(0.14, 0.66, t)                       # pelvis falls to the floor
    fall = smoothstep(0.20, 0.68, t)                       # torso tips back flat
    hit = pulse(t, 0.62, 0.72, 0.75, 0.90)                 # chest / head bounce on landing
    settle = smoothstep(0.72, 1.0, t)                      # limbs relax
    slide = smoothstep(0.60, 0.94, t)                      # left leg slides out straight
    pose = {}
    pose["hips_loc"] = (0.030 * fall, -0.025 - 0.020 * stag - 0.795 * drop + 0.012 * hit,
                        -0.030 * stag - 0.285 * fall)
    pose["Hips"] = (-7.0 * stag - 88.0 * fall + 2.0 * hit, 5.0 * stag - 5.0 * fall,
                    4.0 * stag + 5.0 * fall)
    pose["Spine"] = (-10.0 * stag - 2.0 * fall + 5.0 * hit, 0.0, -2.0 * stag)
    pose["Chest"] = (-7.0 * stag + 3.0 * hit, 0.0, 0.0)
    pose["Neck"] = (9.0 * stag + 2.0 * fall + 4.0 * hit - 1.0 * settle, 6.0 * fall + 10.0 * settle, 0.0)
    pose["Head"] = (15.0 * stag - 3.0 * fall + 7.0 * hit - 2.0 * settle,
                    10.0 * fall + 16.0 * settle, 5.0 * fall)
    # legs: both buckle under the falling pelvis; the left foot then slides out along
    # the floor to a straight leg, the right foot stays planted with the knee up
    aL, aR = ankle_rest(skel, "L"), ankle_rest(skel, "R")
    solve_leg_ik(skel, pose, "L",
                 (aL[0] - 0.012 - 0.005 * slide, aL[1] - 0.030 * slide, aL[2] + 0.010 + 0.490 * slide),
                 knee_hint=(-0.20 - 0.25 * fall, 0.55 * fall, 1.0 - 0.55 * fall),
                 foot_pitch=6.0 * drop * (1.0 - slide) - 58.0 * slide, foot_yaw=-6.0 - 22.0 * slide,
                 foot_roll=-16.0 * slide)
    solve_leg_ik(skel, pose, "R",
                 (aR[0] + 0.050 + 0.010 * fall, aR[1], aR[2] + 0.020),
                 knee_hint=(0.26, 0.95 * fall, 1.0 - 0.55 * fall),
                 foot_pitch=0.0, foot_yaw=12.0 + 12.0 * fall)
    # arms: fling forward and open on the hit, then spread flat as the body lands
    for side, s in (("L", -1), ("R", 1)):
        if side == "L":
            swing = -34.0 * stag + 4.0 * hit
            out = -10.5 + 18.0 * stag + 71.5 * fall
            elbow = 16.0 + 20.0 * stag + 4.0 * fall
            twist = -10.0 * stag - 45.0 * fall
        else:
            swing = -30.0 * stag + 4.0 * hit
            out = -11.0 + 16.0 * stag + 34.0 * fall - 6.0 * hit
            elbow = 14.0 + 26.0 * stag + 2.0 * fall + 1.0 * settle
            twist = -8.0 * stag - 150.0 * fall
        pose["UpperArm." + side] = (-swing + 2.0, twist, s * out)
        pose["LowerArm." + side] = (-elbow, 0.0, 0.0)
        pose["Hand." + side] = (-5.0 * fall + 6.0 * hit, s * 6.0 * fall, 0.0)
        pose["Fingers." + side] = rot_z(-s * (31.0 - 9.0 * fall))
    return pose


def clip_victory(skel, t):
    # 2.0 s loop: rifle thrust high in the right hand and pumped twice, chest out,
    # chin up, left fist planted on the hip; the whole body bounces with each pump
    pump = 0.5 - 0.5 * math.cos(TAU * t * 2.0)
    br = math.sin(TAU * t)
    pose = {}
    pose["hips_loc"] = (0.022 * br, -0.044 + 0.022 * pump - 0.004 * abs(br), 0.0)
    pose["Hips"] = (-2.0 + 1.5 * pump, -4.0 + 2.0 * br, 3.0 * br + 1.5 * pump)
    pose["Spine"] = (-3.0 + 2.5 * pump, 5.0 - 1.5 * br, -1.5 * br)
    pose["Chest"] = (-3.5 + 3.5 * pump, 5.0 - 1.0 * br, -1.0 * br)
    pose["Neck"] = (-1.0 - 1.5 * pump, 3.0, 0.0)
    pose["Head"] = (-5.0 - 2.0 * pump, 6.0 + 1.5 * br, 2.0 * br)
    pose["Shoulder.R"] = (0.0, 0.0, 3.0 + 7.0 * pump)
    pose["Shoulder.L"] = (0.0, 0.0, -1.0 * br)
    stand_legs(skel, pose, spread=0.060, stagger=0.050, yaw=(-6.0, 12.0), knee_out=0.04)
    wpos, wrot = w_victory(t)
    arm_hold_weapon(skel, pose, wpos, wrot, right=True, left=False,
                    r_pole=(0.85, -0.35, -0.85), r_curl=60.0)
    # left fist on the hip, elbow flared out; tiny bounce follows the body
    solve_arm_ik(skel, pose, "L", (-0.228 + 0.020 * br, 0.972 + 0.022 * pump, 0.040),
                 pole=(-1.0, -0.20, -0.45), fingers_curl=54.0)
    pose["Hand.L"] = euler_mat((-18.0, -8.0, 26.0))
    return pose


def clip_defeat(skel, t):
    # 1.5 s one-shot: hands come up to rest on the hips, shoulders and chest sag, the
    # head drops and gives a slow disbelieving shake, knees soften and the weight
    # settles onto the right leg with a heavy exhale in the middle
    sl = smoothstep(0.0, 0.30, t)                     # hands settle on the hips
    sag = smoothstep(0.10, 0.42, t)                   # shoulders and chest sink a beat later
    sigh = pulse(t, 0.40, 0.60, 0.68, 0.96)           # exhale: chest drops, head dips
    shake = math.sin(TAU * 1.45 * (t - 0.30)) * pulse(t, 0.33, 0.45, 0.70, 0.90)
    br = math.sin(TAU * t * 1.2)
    pose = {}
    pose["hips_loc"] = (0.020 * sl + 0.004 * sl * br, -0.022 - 0.030 * sl - 0.008 * sag - 0.006 * sigh, 0.012 * sl)
    pose["Hips"] = (3.0 * sl + 1.5 * sigh, -4.0 * sl, -3.5 * sl)
    pose["Spine"] = (8.0 * sl + 2.0 * sigh + 0.5 * br, 3.0 * sl, 2.0 * sl)
    pose["Chest"] = (8.0 * sag + 2.5 * sigh + 0.8 * br, 3.0 * sag, 1.5 * sl)
    pose["Neck"] = (7.0 * sl + 3.0 * sigh, -5.0 * shake, -1.0 * sl)
    pose["Head"] = (15.0 * sl + 5.0 * sigh, 16.0 * shake, 3.0 * sl)
    pose["Shoulder.R"] = (0.0, -5.0 * sag, -6.0 * sag - 2.0 * sigh)
    pose["Shoulder.L"] = (0.0, 5.0 * sag, 6.0 * sag + 2.0 * sigh)
    stand_legs(skel, pose, spread=0.055, stagger=0.025, yaw=(-6.0, 11.0), knee_out=0.06)
    # arms: from hanging by the sides up onto the hip crests, elbows flared out
    for side, s in (("R", 1), ("L", -1)):
        p_side = (s * 0.255, 0.905, 0.030)
        p_hip = (s * 0.228 + 0.020 * sl, 1.010 - 0.050 * sl, 0.048)
        tgt = vlerp(p_side, p_hip, sl)
        R_side = euler_mat((-4.0, 0.0, -s * 8.0))
        R_hip = euler_mat((-38.0, s * 6.0, -s * 4.0))
        hand_w = slerp_m3(R_side, R_hip, sl)
        solve_arm_ik(skel, pose, side, tgt, pole=(s * 1.0, -0.25, -0.55), hand_world=hand_w,
                     fingers_curl=30.0 + 22.0 * sl)
    return pose


def clip_reload(skel, t):
    # 2.0 s: rifle cants inward and dips; the right hand drops from the grip to the belt
    # pouch, comes up with a fresh magazine into the mag well, seats it with a tap and
    # returns to the grip; torso bends and the head tracks the magazine.
    tilt, bend, seat = _reload_beats(t)
    pose = _aim_base(skel)
    _add_loc(pose, 0.010 * bend, -0.012 * tilt - 0.010 * bend, -0.008 * tilt)
    _add_rot(pose, "Hips", 1.5 * tilt, -2.0 * bend, 1.0 * tilt)
    _add_rot(pose, "Spine", 5.0 * bend - 1.5 * tilt, -3.0 * bend, -1.5 * tilt)
    _add_rot(pose, "Chest", 3.5 * bend - 2.0 * tilt, -4.0 * bend, 2.0 * tilt)
    _add_rot(pose, "Neck", 6.0 * bend, 5.0 * bend, 0.0)
    _add_rot(pose, "Head", 11.0 * bend + 2.0 * tilt, 8.0 * bend, 0.0)
    _aim_stance(skel, pose)
    wpos, wrot = w_reload(t)
    arm_hold_weapon(skel, pose, wpos, wrot, right=False, left=True, l_curl=46.0)

    def grip_at(tk):
        wp, wr = w_reload(tk)
        Rm = euler_mat(wr)
        w, _ = grip_wrist(wp, Rm)
        return w, Rm

    def mag_at(tk, local_off=(0.0, 0.0, 0.0)):
        wp, wr = w_reload(tk)
        Rm = euler_mat(wr)
        off = (MAG_GRIP_LOCAL[0] + local_off[0], MAG_GRIP_LOCAL[1] + local_off[1],
               MAG_GRIP_LOCAL[2] + local_off[2])
        return v_add(wp, m3_vec(Rm, off)), m3_mul(Rm, euler_mat((-82.0, 6.0, 14.0)))

    def belt_at(dx=0.0, dy=0.0, dz=0.0):
        return ((0.158 + dx, 0.948 + dy, 0.135 + 0.014 * bend + dz), euler_mat((-16.0, 24.0, -16.0)))

    g0, r0 = grip_at(0.0)
    g1, r1 = grip_at(0.09)
    b1, br1 = belt_at()
    b2, br2 = belt_at(dy=-0.008)
    b3, br3 = belt_at(dy=-0.022, dz=-0.012)
    m0, mr0 = mag_at(0.50, (0.004, -0.035, -0.012))
    m1, mr1 = mag_at(0.56)
    m2, mr2 = mag_at(0.595, (0.0, 0.020, 0.0))
    m3, mr3 = mag_at(0.64)
    g2, r2 = grip_at(0.80)
    g3, r3 = grip_at(1.0)
    keys = [
        (0.00, g0, r0, 58.0), (0.09, g1, r1, 52.0),
        (0.24, b1, br1, 18.0), (0.29, b2, br2, 40.0), (0.35, b3, br3, 54.0),
        (0.50, m0, mr0, 38.0), (0.56, m1, mr1, 52.0), (0.595, m2, mr2, 54.0),
        (0.64, m3, mr3, 54.0), (0.80, g2, r2, 56.0), (1.00, g3, r3, 58.0),
    ]
    wr, Rm_w, curl = _key_mix(keys, t)
    solve_arm_ik(skel, pose, "R", wr, pole=R_ELBOW_POLE, hand_world=Rm_w, fingers_curl=curl)
    return pose


def clip_bandage(skel, t):
    # 2.0 s one-shot: knees soften and the torso curls over; the right forearm is
    # presented across the upper abdomen palm up while the left hand circles it three
    # times with a bandage roll, then both arms ease back down to the sides
    g = pulse(t, 0.08, 0.26, 0.76, 0.94)              # gesture in / hold / out
    c = smoothstep(0.0, 0.24, t) * (1.0 - smoothstep(0.80, 1.0, t))   # crouch + curl
    ang = TAU * 3.0 * smoothstep(0.14, 0.88, t)       # three wrapping strokes
    ca, sa = math.cos(ang), math.sin(ang)
    pose = {}
    pose["hips_loc"] = (-0.006 * c, -0.022 - 0.030 * c - 0.012 * g, 0.010 * c)
    pose["Hips"] = (7.0 * c, -4.0 * c, -1.5 * c)
    pose["Spine"] = (11.0 * c + 0.8 * g * sa, -4.0 * c, 2.0 * c)
    pose["Chest"] = (9.0 * c + 0.6 * g * ca, -5.0 * c, 2.0 * c + 1.2 * g * sa)
    pose["Neck"] = (8.0 * c, -3.0 * c, 0.0)
    pose["Head"] = (19.0 * c + 1.5 * g * sa, -5.0 * c + 1.5 * g * ca, 2.0 * c)
    pose["Shoulder.R"] = (0.0, -3.0 * c, 0.0)
    pose["Shoulder.L"] = (0.0, 3.0 * c - 2.0 * g * sa, 0.0)
    stand_legs(skel, pose, spread=0.050, stagger=0.030, yaw=(-6.0, 10.0), knee_out=0.06)
    # right arm: hanging -> presented across the upper abdomen, palm up, fingers left
    u = g
    R_side, R_ctl, R_end = (0.262, 0.915, 0.030), (0.235, 1.020, 0.305), (-0.040, 1.165, 0.305)
    R_t = _bez2(R_side, R_ctl, R_end, u)
    R_hw = slerp_m3(euler_mat((-4.0, 0.0, -8.0)), euler_mat((-8.0, 24.0, -90.0)), u)
    solve_arm_ik(skel, pose, "R", R_t, pole=(0.95, -0.85, -0.30), hand_world=R_hw,
                 fingers_curl=18.0 + 6.0 * u)
    # left hand orbits the right forearm around its midpoint, hand pointing at the wrap
    worlds, _ = rig.fk_world(skel, pose)
    elbow_r = joint_world_head(skel, worlds, skel["index"]["LowerArm.R"])
    wrist_r = joint_world_head(skel, worlds, skel["index"]["Hand.R"])
    axis = vnorm(v_sub(wrist_r, elbow_r))
    mid = vlerp(elbow_r, wrist_r, 0.44)
    e2 = vnorm(v_sub((0.0, 1.0, 0.0), v_mul(axis, v_dot((0.0, 1.0, 0.0), axis))))
    e1 = vcross(axis, e2)
    off = v_add(v_mul(e2, ca), v_mul(e1, sa))
    L_orbit = v_add(mid, v_mul(off, 0.062))
    R_orb = rot_axis(axis, math.degrees(ang))
    L_side, L_ctl = (-0.262, 0.915, 0.030), (-0.250, 1.030, 0.275)
    L_t = _bez2(L_side, L_ctl, L_orbit, u)
    L_hw = slerp_m3(euler_mat((-4.0, 0.0, 8.0)), R_orb, u)
    solve_arm_ik(skel, pose, "L", L_t, pole=(-0.95, -0.80, -0.15), hand_world=L_hw,
                 fingers_curl=30.0 + 20.0 * u)
    return pose


def clip_weapon_switch(skel, t):
    # 0.8 s: rifle dips to the right hip muzzle-down while the left hand lets go and
    # checks the left hip, then both snap back up to the aim anchor with a small overshoot
    dip, reach, lift = _switch_beats(t)
    pose = _aim_base(skel)
    _add_loc(pose, 0.006 * dip - 0.010 * reach, -0.030 * dip - 0.010 * reach + 0.008 * lift,
             -0.006 * reach)
    _add_rot(pose, "Hips", 1.5 * dip, -1.5 * reach, 1.0 * reach)
    _add_rot(pose, "Spine", 5.0 * dip - 1.5 * lift, -3.5 * reach, -1.5 * reach)
    _add_rot(pose, "Chest", 3.5 * dip - 1.0 * lift, -4.5 * reach, -1.5 * reach)
    _add_rot(pose, "Neck", 1.5 * dip, 4.0 * reach, 0.0)
    _add_rot(pose, "Head", 5.0 * dip - 1.5 * lift, 6.0 * reach, 1.5 * reach)
    _aim_stance(skel, pose)
    wpos, wrot = w_switch(t)
    arm_hold_weapon(skel, pose, wpos, wrot,
                    l_blend=(reach, (-0.215, 0.985, 0.105), euler_mat((-15.0, -26.0, 16.0)), 40.0))
    return pose


def clip_inspect(skel, t):
    # 1.6 s: lift and roll the rifle to examine both sides, head and shoulders follow
    # the weapon, then it is brought back down to the aim anchor
    k = pulse(t, 0.03, 0.22, 0.78, 0.98)
    sw = math.sin(TAU * t)
    tilt = 0.5 - 0.5 * math.cos(TAU * t)
    pose = _aim_base(skel)
    _add_loc(pose, 0.0, -0.010 * k, -0.004 * k)
    _add_rot(pose, "Hips", 0.5 * k, 0.0, 0.0)
    _add_rot(pose, "Spine", 1.5 * k, -2.0 * sw * k, 0.0)
    _add_rot(pose, "Chest", 2.5 * tilt * k, -4.0 * sw * k, 1.5 * tilt * k)
    _add_rot(pose, "Neck", 2.0 * k, 2.0 * sw * k, 0.0)
    _add_rot(pose, "Head", 5.0 * k + 2.0 * sw * k, 5.0 * sw * k, 2.0 * tilt * k)
    _aim_stance(skel, pose)
    wpos, wrot = w_inspect(t)
    arm_hold_weapon(skel, pose, wpos, wrot)
    return pose


# ---------------------------------------------------------------------------
# Clip registry: (name, loop, duration_seconds, frames, function)
# ---------------------------------------------------------------------------
CLIPS = [
    ("Idle", True, 2.0, 60, clip_idle),
    ("Walk", True, 1.0, 30, clip_walk),
    ("Run", True, 0.7, 21, clip_run),
    ("Sprint", True, 0.6, 18, clip_sprint),
    ("Jump", False, 0.8, 24, clip_jump),
    ("Fall", True, 1.0, 30, clip_fall),
    ("CrouchIdle", True, 2.0, 60, clip_crouch_idle),
    ("CrouchWalk", True, 1.1, 33, clip_crouch_walk),
    ("Aim", True, 2.0, 60, clip_aim),
    ("Fire", False, 0.3, 9, clip_fire),
    ("Reload", False, 2.0, 60, clip_reload),
    ("WeaponSwitch", False, 0.8, 24, clip_weapon_switch),
    ("Inspect", False, 1.6, 48, clip_inspect),
    ("HitReaction", False, 0.5, 15, clip_hit_reaction),
    ("Death", False, 1.5, 45, clip_death),
    ("Victory", True, 2.0, 60, clip_victory),
    ("Defeat", False, 1.5, 45, clip_defeat),
    ("Bandage", False, 2.0, 60, clip_bandage),
]
CLIP_BY_NAME = {c[0]: c for c in CLIPS}


def sample_clip(skel, clip_name, frame):
    """Return the pose dict for a clip frame index (0..frames)."""
    name, loop, dur, frames, fn = CLIP_BY_NAME[clip_name]
    t = (frame % frames) / float(frames) if loop else min(1.0, frame / float(frames))
    pose = fn(skel, t)
    return pose


def pose_local_mats(skel, pose):
    """Full local rotation matrices for every bone (unspecified -> identity)."""
    out = []
    for bn in skel["bones"]:
        nm = bn["name"]
        if nm == "Root":
            out.append(rig.rot_value(pose.get("root_rot", I3)))
        else:
            out.append(rig.rot_value(pose.get(nm, I3)))
    return out


if __name__ == "__main__":
    import time
    t0 = time.time()
    for st in ({"name": "Viper", "bulk": 1.0},):
        pass
    import agents
    sk = rig.build_skeleton(agents.AGENTS[0])
    for cname, loop, dur, frames, fn in CLIPS:
        for f in (0, frames // 2, frames):
            pose = sample_clip(sk, cname, f)
            worlds, _ = rig.fk_world(sk, pose)
        print(f"{cname:13s} loop={int(loop)} dur={dur}s frames={frames} ok")
    print("elapsed", round(time.time() - t0, 2))
