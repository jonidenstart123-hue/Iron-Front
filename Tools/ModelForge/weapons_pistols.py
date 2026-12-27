"""
ModelForge pistol generators: DesertEagle, USP, G22, P350.
Original stylized hard-surface sidearms (+Z = muzzle, +Y = up).
"""
import math
from mesh import MeshBuilder, rounded_rect, rot_euler
from wk import (setup_materials, M, side, rounded_side, rounded_box, bevel_box_y, tube_z, tube_x, tube_y,
                capsule, barrel, muzzle_brake, picatinny, rail_under, rail_side, front_sight, rear_sight,
                trigger_group, screw, pistol_grip, grip_texture_strips)


def serrations(mb, x_half, z0, z1, y0, y1, count, mat, slant=16.0, thick=0.003, depth=0.008):
    """Slanted cocking serration blocks on both sides of a slide."""
    for s in (-1, 1):
        for i in range(count):
            t = i / max(1, count - 1)
            z = z0 + (z1 - z0) * t
            yc = (y0 + y1) * 0.5
            mb.box((s * (x_half + thick * 0.3), yc, z), (thick * 2.0, (y1 - y0), depth), mat, rot=(0, -slant, 0))


# ===========================================================================
# Desert Eagle (large-frame gas pistol)
# ===========================================================================
def build_deserteagle():
    setup_materials()
    mb = MeshBuilder("Weapon_DesertEagle")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    BY = 0.084  # bore axis

    # ---- barrel housing / slide (two-tone polished steel) ----
    slide = [(-0.086, 0.058), (-0.086, 0.106), (-0.062, 0.114), (0.040, 0.114), (0.180, 0.112),
             (0.208, 0.106), (0.218, 0.094), (0.218, 0.064), (0.200, 0.056), (0.060, 0.058), (-0.020, 0.058)]
    side(mb, slide, 0.042, ST)
    # faceted top barrel rib / gas tube shroud
    side(mb, [(0.060, 0.112), (0.176, 0.111), (0.204, 0.102), (0.206, 0.090), (0.060, 0.094)], 0.026, ST)
    side(mb, [(0.075, 0.114), (0.165, 0.113), (0.190, 0.106), (0.076, 0.108)], 0.020, DS)
    # side flutes on barrel housing
    for s in (-1, 1):
        side(mb, [(0.082, 0.068), (0.188, 0.070), (0.188, 0.084), (0.082, 0.082)], 0.006, M("PolymerGrey"), x=s * 0.021)
        side(mb, [(0.088, 0.072), (0.182, 0.074), (0.182, 0.080), (0.088, 0.078)], 0.007, DS, x=s * 0.021)
    # barrel muzzle (large bore) + top muzzle brake ports
    tube_z(mb, 0.206, 0.232, BY, 0.0155, DS, n=14)
    mb.loft([((0, BY, 0.230), 0.0125, 0.0125), ((0, BY, 0.2345), 0.0115, 0.0115)], BK, n=14, cap_start=False, cap_end=True)
    for i in range(3):
        z = 0.196 + i * 0.009
        mb.box((0, 0.116, z), (0.026, 0.008, 0.005), BK)
    # top rail section ahead of rear sight
    picatinny(mb, 0.020, 0.190, 0.114, width=0.028, mat=DS, pitch=0.010, gap=0.003, base_h=0.007, tooth_h=0.006)
    # rear sight + front sight blade
    rear_sight(mb, -0.068, 0.112, base=0.012, height=0.022, mat=DS, kind="flip")
    front_sight(mb, 0.204, 0.108, base=0.010, post=0.026, mat=DS, wings=True, width=0.016)
    # rear slide serrations (both sides)
    serrations(mb, 0.021, -0.075, -0.030, 0.068, 0.104, 5, BK, slant=10, depth=0.006)
    # rear slide cap + safety
    side(mb, [(-0.094, 0.064), (-0.084, 0.060), (-0.084, 0.106), (-0.094, 0.100)], 0.034, DS)
    # side accent stripe (gold/copper accent)
    for s in (-1, 1):
        side(mb, [(-0.050, 0.062), (0.058, 0.062), (0.058, 0.068), (-0.050, 0.068)], 0.005, M("Copper"), x=s * 0.022)
    # ejection port (right)
    mb.box((0.021, 0.088, 0.046), (0.006, 0.022, 0.060), BK)
    mb.box((0.023, 0.098, 0.046), (0.006, 0.007, 0.064), ST)

    # ---- frame ----
    frame = [(-0.080, 0.058), (-0.078, 0.018), (-0.040, 0.008), (0.020, 0.006), (0.050, -0.002),
             (0.150, 0.000), (0.166, 0.012), (0.176, 0.030), (0.176, 0.058), (0.060, 0.060), (-0.020, 0.060)]
    side(mb, frame, 0.036, DS)
    # dust cover rail (under barrel)
    rail_under(mb, 0.085, 0.168, 0.000, width=0.026, mat=DS, pitch=0.011, tooth_h=0.006)
    # frame rail accent
    for s in (-1, 1):
        side(mb, [(0.060, 0.022), (0.150, 0.022), (0.156, 0.036), (0.060, 0.036)], 0.005, BL, x=s * 0.019)
    # slide stop lever (left) and takedown pin
    side(mb, [(-0.020, 0.044), (0.045, 0.044), (0.055, 0.052), (0.045, 0.060), (-0.020, 0.060)], 0.008, ST, x=-0.024)
    mb.box((-0.030, 0.052, 0.032), (0.010, 0.014, 0.024), DS)
    # safety lever at rear left
    side(mb, [(-0.066, 0.038), (-0.028, 0.040), (-0.026, 0.050), (-0.062, 0.056)], 0.008, BL, x=-0.024)
    # hammer
    side(mb, [(-0.092, 0.068), (-0.084, 0.060), (-0.078, 0.068), (-0.086, 0.090), (-0.098, 0.092)], 0.016, DS)
    mb.ellipsoid((-0.094, 0.090, 0.0), (0.010, 0.012, 0.008), ST, n=8, m=4)
    # mag release button (left)
    tube_x(mb, -0.028, -0.018, 0.022, 0.004, 0.009, ST, n=10)

    # ---- trigger group ----
    trigger_group(mb, z=0.022, y_top=0.006, guard_len=0.078, guard_depth=0.046, guard_mat=DS, trigger_mat=ST)

    # ---- grip ----
    pistol_grip(mb, (-0.056, 0.008), length=0.118, back_lean=0.034, width=0.050, depth_top=0.066, depth_bot=0.060,
                mat_frame=M("Rubber"), mat_panel=DS, cap=ST, sections=6)
    # finger groove ridges + medallion
    for i in range(3):
        t = 0.24 + i * 0.21
        y = 0.008 - 0.118 * t
        z = -0.056 - 0.034 * (t ** 1.25) + (0.066 + (0.060 - 0.066) * t) * 0.46
        capsule(mb, (0, y + 0.009, z), (0, y - 0.009, z + 0.001), 0.010, M("Rubber"), 0.010, n=8)
    for s in (-1, 1):
        mb.torus((s * 0.027, -0.048, -0.069), (1, 0, 0), 0.014, 0.004, M("Copper"), n=12, m=5)
        mb.ellipsoid((s * 0.027, -0.048, -0.069), (0.004, 0.012, 0.012), DS, n=8, m=4)
    # magazine base plate
    mb.box((0, -0.116, -0.090), (0.052, 0.012, 0.070), DS)
    mb.box((0, -0.124, -0.092), (0.056, 0.006, 0.064), ST)

    # ---- extra gas-system details ----
    tube_z(mb, 0.060, 0.200, 0.096, 0.007, DS, n=10)
    mb.box((0, 0.056, 0.045), (0.022, 0.008, 0.055), BL)

    return mb


