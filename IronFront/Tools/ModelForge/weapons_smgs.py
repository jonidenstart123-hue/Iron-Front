"""
ModelForge SMG generators: UMP45, MP5, MP7, P90.
Original stylized hard-surface models (+Z = muzzle, +Y = up).
"""
import math
from mesh import MeshBuilder, rounded_rect, rot_euler
from wk import (setup_materials, M, side, top_plate, rounded_side, rounded_box, bevel_box_y, tube_z, tube_x, tube_y,
                capsule, barrel, muzzle_brake, flash_hider, suppressor, picatinny, rail_under, rail_side,
                front_sight, rear_sight, trigger_group, screw, curved_magazine, pistol_grip, grip_texture_strips)


# ===========================================================================
# UMP45
# ===========================================================================
def build_ump45():
    setup_materials()
    mb = MeshBuilder("Weapon_UMP45")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    POLY, PGR = M("Polymer"), M("PolymerGrey")

    # ---- receiver ----
    rec = [(-0.145, -0.006), (-0.145, 0.046), (-0.122, 0.068), (0.070, 0.070), (0.135, 0.062),
           (0.152, 0.040), (0.152, -0.006), (0.105, -0.024), (0.045, -0.032), (-0.030, -0.032),
           (-0.075, -0.022), (-0.110, -0.014)]
    side(mb, rec, 0.058, POLY)
    # angular side panel insets
    for s in (-1, 1):
        side(mb, [(-0.118, 0.010), (-0.050, 0.008), (-0.050, 0.056), (-0.118, 0.052)], 0.006, PGR, x=s * 0.030)
        side(mb, [(-0.035, 0.010), (0.098, 0.012), (0.126, 0.034), (0.088, 0.050), (-0.035, 0.052)], 0.006, BL, x=s * 0.030)
        for z in (-0.110, -0.094, -0.078):
            mb.box((s * 0.032, 0.032, z), (0.005, 0.030, 0.008), POLY)
        for z, y in ((-0.120, 0.004), (-0.048, 0.004), (0.058, 0.004), (0.124, 0.022)):
            screw(mb, s * 0.030, y, z, 0.006, "x", ST)
    # top rail
    picatinny(mb, -0.085, 0.330, 0.070, width=0.026, mat=DS, pitch=0.012, gap=0.004, base_h=0.010, tooth_h=0.007)
    # ejection port + bolt (right side)
    mb.box((0.030, 0.044, 0.030), (0.008, 0.022, 0.070), BK)
    mb.box((0.033, 0.054, 0.030), (0.008, 0.008, 0.074), ST)
    # charging handle (left side, forward assist style)
    capsule(mb, (-0.030, 0.050, 0.015), (-0.056, 0.050, 0.020), 0.007, ST, 0.008, n=8)
    mb.ellipsoid((-0.060, 0.050, 0.021), (0.010, 0.012, 0.014), DS, n=8, m=4)

    # ---- handguard ----
    mb.loft([((0, 0.030, 0.145), 0.034, 0.040), ((0, 0.032, 0.170), 0.036, 0.044),
             ((0, 0.034, 0.280), 0.035, 0.042), ((0, 0.034, 0.305), 0.031, 0.035)], PGR, n=14, cap_start=True, cap_end=True)
    for s in (-1, 1):
        for z in (0.190, 0.225, 0.260):
            mb.box((s * 0.034, 0.040, z), (0.006, 0.011, 0.026), BK)
        rail_side(mb, s * 0.034, 0.180, 0.292, 0.020, height=0.020, mat=DS, pitch=0.012, tooth_w=0.007)
        side(mb, [(0.155, 0.008), (0.300, 0.008), (0.300, 0.030), (0.155, 0.030)], 0.006, BL, x=s * 0.034)
    rail_under(mb, 0.165, 0.295, 0.000, width=0.024, mat=DS, pitch=0.012, tooth_h=0.007)
    # hand stop / angled foregrip stub
    side(mb, [(0.205, -0.004), (0.228, -0.004), (0.238, -0.042), (0.218, -0.042)], 0.034, POLY)
    # front cap
    mb.loft([((0, 0.034, 0.300), 0.032, 0.036), ((0, 0.034, 0.316), 0.026, 0.028)], DS, n=14, cap_start=True, cap_end=True)

    # ---- barrel & muzzle ----
    BY = 0.040
    barrel(mb, 0.310, 0.425, BY, 0.0115, DS, bore_r=0.006, n=14)
    flash_hider(mb, 0.420, 0.468, BY, 0.017, DS, slots=4, n=12)
    # front sight on rail
    front_sight(mb, 0.300, 0.088, base=0.012, post=0.034, mat=DS, wings=True, width=0.020)
    rear_sight(mb, -0.075, 0.088, base=0.012, height=0.028, mat=DS, kind="flip")

    # ---- folding skeleton stock ----
    # hinge knuckle
    tube_x(mb, -0.036, 0.036, 0.026, -0.154, 0.016, DS, n=12)
    mb.box((0, 0.036, -0.150), (0.046, 0.052, 0.024), DS)
    # top strut
    side(mb, [(-0.158, 0.040), (-0.335, 0.036), (-0.350, 0.048), (-0.350, 0.062), (-0.330, 0.060), (-0.158, 0.060)], 0.032, POLY)
    # lower diagonal strut
    side(mb, [(-0.158, -0.016), (-0.310, -0.068), (-0.322, -0.056), (-0.170, 0.000)], 0.028, POLY)
    # rear gusset + butt pad
    side(mb, [(-0.310, -0.076), (-0.352, -0.080), (-0.352, 0.058), (-0.320, 0.060), (-0.305, 0.030)], 0.040, PGR)
    rounded_side(mb, -0.370, -0.352, -0.086, 0.066, 0.012, 0.044, M("Rubber"))
    for i in range(2):
        mb.box((0, -0.070 + i * 0.124, -0.371), (0.036, 0.006, 0.004), BL)
    # cheek pad
    rounded_side(mb, -0.310, -0.185, 0.060, 0.076, 0.008, 0.036, BL)
    # sling loops
    mb.torus((-0.032, 0.008, -0.300), (1, 0, 0), 0.016, 0.0045, ST, n=10, m=5)
    mb.torus((0.032, 0.014, 0.295), (1, 0, 0), 0.014, 0.004, ST, n=10, m=5)

    # ---- trigger group ----
    trigger_group(mb, z=0.000, y_top=-0.030, guard_len=0.085, guard_depth=0.050, guard_mat=POLY, trigger_mat=DS)
    # ambidextrous safety selector
    for s in (-1, 1):
        tube_x(mb, s * 0.030 - 0.004, s * 0.030 + 0.004, 0.004, -0.045, 0.011, DS, n=10)
        mb.box((s * 0.036, 0.004, -0.058), (0.006, 0.009, 0.026), DS, rot=(30, 0, 0))
    mb.box((-0.039, 0.014, -0.062), (0.004, 0.010, 0.006), M("Red"))
    # mag release paddle
    side(mb, [(0.060, -0.028), (0.078, -0.028), (0.076, -0.056), (0.062, -0.052)], 0.014, DS)

    # ---- magazine (.45, nearly straight) ----
    curved_magazine(mb, (0.100, -0.030),
                    [(-0.001, -0.038), (0.002, -0.039), (0.005, -0.039), (0.008, -0.039), (0.010, -0.038), (0.012, -0.032)],
                    BL, DS, width=0.050, depth=0.060, rib_every=2)

    # ---- grip ----
    pistol_grip(mb, (-0.062, -0.026), length=0.108, back_lean=0.028, width=0.048, depth_top=0.060, depth_bot=0.054,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=DS, sections=5)
    grip_texture_strips(mb, (-0.062, -0.026), 0.108, 0.028, 0.048, 0.060, 0.054, POLY,
                        rows=4, cols=3, row_frac=0.58, depth_frac=0.64, thick=0.0030)
    # beavertail
    side(mb, [(-0.130, -0.014), (-0.100, -0.012), (-0.098, -0.034), (-0.122, -0.028)], 0.030, POLY)

    return mb


