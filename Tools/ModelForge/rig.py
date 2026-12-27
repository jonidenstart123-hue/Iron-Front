"""
IronFront ModelForge rigging core (pure Python, no third-party packages).

- 24-bone humanoid skeleton fitted to each agent's proportions (bulk factor).
- Automatic skin weights from vertex position + builder part marks (sections/marks
  recorded by agents.py), up to 4 influences per vertex.
- FK / linear-blend skinning for previews (pose -> deformed vertex positions).
- Rigged GLB (glTF 2.0 binary) export with skin + baked animation clips.

Conventions: Y up, +Z forward, +X right; bind pose = the generated A-pose.
Bone naming: Root, Hips, Spine, Chest, Neck, Head, Shoulder.L/R, UpperArm.L/R,
LowerArm.L/R, Hand.L/R, Fingers.L/R, UpperLeg.L/R, LowerLeg.L/R, Foot.L/R, Toe.L/R.
"""
import math
import struct
import json

import mesh as mesh_mod
from agents import AGENTS, build_agent

FINGER_BLEND_HI = 0.829   # above this hand y (world) -> Hand bone only
FINGER_BLEND_LO = 0.800   # below this hand y (world) -> Fingers bone

# ---------------------------------------------------------------------------
# math: 3x3 matrices, quaternions, helpers
# ---------------------------------------------------------------------------
I3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_len(a):
    return math.sqrt(v_dot(a, a))


def m3_mul(a, b):
    return tuple(
        tuple(a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j] for j in range(3))
        for i in range(3)
    )


def m3_vec(a, v):
    return (a[0][0] * v[0] + a[0][1] * v[1] + a[0][2] * v[2],
            a[1][0] * v[0] + a[1][1] * v[1] + a[1][2] * v[2],
            a[2][0] * v[0] + a[2][1] * v[1] + a[2][2] * v[2])


def m3_transpose(a):
    return tuple(tuple(a[j][i] for j in range(3)) for i in range(3))