# ===========================================================================
# USP (polymer-frame service pistol)
# ===========================================================================
def build_usp():
    setup_materials()
    mb = MeshBuilder("Weapon_USP")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    POLY = M("Polymer")
    BY = 0.076

    # ---- slide ----
    slide = [(-0.072, 0.058), (-0.072, 0.096), (-0.058, 0.103), (0.052, 0.103), (0.128, 0.100),
             (0.152, 0.088), (0.156, 0.074), (0.150, 0.060), (0.060, 0.057), (-0.020, 0.057)]
    side(mb, slide, 0.034, BL)
    # slide top flat + chamfer line
    side(mb, [(-0.060, 0.101), (0.125, 0.099), (0.146, 0.088), (0.060, 0.090), (-0.060, 0.092)], 0.026, DS)
    for s in (-1, 1):
        side(mb, [(-0.072, 0.080), (0.150, 0.080), (0.152, 0.086), (-0.072, 0.087)], 0.004, DS, x=s * 0.017)
    serrations(mb, 0.017, -0.060, -0.018, 0.064, 0.094, 6, BK, slant=12, depth=0.006)
    # front serrations (subtle)
    serrations(mb, 0.017, 0.118, 0.144, 0.068, 0.088, 3, BL, slant=12, depth=0.005)
    # ejection port + extractor
    mb.box((0.017, 0.081, 0.040), (0.006, 0.018, 0.052), BK)
    mb.box((0.019, 0.089, 0.040), (0.006, 0.006, 0.060), ST)
    mb.box((0.018, 0.091, 0.076), (0.007, 0.008, 0.024), ST)

    # ---- barrel & recoil guide rod ----
    tube_z(mb, 0.150, 0.170, BY, 0.0105, DS, n=14)
    mb.loft([((0, BY, 0.168), 0.0085, 0.0085), ((0, BY, 0.172), 0.0075, 0.0075)], BK, n=14, cap_start=False, cap_end=True)
    mb.loft([((0, BY, 0.1665), 0.0091, 0.0091), ((0, BY, 0.1695), 0.0087, 0.0087)], ST, n=14, cap_start=False, cap_end=True)
    tube_z(mb, 0.146, 0.158, 0.062, 0.006, ST, n=8)

    # ---- polymer frame ----
    frame = [(-0.078, 0.058), (-0.076, 0.014), (-0.050, 0.006), (0.020, 0.004), (0.045, -0.002),
             (0.142, 0.004), (0.162, 0.018), (0.170, 0.036), (0.170, 0.058), (0.060, 0.060), (-0.030, 0.060)]
    side(mb, frame, 0.036, POLY)
    # textured frame panel
    for s in (-1, 1):
        side(mb, [(0.058, 0.016), (0.138, 0.020), (0.148, 0.040), (0.058, 0.040)], 0.005, M("PolymerGrey"), x=s * 0.019)
        for z in (0.072, 0.092, 0.112, 0.132):
            mb.box((s * 0.021, 0.028, z), (0.004, 0.016, 0.012), POLY)
    # accessory rail under dust cover
    rail_under(mb, 0.074, 0.162, 0.010, width=0.026, mat=POLY, pitch=0.012, tooth_h=0.007)
    # front frame hook / rail cross slot
    mb.box((0, 0.016, 0.160), (0.030, 0.022, 0.014), POLY)
    # ambidextrous slide release / lever on left
    side(mb, [(-0.018, 0.044), (0.040, 0.046), (0.050, 0.054), (0.040, 0.062), (-0.018, 0.060)], 0.008, ST, x=-0.023)
    mb.box((-0.026, 0.054, 0.030), (0.012, 0.014, 0.020), DS)
    # takedown pin & rail pins
    screw(mb, -0.020, 0.020, 0.050, 0.008, "x", DS)
    screw(mb, 0.020, 0.020, 0.050, 0.008, "x", DS)
    # hammer with ring
    side(mb, [(-0.086, 0.072), (-0.074, 0.064), (-0.068, 0.076), (-0.080, 0.094), (-0.090, 0.090)], 0.014, DS)
    mb.torus((-0.090, 0.096, 0.0), (1, 0, 0), 0.009, 0.004, ST, n=10, m=5)
    # safety / decocker lever (left, rear)
    side(mb, [(-0.060, 0.040), (-0.028, 0.038), (-0.026, 0.050), (-0.058, 0.054)], 0.008, DS, x=-0.023)
    # paddle mag release at rear of trigger guard
    side(mb, [(-0.030, 0.008), (-0.014, 0.010), (-0.012, -0.018), (-0.026, -0.014)], 0.014, DS)

    # ---- sights ----
    rear_sight(mb, -0.062, 0.103, base=0.010, height=0.018, mat=DS, kind="flip")
    front_sight(mb, 0.142, 0.098, base=0.009, post=0.021, mat=DS, wings=True, width=0.015)

    # ---- trigger ----
    trigger_group(mb, z=0.020, y_top=0.006, guard_len=0.078, guard_depth=0.048, guard_mat=POLY, trigger_mat=DS)
    # trigger safety tab
    capsule(mb, (0, -0.012, 0.024), (0, -0.030, 0.023), 0.004, ST, 0.0035, n=6)

    # ---- grip ----
    pistol_grip(mb, (-0.050, 0.006), length=0.108, back_lean=0.026, width=0.046, depth_top=0.062, depth_bot=0.054,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=DS, sections=5)
    # backstrap finger swells and grip stipple dots (sparse)
    for i in range(3):
        t = 0.25 + i * 0.22
        y = 0.006 - 0.108 * t
        z = -0.050 - 0.026 * (t ** 1.25) + (0.062 - 0.008 * t) * 0.48
        capsule(mb, (0, y + 0.008, z), (0, y - 0.008, z + 0.001), 0.009, POLY, 0.009, n=8)
    grip_texture_strips(mb, (-0.050, 0.006), 0.108, 0.026, 0.046, 0.062, 0.054, POLY,
                        rows=5, cols=3, row_frac=0.55, depth_frac=0.66, thick=0.0032)
    # USP-style front slide serration / match trigger accent
    mb.box((0, 0.065, 0.132), (0.004, 0.006, 0.020), ST)
    # magazine floor plate
    mb.box((0, -0.107, -0.083), (0.050, 0.010, 0.066), DS)
    mb.box((0, -0.114, -0.083), (0.054, 0.006, 0.060), BL)

    return mb


