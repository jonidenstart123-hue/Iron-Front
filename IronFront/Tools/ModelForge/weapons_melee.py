"""
ModelForge melee weapon generators: Karambit, Butterfly, M9 bayonet, Kunai.
Original stylized hard-surface models.
Knife convention: +Z = tip, +Y = spine side, +X = thickness. Handles extend toward -Z.
"""
import math
from mesh import MeshBuilder, rounded_rect, rot_euler
from wk import (setup_materials, M, side, rounded_side, rounded_box, bevel_box_y, tube_z, tube_x, tube_y,
                capsule, screw, grip_texture_strips)


# ===========================================================================
# Karambit
# ===========================================================================
def build_karambit():
    setup_materials()
    mb = MeshBuilder("Weapon_Karambit")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    PGR, GRP, RUB = M("PolymerGrey"), M("GripTape"), M("Rubber")

    # ---- hooked talon blade (sickle silhouette, tip sweeping down) ----
    spine = [(0.018, 0.034), (0.050, 0.054), (0.090, 0.070), (0.132, 0.074), (0.170, 0.062),
             (0.198, 0.034), (0.212, -0.004), (0.206, -0.042)]
    inner = [(0.194, -0.036), (0.190, -0.012), (0.172, 0.012), (0.146, 0.026), (0.114, 0.030),
             (0.080, 0.022), (0.052, 0.006), (0.032, -0.004), (0.018, -0.002)]
    blade = spine + inner
    side(mb, blade, 0.0064, DS)
    # bright ground cutting-edge bevel hugging the concave inner curve
    edge_outer = list(reversed(inner))                       # base -> ... -> tip
    edge_grind = [(0.196, -0.034), (0.186, -0.022), (0.180, 0.000), (0.164, 0.021), (0.142, 0.034),
                  (0.114, 0.038), (0.082, 0.030), (0.056, 0.014), (0.036, 0.005), (0.022, 0.006)]
    edge = edge_outer + edge_grind
    side(mb, edge, 0.0072, ST)
    # satin primary grind flat following the spine arc
    fuller = [(0.030, 0.040), (0.058, 0.053), (0.090, 0.063), (0.128, 0.066), (0.160, 0.056),
              (0.184, 0.038), (0.172, 0.035), (0.150, 0.047), (0.122, 0.055), (0.090, 0.054),
              (0.060, 0.044), (0.036, 0.032)]
    side(mb, fuller, 0.0078, ST)
    # dark accent groove inside the grind flat
    groove = [(0.040, 0.044), (0.062, 0.054), (0.090, 0.060), (0.124, 0.062), (0.152, 0.054),
              (0.168, 0.043), (0.162, 0.042), (0.148, 0.051), (0.122, 0.057), (0.090, 0.055),
              (0.062, 0.049), (0.044, 0.040)]
    side(mb, groove, 0.0082, BK)
    # spine jimping near handle (raised teeth)
    for i, (jz, jy) in enumerate(((0.024, 0.037), (0.032, 0.043), (0.040, 0.048), (0.049, 0.052), (0.058, 0.056))):
        mb.box((0, jy + 0.004, jz), (0.010, 0.007, 0.0065), ST, rot=(-32, 0, 0))
    # blade lightening hole near tang (dark disc both sides)
    for s in (-1, 1):
        tube_x(mb, s * 0.0032, s * 0.0050, 0.034, 0.052, 0.0078, BK, n=14)
        mb.torus((s * 0.0048, 0.034, 0.052), (1, 0, 0), 0.0084, 0.0018, ST, n=14, m=4)
        # small spine-side swedge highlight near the hook
        side(mb, [(0.150, 0.058), (0.174, 0.050), (0.196, 0.030), (0.190, 0.028), (0.170, 0.045), (0.150, 0.052)],
             0.0086, BL)

    # ---- bolster / blade collar ----
    bolster = [(-0.020, 0.010), (-0.004, 0.004), (0.024, 0.004), (0.026, 0.046), (-0.004, 0.050), (-0.022, 0.040)]
    side(mb, bolster, 0.030, DS)
    for s in (-1, 1):
        side(mb, [(-0.010, 0.016), (0.016, 0.014), (0.016, 0.034), (-0.010, 0.038)], 0.005, BL, x=s * 0.016)
    # pivot pin
    tube_x(mb, -0.034, 0.034, 0.024, 0.004, 0.010, DS, n=12)
    for s in (-1, 1):
        tube_x(mb, s * 0.034, s * 0.038, 0.024, 0.004, 0.0065, ST, n=10)
        mb.ellipsoid((s * 0.039, 0.024, 0.004), (0.002, 0.003, 0.003), BK, n=8, m=4)

    # ---- curved ergonomic handle ----
    handle = [(-0.128, 0.002), (-0.130, -0.020), (-0.115, -0.036), (-0.085, -0.038), (-0.045, -0.028),
              (-0.008, -0.018), (0.024, -0.012), (0.026, 0.012), (0.000, 0.022), (-0.040, 0.028),
              (-0.085, 0.028), (-0.115, 0.018)]
    side(mb, handle, 0.026, RUB)
    # palm swell insert
    mb.ellipsoid((0, 0.000, -0.056), (0.017, 0.030, 0.052), PGR, n=14, m=6)
    # grip tape side inlays & finger grooves
    for s in (-1, 1):
        side(mb, [(-0.105, -0.024), (-0.088, -0.030), (-0.028, -0.018), (-0.020, 0.012), (-0.048, 0.018),
                  (-0.090, 0.014), (-0.112, 0.000)], 0.006, PGR, x=s * 0.014)
        # raised checkering ribs
        for i in range(4):
            zc = -0.095 + i * 0.018
            yc = -0.010 - i * 0.002
            mb.box((s * 0.0185, yc, zc), (0.0035, 0.028, 0.006), GRP, rot=(12, 0, 0))
        # handle screws
        for zc, yc in ((-0.100, 0.000), (-0.030, 0.005)):
            tube_x(mb, s * 0.016, s * 0.021, yc, zc, 0.007, ST, n=10)
            mb.ellipsoid((s * 0.022, yc, zc), (0.002, 0.004, 0.004), BK, n=8, m=4)
        # finger groove scallops (dark creases)
        for zc in (-0.082, -0.058, -0.034):
            mb.ellipsoid((s * 0.011, -0.024, zc), (0.008, 0.012, 0.010), BK, n=8, m=4)
    # tang connecting to finger ring
    tang = [(-0.112, 0.014), (-0.140, 0.012), (-0.162, 0.006), (-0.164, -0.022), (-0.140, -0.032), (-0.112, -0.026)]
    side(mb, tang, 0.020, DS)
    side(mb, [(-0.128, 0.008), (-0.150, 0.004), (-0.150, -0.016), (-0.128, -0.020)], 0.024, ST)
    # finger ring (lies in blade plane YZ)
    ring_c = (0.0, -0.016, -0.178)
    mb.torus(ring_c, (1, 0, 0), 0.028, 0.0085, PGR, n=20, m=8)
    mb.torus(ring_c, (1, 0, 0), 0.0195, 0.0050, DS, n=18, m=6)
    # textured outer ring segments
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.35
        cy = ring_c[1] + math.cos(a) * 0.028
        cz = ring_c[2] + math.sin(a) * 0.028
        mb.ellipsoid((0, cy, cz), (0.011, 0.007, 0.007), GRP, n=8, m=4)

    return mb


