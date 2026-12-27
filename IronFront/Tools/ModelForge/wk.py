"""
ModelForge weapon kit: shared materials + hard-surface helpers.
Coordinate convention: +Z = muzzle / blade tip, +Y = up, +X = right.
Guns are modeled with bore line near y = +0.03 and origin around receiver center.
"""
import math
from mesh import (MeshBuilder, register_mat, rounded_rect, rot_euler, vadd, vsub, vmul,
                  vlen, vnorm, vlerp, circle_profile)

MAT = {}


def setup_materials():
    if MAT:
        return MAT

    def r(key, color, metallic=0.0, rough=0.6):
        MAT[key] = register_mat("W_" + key, color, metallic, rough)
    r("Steel", 0x9aa2aa, 0.9, 0.28)
    r("DarkSteel", 0x4c535c, 0.88, 0.36)
    r("Blued", 0x2a3039, 0.84, 0.34)
    r("Black", 0x1b1e23, 0.35, 0.55)
    r("Polymer", 0x282c33, 0.03, 0.74)
    r("PolymerGrey", 0x454c55, 0.04, 0.7)
    r("Tan", 0xb7a079, 0.04, 0.68)
    r("TanDark", 0x8b7853, 0.05, 0.7)
    r("Olive", 0x63714b, 0.06, 0.64)
    r("OliveDark", 0x434f35, 0.06, 0.66)
    r("Wood", 0x8e5a2c, 0.0, 0.55)
    r("WoodDark", 0x5c381d, 0.0, 0.6)
    r("Bakelite", 0x8e4d24, 0.05, 0.46)
    r("Brass", 0xc39d47, 0.9, 0.32)
    r("Copper", 0xaa6a40, 0.86, 0.36)
    r("Red", 0xa83232, 0.05, 0.5)
    r("Orange", 0xde7c2f, 0.05, 0.5)
    r("Yellow", 0xdcb63d, 0.1, 0.5)
    r("GreenBody", 0x5e6c43, 0.12, 0.6)
    r("SmokeBody", 0x8a9195, 0.35, 0.52)
    r("FlashBody", 0x7c838a, 0.42, 0.46)
    r("Glass", 0x1f4d63, 0.68, 0.08)
    r("Lens", 0x6fb0cf, 0.8, 0.07)
    r("White", 0xd7dadd, 0.05, 0.55)
    r("Rubber", 0x131518, 0.0, 0.88)
    r("GripTape", 0x1d2024, 0.0, 0.95)
    return MAT


def M(key):
    return MAT[key]


# ---------------------------------------------------------------------------
# 2D side-profile extrusion helpers
# ---------------------------------------------------------------------------
def side(mb, pts_zy, thick, mat, x=0.0):
    """Extrude a (z, y) side profile along X, centered at x."""
    mb.prism(pts_zy, thick, mat, origin=(x, 0.0, 0.0), a=(0, 0, 1), b=(0, 1, 0))


def top_plate(mb, pts_zx, thick, mat, y=0.0):
    """Extrude a (z, x) top-view profile along Y, centered at y."""
    mb.prism(pts_zx, thick, mat, origin=(0.0, y, 0.0), a=(0, 0, 1), b=(1, 0, 0))


def rounded_side(mb, z0, z1, y0, y1, r, thick, mat, x=0.0, seg=3):
    """Rounded rectangle in side view (z,y), extruded along X."""
    w, h = z1 - z0, y1 - y0
    r = min(r, w * 0.5 - 1e-4, h * 0.5 - 1e-4)
    prof = rounded_rect(w, h, r, seg, cx=(z0 + z1) * 0.5, cy=(y0 + y1) * 0.5)
    side(mb, prof, thick, mat, x)


def rounded_box(mb, center, size, r, mat, seg=2):
    """Rounded box: rounded profile in (x,z) extruded along Y?  Simpler: side-rounded prism along X."""
    cx, cy, cz = center
    sx, sy, sz = size
    w, h = sx, sy
    r = min(r, w * 0.5 - 1e-4, h * 0.5 - 1e-4)
    prof = rounded_rect(w, h, r, seg, cx=cx, cy=cy)
    mb.prism(prof, sz, mat, origin=(0.0, 0.0, cz), a=(1, 0, 0), b=(0, 1, 0))
    return