# ===========================================================================
# MP5
# ===========================================================================
def build_mp5():
    setup_materials()
    mb = MeshBuilder("Weapon_MP5")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    POLY = M("Polymer")

    BY = 0.044
    # ---- receiver upper tube ----
    mb.loft([((0, 0.040, -0.160), 0.028, 0.030), ((0, 0.042, -0.140), 0.030, 0.034),
             ((0, 0.042, 0.020), 0.030, 0.034), ((0, 0.042, 0.120), 0.030, 0.034),
             ((0, 0.042, 0.140), 0.027, 0.028)], BL, n=16, cap_start=True, cap_end=True)
    # lower receiver box (trigger housing)
    lower = [(-0.150, 0.018), (-0.150, -0.020), (-0.120, -0.034), (0.070, -0.036), (0.135, -0.020),
             (0.148, 0.004), (0.120, 0.018)]
    side(mb, lower, 0.054, DS)
    # magazine well housing
    side(mb, [(0.030, -0.010), (0.105, -0.010), (0.098, -0.045), (0.030, -0.045)], 0.058, DS)
    # side ribs & pins
    for s in (-1, 1):
        for z in (-0.118, -0.084):
            mb.box((s * 0.029, 0.018, z), (0.005, 0.008, 0.020), BK)
        side(mb, [(-0.150, -0.028), (0.070, -0.028), (0.070, -0.018), (-0.150, -0.018)], 0.004, BL, x=s * 0.028)
        for z, y in ((-0.134, -0.006), (-0.090, 0.004), (0.118, 0.004), (0.030, -0.004)):
            screw(mb, s * 0.029, y, z, 0.0055, "x", ST)
        # selector markings / lever
        tube_x(mb, s * 0.028, s * 0.038, -0.004, -0.052, 0.010, DS, n=10)
        mb.box((s * 0.042, -0.004, -0.064), (0.006, 0.008, 0.024), DS, rot=(25, 0, 0))
        mb.box((s * 0.0295, 0.006, -0.036), (0.003, 0.008, 0.010), M("White"))
        mb.box((s * 0.0295, -0.004, -0.070), (0.003, 0.010, 0.010), M("Red"))
    # ejection port right + deflector
    mb.box((0.030, 0.048, 0.005), (0.008, 0.016, 0.062), BK)
    mb.box((0.032, 0.056, 0.005), (0.008, 0.006, 0.066), ST)
    mb.box((0.037, 0.050, -0.030), (0.006, 0.016, 0.020), DS, rot=(0, 0, -25))

    # ---- cocking tube above barrel ----
    tube_z(mb, 0.125, 0.385, 0.078, 0.0145, DS, n=14)
    # cocking handle slot (left)
    mb.box((-0.014, 0.078, 0.255), (0.006, 0.010, 0.120), BK)
    # charging handle (left) with knob
    capsule(mb, (-0.010, 0.086, 0.215), (-0.048, 0.074, 0.245), 0.008, ST, 0.008, n=8)
    mb.ellipsoid((-0.052, 0.072, 0.248), (0.012, 0.014, 0.016), BL, n=10, m=5)
    # cocking tube front cap + support to barrel
    mb.loft([((0, 0.078, 0.375), 0.017, 0.017), ((0, 0.078, 0.398), 0.016, 0.016)], DS, n=14, cap_start=True, cap_end=True)
    side(mb, [(0.355, 0.020), (0.398, 0.028), (0.402, 0.080), (0.372, 0.080), (0.352, 0.060)], 0.032, DS)
    # front sight hooded ring and post
    mb.torus((0, 0.090, 0.398), (0, 0, 1), 0.024, 0.006, DS, n=16, m=6)
    mb.box((0, 0.084, 0.398), (0.007, 0.034, 0.008), ST)
    mb.box((0, 0.070, 0.398), (0.024, 0.012, 0.022), DS)
    # support bar from cocking tube to front sight ring
    mb.box((0, 0.090, 0.392), (0.012, 0.014, 0.020), DS)

    # ---- rear sight drum ----
    rear_sight(mb, -0.058, 0.076, base=0.012, height=0.024, mat=DS, kind="drum")

    # ---- handguard ----
    mb.loft([((0, 0.036, 0.140), 0.034, 0.040), ((0, 0.034, 0.165), 0.037, 0.045),
             ((0, 0.032, 0.255), 0.035, 0.042), ((0, 0.032, 0.322), 0.031, 0.036),
             ((0, 0.036, 0.345), 0.028, 0.030)], POLY, n=14, cap_start=True, cap_end=True)
    # handguard vent ribs / grooves sides
    for s in (-1, 1):
        for z in (0.190, 0.222, 0.254, 0.286):
            mb.box((s * 0.035, 0.034, z), (0.010, 0.024, 0.010), BL, rot=(0, 0, 0))
            mb.box((s * 0.038, 0.034, z), (0.004, 0.014, 0.018), BK)
        mb.box((s * 0.036, 0.016, 0.240), (0.006, 0.008, 0.080), DS)
    # handguard end cap
    mb.loft([((0, 0.036, 0.342), 0.029, 0.031), ((0, 0.036, 0.354), 0.024, 0.025)], DS, n=14, cap_start=True, cap_end=True)

    # ---- barrel ----
    barrel(mb, 0.350, 0.515, BY, 0.0105, DS, bore_r=0.0055, n=14)
    # 3-lug / thread protector muzzle device
    tube_z(mb, 0.495, 0.530, BY, 0.015, BL, n=14)
    for z in (0.503, 0.511, 0.519):
        mb.loft([((0, BY, z), 0.0165, 0.0165), ((0, BY, z + 0.004), 0.0165, 0.0165)], DS, n=14, cap_start=True, cap_end=True)
    mb.loft([((0, BY, 0.528), 0.0105, 0.0105), ((0, BY, 0.532), 0.0095, 0.0095)], BK, n=14, cap_start=False, cap_end=True)

    # ---- fixed A2-style stock ----
    stock = [(-0.150, 0.062), (-0.150, -0.028), (-0.250, -0.054), (-0.330, -0.080), (-0.384, -0.080),
             (-0.384, 0.046), (-0.352, 0.062), (-0.250, 0.068)]
    side(mb, stock, 0.040, POLY)
    for s in (-1, 1):
        side(mb, [(-0.195, -0.004), (-0.330, -0.044), (-0.330, -0.030), (-0.195, 0.010)], 0.005, BL, x=s * 0.020)
        side(mb, [(-0.220, 0.030), (-0.350, 0.026), (-0.350, 0.044), (-0.220, 0.050)], 0.004, M("PolymerGrey"), x=s * 0.021)
    # cheek rest
    rounded_side(mb, -0.290, -0.170, 0.064, 0.077, 0.006, 0.036, POLY)
    # butt pad
    rounded_side(mb, -0.400, -0.382, -0.083, 0.050, 0.010, 0.044, M("Rubber"))
    for i in range(3):
        mb.box((0, -0.062 + i * 0.042, -0.401), (0.034, 0.006, 0.004), BL)
    # stock pins + sling loop
    screw(mb, 0.022, 0.030, -0.185, 0.007, "x", ST)
    mb.torus((-0.024, -0.062, -0.335), (1, 0, 0), 0.017, 0.0045, ST, n=10, m=5)
    mb.torus((0.030, 0.010, 0.350), (1, 0, 0), 0.014, 0.004, ST, n=10, m=5)

    # ---- trigger group ----
    trigger_group(mb, z=-0.018, y_top=-0.036, guard_len=0.085, guard_depth=0.048, guard_mat=DS, trigger_mat=ST)
    # mag release paddle
    side(mb, [(0.086, -0.030), (0.102, -0.030), (0.098, -0.056), (0.086, -0.050)], 0.014, DS)
    # trigger housing front pin
    screw(mb, 0.028, -0.020, 0.020, 0.006, "x", ST)

    # ---- curved magazine ----
    curved_magazine(mb, (0.066, -0.044),
                    [(-0.004, -0.036), (-0.002, -0.040), (0.003, -0.040), (0.009, -0.040), (0.015, -0.038),
                     (0.021, -0.036), (0.026, -0.032)],
                    DS, BL, width=0.044, depth=0.050, rib_every=2)
    # magwell collar
    mb.loft([((0, -0.012, 0.066), 0.032, 0.020), ((0, -0.050, 0.066), 0.032, 0.020)], DS, n=12, cap_start=True, cap_end=True)

    # ---- grip ----
    pistol_grip(mb, (-0.078, -0.034), length=0.106, back_lean=0.026, width=0.046, depth_top=0.056, depth_bot=0.052,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=DS, sections=5)
    grip_texture_strips(mb, (-0.078, -0.034), 0.106, 0.026, 0.046, 0.056, 0.052, POLY,
                        rows=4, cols=3, row_frac=0.58, depth_frac=0.64, thick=0.0030)

    return mb