# ===========================================================================
# Butterfly knife (balisong)
# ===========================================================================
def build_butterfly():
    setup_materials()
    mb = MeshBuilder("Weapon_Butterfly")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    TAN, TD = M("Tan"), M("TanDark")
    RUB = M("Rubber")

    # ---- clip-point blade ----
    blade = [(0.265, 0.034), (0.242, 0.046), (0.211, 0.048), (0.180, 0.042), (0.120, 0.044),
             (0.055, 0.040), (0.030, 0.036), (0.030, -0.012), (0.050, -0.010), (0.070, -0.002),
             (0.110, 0.004), (0.160, 0.010), (0.205, 0.018), (0.236, 0.026)]
    side(mb, blade, 0.0064, ST)
    # bright edge bevel along the cutting edge
    edge = [(0.030, -0.012), (0.050, -0.010), (0.070, -0.002), (0.110, 0.004), (0.160, 0.010),
            (0.205, 0.018), (0.236, 0.026), (0.265, 0.034), (0.250, 0.036), (0.232, 0.032),
            (0.202, 0.026), (0.158, 0.019), (0.108, 0.013), (0.070, 0.007), (0.050, 0.001), (0.030, -0.002)]
    side(mb, edge, 0.0072, M("White"))
    # dark fuller groove + satin spine grind line
    for s in (-1, 1):
        side(mb, [(0.070, 0.026), (0.190, 0.030), (0.200, 0.026), (0.075, 0.021)], 0.0078, BL, x=0.0)
    # clip swedge grind (top clip)
    side(mb, [(0.215, 0.046), (0.245, 0.044), (0.263, 0.036), (0.250, 0.036), (0.236, 0.041), (0.214, 0.041)], 0.0080, M("White"))
    # spine jimping near tang
    for i in range(5):
        mb.box((0, 0.044, 0.040 + i * 0.008), (0.0085, 0.005, 0.005), DS)
    # tang (hidden between handles) + tang pins
    side(mb, [(0.034, 0.036), (0.034, -0.012), (-0.020, -0.008), (-0.016, 0.030)], 0.008, DS)
    for z in (-0.002, 0.022):
        tube_x(mb, -0.028, 0.028, 0.018, z, 0.0075, ST, n=10)
    # small blade stop pin
    tube_x(mb, -0.030, 0.030, 0.024, 0.032, 0.0055, DS, n=8)

    # ---- two handles (safe handle tan, bite handle dark grey) ----
    for s, hmat, accent, hx in ((-1, TAN, TD, -0.017), (1, M("PolymerGrey"), DS, 0.017)):
        prof = [(-0.248, 0.020), (-0.250, 0.010), (-0.240, 0.000), (-0.030, -0.006), (-0.012, -0.004),
                (-0.010, 0.034), (-0.028, 0.042), (-0.210, 0.044), (-0.238, 0.036)]
        side(mb, prof, 0.020, hmat, x=hx)
        # inner channel / skeleton cut-outs on outer faces
        for sx in (-1, 1):
            ox = hx + sx * 0.0106
            for zc, ln in ((-0.190, 0.052), (-0.120, 0.060), (-0.056, 0.034)):
                side(mb, [(zc - ln * 0.5, 0.008), (zc + ln * 0.5, 0.008), (zc + ln * 0.5 + 0.006, 0.030),
                          (zc - ln * 0.5 + 0.006, 0.030)], 0.0030, BK if sx > 0 else accent, x=ox)
                side(mb, [(zc - ln * 0.5 + 0.006, 0.012), (zc + ln * 0.5 + 0.004, 0.012),
                          (zc + ln * 0.5 + 0.008, 0.026), (zc - ln * 0.5 + 0.008, 0.026)], 0.0034, BL if hmat == TAN else BK, x=ox + sx * 0.0004)
            # raised traction grooves near pommel
            for k in range(4):
                mb.box((ox + sx * 0.0014, 0.035, -0.225 + k * 0.010), (0.003, 0.012, 0.005), accent)
            # pivot screw with torx
            tube_x(mb, hx + sx * 0.010, hx + sx * 0.017, 0.016, -0.006, 0.011, ST, n=12)
            mb.ellipsoid((hx + sx * 0.018, 0.016, -0.006), (0.002, 0.0055, 0.0055), BK, n=8, m=4)
            # pivot collar ring
            mb.torus((hx + sx * 0.0115, 0.016, -0.006), (1, 0, 0), 0.011, 0.0025, DS, n=12, m=4)
        # handle edge liners (thin steel strips)
        side(mb, [(-0.240, 0.016), (-0.238, 0.004), (-0.030, -0.002), (-0.020, 0.004), (-0.024, 0.010), (-0.238, 0.020)], 0.0208, DS, x=hx)
        # tang horns
        side(mb, [(-0.012, 0.034), (0.004, 0.038), (0.012, 0.030), (-0.008, 0.022)], 0.020, hmat, x=hx)
        # washer at pivot
        tube_x(mb, hx - 0.013, hx + 0.013, 0.016, -0.006, 0.014, BL, n=12)
        tube_x(mb, hx - 0.015, hx + 0.015, 0.016, -0.006, 0.011, ST, n=12)
    # latch at the safe handle tail
    side(mb, [(-0.256, 0.012), (-0.240, 0.010), (-0.240, 0.022), (-0.256, 0.020)], 0.010, ST, x=-0.017)
    mb.ellipsoid((-0.017, 0.016, -0.258), (0.007, 0.008, 0.008), DS, n=8, m=4)

    return mb