def bevel_box_y(mb, center, size, r, mat, seg=2):
    """Box rounded in (x,z) plan view, extruded along Y."""
    cx, cy, cz = center
    sx, sy, sz = size
    r = min(r, sx * 0.5 - 1e-4, sz * 0.5 - 1e-4)
    prof = rounded_rect(sx, sz, r, seg, cx=cx, cy=cz)
    mb.prism(prof, sy, mat, origin=(0.0, cy, 0.0), a=(1, 0, 0), b=(0, 0, 1))


def tube_z(mb, z0, z1, y, r, mat, x=0.0, r1=None, n=14, caps=True):
    r1 = r if r1 is None else r1
    mb.loft([((x, y, z0), r, r), ((x, y, z1), r1, r1)], mat, n=n, cap_start=caps, cap_end=caps)


def tube_x(mb, x0, x1, y, z, r, mat, r1=None, n=12, caps=True):
    r1 = r if r1 is None else r1
    mb.loft([((x0, y, z), r, r), ((x1, y, z), r1, r1)], mat, n=n, cap_start=caps, cap_end=caps)


def tube_y(mb, y0, y1, x, z, r, mat, r1=None, n=12, caps=True):
    r1 = r if r1 is None else r1
    mb.loft([((x, y0, z), r, r), ((x, y1, z), r1, r1)], mat, n=n, cap_start=caps, cap_end=caps)


def capsule(mb, a, b, r0, mat, r1=None, n=10):
    mb.capsule(a, b, r0, r0 if r1 is None else r1, mat, n=n)


def barrel(mb, z0, z1, y, r, mat=None, bore_r=None, n=14, steps=1, taper=1.0, x=0.0):
    """Outer barrel with a dark recessed bore disc at the muzzle end."""
    mat = mat or M("DarkSteel")
    bore_r = bore_r if bore_r is not None else r * 0.55
    if steps <= 1:
        mb.loft([((x, y, z0), r, r), ((x, y, z1), r * taper, r * taper)], mat, n=n, cap_start=True, cap_end=True)
    else:
        secs = []
        for i in range(steps + 1):
            t = i / steps
            secs.append(((x, y, z0 + (z1 - z0) * t), r * (1.0 + (taper - 1.0) * t), r * (1.0 + (taper - 1.0) * t)))
        mb.loft(secs, mat, n=n, cap_start=True, cap_end=True)
    rm = r * taper
    # dark bore ring/cap slightly proud of muzzle
    mb.loft([((x, y, z1 - 0.002), rm * 0.86, rm * 0.86), ((x, y, z1 + 0.0015), bore_r, bore_r)],
            M("Black"), n=n, cap_start=False, cap_end=True)


def muzzle_brake(mb, z0, z1, y, r, mat=None, ports=3, n=14, x=0.0):
    """Cylindrical muzzle brake with side port cuts suggested by dark slots."""
    mat = mat or M("DarkSteel")
    mb.loft([((x, y, z0), r * 0.82, r * 0.82), ((x, y, z0 + 0.012), r, r),
             ((x, y, z1 - 0.010), r, r), ((x, y, z1), r * 0.88, r * 0.88)],
            mat, n=n, cap_start=True, cap_end=True)
    # bore
    mb.loft([((x, y, z1 - 0.002), r * 0.62, r * 0.62), ((x, y, z1 + 0.002), r * 0.5, r * 0.5)],
            M("Black"), n=n, cap_start=False, cap_end=True)
    # ports: dark recessed slots on sides & top
    span = z1 - z0 - 0.036
    for i in range(ports):
        pz = z0 + 0.020 + span * (i / max(1, ports - 1) if ports > 1 else 0.5)
        for s in (-1, 1):
            mb.box((x + s * r * 0.90, y, pz), (0.010, r * 0.74, 0.016), M("Black"))
        mb.box((x, y + r * 0.90, pz), (r * 0.7, 0.010, 0.016), M("Black"))


