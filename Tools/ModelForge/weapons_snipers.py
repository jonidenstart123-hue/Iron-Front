"""
ModelForge sniper rifle generators: AWM, M40, M110.
Original stylized hard-surface models (+Z = muzzle, +Y = up).
"""
import math
from mesh import MeshBuilder, rounded_rect, rot_euler
from wk import (setup_materials, M, side, top_plate, rounded_side, rounded_box, bevel_box_y, tube_z, tube_x, tube_y,
                capsule, barrel, muzzle_brake, flash_hider, suppressor, picatinny, rail_under, rail_side,
                front_sight, rear_sight, trigger_group, screw, curved_magazine, pistol_grip, grip_texture_strips,
                scope, scope_rail)


# ===========================================================================
# AWM  (bolt-action magnum sniper rifle, olive thumbhole chassis)
# ===========================================================================
def build_awm():
    setup_materials()
    mb = MeshBuilder("Weapon_AWM")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    OLV, OLD, TAN = M("Olive"), M("OliveDark"), M("TanDark")
    RUB = M("Rubber")
    BY = 0.060

    # ---- thumbhole stock: upper beam ----
    beam = [(-0.560, 0.014), (-0.560, 0.066), (-0.520, 0.076), (-0.440, 0.080), (-0.340, 0.076),
            (-0.250, 0.070), (-0.165, 0.068), (-0.135, 0.064), (-0.135, -0.010), (-0.185, -0.012),
            (-0.260, 0.008), (-0.360, 0.018), (-0.450, 0.008), (-0.515, 0.000)]
    side(mb, beam, 0.058, OLV)
    # lower butt stock (leaves the thumbhole open between butt and grip)
    butt = [(-0.560, -0.090), (-0.560, 0.006), (-0.515, 0.008), (-0.460, -0.008), (-0.390, -0.028),
            (-0.330, -0.040), (-0.300, -0.060), (-0.360, -0.074), (-0.450, -0.086), (-0.515, -0.088)]
    side(mb, butt, 0.054, OLV)
    # dark grip-line / thumbhole inner liner
    for s in (-1, 1):
        side(mb, [(-0.545, 0.022), (-0.350, 0.030), (-0.270, 0.016), (-0.350, 0.010), (-0.535, 0.006)], 0.006, OLD, x=s * 0.030)
        side(mb, [(-0.515, -0.068), (-0.360, -0.060), (-0.320, -0.050), (-0.375, -0.050), (-0.510, -0.054)], 0.006, OLD, x=s * 0.029)
        # metal sling / accessory rail inset on rear beam
        side(mb, [(-0.500, 0.036), (-0.390, 0.042), (-0.390, 0.054), (-0.500, 0.048)], 0.006, DS, x=s * 0.030)
        screw(mb, s * 0.033, 0.045, -0.492, 0.007, "x", ST)
        screw(mb, s * 0.033, 0.048, -0.398, 0.007, "x", ST)

    # ---- adjustable cheek riser ----
    rounded_side(mb, -0.500, -0.335, 0.068, 0.098, 0.012, 0.062, TAN)
    for z in (-0.470, -0.365):
        tube_x(mb, -0.042, 0.042, 0.060, z, 0.009, ST, n=12)
        for s in (-1, 1):
            mb.ellipsoid((s * 0.043, 0.060, z), (0.004, 0.017, 0.017), DS, n=10, m=4)
        for i in range(8):
            a = 2 * math.pi * i / 8
            mb.torus((0, 0.060 + math.cos(a) * 0.011, z + math.sin(a) * 0.011), (1, 0, 0), 0.0125, 0.002, DS, n=10, m=4)
    # cheek pad strip
    rounded_side(mb, -0.470, -0.365, 0.098, 0.103, 0.004, 0.052, M("GripTape"))
    for s in (-1, 1):
        for i in range(5):
            mb.box((s * 0.027, 0.100, -0.455 + i * 0.022), (0.006, 0.005, 0.012), TAN)

    # ---- butt pad & spacers ----
    rounded_side(mb, -0.566, -0.558, -0.092, 0.070, 0.004, 0.058, DS)
    rounded_side(mb, -0.602, -0.572, -0.096, 0.074, 0.014, 0.060, RUB)
    for i in range(4):
        mb.box((0, -0.074 + i * 0.038, -0.603), (0.046, 0.007, 0.004), BL)
    # rear sling swivel
    mb.torus((-0.032, -0.082, -0.470), (1, 0, 0), 0.018, 0.0045, ST, n=12, m=5)
    mb.box((-0.030, -0.080, -0.470), (0.018, 0.012, 0.026), DS)

    # ---- forend / chassis ----
    forend = [(-0.145, 0.038), (-0.145, 0.064), (-0.100, 0.068), (0.140, 0.070), (0.250, 0.066),
              (0.320, 0.052), (0.336, 0.026), (0.318, 0.000), (0.220, -0.018), (0.040, -0.022),
              (-0.080, -0.016), (-0.145, 0.000)]
    side(mb, forend, 0.058, OLV)
    # forend side panels / venting + accessory rail slots
    for s in (-1, 1):
        side(mb, [(0.000, 0.026), (0.130, 0.026), (0.130, 0.058), (0.000, 0.058)], 0.006, OLD, x=s * 0.031)
        for z in (0.165, 0.200, 0.235, 0.270):
            mb.box((s * 0.031, 0.036, z), (0.006, 0.018, 0.024), BK)
            mb.box((s * 0.030, 0.010, z), (0.006, 0.010, 0.024), OLD)
        # keymod-like slots along forend bottom
        for z in (0.070, 0.100, 0.130):
            mb.box((s * 0.030, -0.002, z), (0.005, 0.014, 0.018), BK)
        screw(mb, s * 0.032, 0.046, 0.020, 0.007, "x", ST)
        screw(mb, s * 0.032, 0.046, 0.110, 0.007, "x", ST)
    rail_under(mb, 0.150, 0.300, 0.000, width=0.024, mat=DS, pitch=0.012, tooth_h=0.007)
    # forend nose bumper
    rounded_side(mb, 0.326, 0.344, 0.002, 0.056, 0.010, 0.060, OLD)
    # front sling loop
    mb.torus((0.034, 0.010, 0.320), (1, 0, 0), 0.018, 0.0045, ST, n=12, m=5)
    mb.box((0.031, 0.014, 0.318), (0.012, 0.014, 0.022), DS)

    # ---- receiver / action ----
    rounded_side(mb, -0.168, 0.178, 0.030, 0.090, 0.014, 0.056, DS)
    # cylindrical action body
    mb.loft([((0, 0.060, -0.165), 0.031, 0.031), ((0, 0.060, -0.145), 0.033, 0.033),
             ((0, 0.060, 0.160), 0.032, 0.032), ((0, 0.060, 0.182), 0.029, 0.029)], DS, n=16, cap_start=True, cap_end=True)
    # bolt shroud + firing pin cap at rear
    mb.loft([((0, 0.060, -0.205), 0.020, 0.020), ((0, 0.060, -0.195), 0.026, 0.026),
             ((0, 0.060, -0.165), 0.024, 0.024)], BL, n=14, cap_start=True, cap_end=True)
    mb.loft([((0, 0.060, -0.214), 0.013, 0.013), ((0, 0.060, -0.205), 0.017, 0.017)], ST, n=12, cap_start=True, cap_end=True)
    # bolt handle (right side)
    tube_x(mb, 0.026, 0.040, 0.058, -0.050, 0.015, DS, n=12)
    capsule(mb, (0.036, 0.058, -0.050), (0.070, 0.050, -0.044), 0.010, ST, 0.009, n=10)
    capsule(mb, (0.070, 0.050, -0.044), (0.083, 0.024, -0.032), 0.009, ST, 0.009, n=10)
    mb.ellipsoid((0.086, 0.013, -0.029), (0.019, 0.017, 0.021), BL, n=12, m=6)
    # ejection port + brass cartridge hint
    mb.box((0.030, 0.063, 0.062), (0.008, 0.022, 0.088), BK)
    mb.box((0.032, 0.073, 0.062), (0.007, 0.006, 0.092), DS)
    mb.box((0.034, 0.058, 0.070), (0.004, 0.009, 0.045), M("Brass"), rot=(0, 0, 0))
    # action screws / bolt release
    for z in (-0.115, 0.150):
        screw(mb, 0.033, 0.036, z, 0.008, "x", ST)
    side(mb, [(0.040, 0.032), (0.100, 0.032), (0.100, 0.046), (0.040, 0.046)], 0.008, ST, x=0.032)

    # ---- detachable box magazine ----
    mag = [(0.042, 0.034), (0.132, 0.034), (0.138, -0.020), (0.124, -0.046), (0.058, -0.046), (0.040, -0.014)]
    side(mb, mag, 0.058, DS)
    side(mb, [(0.054, -0.030), (0.126, -0.030), (0.128, -0.044), (0.060, -0.044)], 0.062, BL)
    for s in (-1, 1):
        side(mb, [(0.060, 0.006), (0.126, 0.006), (0.128, 0.022), (0.060, 0.022)], 0.006, BK, x=s * 0.031)
        mb.box((s * 0.032, -0.036, 0.092), (0.005, 0.008, 0.048), ST)
    # mag release lever in front of trigger guard
    side(mb, [(0.152, -0.004), (0.176, -0.004), (0.174, -0.036), (0.156, -0.030)], 0.012, DS)

    # ---- trigger group & grip ----
    trigger_group(mb, z=-0.028, y_top=-0.012, guard_len=0.098, guard_depth=0.056, guard_mat=DS, trigger_mat=ST)
    pistol_grip(mb, (-0.108, -0.010), length=0.118, back_lean=0.036, width=0.052, depth_top=0.064, depth_bot=0.056,
                mat_frame=OLV, mat_panel=M("GripTape"), cap=DS, sections=6)
    grip_texture_strips(mb, (-0.108, -0.010), 0.118, 0.036, 0.052, 0.064, 0.056, OLD,
                        rows=4, cols=3, row_frac=0.56, depth_frac=0.62, thick=0.0034)
    # grip cap medallion
    mb.ellipsoid((0, -0.134, -0.155), (0.020, 0.008, 0.022), DS, n=10, m=4)

    # ---- barrel ----
    tube_z(mb, 0.172, 0.205, BY, 0.019, DS, n=16)
    barrel(mb, 0.200, 0.690, BY, 0.0145, BL, bore_r=0.0065, n=16, steps=4, taper=0.80)
    # fluting hint strips along exposed barrel
    for k in range(4):
        ang = math.pi * 0.25 + k * math.pi * 0.5
        for z0, z1 in ((0.225, 0.330), (0.360, 0.480), (0.510, 0.630)):
            cy = BY + math.sin(ang) * 0.012
            cx = math.cos(ang) * 0.012
            mb.box((cx, cy, (z0 + z1) * 0.5), (0.004, 0.004, z1 - z0), BK, rot=(0, 0, math.degrees(ang)))
    # large 3-port muzzle brake
    muzzle_brake(mb, 0.686, 0.764, BY, 0.0225, DS, ports=3, n=16)
    for s in (-1, 1):
        for z in (0.708, 0.728, 0.748):
            mb.box((s * 0.019, BY, z), (0.010, 0.026, 0.008), BL)
    # muzzle brake top baffle ridges
    for z in (0.700, 0.720, 0.740):
        mb.box((0, BY + 0.021, z), (0.024, 0.008, 0.008), BL)

    # ---- folded bipod ----
    mb.box((0, -0.012, 0.300), (0.070, 0.034, 0.040), DS)
    tube_x(mb, -0.042, 0.042, -0.012, 0.300, 0.011, ST, n=10)
    for s in (-1, 1):
        side(mb, [(0.298, -0.014), (0.168, -0.044), (0.148, -0.036), (0.154, -0.022), (0.284, 0.006)], 0.016, DS, x=s * 0.036)
        mb.ellipsoid((s * 0.036, -0.037, 0.143), (0.014, 0.014, 0.020), RUB, n=10, m=5)
        screw(mb, s * 0.045, -0.012, 0.300, 0.007, "x", ST)

    # ---- scope rail, scope ----
    picatinny(mb, -0.118, 0.176, 0.088, width=0.027, mat=DS, pitch=0.012, gap=0.004, base_h=0.009, tooth_h=0.007)
    scope(mb, -0.092, 0.252, 0.156, r=0.0215, mounts=(-0.038, 0.122), rail_y=0.104,
          body_mat=M("Black"), trim_mat=DS, lens_mat=M("Glass"), sunshade=0.046, r_obj=1.62, r_eye=1.28)
    # anti-cant bubble level on rear mount
    tube_x(mb, 0.000, 0.042, 0.128, 0.040, 0.006, M("DarkSteel"), n=8)
    mb.ellipsoid((0.043, 0.128, 0.040), (0.003, 0.006, 0.006), M("Lens"), n=8, m=4)

    return mb