# ===========================================================================
# M9 bayonet
# ===========================================================================
def build_m9():
    setup_materials()
    mb = MeshBuilder("Weapon_M9")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    PGR, GRP, OLV = M("PolymerGrey"), M("GripTape"), M("OliveDark")

    # ---- clip-point blade ----
    blade = [(0.005, 0.030), (0.190, 0.031), (0.225, 0.033), (0.255, 0.022), (0.298, 0.004),
             (0.282, -0.010), (0.232, -0.022), (0.155, -0.030), (0.052, -0.034), (0.005, -0.034)]
    side(mb, blade, 0.0066, DS)
    # bright bevel along cutting edge
    edge = [(0.005, -0.034), (0.052, -0.034), (0.155, -0.030), (0.232, -0.022), (0.282, -0.010),
            (0.298, 0.004), (0.284, 0.002), (0.270, -0.002), (0.228, -0.013), (0.154, -0.021),
            (0.054, -0.025), (0.005, -0.025)]
    side(mb, edge, 0.0074, ST)
    # clip point swedge (top bright grind)
    swedge = [(0.225, 0.033), (0.255, 0.022), (0.298, 0.004), (0.290, 0.004), (0.254, 0.017), (0.228, 0.028)]
    side(mb, swedge, 0.0074, ST)
    # fuller groove on both sides
    for s in (-1, 1):
        side(mb, [(0.040, 0.014), (0.205, 0.016), (0.205, 0.003), (0.040, 0.001)], 0.0074, BL)
        side(mb, [(0.050, 0.012), (0.198, 0.014), (0.198, 0.006), (0.050, 0.004)], 0.0080, DS)
    # spine saw teeth near guard
    for i in range(8):
        z0 = 0.040 + i * 0.016
        prof = [(z0, 0.030), (z0 + 0.013, 0.030), (z0 + 0.012, 0.040), (z0 + 0.003, 0.036)]
        side(mb, prof, 0.0082, DS)
    # wire-cutter / lanyard hole with metal grommet
    for s in (-1, 1):
        tube_x(mb, s * 0.0038, s * 0.0058, 0.006, 0.023, 0.0105, BK, n=14)
        mb.torus((s * 0.0052, 0.006, 0.023), (1, 0, 0), 0.0112, 0.0022, ST, n=14, m=4)

    # ---- crossguard with muzzle ring ----
    guard = [(-0.014, -0.068), (0.014, -0.068), (0.018, -0.036), (0.020, 0.010), (0.014, 0.048),
             (0.006, 0.062), (-0.012, 0.058), (-0.018, 0.028), (-0.018, -0.032)]
    side(mb, guard, 0.034, DS)
    # muzzle ring
    mb.torus((0.0, 0.056, 0.002), (0, 0, 1), 0.0155, 0.0062, DS, n=18, m=7)
    mb.torus((0.0, 0.056, 0.002), (0, 0, 1), 0.0108, 0.0026, ST, n=18, m=5)
    # bayonet lug slot / crossguard pins
    for s in (-1, 1):
        side(mb, [(-0.006, 0.006), (0.012, 0.004), (0.010, 0.028), (-0.008, 0.030)], 0.006, BL, x=s * 0.018)
        mb.box((s * 0.018, 0.018, 0.002), (0.005, 0.014, 0.014), BK)

    # ---- ribbed handle ----
    # base grip core (loft along Z at y=-0.010)
    mb.loft([((0, -0.010, -0.148), 0.022, 0.026), ((0, -0.010, -0.138), 0.026, 0.031),
             ((0, -0.010, -0.120), 0.023, 0.028), ((0, -0.010, -0.060), 0.022, 0.026),
             ((0, -0.010, -0.030), 0.024, 0.029), ((0, -0.010, -0.016), 0.026, 0.032)],
            GRP, n=14, cap_start=True, cap_end=True)
    # raised ribbed grip bands
    for i in range(8):
        zc = -0.136 + i * 0.0155
        rr = 1.0 + 0.04 * math.sin(i * 0.9)
        mb.loft([((0, -0.010, zc - 0.0065), 0.0245 * rr, 0.0290 * rr),
                 ((0, -0.010, zc - 0.0020), 0.0275 * rr, 0.0330 * rr),
                 ((0, -0.010, zc + 0.0020), 0.0275 * rr, 0.0330 * rr),
                 ((0, -0.010, zc + 0.0065), 0.0245 * rr, 0.0290 * rr)],
                OLV, n=14, cap_start=False, cap_end=False)
    # side grip flats + center screw
    for s in (-1, 1):
        side(mb, [(-0.135, -0.030), (-0.095, -0.026), (-0.050, -0.024), (-0.030, -0.028), (-0.032, -0.002),
                  (-0.070, 0.010), (-0.120, 0.008), (-0.138, -0.010)], 0.004, PGR, x=s * 0.0265)
        mb.torus((s * 0.029, -0.010, -0.078), (1, 0, 0), 0.010, 0.0026, DS, n=12, m=4)
    # handguard collar
    mb.loft([((0, -0.010, -0.022), 0.028, 0.034), ((0, -0.010, -0.008), 0.030, 0.036),
             ((0, -0.010, -0.002), 0.026, 0.031)], DS, n=14, cap_start=True, cap_end=True)

    # ---- pommel & bayonet latch ----
    rounded_side(mb, -0.172, -0.146, -0.046, 0.026, 0.010, 0.048, DS)
    rounded_side(mb, -0.178, -0.168, -0.040, 0.020, 0.006, 0.040, BL)
    # latch lever on top of pommel
    side(mb, [(-0.160, 0.026), (-0.108, 0.030), (-0.100, 0.040), (-0.150, 0.044), (-0.166, 0.036)], 0.016, ST)
    side(mb, [(-0.154, 0.040), (-0.110, 0.042), (-0.108, 0.050), (-0.148, 0.052)], 0.012, DS)
    tube_x(mb, -0.026, 0.026, 0.030, -0.150, 0.008, ST, n=10)
    # lanyard hole in pommel
    for s in (-1, 1):
        tube_x(mb, s * 0.022, s * 0.027, -0.026, -0.164, 0.008, BK, n=10)
        mb.torus((s * 0.0245, -0.026, -0.164), (1, 0, 0), 0.0085, 0.002, ST, n=10, m=4)

    return mb