def flash_hider(mb, z0, z1, y, r, mat=None, slots=4, n=12, x=0.0):
    mat = mat or M("DarkSteel")
    # birdcage style: body with slots and crown prongs
    mb.loft([((x, y, z0), r * 0.72, r * 0.72), ((x, y, z0 + 0.015), r, r),
             ((x, y, z1 - 0.022), r, r), ((x, y, z1), r * 0.94, r * 0.94)],
            mat, n=n, cap_start=True, cap_end=True)
    # dark longitudinal slot panels
    for k in range(slots):
        ang = 2 * math.pi * (k + 0.5) / slots
        cx = x + math.cos(ang) * r * 0.94
        cy = y + math.sin(ang) * r * 0.94
        mb.box((cx, cy, (z0 + z1) * 0.5 + 0.002), (0.009, 0.009, (z1 - z0) * 0.42), M("Black"), rot=(0, 0, 0))
    mb.loft([((x, y, z1 - 0.004), r * 0.62, r * 0.62), ((x, y, z1 + 0.002), r * 0.55, r * 0.55)],
            M("Black"), n=n, cap_start=False, cap_end=True)


def suppressor(mb, z0, z1, y, r, x=0.0, mat=None, ribbed=True):
    mat = mat or M("Black")
    mb.loft([((x, y, z0), r * 0.72, r * 0.72), ((x, y, z0 + 0.020), r, r),
             ((x, y, z0 + 0.055), r, r), ((x, y, z1 - 0.035), r, r), ((x, y, z1), r * 0.94, r * 0.94)],
            mat, n=16, cap_start=True, cap_end=True)
    if ribbed:
        n_rib = 5
        for i in range(n_rib):
            rz = z0 + 0.07 + (z1 - z0 - 0.12) * i / max(1, n_rib - 1)
            mb.loft([((x, y, rz - 0.008), r * 1.045, r * 1.045), ((x, y, rz + 0.008), r * 1.045, r * 1.045)],
                    M("DarkSteel"), n=16, cap_start=False, cap_end=False)
    # muzzle cap ring + bore
    mb.loft([((x, y, z1 - 0.012), r * 0.5, r * 0.5), ((x, y, z1 + 0.003), r * 0.42, r * 0.42)],
            M("DarkSteel"), n=14, cap_start=False, cap_end=True)
    mb.loft([((x, y, z1 + 0.002), r * 0.32, r * 0.32), ((x, y, z1 + 0.0045), r * 0.28, r * 0.28)],
            M("Black"), n=14, cap_start=False, cap_end=True)


def picatinny(mb, z0, z1, y, width=0.026, mat=None, tooth_h=0.008, pitch=0.012, gap=0.004, base_h=0.010):
    """Top Picatinny rail along Z with repeated teeth."""
    mat = mat or M("DarkSteel")
    length = z1 - z0
    mb.box((0, y + base_h * 0.5, (z0 + z1) * 0.5), (width, base_h, length), mat)
    yt = y + base_h + tooth_h * 0.5
    pos = z0 + 0.004
    while pos + pitch - gap <= z1 - 0.002:
        mb.box((0, yt, pos + (pitch - gap) * 0.5), (width * 0.94, tooth_h, pitch - gap), M("Blued"))
        pos += pitch


def rail_under(mb, z0, z1, y, width=0.024, mat=None, pitch=0.012, tooth_h=0.007):
    mat = mat or M("DarkSteel")
    mb.box((0, y - 0.004, (z0 + z1) * 0.5), (width, 0.008, z1 - z0), mat)
    pos = z0 + 0.004
    while pos + pitch - 0.004 <= z1 - 0.002:
        mb.box((0, y - 0.008 - tooth_h * 0.5, pos + (pitch - 0.004) * 0.5),
               (width * 0.94, tooth_h, pitch - 0.004), M("Blued"))
        pos += pitch


def rail_side(mb, x, z0, z1, y, height=0.022, mat=None, pitch=0.012, tooth_w=0.008):
    """Side accessory rail on X-facing surface (sign of x selects side)."""
    mat = mat or M("DarkSteel")
    s = 1.0 if x >= 0 else -1.0
    mb.box((x + s * 0.003, y, (z0 + z1) * 0.5), (0.006, height, z1 - z0), mat)
    pos = z0 + 0.004
    while pos + pitch - 0.004 <= z1 - 0.002:
        mb.box((x + s * 0.008, y, pos + (pitch - 0.004) * 0.5), (tooth_w, height * 0.9, pitch - 0.004), M("Blued"))
        pos += pitch