def rot_x(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def rot_y(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def rot_z(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def euler_mat(rot):
    """Intrinsic XYZ euler (degrees): R = Rz * Ry * Rx."""
    if rot is None:
        return I3
    rx, ry, rz = rot
    m = I3
    if rx:
        m = m3_mul(rot_x(rx), m)
    if ry:
        m = m3_mul(rot_y(ry), m)
    if rz:
        m = m3_mul(rot_z(rz), m)
    return m


def m3_to_quat(m):
    """Return (x, y, z, w) unit quaternion for rotation matrix m."""
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (m[2][1] - m[1][2]) / s
        y = (m[0][2] - m[2][0]) / s
        z = (m[1][0] - m[0][1]) / s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2.0
        w = (m[2][1] - m[1][2]) / s
        x = 0.25 * s
        y = (m[0][1] + m[1][0]) / s
        z = (m[0][2] + m[2][0]) / s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2.0
        w = (m[0][2] - m[2][0]) / s
        x = (m[0][1] + m[1][0]) / s
        y = 0.25 * s
        z = (m[1][2] + m[2][1]) / s
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2.0
        w = (m[1][0] - m[0][1]) / s
        x = (m[0][2] + m[2][0]) / s
        y = (m[1][2] + m[2][1]) / s
        z = 0.25 * s
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    return (x / n, y / n, z / n, w / n)


def quat_to_m3(q):
    x, y, z, w = q
    return (
        (1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
        (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
        (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)),
    )


def quat_normalize(q, prev=None):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    q = (x / n, y / n, z / n, w / n)
    if prev is not None and (q[0] * prev[0] + q[1] * prev[1] + q[2] * prev[2] + q[3] * prev[3]) < 0.0:
        q = (-q[0], -q[1], -q[2], -q[3])
    return q


def seg_dist(p, a, b):
    ab = v_sub(b, a)
    denom = v_dot(ab, ab)
    if denom < 1e-12:
        return v_len(v_sub(p, a))
    t = clamp(v_dot(v_sub(p, a), ab) / denom)
    q = v_add(a, v_mul(ab, t))
    return v_len(v_sub(p, q))


# ---------------------------------------------------------------------------
# Skeleton
# ---------------------------------------------------------------------------
def build_skeleton(style):
    """Create the humanoid skeleton fitted to an agent style dict."""
    b = style["bulk"]

    def arm_pts(s):
        shoulder = (s * 0.205 * b, 1.445, 0.0)
        elbow = (s * 0.292 * b, 1.165, 0.018)
        wrist = (s * 0.335 * b, 0.905, 0.055)
        inward = -s
        hand_tail = (wrist[0] + inward * 0.004, wrist[1] - 0.092, wrist[2] + 0.012)
        fingers_tail = (wrist[0] + inward * 0.026, wrist[1] - 0.168, wrist[2] + 0.014)
        return shoulder, elbow, wrist, hand_tail, fingers_tail

    def leg_pts(s):
        hip = (s * 0.095 * b, 0.930, 0.0)
        knee = (s * 0.105 * b, 0.530, 0.012)
        ankle = (s * 0.110 * b, 0.120, 0.006)
        ball = (s * 0.110 * b, 0.032, 0.105)
        toe = (s * 0.110 * b, 0.030, 0.212)
        return hip, knee, ankle, ball, toe

    bones = []

    def add(name, parent, head, tail, deform=True):
        bones.append({"name": name, "parent": parent, "head": tuple(head), "tail": tuple(tail), "deform": deform})

    add("Root", None, (0.0, 0.0, 0.0), (0.0, 0.10, 0.0), deform=False)
    add("Hips", "Root", (0.0, 0.930, 0.0), (0.0, 1.050, 0.006))
    add("Spine", "Hips", (0.0, 1.050, 0.006), (0.0, 1.210, 0.010))
    add("Chest", "Spine", (0.0, 1.210, 0.010), (0.0, 1.470, 0.002))
    add("Neck", "Chest", (0.0, 1.470, 0.002), (0.0, 1.595, 0.006))
    add("Head", "Neck", (0.0, 1.595, 0.006), (0.0, 1.870, 0.010))
    for side, s in (("L", -1), ("R", 1)):
        sh, el, wr, ht, ft = arm_pts(s)
        add("Shoulder." + side, "Chest", (s * 0.055 * b, 1.448, 0.0), (s * 0.185 * b, 1.445, 0.0), deform=False)
        add("UpperArm." + side, "Shoulder." + side, sh, el)
        add("LowerArm." + side, "UpperArm." + side, el, wr)
        add("Hand." + side, "LowerArm." + side, wr, ht)
        add("Fingers." + side, "Hand." + side, ht, ft)
    for side, s in (("L", -1), ("R", 1)):
        hip, knee, ankle, ball, toe = leg_pts(s)
        add("UpperLeg." + side, "Hips", hip, knee)
        add("LowerLeg." + side, "UpperLeg." + side, knee, ankle)
        add("Foot." + side, "LowerLeg." + side, ankle, ball)
        add("Toe." + side, "Foot." + side, ball, toe)
    by_name = {bn["name"]: bn for bn in bones}
    index = {bn["name"]: i for i, bn in enumerate(bones)}
    skel = {"b": b, "bones": bones, "by_name": by_name, "index": index,
            "wrist_y": {side: arm_pts(s)[2][1] for side, s in (("L", -1), ("R", 1))}}
    return skel


# ---------------------------------------------------------------------------
# Skin weights
# ---------------------------------------------------------------------------
def _norm_weights(d, max_infl=4, min_w=0.012):
    items = [(k, v) for k, v in d.items() if v > 1e-6]
    items.sort(key=lambda kv: -kv[1])
    items = items[:max_infl]
    s = sum(v for _, v in items)
    if s <= 0:
        return [("Hips", 1.0)]
    items = [(k, v / s) for k, v in items]
    items = [(k, v) for k, v in items if v >= min_w]
    s = sum(v for _, v in items)
    return [(k, v / s) for k, v in items]


def _chain(p, skel, names, power=3.0, eps=0.02):
    ws = {}
    for nm in names:
        bn = skel["by_name"][nm]
        d = seg_dist(p, bn["head"], bn["tail"])
        ws[nm] = 1.0 / ((d + eps) ** power)
    return ws


def _torso_blend(y):
    """Rigid-ish vertical blend along Hips/Spine/Chest for torso gear."""
    if y >= 1.27:
        return {"Chest": 1.0}
    if y >= 1.13:
        t = smoothstep(1.13, 1.27, y)
        return {"Spine": 1.0 - t, "Chest": t}
    if y >= 1.04:
        return {"Spine": 1.0}
    t = smoothstep(0.97, 1.04, y)
    return {"Hips": 1.0 - t, "Spine": t}


def _side_gate(x, half=0.012):
    """Soft left/right gating: R for +X, L for -X."""
    gR = smoothstep(-half, half, x)
    return {"L": 1.0 - gR, "R": gR}


def compute_weights(mb, skel):
    """Return list of [(joint_name, weight), ...] per vertex (<=4 influences, sums to 1)."""
    b = skel["b"]
    marks = mb.marks
    out = [None] * len(mb.verts)

    def assign_range(rng, fn):
        if not rng:
            return
        v0, v1 = rng
        for vi in range(v0, v1):
            p = mb.verts[vi]
            d = fn(vi, p)
            out[vi] = _norm_weights(d)

    # --- legs (everything except pelvis ellipsoid) ---
    legs0, legs1 = mb.sections["legs"]
    pel0, pel1 = marks["pelvis"]
    wrists = skel["wrist_y"]

    def legs_fn(vi, p):
        if pel0 <= vi < pel1:
            return {"Hips": 1.0}
        gate = _side_gate(p[0], 0.010)
        d = {"Hips": 1.6}
        for side in ("L", "R"):
            g = gate[side]
            if g <= 0.001:
                continue
            for nm in ("UpperLeg." + side, "LowerLeg." + side, "Foot." + side, "Toe." + side):
                bn = skel["by_name"][nm]
                dist = seg_dist(p, bn["head"], bn["tail"])
                # scale weight by side gate (not distance) to keep influence local
                d[nm] = g / ((dist + 0.02) ** 3.0)
        return d

    assign_range((legs0, legs1), legs_fn)

    # --- torso ---
    def torso_fn(vi, p):
        return _chain(p, skel, ("Hips", "Spine", "Chest"), power=3.0, eps=0.02)

    assign_range(mb.sections["torso"], torso_fn)

    # --- arms ---
    def arm_fn(side):
        def fn(vi, p):
            names = ("Chest", "UpperArm." + side, "LowerArm." + side, "Hand." + side)
            d = _chain(p, skel, names, power=3.2, eps=0.018)
            # hand / fingers split for the lower hand region
            wy = wrists[side]
            wf = smoothstep(FINGER_BLEND_HI, FINGER_BLEND_LO, p[1])
            if wf > 0.0 and "Hand." + side in d:
                wh = d["Hand." + side]
                # only split the portion already assigned to the hand bone
                d["Hand." + side] = wh * (1.0 - wf)
                d["Fingers." + side] = wh * wf
            return d
        return fn

    assign_range(marks.get("arm_L"), arm_fn("L"))
    assign_range(marks.get("arm_R"), arm_fn("R"))

    # --- belt & attachments ---
    assign_range(marks.get("belt_band"), lambda vi, p: {"Hips": 1.0})
    assign_range(marks.get("holster"), lambda vi, p: {"UpperLeg.R": 1.0})
    assign_range(marks.get("knife"), lambda vi, p: {"UpperLeg.L": 1.0})
    assign_range(marks.get("grenade"), lambda vi, p: {"Hips": 1.0})

    # --- vest (rigid-ish torso gear) ---
    assign_range(mb.sections["vest"], lambda vi, p: dict(_torso_blend(p[1])))

    # --- back gear ---
    assign_range(marks.get("binocular"), lambda vi, p: dict(_torso_blend(p[1])))

    def pack_fn(vi, p):
        # backpack, straps, bedroll: rigid on chest
        return {"Chest": 1.0}

    assign_range(marks.get("pack"), pack_fn)

    def coat_fn(vi, p):
        y, x = p[1], p[0]
        if y >= 1.30:
            return _torso_blend(y)
        if y >= 1.02:
            t = smoothstep(1.02, 1.30, y)
            return {"Hips": 1.0 - t, "Spine": t}
        t = smoothstep(1.02, 0.50, y)          # 0 at waist -> 1 near hem
        wt = 0.55 * t
        gate = _side_gate(x, 0.06)
        d = {"Hips": 1.0 - wt}
        for side in ("L", "R"):
            if gate[side] > 0.001:
                d["UpperLeg." + side] = wt * gate[side]
        return d

    assign_range(marks.get("coat"), coat_fn)

    # --- head (cranium, face, headgear, neck) ---
    def head_fn(vi, p):
        x, y, z = p
        # neck cylinder blends Chest -> Neck -> Head; everything else above collar is Head
        r = math.sqrt(x * x + z * z)
        if y > 1.605 or (y > 1.555 and r > 0.078) or (y > 1.56 and z > 0.075):
            return {"Head": 1.0}
        w_head = smoothstep(1.52, 1.60, y)
        w_neck = (1.0 - w_head) * smoothstep(1.44, 1.50, y)
        w_chest = 1.0 - w_head - w_neck
        d = {}
        if w_head > 0.001:
            d["Head"] = w_head
        if w_neck > 0.001:
            d["Neck"] = w_neck
        if w_chest > 0.001:
            d["Chest"] = w_chest
        return d

    assign_range(mb.sections["head"], head_fn)

    # --- scarf / cowl ---
    def scarf_fn(vi, p):
        y = p[1]
        if y >= 1.565:
            return {"Head": 1.0}
        w_head = smoothstep(1.49, 1.565, y)
        w_neck = (1.0 - w_head) * smoothstep(1.42, 1.50, y)
        rest = 1.0 - w_head - w_neck
        d = {}
        if w_head > 0.001:
            d["Head"] = w_head
        if w_neck > 0.001:
            d["Neck"] = w_neck
        if rest > 0.001:
            for k, v in _torso_blend(y).items():
                d[k] = d.get(k, 0.0) + rest * v
        return d

    assign_range(mb.sections["scarf"], scarf_fn)

    # --- fallback for anything unassigned ---
    for i, w in enumerate(out):
        if w is None:
            out[i] = [("Hips", 1.0)]
    return out


# ---------------------------------------------------------------------------
# FK + skinning
# ---------------------------------------------------------------------------
def rot_value(val):
    """Pose rotation value -> 3x3 matrix. Accepts (rx,ry,rz) degrees or a 3x3 tuple."""
    if val is None:
        return I3
    if len(val) == 3 and isinstance(val[0], (int, float)):
        return euler_mat(val)
    return val


def fk_world(skel, pose):
    """Compute world (R, t) per bone index from a pose.

    pose: {bone_name: (rx, ry, rz) degrees or 3x3 matrix}, optional 'hips_loc': (dx, dy, dz)
          (hips offset in root space), optional 'root_rot': (rx,ry,rz or matrix).
    Returns (worlds, locals) where worlds[i] = (R 3x3, t vector),
    locals[i] = (local_rot 3x3, local_translation vector).
    """
    bones = skel["bones"]
    index = skel["index"]
    hips_loc = pose.get("hips_loc", (0.0, 0.0, 0.0))
    root_rot = rot_value(pose.get("root_rot", (0.0, 0.0, 0.0)))
    worlds = [None] * len(bones)
    locals_ = [None] * len(bones)
    for i, bn in enumerate(bones):
        nm = bn["name"]
        rot = root_rot if nm == "Root" else rot_value(pose.get(nm, (0.0, 0.0, 0.0)))
        par = bn["parent"]
        if par is None:
            worlds[i] = (rot, (0.0, 0.0, 0.0))
            locals_[i] = (rot, (0.0, 0.0, 0.0))
            continue
        pi = index[par]
        Rp, tp = worlds[pi]
        d = v_sub(bn["head"], skel["by_name"][par]["head"])
        if nm == "Hips":
            d = v_add(d, hips_loc)
        Rc = m3_mul(Rp, rot)
        tc = v_add(tp, m3_vec(Rp, d))
        worlds[i] = (Rc, tc)
        locals_[i] = (rot, d)
    return worlds, locals_


def pose_from_samples_cached(skel, pose):
    return fk_world(skel, pose)


def skin_vertices(verts, weights, skel, pose):
    """Linear-blend skinning. Returns list of deformed (x,y,z)."""
    worlds, _ = fk_world(skel, pose)
    index = skel["index"]
    bones = skel["bones"]
    # skinning transforms per joint: p' = R*(p - head) + t
    xf = []
    for i, bn in enumerate(bones):
        R, t = worlds[i]
        xf.append((R, bn["head"], t))
    out = []
    # cache per joint transform results
    for vi, p in enumerate(verts):
        acc = [0.0, 0.0, 0.0]
        for nm, w in weights[vi]:
            xi = index[nm]
            R, h, t = xf[xi]
            q = (p[0] - h[0], p[1] - h[1], p[2] - h[2])
            q = m3_vec(R, q)
            acc[0] += w * (q[0] + t[0])
            acc[1] += w * (q[1] + t[1])
            acc[2] += w * (q[2] + t[2])
        out.append((acc[0], acc[1], acc[2]))
    return out


def skinned_mesh(mb, weights, skel, pose, extra=None):
    """Create a new MeshBuilder with skinned vertices and original faces.

    extra: optional list of (verts, faces) static add-ons already transformed
           (e.g. an attached weapon mesh). Faces are (a,b,c,mat) with local indices.
    """
    nmb = mesh_mod.MeshBuilder(mb.name + "_posed")
    new_verts = skin_vertices(mb.verts, weights, skel, pose)
    nmb.verts = list(new_verts)
    nmb.faces = list(mb.faces)
    if extra:
        for ev, ef in extra:
            base = len(nmb.verts)
            nmb.verts.extend(ev)
            nmb.faces.extend((a + base, b + base, c + base, m) for a, b, c, m in ef)
    return nmb