# ===========================================================================
# G22 (boxy polymer-frame pistol)
# ===========================================================================
def build_g22():
    setup_materials()
    mb = MeshBuilder("Weapon_G22")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    POLY = M("Polymer")
    BY = 0.076

    # ---- slide (boxy with chamfered nose) ----
    slide = [(-0.072, 0.058), (-0.072, 0.100), (-0.062, 0.105), (0.136, 0.105), (0.152, 0.099),
             (0.162, 0.088), (0.162, 0.064), (0.148, 0.058), (0.060, 0.057), (-0.020, 0.057)]
    side(mb, slide, 0.036, BL)
    # flat top panel + front nose bevel lines
    side(mb, [(-0.062, 0.101), (0.132, 0.101), (0.146, 0.095), (0.060, 0.097), (-0.062, 0.097)], 0.030, DS)
    for s in (-1, 1):
        side(mb, [(-0.070, 0.080), (0.154, 0.080), (0.160, 0.086), (-0.070, 0.086)], 0.004, DS, x=s * 0.0185)
    # rear & front serrations (Glock-style vertical)
    serrations(mb, 0.018, -0.064, -0.024, 0.064, 0.096, 7, BK, slant=4, depth=0.006, thick=0.0025)
    serrations(mb, 0.018, 0.120, 0.150, 0.066, 0.090, 3, BL, slant=4, depth=0.004, thick=0.0025)
    # ejection port, extractor, loaded chamber indicator
    mb.box((0.018, 0.083, 0.042), (0.006, 0.019, 0.052), BK)
    mb.box((0.020, 0.091, 0.042), (0.006, 0.006, 0.060), ST)
    mb.box((0.019, 0.092, 0.074), (0.007, 0.008, 0.022), ST)
    # slide nose cap
    rounded_side(mb, 0.158, 0.166, 0.068, 0.092, 0.004, 0.032, DS)
    # rear slide cover plate
    rounded_side(mb, -0.080, -0.070, 0.066, 0.096, 0.004, 0.026, DS)
    mb.box((0, 0.080, -0.081), (0.010, 0.020, 0.004), ST)

    # ---- barrel ----
    tube_z(mb, 0.158, 0.176, BY, 0.0105, DS, n=14)
    mb.loft([((0, BY, 0.174), 0.0086, 0.0086), ((0, BY, 0.178), 0.0078, 0.0078)], BK, n=14, cap_start=False, cap_end=True)
    mb.loft([((0, BY, 0.173), 0.0092, 0.0092), ((0, BY, 0.1755), 0.0088, 0.0088)], ST, n=14, cap_start=False, cap_end=True)

    # ---- polymer frame ----
    frame = [(-0.082, 0.060), (-0.080, 0.012), (-0.058, 0.002), (0.018, 0.000), (0.050, 0.010),
             (0.146, 0.014), (0.170, 0.024), (0.180, 0.040), (0.178, 0.060), (0.060, 0.060), (-0.030, 0.060)]
    side(mb, frame, 0.036, POLY)
    # distinctive square trigger guard / dust cover block
    rounded_side(mb, 0.042, 0.166, 0.004, 0.042, 0.010, 0.036, POLY)
    # under-barrel rail
    rail_under(mb, 0.084, 0.166, 0.010, width=0.026, mat=POLY, pitch=0.012, tooth_h=0.007)
    # frame texture & trigger pin
    for s in (-1, 1):
        side(mb, [(-0.074, 0.030), (-0.030, 0.030), (-0.030, 0.050), (-0.074, 0.050)], 0.005, M("PolymerGrey"), x=s * 0.019)
        for z in (0.062, 0.082, 0.102, 0.122, 0.142):
            mb.box((s * 0.020, 0.030, z), (0.006, 0.014, 0.012), POLY)
    screw(mb, -0.020, 0.018, 0.050, 0.007, "x", DS)
    screw(mb, -0.020, 0.018, 0.088, 0.007, "x", DS)
    # slide stop lever + takedown tabs
    side(mb, [(-0.004, 0.046), (0.040, 0.044), (0.050, 0.052), (0.038, 0.062), (-0.004, 0.060)], 0.008, ST, x=-0.024)
    side(mb, [(-0.034, 0.042), (-0.012, 0.042), (-0.008, 0.052), (-0.030, 0.056)], 0.008, DS, x=-0.024)
    # reversible mag catch (left)
    mb.box((-0.029, 0.014, 0.004), (0.010, 0.024, 0.020), DS)
    # no external hammer; add backstrap beavertail
    side(mb, [(-0.106, 0.058), (-0.080, 0.060), (-0.074, 0.040), (-0.096, 0.038)], 0.028, POLY)

    # ---- sights ----
    # rear notch sight (block with U)
    mb.box((0, 0.110, -0.058), (0.024, 0.012, 0.024), DS)
    for s in (-1, 1):
        mb.box((s * 0.0085, 0.120, -0.058), (0.007, 0.012, 0.014), DS)
    mb.box((0, 0.111, -0.058), (0.008, 0.006, 0.016), BK)
    # front dot sight
    mb.box((0, 0.110, 0.142), (0.026, 0.012, 0.022), DS)
    mb.box((0, 0.122, 0.142), (0.007, 0.020, 0.012), DS)
    mb.box((0, 0.128, 0.149), (0.0035, 0.0040, 0.002), M("White"))

    # ---- trigger ----
    trigger_group(mb, z=0.024, y_top=0.004, guard_len=0.078, guard_depth=0.050, guard_mat=POLY, trigger_mat=DS)
    # trigger safety blade
    capsule(mb, (0, -0.014, 0.026), (0, -0.034, 0.026), 0.004, BK, 0.0035, n=6)

    # ---- grip ----
    pistol_grip(mb, (-0.052, 0.004), length=0.112, back_lean=0.032, width=0.046, depth_top=0.064, depth_bot=0.056,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=BL, sections=5)
    # backstrap hump
    mb.ellipsoid((0, -0.050, -0.104), (0.021, 0.050, 0.022), POLY, n=12, m=5)
    # grip texture blocks lying flush on the grip sides
    grip_texture_strips(mb, (-0.052, 0.004), 0.112, 0.032, 0.046, 0.064, 0.056, POLY,
                        rows=6, cols=3, row_frac=0.58, depth_frac=0.64, thick=0.0032)
    # backstrap hump (removed to avoid silhouette bump; keep subtle lower swell)
    mb.ellipsoid((0, -0.072, -0.094), (0.020, 0.030, 0.018), POLY, n=12, m=5)
    # mag floor plate with dot
    mb.box((0, -0.119, -0.092), (0.050, 0.010, 0.068), BL)
    mb.box((0, -0.125, -0.092), (0.054, 0.005, 0.060), M("PolymerGrey"))

    return mb