def front_sight(mb, z, y, base=0.016, post=0.032, mat=None, wings=True, width=0.018):
    mat = mat or M("DarkSteel")
    mb.box((0, y + base * 0.5, z), (width * 1.5, base, 0.032), mat)
    mb.box((0, y + base + post * 0.5, z), (0.006, post, 0.010), mat)
    if wings:
        for s in (-1, 1):
            mb.box((s * width * 0.62, y + base + post * 0.55, z + 0.002), (0.005, post * 1.05, 0.020), mat)


def rear_sight(mb, z, y, base=0.016, height=0.024, mat=None, notch=True, kind="flip"):
    mat = mat or M("DarkSteel")
    if kind == "flip":
        mb.box((0, y + base * 0.5, z), (0.030, base, 0.040), mat)
        for s in (-1, 1):
            mb.box((s * 0.011, y + base + height * 0.5, z), (0.008, height, 0.022), mat)
        mb.box((0, y + base + 0.006, z + 0.016), (0.034, 0.010, 0.010), M("Blued"))
    elif kind == "drum":
        # MP5-style rotary drum sight
        mb.box((0, y + 0.006, z), (0.028, 0.012, 0.055), mat)
        mb.torus((0, y + 0.022, z), (1, 0, 0), 0.020, 0.007, mat, n=12, m=6)
        tube_x(mb, -0.012, 0.012, y + 0.026, z, 0.007, M("Blued"), n=8)
        for s in (-1, 1):
            mb.box((s * 0.009, y + 0.036, z), (0.006, 0.018, 0.018), mat)
    elif kind == "leaf":
        mb.box((0, y + 0.005, z), (0.026, 0.010, 0.050), mat)
        mb.box((0, y + 0.026, z), (0.018, 0.034, 0.006), mat, rot=(-14, 0, 0))
        mb.box((0, y + 0.027, z + 0.001), (0.004, 0.010, 0.009), M("Black"))


def trigger_group(mb, z, y_top, guard_len=0.085, guard_depth=0.050, mat=None, guard_mat=None, trigger_mat=None):
    """Trigger guard loop below receiver + curved trigger."""
    mat = guard_mat or M("DarkSteel")
    trigger_mat = trigger_mat or M("Blued")
    # guard as thin side profile strip
    gx = 0.010
    path = [
        (z - guard_len * 0.50, y_top),
        (z - guard_len * 0.50, y_top - guard_depth * 0.72),
        (z - guard_len * 0.36, y_top - guard_depth),
        (z + guard_len * 0.34, y_top - guard_depth),
        (z + guard_len * 0.50, y_top - guard_depth * 0.72),
        (z + guard_len * 0.50, y_top),
    ]
    # build guard as capsules + bottom box
    def P3(q):
        return (0.0, q[1], q[0])
    capsule(mb, P3(path[0]), P3(path[1]), 0.0065, mat, 0.0065, n=8)
    capsule(mb, P3(path[1]), P3(path[2]), 0.0065, mat, 0.0065, n=8)
    capsule(mb, P3(path[2]), P3(path[3]), 0.0065, mat, 0.0065, n=8)
    capsule(mb, P3(path[3]), P3(path[4]), 0.0065, mat, 0.0065, n=8)
    capsule(mb, P3(path[4]), P3(path[5]), 0.0065, mat, 0.0065, n=8)
    # trigger blade
    t0 = (0, y_top - 0.008, z + 0.004)
    t1 = (0, y_top - 0.030, z - 0.002)
    t2 = (0, y_top - 0.048, z + 0.002)
    mb.capsule(t0, t1, 0.007, 0.0065, trigger_mat, n=8)
    mb.capsule(t1, t2, 0.0065, 0.0045, trigger_mat, n=8)


def screw(mb, x, y, z, r=0.008, axis="x", mat=None):
    mat = mat or M("Steel")
    if axis == "x":
        tube_x(mb, x - 0.004, x + 0.004, y, z, r, mat, n=10)
        tube_x(mb, x + 0.004, x + 0.006, y, z, r * 0.45, M("Black"), n=8)
    elif axis == "z":
        mb.loft([((x, y, z - 0.004), r, r), ((x, y, z + 0.004), r, r)], mat, n=10)
        mb.loft([((x, y, z + 0.004), r * 0.45, r * 0.45), ((x, y, z + 0.006), r * 0.45, r * 0.45)], M("Black"), n=8)
    elif axis == "y":
        tube_y(mb, y - 0.004, y + 0.004, x, z, r, mat, n=10)
        tube_y(mb, y + 0.004, y + 0.006, x, z, r * 0.45, M("Black"), n=8)


