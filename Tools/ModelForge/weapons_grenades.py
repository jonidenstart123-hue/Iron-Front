"""
ModelForge grenade generators: Frag, Smoke, Flash.
Original stylized hard-surface models. Vertical axis +Y, spoon/pin on +Z front side.
"""
import math
from mesh import MeshBuilder, rounded_rect, register_mat
from wk import (setup_materials, MAT, M, side, rounded_side, rounded_box, tube_x, tube_y, tube_z,
                capsule, screw)


def _extra_mats():
    setup_materials()
    if "SmokeCyan" not in MAT:
        MAT["SmokeCyan"] = register_mat("G_SmokeCyan", 0x2c97ae, 0.2, 0.45)
        MAT["FragOlive"] = register_mat("G_FragOlive", 0x56633f, 0.1, 0.62)
        MAT["FragOliveDark"] = register_mat("G_FragOliveDark", 0x37422a, 0.1, 0.66)
        MAT["FlashMetal"] = register_mat("G_FlashMetal", 0x7b8289, 0.55, 0.42)
        MAT["FlashWhite"] = register_mat("G_FlashWhite", 0xcfd3d5, 0.1, 0.5)
    return MAT


def _spoon(mb, path, cy_core, width=0.013, thick=0.0038, mat=None):
    """Safety lever ribbon following a bent centerline path [(z, y), ...] from the fuse
    over the top and down the front. Thickness is offset away from the grenade core."""
    mat = mat or M("DarkSteel")
    n = len(path)
    outer, inner = [], []
    for i, (z, y) in enumerate(path):
        if i == 0:
            tz, ty = path[1][0] - z, path[1][1] - y
        elif i == n - 1:
            tz, ty = z - path[i - 1][0], y - path[i - 1][1]
        else:
            tz, ty = path[i + 1][0] - path[i - 1][0], path[i + 1][1] - path[i - 1][1]
        L = math.hypot(tz, ty) or 1.0
        nz, ny = -ty / L, tz / L
        if nz * z + ny * (y - cy_core) < 0:
            nz, ny = -nz, -ny
        outer.append((z + nz * thick * 0.5, y + ny * thick * 0.5))
        inner.append((z - nz * thick * 0.5, y - ny * thick * 0.5))
    side(mb, outer + list(reversed(inner)), width, mat)
    # rolled side rails (thin highlight edges along the lever)
    for s in (-1, 1):
        for i in range(0, n - 1):
            z0, y0 = outer[i]
            z1, y1 = outer[i + 1]
            mb.capsule((s * (width * 0.5 + 0.0004), y0, z0), (s * (width * 0.5 + 0.0004), y1, z1),
                       0.0016, 0.0016, M("Steel"), n=5)
    # flared thumb tab at the lever tip
    ez, ey = path[-1]
    mb.ellipsoid((0, ey - 0.001, ez + 0.004), (width * 0.62, 0.006, 0.004), mat, n=12, m=4)


def _hug_arc(y0, y1, R, cy, ry, gap=0.006, steps=8):
    """Front-contour path (z, y) hugging an ellipsoid body from y0 down to y1."""
    pts = []
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        t = max(0.0, 1.0 - ((y - cy) / ry) ** 2)
        pts.append((R * math.sqrt(t) + gap, y))
    return pts


def _pin_ring(mb, center, major=0.017):
    """Safety pin pull ring with split legs into the fuse."""
    cx, cy, cz = center
    mb.torus(center, (0, 0, 1), major, 0.0024, M("Steel"), n=20, m=6)
    # split legs from ring toward fuse
    capsule(mb, (cx - major, cy + 0.004, cz), (cx - major - 0.030, cy + 0.004, cz - 0.010), 0.0024, M("Steel"), 0.0022, n=6)
    capsule(mb, (cx - major, cy - 0.004, cz), (cx - major - 0.030, cy - 0.004, cz - 0.010), 0.0024, M("Steel"), 0.0022, n=6)
    mb.ellipsoid((cx - major - 0.032, cy, cz - 0.010), (0.004, 0.006, 0.004), M("Steel"), n=8, m=4)