# ===========================================================================
# M40  (classic walnut-stock bolt-action sniper rifle)
# ===========================================================================
def build_m40():
    setup_materials()
    mb = MeshBuilder("Weapon_M40")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    WD, WDD = M("Wood"), M("WoodDark")
    RUB = M("Rubber")
    BY = 0.060

    # ---- one-piece walnut stock ----
    stock = [(-0.505, 0.020), (-0.505, -0.078), (-0.420, -0.060), (-0.320, -0.040), (-0.210, -0.027),
             (-0.145, -0.030), (-0.095, -0.064), (-0.060, -0.086), (-0.030, -0.072), (-0.012, -0.040),
             (0.020, -0.033), (0.120, -0.037), (0.240, -0.035), (0.310, -0.022), (0.342, 0.008),
             (0.344, 0.038), (0.325, 0.052), (0.240, 0.062), (0.120, 0.065), (-0.020, 0.064),
             (-0.120, 0.058), (-0.180, 0.048), (-0.250, 0.054), (-0.330, 0.060), (-0.410, 0.056),
             (-0.470, 0.042), (-0.505, 0.028)]
    side(mb, stock, 0.052, WD)
    # forend tip ebony cap
    side(mb, [(0.316, 0.000), (0.344, 0.008), (0.346, 0.040), (0.326, 0.054), (0.310, 0.052), (0.332, 0.036), (0.331, 0.012)], 0.054, WDD)
    # raised comb & cheek swell
    rounded_side(mb, -0.300, -0.150, 0.058, 0.074, 0.012, 0.046, WD)
    for s in (-1, 1):
        # cheek piece contour (subtle side flats, stronger on left)
        if s == -1:
            mb.ellipsoid((-0.028, 0.054, -0.245), (0.012, 0.034, 0.085), WDD, n=14, m=6)
        # walnut grain accent strips along butt and forend
        side(mb, [(-0.470, -0.052), (-0.360, -0.034), (-0.350, -0.028), (-0.468, -0.045)], 0.004, WDD, x=s * 0.0265)
        side(mb, [(0.030, 0.058), (0.250, 0.055), (0.240, 0.050), (0.040, 0.053)], 0.004, WDD, x=s * 0.0265)
        # grip checkering panel (raised, with diagonal relief lines)
        rounded_side(mb, -0.108, -0.034, -0.064, 0.006, 0.012, 0.005, WDD, x=s * 0.0265)
        for k in range(5):
            zc = -0.095 + k * 0.012
            mb.box((s * 0.0295, -0.030, zc), (0.004, 0.050, 0.0045), WD, rot=(0, 0, s * 22))
            mb.box((s * 0.0298, -0.030, zc), (0.0035, 0.050, 0.0035), WDD, rot=(0, 0, s * -22))
        # forend finger groove / palm swell strip
        mb.ellipsoid((s * 0.024, 0.006, 0.170), (0.006, 0.022, 0.100), WD, n=14, m=5)
        # stock cross pins
        for z in (-0.380, 0.060, 0.090):
            screw(mb, s * 0.027, 0.004, z, 0.0065, "x", DS)
        # sling swivel studs
        tube_x(mb, s * 0.020, s * 0.032, -0.052, -0.365, 0.006, ST, n=8)
    # grip cap
    rounded_side(mb, -0.094, -0.050, -0.094, -0.070, 0.008, 0.048, DS)
    mb.ellipsoid((0, -0.092, -0.072), (0.018, 0.007, 0.016), ST, n=10, m=4)
    # butt pad with spacer
    rounded_side(mb, -0.516, -0.505, -0.082, 0.028, 0.010, 0.056, DS)
    rounded_side(mb, -0.540, -0.518, -0.086, 0.032, 0.016, 0.058, RUB)
    for i in range(3):
        mb.box((0, -0.060 + i * 0.032, -0.541), (0.044, 0.006, 0.004), BL)
    # sling swivels
    mb.torus((0.0, -0.060, -0.420), (1, 0, 0), 0.018, 0.0045, ST, n=12, m=5)
    mb.torus((0.0, -0.040, 0.290), (1, 0, 0), 0.016, 0.0045, ST, n=12, m=5)
    mb.box((0, -0.036, 0.290), (0.016, 0.014, 0.022), DS)
    # rear sling swivel base
    mb.box((0, -0.062, -0.420), (0.016, 0.012, 0.024), DS)

    # ---- internal magazine floorplate & trigger group ----
    rounded_side(mb, -0.018, 0.108, -0.045, -0.030, 0.007, 0.040, DS)
    screw(mb, 0.022, -0.037, 0.020, 0.007, "x", ST)
    screw(mb, 0.022, -0.037, 0.085, 0.007, "x", ST)
    trigger_group(mb, z=-0.026, y_top=-0.030, guard_len=0.108, guard_depth=0.050, guard_mat=DS, trigger_mat=ST)

    # ---- bolt action & receiver ----
    rounded_side(mb, -0.172, 0.135, 0.040, 0.084, 0.016, 0.048, BL)
    mb.loft([((0, 0.060, -0.170), 0.025, 0.027), ((0, 0.060, -0.150), 0.028, 0.030),
             ((0, 0.060, 0.120), 0.028, 0.030), ((0, 0.060, 0.140), 0.025, 0.026)], BL, n=16, cap_start=True, cap_end=True)
    # bolt shroud + cocking piece
    mb.loft([((0, 0.060, -0.208), 0.017, 0.017), ((0, 0.060, -0.198), 0.022, 0.022),
             ((0, 0.060, -0.168), 0.021, 0.021)], DS, n=14, cap_start=True, cap_end=True)
    mb.loft([((0, 0.060, -0.216), 0.011, 0.011), ((0, 0.060, -0.207), 0.015, 0.015)], ST, n=12, cap_start=True, cap_end=True)
    # bolt handle + knob (right)
    tube_x(mb, 0.024, 0.038, 0.059, -0.050, 0.014, DS, n=12)
    capsule(mb, (0.034, 0.059, -0.050), (0.064, 0.050, -0.044), 0.0095, ST, 0.009, n=10)
    capsule(mb, (0.064, 0.050, -0.044), (0.074, 0.022, -0.032), 0.009, ST, 0.009, n=10)
    mb.ellipsoid((0.077, 0.011, -0.029), (0.018, 0.017, 0.020), ST, n=12, m=6)
    # ejection port
    mb.box((0.027, 0.062, 0.050), (0.007, 0.020, 0.072), BK)
    mb.box((0.029, 0.072, 0.050), (0.007, 0.006, 0.076), BL)
    # tang safety at rear of receiver
    side(mb, [(-0.160, 0.084), (-0.128, 0.084), (-0.122, 0.094), (-0.152, 0.096)], 0.018, DS)
    # action screw
    screw(mb, 0.026, 0.046, 0.128, 0.008, "x", ST)

    # ---- barrel ----
    tube_z(mb, 0.132, 0.158, BY, 0.019, BL, n=16)
    barrel(mb, 0.150, 0.598, BY, 0.0138, BL, bore_r=0.0058, n=16, steps=3, taper=0.80)
    # muzzle crown ring
    mb.loft([((0, BY, 0.592), 0.0118, 0.0118), ((0, BY, 0.604), 0.0118, 0.0118)], DS, n=16, cap_start=True, cap_end=True)
    mb.loft([((0, BY, 0.600), 0.0082, 0.0082), ((0, BY, 0.607), 0.0072, 0.0072)], BK, n=14, cap_start=False, cap_end=True)
    # front sight base? M40 is scope-only; add tiny sling stud band under barrel
    mb.box((0, BY - 0.014, 0.300), (0.028, 0.010, 0.020), DS)

    # ---- scope rail & classic long scope ----
    scope_rail(mb, -0.110, 0.128, 0.090, width=0.024, mat=DS)
    scope(mb, -0.092, 0.248, 0.158, r=0.0168, mounts=(-0.045, 0.090), rail_y=0.105,
          body_mat=BL, trim_mat=BL, lens_mat=M("Glass"), sunshade=0.040, r_obj=1.82, r_eye=1.22)
    # turret caps (classic black)
    mb.box((0.002, 0.186, 0.072), (0.020, 0.006, 0.030), DS)
    # scope ring screws
    for zm in (-0.045, 0.090):
        for s in (-1, 1):
            screw(mb, s * 0.020, 0.182, zm, 0.005, "x", ST)

    return mb