def curved_magazine(mb, top_zy, sections, mat_main, mat_rib=None, width=0.056, depth=0.05, rib_every=2, offset_x=0.0):
    """Curved magazine built from rounded box sections along a path.
    top_zy = (z, y) bottom of receiver magwell. sections = list of (dz, dy) cumulative direction steps.
    """
    z, y = top_zy
    mat_rib = mat_rib or M("DarkSteel")
    pts = [(z, y)]
    for dz, dy in sections:
        z += dz
        y += dy
        pts.append((z, y))
    for i in range(len(pts) - 1):
        z0, y0 = pts[i]
        z1, y1 = pts[i + 1]
        cz, cy = (z0 + z1) * 0.5, (y0 + y1) * 0.5
        ang = math.degrees(math.atan2(z1 - z0, -(y1 - y0)))  # lean angle from vertical toward +Z
        # box cross-section width x depth, height = segment length
        dx, dy = z1 - z0, y1 - y0
        seg_len = math.sqrt(dx * dx + dy * dy) + 0.004
        # rotation around X: positive roll tilts +Y toward -Z? rot_euler around X maps y' = y cos - z sin, z' = y sin + z cos
        # so to tilt vertical axis toward +Z, rx = -ang
        mb.box((offset_x, cy, cz), (width, seg_len, depth), mat_main, rot=(-ang, 0, 0))
        if mat_rib is not None and rib_every and i % rib_every == 0 and i > 0:
            mb.box((offset_x, cy - 0.004, cz + 0.004), (width + 0.008, 0.010, depth + 0.008), mat_rib, rot=(-ang, 0, 0))
    # floor plate
    zl, yl = pts[-1]
    zp, yp = pts[-2]
    dx, dy = zl - zp, yl - yp
    ang = math.degrees(math.atan2(dx, -dy))
    mb.box((offset_x, yl - 0.002, zl), (width + 0.014, 0.014, depth + 0.014), mat_rib, rot=(-ang, 0, 0))


def pistol_grip(mb, top_zy, length=0.115, back_lean=0.032, width=0.050, depth_top=0.060, depth_bot=0.054,
                mat_frame=None, mat_panel=None, top_y=None, x=0.0, angle_extra=0.0, sections=5, cap=None):
    """Ergonomic pistol grip: lofted rounded-rect-ish sections from top (z,y) leaning backward (-Z) as it goes down.
    Uses stacked rounded boxes oriented / slightly sheared to keep polygon count low and look clean.
    """
    z0, y0 = top_zy
    mat_frame = mat_frame or M("Polymer")
    mat_panel = mat_panel or M("GripTape")
    # each section slightly shifts backward and narrows
    prev = None
    for i in range(sections + 1):
        t = i / sections
        y = y0 - length * t
        z = z0 - back_lean * (t ** 1.25)
        w = width * (1.0 - 0.10 * t)
        d = depth_top + (depth_bot - depth_top) * t
        # build a short loft segment as rounded-bevel prism along Y? use mb.loft vertical ring in XZ
        # custom rounded rectangle in XZ needs prism along Y at section slice; make block per segment
        if i > 0:
            yt = y0 - length * (i - 1) / sections
            zt = z0 - back_lean * (((i - 1) / sections) ** 1.25)
            wm = width * (1.0 - 0.10 * ((i - 0.5) / sections))
            dm = depth_top + (depth_bot - depth_top) * ((i - 0.5) / sections)
            dz = z - zt
            dy = y - yt
            seg_len = math.sqrt(dz * dz + dy * dy) + 0.002
            ang = math.degrees(math.atan2(dz, -dy))  # lean toward -Z => negative
            # rounded front/back would need prism along Y; plain bevel_box is fine
            cx = x
            bevel_box_y(mb, (cx, (y + yt) * 0.5, (z + zt) * 0.5), (wm, seg_len, dm), min(0.016, dm * 0.28), mat_frame, seg=2)
    # side grip panels (textured dark inlays) and finger front grooves
    for i in range(sections):
        t = (i + 0.5) / sections
        y = y0 - length * t
        z = z0 - back_lean * (t ** 1.25)
        d = depth_top + (depth_bot - depth_top) * t
        w = width * (1.0 - 0.10 * t)
        for s in (-1, 1):
            mb.box((x + s * (w * 0.5 + 0.001), y, z - 0.002), (0.006, length / sections * 0.78, d * 0.62), mat_panel)
    # grip cap / lanyard plug
    mb.box((x, y0 - length - 0.006, z0 - back_lean - 0.002), (width * 0.9, 0.014, depth_bot * 0.95), cap or M("DarkSteel"))
    # front finger grooves: three subtle bumps
    for i in range(3):
        t = 0.25 + i * 0.22
        y = y0 - length * t
        z = z0 - back_lean * (t ** 1.25) + (depth_top + (depth_bot - depth_top) * t) * 0.48
        mb.capsule((x, y + 0.010, z), (x, y - 0.010, z + 0.002), 0.010, 0.010, mat_frame, n=8)