def _fuse_top(mb, y0, base_r=0.016, top_r=0.016, mat=None, hex_mat=None):
    """Threaded neck, hex collar and fuse cap. Returns y of cap top."""
    DS = mat or M("DarkSteel")
    HM = hex_mat or M("DarkSteel")
    # neck
    mb.loft([((0, y0 - 0.006, 0), base_r, base_r), ((0, y0 + 0.010, 0), base_r * 0.92, base_r * 0.92)],
            DS, n=16, cap_start=True, cap_end=True)
    # thread rings
    for i in range(3):
        yy = y0 + 0.001 + i * 0.004
        mb.torus((0, yy, 0), (0, 1, 0), base_r * 0.95, 0.0022, M("Blued"), n=16, m=5)
    # hex collar
    mb.loft([((0, y0 + 0.010, 0), top_r, top_r), ((0, y0 + 0.025, 0), top_r, top_r)], HM, n=6, cap_start=True, cap_end=True)
    # fuse cap
    mb.loft([((0, y0 + 0.025, 0), top_r * 0.86, top_r * 0.86), ((0, y0 + 0.034, 0), top_r * 0.72, top_r * 0.72),
             ((0, y0 + 0.038, 0), top_r * 0.55, top_r * 0.55)], mat or M("Steel"), n=14, cap_start=True, cap_end=True)
    return y0 + 0.038