# ===========================================================================
# MP7
# ===========================================================================
def build_mp7():
    setup_materials()
    mb = MeshBuilder("Weapon_MP7")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    POLY, PGR = M("Polymer"), M("PolymerGrey")

    # ---- compact receiver shell ----
    body = [(-0.135, 0.020), (-0.122, 0.058), (-0.095, 0.074), (0.060, 0.074), (0.118, 0.068),
            (0.155, 0.050), (0.164, 0.024), (0.150, -0.004), (0.085, -0.012), (0.030, -0.012),
            (0.004, -0.004), (-0.040, -0.010), (-0.075, -0.004), (-0.105, 0.006)]
    side(mb, body, 0.054, POLY)
    # side polymer shells with grooves
    for s in (-1, 1):
        side(mb, [(-0.112, 0.016), (-0.090, 0.060), (0.050, 0.060), (0.108, 0.050), (0.142, 0.028),
                  (0.080, 0.006), (0.000, 0.006), (-0.060, 0.010)], 0.007, PGR, x=s * 0.029)
        # diagonal grip texture ribs on front lower receiver
        for i in range(4):
            mb.box((s * 0.033, 0.032, 0.045 + i * 0.022), (0.005, 0.026, 0.010), POLY, rot=(0, 0, s * 18))
        # top rail side channels
        side(mb, [(-0.090, 0.064), (0.090, 0.064), (0.115, 0.054), (0.080, 0.054), (-0.090, 0.056)], 0.005, BL, x=s * 0.029)
        # small pins
        for z, y in ((-0.100, 0.024), (-0.060, 0.014), (0.020, 0.020), (0.110, 0.036)):
            screw(mb, s * 0.032, y, z, 0.0052, "x", ST)
    # rear receiver cap / sling plate
    side(mb, [(-0.146, 0.020), (-0.135, 0.020), (-0.125, 0.060), (-0.140, 0.056)], 0.048, DS)
    # ejection port (right) & bolt
    mb.box((0.028, 0.044, 0.068), (0.008, 0.018, 0.048), BK)
    mb.box((0.030, 0.052, 0.068), (0.008, 0.006, 0.052), ST)
    # ambidextrous charging handle at rear sides
    for s in (-1, 1):
        capsule(mb, (s * 0.028, 0.046, -0.070), (s * 0.050, 0.046, -0.072), 0.007, ST, 0.008, n=8)
        mb.ellipsoid((s * 0.054, 0.046, -0.073), (0.008, 0.010, 0.012), DS, n=8, m=4)
    # fire selector with colored marks (both sides)
    for s in (-1, 1):
        tube_x(mb, s * 0.028, s * 0.038, 0.006, -0.036, 0.010, DS, n=10)
        mb.box((s * 0.042, 0.006, -0.046), (0.006, 0.008, 0.022), DS, rot=(35, 0, 0))
        mb.box((s * 0.030, 0.018, -0.022), (0.003, 0.006, 0.008), M("White"))
        mb.box((s * 0.030, -0.004, -0.052), (0.003, 0.008, 0.008), M("Red"))

    # ---- top rail + iron sights ----
    picatinny(mb, -0.108, 0.245, 0.074, width=0.025, mat=DS, pitch=0.011, gap=0.004, base_h=0.009, tooth_h=0.007)
    front_sight(mb, 0.222, 0.090, base=0.010, post=0.030, mat=BL, wings=True, width=0.018)
    rear_sight(mb, -0.080, 0.090, base=0.010, height=0.026, mat=BL, kind="flip")
    # small side rail on right
    rail_side(mb, 0.030, 0.045, 0.105, 0.036, height=0.018, mat=DS, pitch=0.011, tooth_w=0.006)

    # ---- barrel + flash hider ----
    BY = 0.034
    barrel(mb, 0.150, 0.245, BY, 0.0095, DS, bore_r=0.005, n=14)
    flash_hider(mb, 0.240, 0.292, BY, 0.015, DS, slots=4, n=12)
    tube_z(mb, 0.148, 0.166, BY, 0.016, DS, n=14)

    # ---- folded foregrip under barrel ----
    # mount block
    mb.box((0, 0.006, 0.172), (0.036, 0.024, 0.046), DS)
    # folded grip body running forward under barrel
    side(mb, [(0.156, 0.016), (0.176, 0.016), (0.272, 0.008), (0.286, -0.004), (0.268, -0.016), (0.174, -0.008)], 0.034, POLY)
    for s in (-1, 1):
        mb.box((s * 0.018, 0.002, 0.222), (0.004, 0.008, 0.070), PGR)
    # hinge pin across X
    tube_x(mb, -0.028, 0.028, 0.006, 0.166, 0.010, ST, n=10)
    for s in (-1, 1):
        mb.ellipsoid((s * 0.029, 0.006, 0.166), (0.004, 0.012, 0.012), DS, n=8, m=4)
    rail_under(mb, 0.190, 0.290, -0.014, width=0.022, mat=DS, pitch=0.011, tooth_h=0.006)

    # ---- sliding stock (extended) ----
    # twin guide rails along sides
    for s in (-1, 1):
        tube_z(mb, -0.345, -0.125, 0.038 + s * 0.016, 0.006, DS, x=s * 0.026, n=8)
        mb.box((s * 0.028, 0.038 + s * 0.016, -0.126), (0.014, 0.022, 0.022), DS)
    # butt plate
    rounded_side(mb, -0.362, -0.340, -0.030, 0.074, 0.012, 0.044, POLY)
    rounded_side(mb, -0.374, -0.360, -0.032, 0.070, 0.008, 0.048, M("Rubber"))
    # butt skeleton / adjustment catches
    side(mb, [(-0.342, 0.068), (-0.315, 0.074), (-0.235, 0.060), (-0.235, 0.044), (-0.318, 0.052), (-0.342, 0.050)], 0.030, PGR)
    side(mb, [(-0.342, 0.012), (-0.300, 0.016), (-0.250, 0.026), (-0.250, 0.012), (-0.300, 0.000), (-0.342, -0.004)], 0.028, PGR)
    # cheek pad
    rounded_side(mb, -0.285, -0.180, 0.066, 0.080, 0.007, 0.036, M("GripTape"))
    # release latches on stock base
    for s in (-1, 1):
        mb.box((s * 0.030, 0.030, -0.140), (0.008, 0.030, 0.030), ST)
    # sling loops
    mb.torus((-0.030, 0.002, -0.336), (1, 0, 0), 0.014, 0.004, ST, n=10, m=5)
    mb.torus((0.028, 0.010, 0.285), (1, 0, 0), 0.012, 0.0035, ST, n=10, m=5)

    # ---- trigger group ----
    trigger_group(mb, z=0.019, y_top=-0.010, guard_len=0.078, guard_depth=0.046, guard_mat=POLY, trigger_mat=DS)

    # ---- grip (integrated, magazine through grip) ----
    pistol_grip(mb, (-0.048, -0.008), length=0.108, back_lean=0.026, width=0.048, depth_top=0.058, depth_bot=0.052,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=DS, sections=5)
    grip_texture_strips(mb, (-0.048, -0.008), 0.108, 0.026, 0.048, 0.058, 0.052, PGR,
                        rows=4, cols=3, row_frac=0.56, depth_frac=0.66, thick=0.0032)
    # protruding magazine below the grip
    side(mb, [(-0.090, -0.112), (-0.050, -0.112), (-0.052, -0.186), (-0.092, -0.186)], 0.042, DS)
    side(mb, [(-0.088, -0.122), (-0.054, -0.122), (-0.056, -0.178), (-0.090, -0.178)], 0.046, BL)
    for s in (-1, 1):
        for i in range(3):
            mb.box((s * 0.0235, -0.135 - i * 0.018, -0.071 - i * 0.001), (0.005, 0.008, 0.038), DS)
    mb.box((0, -0.192, -0.073), (0.050, 0.014, 0.058), ST)
    mb.box((0, -0.201, -0.073), (0.046, 0.008, 0.050), DS)
    # magwell collar at grip base
    mb.loft([((0, -0.118, -0.073), 0.030, 0.024), ((0, -0.106, -0.073), 0.034, 0.027)], DS, n=12, cap_start=True, cap_end=True)

    return mb