def grip_texture_strips(mb, top_zy, length, back_lean, width, depth_top, depth_bot, mat,
                        rows=5, cols=3, row_frac=0.66, depth_frac=0.62, thick=0.0035, offset=0.0006):
    """Raised grip texture pads lying flush on a pistol_grip's side surfaces.
    top_zy, length, back_lean, width, depth_top/depth_bot must match the pistol_grip() call.
    """
    z0, y0 = top_zy
    ang = math.degrees(math.atan2(back_lean, length))
    for i in range(rows):
        t = (i + 0.5) / rows
        yc = y0 - length * t
        zc = z0 - back_lean * (t ** 1.25)
        d = depth_top + (depth_bot - depth_top) * t
        w = width * (1.0 - 0.10 * t)
        row_h = (length / rows) * row_frac
        for s in (-1, 1):
            for j in range(cols):
                frac = (j / max(1, cols - 1) - 0.5) if cols > 1 else 0.0
                zj = zc + frac * d * depth_frac
                mb.box((s * (w * 0.5 + offset), yc, zj), (thick, row_h, (d * depth_frac / cols) * 0.72),
                       mat, rot=(ang, 0, 0))


def scope(mb, z0, z1, y, r=0.018, mounts=(), rail_y=0.090, body_mat=None, trim_mat=None,
          lens_mat=None, turret_z=None, sunshade=0.040, r_obj=1.55, r_eye=1.25, side_turret=True):
    """Rifle scope with ocular/objective bells, lenses, turrets, magnification ring and mounts.
    Axis lies along Z at height y. Mount rings are placed at each z in mounts and reach down to rail_y.
    """
    body_mat = body_mat or M("Black")
    trim_mat = trim_mat or M("DarkSteel")
    lens_mat = lens_mat or M("Glass")
    zt_end = z1 + sunshade
    # main body profile (rear eyepiece -> objective bell -> sunshade)
    secs = [
        ((0, y, z0), r * 0.92, r * 0.92),
        ((0, y, z0 + 0.006), r * r_eye * 0.86, r * r_eye * 0.86),
        ((0, y, z0 + 0.020), r * r_eye, r * r_eye),
        ((0, y, z0 + 0.040), r * r_eye, r * r_eye),
        ((0, y, z0 + 0.058), r * 1.06, r * 1.06),
        ((0, y, z0 + 0.080), r, r),
        ((0, y, z1 - 0.090), r, r),
        ((0, y, z1 - 0.070), r * 1.04, r * 1.04),
        ((0, y, z1 - 0.050), r * (0.55 + 0.45 * r_obj), r * (0.55 + 0.45 * r_obj)),
        ((0, y, z1 - 0.025), r * r_obj * 0.93, r * r_obj * 0.93),
        ((0, y, z1), r * r_obj, r * r_obj),
        ((0, y, zt_end), r * r_obj * 1.015, r * r_obj * 1.015),
    ]
    mb.loft(secs, body_mat, n=18, cap_start=True, cap_end=True)
    # objective & ocular lenses
    mb.loft([((0, y, zt_end - 0.012), r * r_obj * 0.88, r * r_obj * 0.88),
             ((0, y, zt_end - 0.006), r * r_obj * 0.93, r * r_obj * 0.93)],
            lens_mat, n=18, cap_start=False, cap_end=True)
    # bright reflection crescent on objective lens (thin lighter arc/ellipse)
    mb.ellipsoid((-r * r_obj * 0.28, y + r * r_obj * 0.26, zt_end - 0.003),
                 (r * r_obj * 0.34, r * r_obj * 0.22, 0.0025), M("Lens"), n=12, m=4)
    mb.loft([((0, y, z0 - 0.002), r * 0.90, r * 0.90), ((0, y, z0 + 0.004), r * 0.94, r * 0.94)],
            lens_mat, n=16, cap_start=True, cap_end=False)
    # lens rim rings
    mb.torus((0, y, zt_end + 0.0005), (0, 0, 1), r * r_obj * 0.97, r * 0.10, trim_mat, n=20, m=6)
    mb.torus((0, y, z0 + 0.020), (0, 0, 1), r * r_eye * 1.01, r * 0.11, trim_mat, n=18, m=6)
    # magnification ring (near ocular)
    mb.torus((0, y, z0 + 0.072), (0, 0, 1), r * 1.09, r * 0.20, trim_mat, n=18, m=7)
    for k in range(8):
        ang = 2 * math.pi * k / 8
        mb.box((math.cos(ang) * r * 1.25, y + math.sin(ang) * r * 1.25, z0 + 0.072),
               (r * 0.16, r * 0.16, 0.012), M("Blued"), rot=(0, 0, math.degrees(ang)))
    # turrets
    zt = turret_z if turret_z is not None else (z0 + z1) * 0.5 - 0.020
    # elevation (top)
    tube_y(mb, y + r * 0.55, y + r + 0.040, 0.0, zt, r * 0.50, trim_mat, n=14)
    mb.torus((0.0, y + r + 0.040, zt), (0, 1, 0), r * 0.50, r * 0.11, M("Blued"), n=14, m=5)
    mb.loft([((0.0, y + r + 0.040, zt), r * 0.40, r * 0.40), ((0.0, y + r + 0.042, zt), r * 0.34, r * 0.34)],
            M("DarkSteel"), n=12, cap_start=False, cap_end=True)
    # windage (right)
    tube_x(mb, r * 0.55, r + 0.036, y, zt, r * 0.46, trim_mat, n=14)
    mb.torus((r + 0.036, y, zt), (1, 0, 0), r * 0.46, r * 0.10, M("Blued"), n=14, m=5)
    mb.loft([((r + 0.036, y, zt), r * 0.36, r * 0.36), ((r + 0.038, y, zt), r * 0.30, r * 0.30)],
            M("DarkSteel"), n=12, cap_start=False, cap_end=True)
    # parallax knob (left, smaller)
    if side_turret:
        tube_x(mb, -(r + 0.026), -r * 0.55, y, zt, r * 0.40, trim_mat, n=14)
        mb.torus((-(r + 0.026), y, zt), (1, 0, 0), r * 0.40, r * 0.09, M("Blued"), n=14, m=5)
    # saddle housing
    rounded_side(mb, zt - 0.028, zt + 0.028, y - r * 0.55, y + r * 0.8, r * 0.3, r * 1.95, trim_mat)
    # mounts
    for zm in mounts:
        base_h = (y - r * 0.85) - rail_y
        if base_h > 0.004:
            mb.box((0, rail_y + base_h * 0.5, zm), (0.040, base_h, 0.032), trim_mat)
            mb.box((0, rail_y + 0.006, zm), (0.050, 0.012, 0.042), trim_mat)
        mb.torus((0, y, zm), (0, 0, 1), r * 1.07, r * 0.26, trim_mat, n=18, m=7)
        # clamp bolts
        for sy in (-0.82, 0.82):
            tube_x(mb, -r * 1.45, r * 1.45, y + r * sy, zm, r * 0.22, M("Steel"), n=8)
            mb.ellipsoid((r * 1.48, y + r * sy, zm), (r * 0.14, r * 0.26, r * 0.26), M("DarkSteel"), n=8, m=4)
    return zt_end


def scope_rail(mb, z0, z1, y, width=0.026, mat=None):
    picatinny(mb, z0, z1, y, width=width, mat=mat or M("DarkSteel"), pitch=0.012, gap=0.004, base_h=0.008, tooth_h=0.007)


def gloved_trigger_finger(mb, z, y, mat=None):
    """Optional small trigger finger shape already handled by trigger_group; placeholder for readability."""
    return