# ===========================================================================
# Frag grenade (segmented spherical body)
# ===========================================================================
def build_frag():
    _extra_mats()
    mb = MeshBuilder("Weapon_FragGrenade")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    OL, OLD = M("FragOlive"), M("FragOliveDark")

    RX, RY, RZ = 0.036, 0.042, 0.036
    # main body
    mb.ellipsoid((0, 0.000, 0), (RX, RY, RZ), OL, n=22, m=12)
    # horizontal fragmentation rings (latitudinal)
    for yy in (-0.030, -0.018, -0.006, 0.006, 0.018, 0.030):
        t = yy / RY
        rr = RX * math.sqrt(max(0.05, 1.0 - t * t))
        mb.torus((0, yy, 0), (0, 1, 0), rr + 0.0008, 0.0026, OLD, n=22, m=6)
    # vertical fragmentation ribs (meridians)
    for a in (0.0, math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        ax = (math.cos(a), 0.0, math.sin(a))
        mb.torus((0, 0.0, 0), ax, 0.0380, 0.0026, OLD if a in (0.0, math.pi / 2) else OL, n=24, m=6)
    # smooth central band + yellow/black hazard marking panel on front
    mb.torus((0, -0.002, 0), (0, 1, 0), RX + 0.002, 0.0045, OLD, n=24, m=6)
    rounded_box(mb, (0, 0.000, 0.0365), (0.026, 0.011, 0.009), 0.004, M("Yellow"))
    mb.box((0, 0.000, 0.0415), (0.004, 0.012, 0.002), BK)
    for s in (-1, 1):
        mb.box((s * 0.008, 0.000, 0.0415), (0.005, 0.011, 0.002), BK)
    # bottom plug
    mb.loft([((0, -0.052, 0), 0.018, 0.018), ((0, -0.044, 0), 0.021, 0.021), ((0, -0.036, 0), 0.019, 0.019)],
            DS, n=16, cap_start=True, cap_end=True)
    mb.loft([((0, -0.058, 0), 0.011, 0.011), ((0, -0.052, 0), 0.015, 0.015)], ST, n=12, cap_start=True, cap_end=True)

    # fuse assembly
    y_cap = _fuse_top(mb, 0.036, base_r=0.0175, top_r=0.0185)
    # slim spoon hugging the +Z face: bends over the fuse and follows the egg body
    spoon_path = ([(0.004, y_cap + 0.004), (0.004, y_cap + 0.013), (0.010, y_cap + 0.019),
                   (0.021, y_cap + 0.013), (0.030, y_cap - 0.004), (0.0345, 0.052)]
                  + _hug_arc(0.030, -0.040, 0.0385, 0.0, 0.042, gap=0.0060, steps=8)
                  + [(0.030, -0.050)])
    _spoon(mb, spoon_path, cy_core=0.004, width=0.013, thick=0.0040, mat=DS)
    # hinge bracket where spoon meets fuse
    tube_x(mb, -0.013, 0.013, y_cap - 0.003, 0.013, 0.0055, ST, n=10)
    # safety pin ring (on the right side, visible from 3/4 view)
    _pin_ring(mb, (0.043, y_cap - 0.012, -0.010), major=0.017)
    # pin goes into fuse collar
    capsule(mb, (0.026, y_cap - 0.010, -0.005), (0.012, y_cap - 0.010, 0.000), 0.0024, ST, 0.0024, n=6)
    capsule(mb, (0.026, y_cap - 0.015, -0.005), (0.012, y_cap - 0.015, 0.000), 0.0024, ST, 0.0024, n=6)
    # small fuse collar ring
    mb.torus((0, 0.050, 0), (0, 1, 0), 0.0188, 0.0022, BL, n=16, m=5)

    return mb


# ===========================================================================
# Smoke grenade (smooth canister with colored smoke band)
# ===========================================================================
def build_smoke():
    _extra_mats()
    mb = MeshBuilder("Weapon_SmokeGrenade")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    BODY, CYAN, WHITE = M("SmokeBody"), M("SmokeCyan"), M("White")
    R = 0.028

    # ---- canister body ----
    mb.loft([((0, -0.078, 0), 0.0235, 0.0235), ((0, -0.070, 0), 0.0290, 0.0290),
             ((0, -0.060, 0), 0.0290, 0.0290), ((0, -0.054, 0), 0.0272, 0.0272),
             ((0, -0.040, 0), 0.0282, 0.0282), ((0, 0.020, 0), 0.0282, 0.0282),
             ((0, 0.042, 0), 0.0282, 0.0282), ((0, 0.052, 0), 0.0272, 0.0272),
             ((0, 0.060, 0), 0.0290, 0.0290), ((0, 0.068, 0), 0.0275, 0.0275),
             ((0, 0.072, 0), 0.0210, 0.0210)], BODY, n=20, cap_start=True, cap_end=True)
    # bottom and top metal rims
    mb.torus((0, -0.064, 0), (0, 1, 0), R + 0.0005, 0.0042, DS, n=22, m=7)
    mb.torus((0, 0.064, 0), (0, 1, 0), R + 0.0003, 0.0040, DS, n=22, m=7)
    mb.torus((0, 0.070, 0), (0, 1, 0), 0.0225, 0.0030, ST, n=18, m=5)
    # colored smoke identification band
    mb.loft([((0, 0.020, 0), R + 0.0010, R + 0.0010), ((0, 0.024, 0), R + 0.0016, R + 0.0016),
             ((0, 0.046, 0), R + 0.0016, R + 0.0016), ((0, 0.050, 0), R + 0.0010, R + 0.0010)],
            CYAN, n=20, cap_start=False, cap_end=False)
    # thin white pinstripes around band edges
    for yy in (0.0225, 0.0475):
        mb.torus((0, yy, 0), (0, 1, 0), R + 0.0020, 0.0013, WHITE, n=22, m=5)
    # body embossed ribs / grip grooves (lower and middle)
    for yy in (-0.046, -0.034, -0.010, 0.004):
        mb.torus((0, yy, 0), (0, 1, 0), R + 0.0008, 0.0016, M("PolymerGrey"), n=22, m=5)
    # instruction label plate on back/front lower
    rounded_box(mb, (0, -0.020, R + 0.0005), (0.026, 0.028, 0.003), 0.003, M("PolymerGrey"))
    for i in range(3):
        mb.box((0, -0.011 - i * 0.008, R + 0.0024), (0.018 - i * 0.003, 0.003, 0.0015), WHITE)
    # bottom cap detail
    mb.loft([((0, -0.090, 0), 0.018, 0.018), ((0, -0.083, 0), 0.022, 0.022)], DS, n=14, cap_start=True, cap_end=True)

    # ---- fuse assembly ----
    y_cap = _fuse_top(mb, 0.070, base_r=0.0150, top_r=0.0155)
    # slim spoon hugging the canister front
    spoon_path = [(0.003, y_cap + 0.004), (0.003, y_cap + 0.013), (0.009, y_cap + 0.019),
                  (0.019, y_cap + 0.013), (0.027, y_cap - 0.004), (0.033, y_cap - 0.022),
                  (0.0356, 0.076), (0.0356, 0.056), (0.0356, 0.034), (0.0356, 0.012),
                  (0.0356, -0.012), (0.0356, -0.034), (0.0382, -0.050)]
    _spoon(mb, spoon_path, cy_core=-0.004, width=0.0125, thick=0.0040, mat=DS)
    tube_x(mb, -0.012, 0.012, y_cap - 0.003, 0.011, 0.0052, ST, n=10)
    # pin ring on right
    _pin_ring(mb, (0.040, y_cap - 0.012, -0.008), major=0.016)
    capsule(mb, (0.024, y_cap - 0.010, -0.004), (0.010, y_cap - 0.010, 0.001), 0.0022, ST, 0.0022, n=6)
    capsule(mb, (0.024, y_cap - 0.015, -0.004), (0.010, y_cap - 0.015, 0.001), 0.0022, ST, 0.0022, n=6)
    # bottom hex nut / filler plug
    mb.loft([((0, -0.104, 0), 0.015, 0.015), ((0, -0.090, 0), 0.017, 0.017)], BL, n=6, cap_start=True, cap_end=True)
    # warning band hatch markers on cyan band (front)
    for i in range(5):
        mb.box((-0.014 + i * 0.007, 0.035, R + 0.0024), (0.0025, 0.016, 0.0014), WHITE, rot=(0, 0, 25))

    return mb


# ===========================================================================
# Flash grenade (perforated flashbang canister)
# ===========================================================================
def build_flash():
    _extra_mats()
    mb = MeshBuilder("Weapon_FlashGrenade")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    MET, WHT, YEL = M("FlashMetal"), M("FlashWhite"), M("Yellow")
    R = 0.0275

    # ---- main perforated body ----
    mb.loft([((0, -0.074, 0), 0.0250, 0.0250), ((0, -0.066, 0), R, R), ((0, 0.050, 0), R, R),
             ((0, 0.062, 0), 0.0262, 0.0262), ((0, 0.070, 0), 0.0210, 0.0210)], MET, n=20, cap_start=True, cap_end=True)
    # end collars (thick machined rims)
    for yy, rr in ((-0.068, 0.0292), (0.064, 0.0292)):
        mb.loft([((0, yy - 0.007, 0), rr * 0.94, rr * 0.94), ((0, yy - 0.004, 0), rr, rr),
                 ((0, yy + 0.004, 0), rr, rr), ((0, yy + 0.007, 0), rr * 0.94, rr * 0.94)],
                DS, n=20, cap_start=True, cap_end=True)
    # knurled rings on collars
    for yy in (-0.072, -0.064, 0.060, 0.068):
        mb.torus((0, yy, 0), (0, 1, 0), 0.0295, 0.0018, BL, n=22, m=5)
    # hazard bands: yellow near top & bottom (below collars)
    for yc in (-0.050, 0.044):
        mb.loft([((0, yc - 0.008, 0), R + 0.0008, R + 0.0008), ((0, yc - 0.005, 0), R + 0.0014, R + 0.0014),
                 ((0, yc + 0.005, 0), R + 0.0014, R + 0.0014), ((0, yc + 0.008, 0), R + 0.0008, R + 0.0008)],
                YEL, n=20, cap_start=False, cap_end=False)
        for k in range(10):
            a = 2 * math.pi * k / 10 + 0.16
            cx, cz = math.sin(a) * (R + 0.0020), math.cos(a) * (R + 0.0020)
            mb.box((cx, yc, cz), (0.0045, 0.012, 0.0020), BK, rot=(0, math.degrees(a), 0))
    # ventilation holes: staggered radial dark wells
    rows = [(-0.026, 0.0), (-0.004, 0.5), (0.018, 0.0)]
    for yy, phase in rows:
        for k in range(8):
            a = 2 * math.pi * k / 8 + phase + 0.25
            dx, dz = math.sin(a), math.cos(a)
            p0 = (dx * (R - 0.006), yy, dz * (R - 0.006))
            p1 = (dx * (R + 0.0018), yy, dz * (R + 0.0018))
            mb.loft([(p0, 0.0058, 0.0058), (p1, 0.0062, 0.0062)], BK, n=10, cap_start=True, cap_end=True)
            mb.loft([((dx * (R + 0.0010), yy, dz * (R + 0.0010)), 0.0076, 0.0076),
                     ((dx * (R - 0.0008), yy, dz * (R - 0.0008)), 0.0080, 0.0080)],
                    DS, n=10, cap_start=False, cap_end=False)
    # vertical reinforcement ribs between hole columns
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.25 + math.pi / 8
        dx, dz = math.sin(a), math.cos(a)
        mb.box((dx * (R + 0.0012), -0.002, dz * (R + 0.0012)), (0.005, 0.086, 0.004), DS, rot=(0, math.degrees(a), 0))

    # ---- hex base plug ----
    mb.loft([((0, -0.098, 0), 0.019, 0.019), ((0, -0.074, 0), 0.021, 0.021)], DS, n=6, cap_start=True, cap_end=True)
    mb.loft([((0, -0.108, 0), 0.014, 0.014), ((0, -0.096, 0), 0.016, 0.016)], BL, n=6, cap_start=True, cap_end=True)
    mb.ellipsoid((0, -0.110, 0), (0.008, 0.003, 0.008), ST, n=10, m=4)

    # ---- fuse assembly & spoon ----
    y_cap = _fuse_top(mb, 0.070, base_r=0.0155, top_r=0.0165)
    spoon_path = [(0.003, y_cap + 0.004), (0.003, y_cap + 0.013), (0.009, y_cap + 0.019),
                  (0.019, y_cap + 0.013), (0.027, y_cap - 0.004), (0.033, y_cap - 0.022),
                  (0.0350, 0.076), (0.0350, 0.056), (0.0350, 0.034), (0.0350, 0.012),
                  (0.0350, -0.012), (0.0350, -0.034), (0.0350, -0.046), (0.0376, -0.056)]
    _spoon(mb, spoon_path, cy_core=-0.004, width=0.0125, thick=0.0040, mat=DS)
    tube_x(mb, -0.012, 0.012, y_cap - 0.003, 0.011, 0.0052, ST, n=10)
    _pin_ring(mb, (0.040, y_cap - 0.012, -0.008), major=0.016)
    capsule(mb, (0.024, y_cap - 0.010, -0.004), (0.010, y_cap - 0.010, 0.001), 0.0022, ST, 0.0022, n=6)
    capsule(mb, (0.024, y_cap - 0.015, -0.004), (0.010, y_cap - 0.015, 0.001), 0.0022, ST, 0.0022, n=6)
    # white identification stripe near top collar
    mb.loft([((0, 0.050, 0), R + 0.0018, R + 0.0018), ((0, 0.056, 0), R + 0.0018, R + 0.0018)],
            WHT, n=20, cap_start=False, cap_end=False)

    return mb