# ===========================================================================
# Kunai
# ===========================================================================
def build_kunai():
    setup_materials()
    mb = MeshBuilder("Weapon_Kunai")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    PGR, GRP, TD = M("PolymerGrey"), M("GripTape"), M("TanDark")

    # ---- diamond-section leaf blade (n=4 loft gives a true rhombic cross-section) ----
    secs = [
        ((0, 0, 0.002), 0.0075, 0.018),
        ((0, 0, 0.020), 0.0095, 0.028),
        ((0, 0, 0.042), 0.0105, 0.034),
        ((0, 0, 0.072), 0.0098, 0.033),
        ((0, 0, 0.106), 0.0082, 0.026),
        ((0, 0, 0.150), 0.0056, 0.0155),
        ((0, 0, 0.186), 0.0028, 0.0065),
        ((0, 0, 0.206), 0.0005, 0.0010),
    ]
    mb.loft(secs, ST, n=4, cap_start=True, cap_end=True)
    # forged-ridge highlight lines along both side ridges of the diamond section
    for s in (-1, 1):
        for z0, z1, rx in ((0.016, 0.072, 0.0092), (0.072, 0.150, 0.0074), (0.150, 0.196, 0.0028)):
            prof = [(z0, 0.0012), (z1, 0.0008), (z1, -0.0008), (z0, -0.0012)]
            side(mb, prof, 0.0018, M("White"), x=s * rx)
    # small forged notch choil near guard
    for s in (-1, 1):
        mb.box((s * 0.0075, 0.0, 0.010), (0.004, 0.024, 0.004), BK)

    # ---- guard / habaki collar ----
    mb.loft([((0, 0, -0.028), 0.021, 0.012), ((0, 0, -0.016), 0.026, 0.018),
             ((0, 0, 0.000), 0.022, 0.024), ((0, 0, 0.014), 0.014, 0.022), ((0, 0, 0.020), 0.010, 0.019)],
            DS, n=12, cap_start=True, cap_end=True)
    mb.torus((0, 0, 0.010), (1, 0, 0), 0.025, 0.005, ST, n=16, m=6)  # stylistic guard ring
    # habaki blade collar blade
    mb.loft([((0, 0, 0.016), 0.0105, 0.021), ((0, 0, 0.030), 0.0105, 0.028), ((0, 0, 0.036), 0.0098, 0.029)],
            M("Brass"), n=4, cap_start=False, cap_end=False)

    # ---- wrapped handle ----
    # core wrapped cloth grip with organic tapered profile
    mb.loft([((0, 0, -0.152), 0.013, 0.015), ((0, 0, -0.140), 0.017, 0.020),
             ((0, 0, -0.105), 0.016, 0.019), ((0, 0, -0.070), 0.018, 0.021),
             ((0, 0, -0.040), 0.016, 0.019), ((0, 0, -0.020), 0.015, 0.018)],
            GRP, n=14, cap_start=True, cap_end=True)
    # crisscross wrap bands (alternating cord layers)
    n_wrap = 9
    for i in range(n_wrap):
        zc = -0.140 + i * 0.0132
        yoff = 0.0012 * (1 if i % 2 == 0 else -1)
        mb.loft([((0.0, yoff, zc - 0.0068), 0.0150, 0.0180), ((0.0, yoff, zc - 0.0025), 0.0190, 0.0225),
                 ((0.0, yoff, zc + 0.0025), 0.0190, 0.0225), ((0.0, yoff, zc + 0.0068), 0.0150, 0.0180)],
                TD if i % 2 == 0 else PGR, n=12, cap_start=False, cap_end=False)
    # mekugi pin
    tube_x(mb, -0.024, 0.024, 0.0, -0.090, 0.004, ST, n=8)
    # fuchi collar at top of grip
    mb.loft([((0, 0, -0.030), 0.019, 0.017), ((0, 0, -0.018), 0.019, 0.017)], DS, n=14, cap_start=True, cap_end=True)

    # ---- pommel neck + ring ----
    mb.loft([((0, 0, -0.176), 0.0085, 0.010), ((0, 0, -0.160), 0.0105, 0.012), ((0, 0, -0.148), 0.014, 0.015)],
            DS, n=12, cap_start=True, cap_end=True)
    ring_c = (0.0, 0.0, -0.202)
    mb.torus(ring_c, (1, 0, 0), 0.024, 0.0060, DS, n=20, m=7)
    # cord-wrapped section of the ring
    for i in range(3):
        a = -0.7 + i * 0.45
        cy = math.cos(a) * 0.024
        cz = ring_c[2] + math.sin(a) * 0.024
        mb.ellipsoid((0, cy, cz), (0.0085, 0.006, 0.006), TD, n=8, m=4)
    # small tassel tied to ring (two short cloth tails)
    capsule(mb, (0.004, -0.024, -0.212), (0.010, -0.070, -0.222), 0.0030, M("Red"), 0.0022, n=6)
    capsule(mb, (0.002, -0.026, -0.208), (0.004, -0.056, -0.198), 0.0026, M("Red"), 0.0018, n=6)
    mb.ellipsoid((0.0, -0.025, -0.208), (0.006, 0.006, 0.006), TD, n=8, m=4)

    return mb