# ===========================================================================
# P350 (tan-frame service pistol with compact optic)
# ===========================================================================
def build_p350():
    setup_materials()
    mb = MeshBuilder("Weapon_P350")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    TAN, TD = M("Tan"), M("TanDark")
    BY = 0.078

    # ---- slide ----
    slide = [(-0.070, 0.060), (-0.070, 0.098), (-0.050, 0.108), (0.040, 0.108), (0.120, 0.106),
             (0.154, 0.096), (0.166, 0.082), (0.162, 0.064), (0.146, 0.058), (0.060, 0.058), (-0.020, 0.058)]
    side(mb, slide, 0.034, DS)
    # stepped upper flat (optic cut area)
    side(mb, [(-0.054, 0.104), (0.070, 0.106), (0.120, 0.104), (0.150, 0.094), (0.080, 0.096), (-0.054, 0.096)], 0.028, BL)
    for s in (-1, 1):
        side(mb, [(-0.070, 0.082), (0.158, 0.082), (0.164, 0.088), (-0.070, 0.088)], 0.004, ST, x=s * 0.017)
    # slide serrations front & rear
    serrations(mb, 0.017, -0.060, -0.026, 0.064, 0.096, 5, BK, slant=14, depth=0.006)
    serrations(mb, 0.017, 0.110, 0.142, 0.068, 0.094, 4, BL, slant=14, depth=0.005)
    # ejection port
    mb.box((0.017, 0.084, 0.046), (0.006, 0.020, 0.052), BK)
    mb.box((0.019, 0.092, 0.046), (0.006, 0.006, 0.058), ST)

    # ---- compact optic (open-emitter reflex sight) ----
    # base + rear housing
    rounded_box(mb, (0, 0.108, -0.008), (0.034, 0.012, 0.058), 0.004, DS)
    mb.box((0, 0.115, -0.028), (0.030, 0.012, 0.014), ST)
    # protective hood: U-shaped frame around glass
    for s in (-1, 1):
        mb.box((s * 0.016, 0.131, 0.005), (0.007, 0.034, 0.016), DS)
    mb.box((0, 0.148, 0.005), (0.036, 0.007, 0.018), DS)
    mb.box((0, 0.1145, 0.005), (0.030, 0.006, 0.014), ST)
    # tilted lens pane
    mb.box((0, 0.131, 0.008), (0.025, 0.030, 0.004), M("Glass"), rot=(-12, 0, 0))
    # reticle
    mb.torus((0, 0.133, 0.014), (0, 0, 1), 0.006, 0.0012, M("Red"), n=12, m=4)
    mb.box((0, 0.133, 0.014), (0.0015, 0.0015, 0.0015), M("Red"))
    # brightness buttons on left
    for z in (-0.020, -0.010):
        mb.box((-0.020, 0.113, z), (0.006, 0.007, 0.007), ST)

    # ---- barrel (threaded + compact compensator) ----
    tube_z(mb, 0.160, 0.178, BY, 0.0115, DS, n=14)
    muzzle_brake(mb, 0.176, 0.206, BY, 0.015, DS, ports=2, n=14)
    # low-profile front sight
    front_sight(mb, 0.152, 0.092, base=0.008, post=0.017, mat=DS, wings=True, width=0.016)

    # ---- frame (tan polymer) ----
    frame = [(-0.078, 0.060), (-0.076, 0.012), (-0.050, 0.002), (0.018, 0.000), (0.050, 0.004),
             (0.144, 0.010), (0.166, 0.022), (0.172, 0.040), (0.172, 0.060), (0.060, 0.062), (-0.030, 0.062)]
    side(mb, frame, 0.036, TAN)
    # two-tone dark panels on dust cover
    for s in (-1, 1):
        side(mb, [(0.062, 0.020), (0.146, 0.024), (0.156, 0.042), (0.062, 0.040)], 0.005, TD, x=s * 0.019)
        side(mb, [(-0.072, 0.032), (-0.028, 0.032), (-0.028, 0.052), (-0.072, 0.052)], 0.005, TD, x=s * 0.019)
    rail_under(mb, 0.082, 0.166, 0.010, width=0.026, mat=TD, pitch=0.012, tooth_h=0.007)
    # slide release, takedown lever, mag release
    side(mb, [(-0.012, 0.046), (0.042, 0.046), (0.054, 0.054), (0.042, 0.062), (-0.012, 0.060)], 0.008, ST, x=-0.024)
    side(mb, [(0.046, 0.024), (0.084, 0.026), (0.084, 0.036), (0.046, 0.034)], 0.008, ST, x=-0.025)
    mb.box((-0.030, 0.016, 0.004), (0.010, 0.024, 0.020), DS)
    # external hammer
    side(mb, [(-0.090, 0.076), (-0.076, 0.064), (-0.070, 0.074), (-0.082, 0.094), (-0.096, 0.090)], 0.016, DS)
    mb.box((-0.094, 0.094, 0.0), (0.018, 0.008, 0.016), ST, rot=(0, 0, 25))
    # beavertail
    side(mb, [(-0.108, 0.060), (-0.080, 0.062), (-0.072, 0.040), (-0.096, 0.040)], 0.030, TAN)

    # ---- trigger ----
    trigger_group(mb, z=0.022, y_top=0.006, guard_len=0.078, guard_depth=0.046, guard_mat=TD, trigger_mat=ST)

    # ---- grip ----
    pistol_grip(mb, (-0.052, 0.008), length=0.114, back_lean=0.030, width=0.048, depth_top=0.064, depth_bot=0.056,
                mat_frame=TAN, mat_panel=TD, cap=DS, sections=5)
    # raised grip tape pads lying flush on the grip sides
    grip_texture_strips(mb, (-0.052, 0.008), 0.114, 0.030, 0.048, 0.064, 0.056, M("GripTape"),
                        rows=5, cols=3, row_frac=0.58, depth_frac=0.68, thick=0.0032)
    for s in (-1, 1):
        # accent badge
        mb.ellipsoid((s * 0.026, -0.104, -0.090), (0.003, 0.010, 0.012), ST, n=8, m=4)
    # front finger grooves
    for i in range(3):
        t = 0.25 + i * 0.21
        y = 0.008 - 0.114 * t
        z = -0.052 - 0.030 * (t ** 1.25) + (0.064 - 0.008 * t) * 0.48
        capsule(mb, (0, y + 0.009, z), (0, y - 0.009, z + 0.001), 0.0095, TAN, 0.0095, n=8)
    # magazine base plate with extended lip
    mb.box((0, -0.110, -0.086), (0.052, 0.010, 0.070), DS)
    mb.box((0, -0.118, -0.086), (0.056, 0.006, 0.064), TD)
    # lanyard loop hint
    mb.torus((0, -0.112, -0.126), (0, 1, 0), 0.012, 0.0035, DS, n=10, m=4)

    return mb