# ===========================================================================
# M110  (semi-auto precision rifle, tan/black chassis with suppressor & bipod)
# ===========================================================================
def build_m110():
    setup_materials()
    mb = MeshBuilder("Weapon_M110")
    ST, DS, BL, BK = M("Steel"), M("DarkSteel"), M("Blued"), M("Black")
    TAN, TD = M("Tan"), M("TanDark")
    BY = 0.040

    # ---- lower receiver ----
    lower = [(-0.140, 0.018), (-0.132, -0.026), (-0.080, -0.040), (0.010, -0.050), (0.090, -0.052),
             (0.155, -0.034), (0.165, 0.014), (0.140, 0.030), (-0.040, 0.030), (-0.100, 0.026)]
    side(mb, lower, 0.054, DS)
    # magwell flare
    side(mb, [(0.054, -0.024), (0.146, -0.024), (0.158, -0.060), (0.048, -0.060)], 0.060, BL)
    # upper receiver
    mb.loft([((0, 0.042, -0.142), 0.028, 0.030), ((0, 0.044, -0.120), 0.031, 0.036),
             ((0, 0.046, 0.030), 0.032, 0.038), ((0, 0.046, 0.130), 0.032, 0.036),
             ((0, 0.044, 0.152), 0.029, 0.028)], DS, n=16, cap_start=True, cap_end=True)
    for s in (-1, 1):
        side(mb, [(-0.118, 0.028), (0.132, 0.028), (0.132, 0.058), (-0.118, 0.058)], 0.006, BL, x=s * 0.031)
    # ejection port, brass deflector, forward assist
    mb.box((0.033, 0.044, 0.070), (0.008, 0.022, 0.068), BK)
    mb.box((0.035, 0.056, 0.070), (0.008, 0.007, 0.072), ST)
    capsule(mb, (0.028, 0.060, 0.098), (0.044, 0.070, 0.115), 0.011, DS, 0.010, n=10)
    side(mb, [(0.112, 0.050), (0.134, 0.040), (0.136, 0.070), (0.110, 0.062)], 0.014, DS, x=0.032)
    # charging handle at rear
    mb.box((0, 0.056, -0.154), (0.060, 0.012, 0.022), DS)
    for s in (-1, 1):
        mb.box((s * 0.032, 0.056, -0.156), (0.014, 0.020, 0.026), BL)
    # controls left side: bolt catch, selector, mag release, pins
    side(mb, [(-0.010, -0.020), (0.012, -0.020), (0.012, 0.030), (0.000, 0.030), (0.000, 0.004), (-0.010, 0.004)], 0.008, ST, x=-0.032)
    for s in (-1, 1):
        tube_x(mb, s * 0.030 - 0.003, s * 0.030 + 0.003, 0.006, -0.060, 0.011, DS, n=10)
        mb.box((s * 0.038, 0.006, -0.072), (0.007, 0.009, 0.026), DS, rot=(30, 0, 0))
        for z, y in ((-0.075, -0.014), (0.020, -0.022), (0.128, -0.020)):
            screw(mb, s * 0.031, y, z, 0.007, "x", ST)
    # trigger guard + trigger
    trigger_group(mb, z=-0.002, y_top=-0.046, guard_len=0.084, guard_depth=0.046, guard_mat=DS, trigger_mat=ST)
    # ambidextrous mag release
    side(mb, [(0.150, -0.034), (0.170, -0.030), (0.168, -0.056), (0.150, -0.050)], 0.018, DS)

    # ---- handguard (long free-float octagonal tube) ----
    mb.loft([((0, 0.042, 0.145), 0.033, 0.036), ((0, 0.042, 0.170), 0.037, 0.040),
             ((0, 0.042, 0.400), 0.037, 0.040), ((0, 0.042, 0.436), 0.033, 0.035)], DS, n=8, cap_start=True, cap_end=True)
    # barrel nut ring + front cap
    mb.loft([((0, 0.042, 0.138), 0.040, 0.040), ((0, 0.042, 0.156), 0.036, 0.036)], BL, n=16, cap_start=True, cap_end=True)
    mb.loft([((0, 0.042, 0.426), 0.035, 0.037), ((0, 0.042, 0.444), 0.030, 0.031)], BL, n=14, cap_start=True, cap_end=True)
    # rail panels (tan) + vent slots
    for s in (-1, 1):
        for z0, z1 in ((0.182, 0.245), (0.285, 0.352)):
            mb.box((s * 0.038, 0.042, (z0 + z1) * 0.5), (0.010, 0.028, z1 - z0), TAN)
            for k in range(4):
                zz = z0 + 0.010 + k * 0.018
                mb.box((s * 0.044, 0.042, zz), (0.004, 0.020, 0.007), TD)
        for z in (0.262, 0.375, 0.408):
            mb.box((s * 0.036, 0.042, z), (0.006, 0.020, 0.018), BK)
    # bottom tan rail cover segment
    mb.box((0, 0.002, 0.230), (0.034, 0.010, 0.095), TAN)
    # top rail: receiver + full length handguard
    picatinny(mb, -0.105, 0.436, 0.080, width=0.027, mat=DS, pitch=0.012, gap=0.004, base_h=0.010, tooth_h=0.007)

    # ---- heavy barrel + suppressor ----
    tube_z(mb, 0.430, 0.456, BY, 0.019, DS, n=16)
    barrel(mb, 0.450, 0.648, BY, 0.0132, DS, bore_r=0.0058, n=16, steps=2, taper=0.85)
    tube_z(mb, 0.640, 0.672, BY, 0.0175, BL, n=16)
    suppressor(mb, 0.664, 0.900, BY, 0.0265, mat=M("Black"), ribbed=False)
    # tan suppressor cover
    mb.loft([((0, BY, 0.716), 0.0298, 0.0298), ((0, BY, 0.728), 0.0305, 0.0305),
             ((0, BY, 0.850), 0.0305, 0.0305), ((0, BY, 0.862), 0.0298, 0.0298)], TAN, n=16, cap_start=True, cap_end=True)
    for z in (0.732, 0.770, 0.808, 0.846):
        mb.torus((0, BY, z), (0, 0, 1), 0.0306, 0.0042, TD, n=16, m=5)
    for z in (0.742, 0.796):
        mb.torus((0, BY, z), (0, 0, 1), 0.0310, 0.0048, M("GripTape"), n=16, m=5)

    # ---- precision adjustable stock ----
    tube_z(mb, -0.310, -0.135, 0.040, 0.016, DS, n=14)
    mb.loft([((0, 0.040, -0.156), 0.022, 0.022), ((0, 0.040, -0.136), 0.022, 0.022)], BL, n=12, cap_start=True, cap_end=True)
    stock = [(-0.250, 0.066), (-0.250, -0.032), (-0.335, -0.074), (-0.466, -0.086), (-0.492, -0.080),
             (-0.492, 0.052), (-0.470, 0.072), (-0.360, 0.076), (-0.280, 0.072)]
    side(mb, stock, 0.054, TAN)
    for s in (-1, 1):
        # skeleton cut-outs
        side(mb, [(-0.300, -0.016), (-0.372, -0.044), (-0.372, -0.028), (-0.300, 0.000)], 0.006, BK, x=s * 0.029)
        side(mb, [(-0.310, 0.034), (-0.430, 0.026), (-0.430, 0.042), (-0.310, 0.052)], 0.006, BK, x=s * 0.029)
        side(mb, [(-0.430, -0.056), (-0.472, -0.062), (-0.472, -0.044), (-0.430, -0.040)], 0.006, BK, x=s * 0.029)
        # adjustment wheels
        mb.ellipsoid((s * 0.030, -0.030, -0.440), (0.006, 0.022, 0.022), DS, n=12, m=5)
        mb.ellipsoid((s * 0.033, -0.030, -0.440), (0.004, 0.012, 0.012), ST, n=10, m=4)
        # sling slot
        side(mb, [(-0.448, 0.010), (-0.476, 0.006), (-0.476, 0.022), (-0.448, 0.026)], 0.006, BK, x=s * 0.029)
    # cheek riser (tan pad + posts)
    rounded_side(mb, -0.455, -0.270, 0.074, 0.104, 0.014, 0.058, TAN)
    rounded_side(mb, -0.450, -0.300, 0.102, 0.108, 0.004, 0.050, M("GripTape"))
    for z in (-0.405, -0.310):
        tube_y(mb, 0.060, 0.110, 0.0, z, 0.010, DS, n=10)
    # butt pad + rear rail
    rounded_side(mb, -0.514, -0.492, -0.086, 0.074, 0.014, 0.060, M("Rubber"))
    for i in range(4):
        mb.box((0, -0.068 + i * 0.036, -0.515), (0.046, 0.007, 0.004), BL)
    side(mb, [(-0.492, 0.030), (-0.486, 0.034), (-0.486, 0.060), (-0.492, 0.056)], 0.030, DS)
    # sling loop at stock front / handguard front
    mb.torus((-0.032, -0.006, -0.255), (1, 0, 0), 0.017, 0.0045, ST, n=12, m=5)
    mb.torus((0.036, 0.010, 0.425), (1, 0, 0), 0.016, 0.0045, ST, n=12, m=5)

    # ---- grip & magazine ----
    pistol_grip(mb, (-0.068, -0.040), length=0.110, back_lean=0.030, width=0.050, depth_top=0.060, depth_bot=0.054,
                mat_frame=TD, mat_panel=M("GripTape"), cap=DS, sections=5)
    grip_texture_strips(mb, (-0.068, -0.040), 0.110, 0.030, 0.050, 0.060, 0.054, TAN,
                        rows=4, cols=3, row_frac=0.56, depth_frac=0.64, thick=0.0032)
    side(mb, [(-0.136, -0.022), (-0.106, -0.020), (-0.100, -0.042), (-0.126, -0.036)], 0.032, DS)
    curved_magazine(mb, (0.092, -0.056),
                    [(-0.001, -0.031), (0.002, -0.033), (0.006, -0.033), (0.011, -0.033), (0.015, -0.031),
                     (0.018, -0.029), (0.021, -0.024)],
                    BL, DS, width=0.054, depth=0.068, rib_every=2)
    mb.box((0, -0.272, 0.158), (0.058, 0.014, 0.074), TAN, rot=(-14, 0, 0))

    # ---- scope rail + precision scope ----
    scope(mb, -0.090, 0.255, 0.158, r=0.0205, mounts=(-0.038, 0.126), rail_y=0.097,
          body_mat=BL, trim_mat=DS, lens_mat=M("Glass"), sunshade=0.048, r_obj=1.56, r_eye=1.28)
    # small accessory rail / level on front ring
    mb.box((0.040, 0.142, 0.126), (0.030, 0.012, 0.020), DS)
    mb.ellipsoid((0.054, 0.147, 0.126), (0.004, 0.006, 0.010), M("Lens"), n=8, m=4)

    # ---- deployed bipod ----
    mb.box((0, 0.000, 0.392), (0.040, 0.022, 0.050), DS)
    tube_x(mb, -0.032, 0.032, -0.006, 0.392, 0.011, ST, n=10)
    knee_y, knee_z = -0.072, 0.378
    for s in (-1, 1):
        # upper leg outward
        capsule(mb, (s * 0.020, -0.006, 0.392), (s * 0.058, knee_y, knee_z), 0.0085, DS, 0.0075, n=10)
        # lower telescoping leg
        capsule(mb, (s * 0.058, knee_y, knee_z), (s * 0.070, -0.166, 0.386), 0.0065, ST, 0.0055, n=10)
        # extension step / collar
        mb.loft([((s * 0.064, -0.104, 0.382), 0.009, 0.009), ((s * 0.065, -0.116, 0.383), 0.009, 0.009)], DS, n=10, cap_start=True, cap_end=True)
        # foot
        mb.ellipsoid((s * 0.071, -0.172, 0.386), (0.016, 0.010, 0.022), M("Rubber"), n=10, m=5)
        mb.box((s * 0.071, -0.164, 0.386), (0.018, 0.014, 0.020), DS)
        # pivot screw
        screw(mb, s * 0.034, -0.006, 0.392, 0.008, "x", ST)
    # cross brace
    capsule(mb, (-0.052, knee_y + 0.018, knee_z - 0.006), (0.052, knee_y + 0.018, knee_z - 0.006), 0.0045, ST, 0.0045, n=8)
    # deployment spring hints
    for s in (-1, 1):
        capsule(mb, (s * 0.026, -0.020, 0.390), (s * 0.050, -0.052, 0.380), 0.0035, ST, 0.0035, n=6)

    return mb