# ===========================================================================
# P90
# ===========================================================================
def build_p90():
    setup_materials()
    mb = MeshBuilder("Weapon_P90")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    POLY, PGR = M("Polymer"), M("PolymerGrey")

    # ---- main upper shell (bullpup body) ----
    upper = [(-0.250, -0.005), (-0.250, 0.055), (-0.228, 0.086), (-0.120, 0.100), (-0.030, 0.098),
             (0.080, 0.094), (0.155, 0.074), (0.188, 0.052), (0.196, 0.026), (0.176, 0.000),
             (0.100, -0.012), (0.030, -0.016), (-0.030, -0.012), (-0.085, -0.006), (-0.150, -0.006), (-0.185, -0.018)]
    side(mb, upper, 0.062, POLY)
    # side shell panels with flow lines
    for s in (-1, 1):
        side(mb, [(-0.232, 0.006), (-0.232, 0.052), (-0.215, 0.074), (-0.120, 0.086),
                  (0.000, 0.082), (0.090, 0.070), (0.150, 0.050), (0.130, 0.030), (0.040, 0.030),
                  (-0.040, 0.022), (-0.100, 0.010)], 0.006, PGR, x=s * 0.033)
        # dark separation groove
        side(mb, [(-0.238, 0.036), (-0.120, 0.056), (0.050, 0.054), (0.165, 0.042)], 0.007, BL, x=s * 0.034)
        side(mb, [(-0.238, 0.031), (-0.120, 0.050), (0.050, 0.048), (0.160, 0.038)], 0.008, POLY, x=s * 0.034)
        # checkered/ribbed butt pad texture
        for i in range(4):
            mb.box((s * 0.035, -0.030 - 0.0, -0.232 + i * 0.014), (0.006, 0.036, 0.007), PGR)
        # takedown pins
        for z, y in ((-0.205, 0.040), (-0.050, 0.052), (0.075, 0.050), (0.155, 0.030)):
            screw(mb, s * 0.035, y, z, 0.0065, "x", ST)
        # sling loop recess
        mb.box((s * 0.035, 0.070, -0.160), (0.006, 0.016, 0.040), BK)
    # butt pad
    rounded_side(mb, -0.270, -0.250, -0.010, 0.060, 0.012, 0.064, M("Rubber"))
    for i in range(4):
        mb.box((0, 0.002 + i * 0.016, -0.271), (0.050, 0.006, 0.004), BL)
    # cheek rest pad
    rounded_side(mb, -0.205, -0.100, 0.094, 0.108, 0.008, 0.050, M("GripTape"))

    # ---- rear lower butt (leaves thumbhole opening to grip) ----
    butt = [(-0.250, -0.010), (-0.250, -0.006), (-0.180, -0.006), (-0.170, -0.026), (-0.188, -0.046),
            (-0.236, -0.048)]
    side(mb, butt, 0.060, POLY)
    for s in (-1, 1):
        side(mb, [(-0.244, -0.020), (-0.186, -0.020), (-0.182, -0.032), (-0.236, -0.040)], 0.006, PGR, x=s * 0.032)
    # thumbhole inner reinforcement bar
    capsule(mb, (0, -0.010, -0.178), (0, -0.030, -0.168), 0.010, PGR, 0.010, n=8)

    # ---- trigger guard / grip ----
    pistol_grip(mb, (-0.055, -0.006), length=0.112, back_lean=0.030, width=0.050, depth_top=0.060, depth_bot=0.052,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=DS, sections=5)
    grip_texture_strips(mb, (-0.055, -0.006), 0.112, 0.030, 0.050, 0.060, 0.052, PGR,
                        rows=4, cols=3, row_frac=0.56, depth_frac=0.64, thick=0.0032)
    trigger_group(mb, z=0.006, y_top=-0.010, guard_len=0.086, guard_depth=0.048, guard_mat=POLY, trigger_mat=DS)
    # integrated front hand stop under forend (P90 style loop)
    capsule(mb, (0, -0.012, 0.050), (0, -0.060, 0.050), 0.013, POLY, 0.011, n=10)
    capsule(mb, (0, -0.060, 0.050), (0, -0.066, 0.155), 0.011, POLY, 0.012, n=10)
    capsule(mb, (0, -0.066, 0.155), (0, -0.010, 0.172), 0.012, POLY, 0.012, n=10)
    # finger ridges on vertical hand stop
    for i in range(3):
        mb.torus((0, -0.036 - i * 0.014, 0.050), (0, 1, 0), 0.012, 0.004, PGR, n=10, m=4)
    # hand stop front plate
    side(mb, [(0.160, 0.000), (0.198, 0.010), (0.200, 0.040), (0.170, 0.028)], 0.038, PGR)

    # ---- top-mounted horizontal magazine ----
    mag = [(-0.160, 0.102), (-0.150, 0.142), (-0.100, 0.156), (0.050, 0.160), (0.120, 0.156),
           (0.165, 0.140), (0.170, 0.112), (0.150, 0.098), (0.060, 0.094), (-0.050, 0.096)]
    side(mb, mag, 0.044, M("SmokeBody"))
    # magazine frame / window rails + cartridges hint (brass rounds)
    for s in (-1, 1):
        side(mb, [(-0.142, 0.112), (-0.136, 0.138), (-0.098, 0.148), (0.055, 0.152), (0.118, 0.148),
                  (0.152, 0.136), (0.158, 0.112), (0.146, 0.104), (0.058, 0.100), (-0.050, 0.102)], 0.006, PGR, x=s * 0.022)
        # window dark slot with brass cartridges
        side(mb, [(-0.125, 0.118), (0.120, 0.118), (0.140, 0.130), (-0.130, 0.132)], 0.008, BK, x=s * 0.023)
        for i in range(10):
            z = -0.112 + i * 0.0235
            mb.box((s * 0.0245, 0.125, z), (0.005, 0.011, 0.014), M("Brass"), rot=(0, 0, 0))
            mb.box((s * 0.0255, 0.126, z + 0.006), (0.004, 0.006, 0.007), M("Copper"))
        # mag top/bottom frame rails
        side(mb, [(-0.152, 0.138), (-0.100, 0.152), (0.050, 0.156), (0.118, 0.152), (0.160, 0.138), (0.150, 0.146), (0.060, 0.161), (-0.100, 0.158), (-0.148, 0.144)], 0.050, POLY)
    # tapered rear mag end cap
    rounded_side(mb, -0.172, -0.152, 0.100, 0.146, 0.010, 0.046, DS)
    # feed throat / clip at front
    mb.box((0, 0.104, 0.155), (0.034, 0.018, 0.030), DS)

    # ---- iron sights (front & rear odd P90 style) ----
    # rear sight block behind magazine
    side(mb, [(-0.238, 0.086), (-0.185, 0.090), (-0.178, 0.124), (-0.200, 0.134), (-0.236, 0.116)], 0.036, POLY)
    mb.box((0, 0.126, -0.212), (0.018, 0.032, 0.014), DS)
    mb.box((0, 0.143, -0.214), (0.012, 0.008, 0.010), BK)
    # front sight tower ahead of magazine
    side(mb, [(0.150, 0.058), (0.190, 0.058), (0.186, 0.094), (0.160, 0.100)], 0.034, POLY)
    mb.box((0, 0.106, 0.176), (0.010, 0.042, 0.014), DS)
    mb.box((0, 0.130, 0.183), (0.0035, 0.010, 0.004), M("White"))
    for s in (-1, 1):
        mb.box((s * 0.014, 0.112, 0.176), (0.007, 0.040, 0.022), DS)

    # ---- barrel & muzzle brake ----
    BY = 0.034
    barrel(mb, 0.180, 0.300, BY, 0.0095, DS, bore_r=0.005, n=14)
    # P90-style slotted muzzle brake (cylindrical with big cut-outs)
    mb.loft([((0, BY, 0.285), 0.014, 0.014), ((0, BY, 0.296), 0.019, 0.019),
             ((0, BY, 0.302), 0.019, 0.019), ((0, BY, 0.318), 0.016, 0.016),
             ((0, BY, 0.348), 0.018, 0.018), ((0, BY, 0.358), 0.016, 0.016)], DS, n=14, cap_start=True, cap_end=True)
    for s in (-1, 1):
        for z in (0.310, 0.324, 0.338):
            mb.box((s * 0.0165, BY, z), (0.007, 0.014, 0.008), BK, rot=(0, 0, 0))
        mb.box((0, BY + 0.016, 0.324), (0.012, 0.005, 0.028), BK)
    mb.loft([((0, BY, 0.356), 0.010, 0.010), ((0, BY, 0.360), 0.0085, 0.0085)], BK, n=14, cap_start=False, cap_end=True)

    # ---- controls / details ----
    # safety cross-bolt behind trigger
    for s in (-1, 1):
        tube_x(mb, s * 0.031, s * 0.040, 0.000, -0.040, 0.009, M("Red"), n=10)
    # mag release at rear of top magazine
    mb.box((0, 0.100, -0.170), (0.034, 0.020, 0.022), ST)
    # side rear sling loop (P90 loop)
    mb.torus((-0.034, 0.062, -0.150), (1, 0, 0), 0.020, 0.006, POLY, n=14, m=6)
    # front sling pin
    tube_x(mb, -0.030, 0.030, 0.012, 0.182, 0.010, ST, n=10)
    # forend side vents
    for s in (-1, 1):
        for z in (0.095, 0.115, 0.135):
            mb.box((s * 0.035, 0.050, z), (0.005, 0.012, 0.010), BK)

    return mb
