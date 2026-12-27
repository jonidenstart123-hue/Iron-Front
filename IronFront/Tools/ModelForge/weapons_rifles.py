"""
ModelForge assault rifle generators (original stylized hard-surface models):
AKR, M4, M4A1, FAMAS.
"""
import math
from mesh import MeshBuilder, rounded_rect, rot_euler
from wk import (setup_materials, M, side, rounded_side, rounded_box, bevel_box_y, tube_z, tube_x, tube_y,
                capsule, barrel, muzzle_brake, flash_hider, suppressor, picatinny, rail_under, rail_side,
                front_sight, rear_sight, trigger_group, screw, curved_magazine, pistol_grip)


# ===========================================================================
# AKR  (AK-pattern assault rifle, original stylized geometry)
# ===========================================================================
def build_akr():
    setup_materials()
    mb = MeshBuilder("Weapon_AKR")
    DS, ST, BL, BK = M("DarkSteel"), M("Steel"), M("Blued"), M("Black")

    # ---- receiver ----
    rec = [(-0.175, -0.024), (-0.175, 0.030), (-0.130, 0.046), (0.080, 0.050), (0.145, 0.044),
           (0.165, 0.020), (0.165, -0.018), (0.100, -0.032), (0.015, -0.030), (-0.085, -0.026)]
    side(mb, rec, 0.058, DS)
    # stamped side reinforcement rib & rivets
    for s in (-1, 1):
        side(mb, [(-0.10, -0.014), (0.085, -0.014), (0.085, -0.002), (-0.10, -0.002)], 0.006, BL, x=s * 0.030)
        for z, y in ((-0.125, -0.010), (-0.070, 0.030), (0.070, 0.028), (0.118, 0.010), (0.020, -0.018)):
            screw(mb, s * 0.031, y, z, 0.0055, "x", ST)
    # dust cover (rounded top) with rib
    mb.loft([((0, 0.052, -0.120), 0.031, 0.012), ((0, 0.064, -0.085), 0.033, 0.024),
             ((0, 0.070, 0.000), 0.033, 0.026), ((0, 0.068, 0.080), 0.033, 0.024),
             ((0, 0.060, 0.118), 0.031, 0.014)], DS, n=14, cap_start=True, cap_end=True)
    mb.box((0, 0.097, -0.005), (0.012, 0.008, 0.165), BL)
    # rear of dust cover release button
    tube_x(mb, -0.020, 0.020, 0.036, -0.150, 0.012, DS, n=10)
    # rear sight block
    side(mb, [(0.080, 0.052), (0.145, 0.050), (0.145, 0.070), (0.112, 0.088), (0.082, 0.082)], 0.034, DS)
    # rear sight leaf (notch sight)
    side(mb, [(0.086, 0.084), (0.138, 0.090), (0.138, 0.098), (0.086, 0.092)], 0.028, BL)
    for s in (-1, 1):
        mb.box((s * 0.012, 0.100, 0.094), (0.008, 0.014, 0.022), BL)
    mb.box((0, 0.104, 0.132), (0.010, 0.014, 0.008), BL)  # rear notch slider
    # ejection port (right side)
    mb.box((0.030, 0.034, 0.045), (0.008, 0.024, 0.080), BK)
    mb.box((0.033, 0.043, 0.045), (0.008, 0.008, 0.085), ST)
    # charging handle (right side) with bolt carrier stub
    capsule(mb, (0.030, 0.044, 0.105), (0.056, 0.046, 0.108), 0.008, ST, 0.009, n=8)
    mb.capsule((0.050, 0.046, 0.108), (0.062, 0.036, 0.105), 0.007, 0.006, DS, n=8)
    # AK selector lever on right side
    side(mb, [(-0.132, -0.016), (0.035, -0.010), (0.052, 0.000), (0.036, 0.010), (-0.132, 0.004)], 0.006, ST, x=0.032)
    side(mb, [(-0.150, -0.014), (-0.118, -0.014), (-0.118, 0.014), (-0.150, 0.014)], 0.010, ST, x=0.036)
    mb.box((0.040, 0.006, 0.015), (0.006, 0.022, 0.012), ST)

    # ---- barrel & gas system ----
    BY = 0.043
    barrel(mb, 0.150, 0.615, BY, 0.0105, DS, bore_r=0.0055, n=14)
    muzzle_brake(mb, 0.612, 0.678, BY, 0.0175, DS, ports=3)
    # barrel collar in front of handguard
    tube_z(mb, 0.325, 0.345, BY, 0.019, DS, n=14)
    # gas tube above barrel (partly hidden in upper handguard)
    tube_z(mb, 0.145, 0.405, 0.074, 0.0105, DS, n=12)
    # gas block combining barrel and gas tube
    side(mb, [(0.388, 0.016), (0.428, 0.028), (0.438, 0.085), (0.410, 0.092), (0.392, 0.070), (0.378, 0.040)], 0.032, DS)
    mb.box((0.0, 0.088, 0.418), (0.022, 0.012, 0.030), BL)
    # cleaning rod under barrel
    tube_z(mb, 0.240, 0.590, 0.024, 0.0045, ST, n=8)
    mb.loft([((0, 0.024, 0.590), 0.0045, 0.0045), ((0, 0.024, 0.614), 0.0075, 0.0075)], DS, n=8)

    # ---- handguards (wood) ----
    WH = M("Wood")
    # lower handguard with palm swell
    mb.loft([((0, 0.026, 0.152), 0.036, 0.036), ((0, 0.022, 0.180), 0.039, 0.042),
             ((0, 0.020, 0.250), 0.038, 0.041), ((0, 0.024, 0.318), 0.034, 0.035),
             ((0, 0.028, 0.334), 0.032, 0.031)], WH, n=16, cap_start=True, cap_end=True)
    # upper handguard over gas tube
    mb.loft([((0, 0.074, 0.156), 0.024, 0.020), ((0, 0.076, 0.190), 0.026, 0.025),
             ((0, 0.076, 0.270), 0.025, 0.024), ((0, 0.074, 0.306), 0.022, 0.021)],
            WH, n=14, cap_start=True, cap_end=True)
    # handguard metal ferrules
    for z, r, y, rz in ((0.157, 0.039, 0.027, 0.044), (0.327, 0.035, 0.026, 0.035)):
        mb.loft([((0, y, z), r, rz), ((0, y, z + 0.012), r, rz)], DS, n=16, cap_start=True, cap_end=True)
    for z in (0.166, 0.298):
        mb.loft([((0, 0.075, z), 0.027, 0.026), ((0, 0.075, z + 0.010), 0.027, 0.026)], DS, n=14, cap_start=True, cap_end=True)
    # handguard vent cut-outs (dark slots) on sides
    for s in (-1, 1):
        for z in (0.205, 0.240, 0.275):
            mb.box((s * 0.0365, 0.060, z), (0.006, 0.007, 0.024), M("WoodDark"))
        # lower handguard finger grooves
        for z in (0.200, 0.232, 0.264):
            mb.box((s * 0.036, 0.012, z), (0.006, 0.010, 0.022), M("WoodDark"))
    # sling swivel on handguard band
    mb.torus((-0.036, 0.012, 0.333), (1, 0, 0), 0.014, 0.004, ST, n=10, m=5)
    mb.box((-0.034, 0.020, 0.333), (0.012, 0.018, 0.020), DS)

    # ---- front sight block ----
    side(mb, [(0.530, 0.016), (0.574, 0.016), (0.574, 0.060), (0.560, 0.070), (0.540, 0.070), (0.530, 0.060)], 0.028, DS)
    front_sight(mb, 0.548, 0.068, base=0.012, post=0.040, mat=BL, wings=True, width=0.020)
    # bayonet lug / cleaning rod guide
    mb.box((0, 0.014, 0.560), (0.018, 0.020, 0.030), DS)

    # ---- stock ----
    WD = M("WoodDark")
    stock = [(-0.170, 0.040), (-0.170, -0.026), (-0.250, -0.052), (-0.330, -0.080), (-0.368, -0.072),
             (-0.368, 0.022), (-0.285, 0.038), (-0.205, 0.036)]
    side(mb, stock, 0.042, WH)
    # wood grain ridge strips + butt plate
    for s in (-1, 1):
        side(mb, [(-0.195, 0.012), (-0.345, -0.048), (-0.350, -0.036), (-0.200, 0.024)], 0.005, WD, x=s * 0.021)
    rounded_side(mb, -0.378, -0.364, -0.078, 0.028, 0.008, 0.046, DS)
    rounded_side(mb, -0.382, -0.372, -0.075, 0.025, 0.006, 0.040, BK)
    # upper stock tang
    mb.box((0, 0.044, -0.195), (0.036, 0.014, 0.060), DS)
    screw(mb, 0.024, -0.004, -0.188, 0.007, "x", ST)
    # rear sling swivel
    mb.torus((0.0, -0.072, -0.300), (1, 0, 0), 0.018, 0.0045, ST, n=12, m=6)
    mb.box((0, -0.064, -0.300), (0.026, 0.018, 0.022), DS)

    # ---- pistol grip & trigger group ----
    pistol_grip(mb, (-0.066, -0.026), length=0.108, back_lean=0.030, width=0.046, depth_top=0.052, depth_bot=0.046,
                mat_frame=M("Bakelite"), mat_panel=M("GripTape"), cap=DS)
    trigger_group(mb, z=-0.008, y_top=-0.028, guard_len=0.086, guard_depth=0.050, guard_mat=DS, trigger_mat=ST)
    # mag release paddle in front of trigger guard
    side(mb, [(0.070, -0.028), (0.090, -0.028), (0.088, -0.052), (0.074, -0.048)], 0.012, DS)

    # ---- magazine (curved, ribbed) ----
    curved_magazine(mb, (0.105, -0.030),
                    [(-0.002, -0.038), (0.002, -0.042), (0.009, -0.042), (0.018, -0.040), (0.026, -0.036), (0.032, -0.030)],
                    M("Bakelite"), DS, width=0.056, depth=0.060, rib_every=2)
    # magwell collar
    mb.loft([((0, -0.006, 0.105), 0.036, 0.020), ((0, -0.036, 0.105), 0.036, 0.020)], DS, n=12, cap_start=True, cap_end=True)

    # AK-style ribbed butt stock kit / accessory accessory? small cleaning kit tube in stock (subtle)
    # No external attachments, keeps silhouette clean.

    return mb


# ===========================================================================
# M4 / M4A1 family
# ===========================================================================
def _build_m4_family(variant="m4"):
    setup_materials()
    is_a1 = variant == "m4a1"
    name = "Weapon_M4A1" if is_a1 else "Weapon_M4"
    mb = MeshBuilder(name)
    DS, ST, BL, BK = M("DarkSteel"), M("Steel"), M("Blued"), M("Black")

    # ---- lower receiver ----
    lower = [(-0.120, 0.010), (-0.112, -0.030), (-0.065, -0.040), (0.015, -0.046), (0.075, -0.045),
             (0.120, -0.028), (0.120, 0.012), (0.045, 0.018), (-0.045, 0.018), (-0.095, 0.020)]
    side(mb, lower, 0.050, DS)
    # magwell flare
    side(mb, [(0.050, -0.020), (0.118, -0.020), (0.128, -0.050), (0.042, -0.050)], 0.054, BL)
    # upper receiver (rounded body)
    mb.loft([((0, 0.038, -0.126), 0.026, 0.028), ((0, 0.040, -0.112), 0.029, 0.033),
             ((0, 0.042, 0.020), 0.030, 0.035), ((0, 0.042, 0.104), 0.030, 0.034),
             ((0, 0.040, 0.120), 0.028, 0.027)], DS, n=16, cap_start=True, cap_end=True)
    # side flats & forward assist housing
    for s in (-1, 1):
        side(mb, [(-0.110, 0.026), (0.105, 0.026), (0.105, 0.052), (-0.110, 0.052)], 0.006, BL, x=s * 0.029)
    mb.loft([((0.026, 0.056, 0.076), 0.011, 0.011), ((0.041, 0.066, 0.094), 0.010, 0.010)], DS, n=10, cap_start=True, cap_end=True)
    # ejection port + dust cover on right
    mb.box((0.031, 0.038, 0.040), (0.008, 0.026, 0.066), BK)
    mb.box((0.034, 0.050, 0.040), (0.008, 0.008, 0.070), ST)
    # bolt catch, selector, takedown pins on left side
    side(mb, [(0.018, -0.018), (0.036, -0.018), (0.036, 0.026), (0.026, 0.026), (0.026, 0.004), (0.018, 0.004)], 0.007, ST, x=-0.030)
    tube_x(mb, -0.038, -0.028, 0.006, -0.050, 0.010, ST, n=10)
    mb.box((-0.040, 0.014, -0.061), (0.012, 0.022, 0.010), DS)
    for s in (-1, 1):
        for z, y in ((-0.060, -0.010), (0.030, -0.016), (0.020, 0.022)):
            screw(mb, s * 0.028, y, z, 0.0065, "x", ST)
    # trigger guard + trigger
    trigger_group(mb, z=-0.006, y_top=-0.040, guard_len=0.078, guard_depth=0.042, guard_mat=DS, trigger_mat=ST)

    # ---- buffer tube & stock ----
    tube_z(mb, -0.290, -0.118, 0.036, 0.0155, DS, n=14)
    # castle nut
    mb.loft([((0, 0.036, -0.146), 0.021, 0.021), ((0, 0.036, -0.128), 0.021, 0.021)], BL, n=12, cap_start=True, cap_end=True)
    for k in range(6):
        a = k * math.pi / 3
        mb.box((math.cos(a) * 0.020, 0.036 + math.sin(a) * 0.020, -0.137), (0.008, 0.008, 0.016), DS, rot=(0, 0, math.degrees(a)))
    # stock body
    stock_mat = M("TanDark") if is_a1 else M("Polymer")
    stock = [(-0.195, 0.056), (-0.195, -0.026), (-0.260, -0.060), (-0.320, -0.080), (-0.338, -0.074),
             (-0.338, 0.040), (-0.318, 0.064), (-0.255, 0.072), (-0.210, 0.066)]
    side(mb, stock, 0.050, stock_mat)
    # hollow cut-out hint both sides
    for s in (-1, 1):
        side(mb, [(-0.230, -0.004), (-0.305, -0.030), (-0.305, -0.010), (-0.230, 0.018)], 0.004, BK, x=s * 0.025)
        side(mb, [(-0.240, 0.036), (-0.305, 0.024), (-0.305, 0.040), (-0.240, 0.052)], 0.004, BL if not is_a1 else M("Tan"), x=s * 0.025)
    # cheek riser
    rounded_side(mb, -0.300, -0.205, 0.052, 0.078, 0.012, 0.046, stock_mat)
    # butt pad with ribs
    rounded_side(mb, -0.352, -0.334, -0.078, 0.050, 0.010, 0.052, M("Rubber"))
    for i in range(4):
        mb.box((0, -0.062 + i * 0.028, -0.353), (0.040, 0.007, 0.004), BL)
    # adjustment lever
    side(mb, [(-0.245, -0.044), (-0.200, -0.032), (-0.202, -0.022), (-0.247, -0.036)], 0.034, DS)
    # sling loop on stock
    mb.torus((0.027, -0.040, -0.250), (1, 0, 0), 0.014, 0.004, ST, n=10, m=5)

    # ---- handguard / rail ----
    HG_MAT = M("TanDark") if is_a1 else DS
    # octagonal-style handguard tube
    mb.loft([((0, 0.040, 0.120), 0.031, 0.032), ((0, 0.042, 0.150), 0.033, 0.034),
             ((0, 0.042, 0.310), 0.033, 0.034), ((0, 0.040, 0.345), 0.030, 0.031)], HG_MAT, n=8, cap_start=True, cap_end=True)
    # barrel nut / delta ring
    mb.loft([((0, 0.041, 0.112), 0.038, 0.034), ((0, 0.041, 0.138), 0.034, 0.034)], DS, n=16, cap_start=True, cap_end=True)
    mb.loft([((0, 0.041, 0.336), 0.030, 0.030), ((0, 0.041, 0.350), 0.026, 0.026)], DS, n=14, cap_start=True, cap_end=True)
    # top rail along receiver and handguard
    picatinny(mb, -0.095, 0.340, 0.078, width=0.024, mat=DS, pitch=0.012, gap=0.004)
    # side + bottom rail teeth on handguard
    for s in (-1, 1):
        rail_side(mb, s * 0.032, 0.145, 0.330, 0.040, height=0.022, mat=DS, pitch=0.012, tooth_w=0.007)
    rail_under(mb, 0.150, 0.325, 0.008, width=0.026, mat=DS, pitch=0.012, tooth_h=0.007)
    # rail covers / vent slots
    if is_a1:
        for s in (-1, 1):
            for z in (0.180, 0.230, 0.280):
                mb.box((s * 0.036, 0.040, z), (0.012, 0.026, 0.040), M("Tan"), rot=(0, 0, 0))
    else:
        for s in (-1, 1):
            for z in (0.175, 0.210, 0.245, 0.280, 0.310):
                mb.box((s * 0.0345, 0.040, z), (0.006, 0.016, 0.024), BK)

    # ---- barrel & muzzle ----
    BY = 0.040
    barrel(mb, 0.340, 0.590, BY, 0.0095, DS, bore_r=0.0048, n=14)
    if is_a1:
        # carbine-length barrel + suppressor
        tube_z(mb, 0.560, 0.600, BY, 0.013, DS, n=12)
        suppressor(mb, 0.590, 0.790, BY, 0.025, mat=M("Black"), ribbed=True)
        # tan suppressor cover band
        mb.loft([((0, BY, 0.640), 0.028, 0.028), ((0, BY, 0.748), 0.028, 0.028)], M("TanDark"), n=16, cap_start=False, cap_end=False)
        for z in (0.632, 0.668, 0.720, 0.756):
            mb.loft([((0, BY, z), 0.0295, 0.0295), ((0, BY, z + 0.008), 0.0295, 0.0295)], M("GripTape"), n=16, cap_start=False, cap_end=True)
    else:
        flash_hider(mb, 0.585, 0.648, BY, 0.013, DS, slots=4, n=12)
    # low-profile gas block
    mb.box((0, 0.052, 0.455), (0.024, 0.030, 0.032), DS)
    tube_z(mb, 0.455, 0.480, 0.060, 0.0045, ST, n=8)
    # sling swivel on front sight base / rail
    mb.torus((0.028, 0.014, 0.342), (1, 0, 0), 0.016, 0.004, ST, n=10, m=5)

    # ---- grip ----
    grip_mat = M("TanDark") if is_a1 else M("Polymer")
    pistol_grip(mb, (-0.066, -0.040), length=0.108, back_lean=0.030, width=0.046, depth_top=0.054, depth_bot=0.050,
                mat_frame=grip_mat, mat_panel=M("GripTape"), cap=DS)
    # beavertail / grip tang
    side(mb, [(-0.112, -0.022), (-0.086, -0.026), (-0.078, -0.044), (-0.106, -0.036)], 0.028, DS)
    # trigger guard front check (small)
    mb.box((0, -0.086, 0.040), (0.022, 0.008, 0.016), DS)

    # ---- magazine (STANAG curved) ----
    mag_mat = M("TanDark") if is_a1 else M("PolymerGrey")
    curved_magazine(mb, (0.084, -0.045),
                    [(-0.001, -0.036), (0.003, -0.038), (0.009, -0.038), (0.015, -0.038), (0.021, -0.036), (0.026, -0.032)],
                    mag_mat, DS, width=0.050, depth=0.060, rib_every=2)
    if is_a1:
        # tan ranger plates / pull tab on base
        mb.box((0, -0.272, 0.158), (0.052, 0.014, 0.066), M("TanDark"), rot=(-12, 0, 0))

    # ---- sights ----
    if not is_a1:
        # M4 classic: detachable carry handle + A-frame front sight
        # carry handle base + rear sight tower + top bar (creates visible gap under bar)
        side(mb, [(-0.104, 0.086), (-0.050, 0.086), (-0.040, 0.128), (-0.075, 0.136), (-0.102, 0.112)], 0.044, DS)
        side(mb, [(-0.086, 0.088), (0.050, 0.088), (0.062, 0.108), (0.045, 0.114), (-0.060, 0.114), (-0.090, 0.102)], 0.040, DS)
        mb.box((0, 0.116, 0.005), (0.036, 0.012, 0.105), BL)
        # rear aperture + elevation knob
        mb.box((-0.004, 0.132, -0.070), (0.030, 0.026, 0.028), DS)
        mb.box((-0.004, 0.147, -0.070), (0.014, 0.014, 0.012), BK)
        for s in (-1, 1):
            tube_x(mb, s * 0.022 - 0.006, s * 0.022 + 0.006, 0.122, -0.060, 0.012, ST, n=10)
        # A-frame front sight tower
        side(mb, [(0.318, 0.068), (0.392, 0.068), (0.372, 0.138), (0.352, 0.138)], 0.030, DS)
        mb.box((0, 0.122, 0.358), (0.022, 0.032, 0.022), DS)
        mb.box((0, 0.142, 0.360), (0.007, 0.030, 0.010), BL)
        for s in (-1, 1):
            mb.box((s * 0.016, 0.136, 0.356), (0.006, 0.040, 0.020), DS)
        # carry handle rear sight windage
    else:
        # M4A1 SOPMOD: low-profile rear BUIS + holographic sight
        rear_sight(mb, -0.055, 0.090, base=0.014, height=0.030, mat=BL, kind="flip")
        # holographic sight (EOTech-like original shape)
        mb.box((0, 0.106, 0.020), (0.050, 0.030, 0.088), DS)
        mb.box((0, 0.098, 0.020), (0.054, 0.014, 0.040), BL)
        mb.box((0, 0.100, -0.028), (0.036, 0.022, 0.026), DS)
        # protective hood
        side(mb, [(0.020, 0.120), (0.066, 0.120), (0.072, 0.148), (0.062, 0.168), (0.024, 0.168), (0.014, 0.148)], 0.056, DS)
        # window with glass
        side(mb, [(0.030, 0.126), (0.060, 0.126), (0.064, 0.148), (0.058, 0.160), (0.028, 0.160), (0.022, 0.148)], 0.060, BL)
        side(mb, [(0.032, 0.129), (0.058, 0.129), (0.061, 0.147), (0.056, 0.157), (0.030, 0.157), (0.025, 0.147)], 0.061, M("Glass"))
        # reticle ring
        mb.torus((0, 0.143, 0.044), (0, 0, 1), 0.009, 0.0016, M("Red"), n=12, m=4)
        mb.box((0, 0.143, 0.044), (0.002, 0.002, 0.002), M("Red"))
        # buttons on left
        for z in (-0.010, 0.004):
            mb.box((-0.055, 0.108, z), (0.006, 0.010, 0.010), ST)
        # laser/illuminator module on right handguard
        mb.box((0.048, 0.046, 0.285), (0.032, 0.034, 0.085), DS)
        mb.loft([((0.050, 0.046, 0.325), 0.014, 0.014), ((0.050, 0.046, 0.336), 0.017, 0.017)], BL, n=12, cap_start=True, cap_end=True)
        mb.loft([((0.050, 0.046, 0.335), 0.011, 0.011), ((0.050, 0.046, 0.338), 0.010, 0.010)], M("Lens"), n=12, cap_start=True, cap_end=True)
        mb.box((0.048, 0.064, 0.285), (0.016, 0.006, 0.070), M("Tan"))
        # pressure switch cable along top rail
        capsule(mb, (0.040, 0.070, 0.330), (0.040, 0.084, 0.220), 0.004, M("Rubber"), n=6)
        capsule(mb, (0.040, 0.084, 0.220), (0.026, 0.096, 0.150), 0.004, M("Rubber"), n=6)
        # stubby vertical foregrip on bottom rail
        tube_y(mb, -0.010, -0.095, 0.0, 0.235, 0.019, M("Polymer"), r1=0.017, n=14)
        tube_y(mb, -0.095, -0.110, 0.0, 0.235, 0.022, M("TanDark"), n=14)
        for z in (0.222, 0.232, 0.242):
            mb.loft([((0, -0.088, z), 0.020, 0.020), ((0, -0.080, z), 0.021, 0.021)], M("Tan"), n=14, cap_start=False, cap_end=False)
        # front flip sight tucked at rail front
        front_sight(mb, 0.318, 0.090, base=0.012, post=0.026, mat=BL, wings=True, width=0.018)

    return mb


def build_m4():
    return _build_m4_family("m4")


def build_m4a1():
    return _build_m4_family("m4a1")


# ===========================================================================
# FAMAS (bullpup assault rifle)
# ===========================================================================
def build_famas():
    setup_materials()
    mb = MeshBuilder("Weapon_FAMAS")
    DS, ST, BL, BK = M("DarkSteel"), M("Steel"), M("Blued"), M("Black")
    POLY = M("PolymerGrey")

    # ---- main bullpup shell ----
    shell = [(-0.350, 0.000), (-0.352, 0.060), (-0.310, 0.094), (-0.180, 0.100), (0.060, 0.098),
             (0.175, 0.086), (0.200, 0.060), (0.190, 0.010), (0.150, -0.010), (0.060, -0.004),
             (0.020, 0.018), (-0.060, 0.010), (-0.120, -0.016), (-0.270, -0.020), (-0.340, -0.030)]
    side(mb, shell, 0.060, POLY)
    # side panel depressions + polymer ridges
    for s in (-1, 1):
        side(mb, [(-0.300, 0.018), (-0.150, 0.016), (-0.150, 0.074), (-0.300, 0.070)], 0.006, M("OliveDark"), x=s * 0.031)
        side(mb, [(-0.110, 0.022), (0.020, 0.024), (0.020, 0.076), (-0.110, 0.074)], 0.006, BL, x=s * 0.031)
        for z in (-0.280, -0.245, -0.210, -0.175):
            mb.box((s * 0.034, 0.046, z), (0.005, 0.040, 0.012), M("Polymer"))
        # ejection port (right side, bullpup rear)
        if s == 1:
            mb.box((0.032, 0.046, -0.085), (0.008, 0.026, 0.076), BK)
            mb.box((0.034, 0.058, -0.085), (0.007, 0.010, 0.080), ST)
        for z, y in ((-0.330, 0.030), (-0.130, 0.010), (0.050, 0.010), (0.140, 0.030)):
            screw(mb, s * 0.031, y, z, 0.006, "x", ST)
    # cheek rest
    rounded_side(mb, -0.260, -0.100, 0.094, 0.112, 0.008, 0.052, BK)
    # butt pad
    rounded_side(mb, -0.368, -0.350, -0.032, 0.096, 0.014, 0.060, M("Rubber"))
    for i in range(4):
        mb.box((0, -0.010 + i * 0.026, -0.369), (0.046, 0.007, 0.004), BL)

    # ---- barrel ----
    BY = 0.044
    barrel(mb, 0.180, 0.500, BY, 0.0105, DS, bore_r=0.0055, n=14)
    # long FAMAS-style flash hider / rifle grenade launcher rings
    mb.loft([((0, BY, 0.488), 0.015, 0.015), ((0, BY, 0.506), 0.021, 0.021),
             ((0, BY, 0.512), 0.021, 0.021), ((0, BY, 0.518), 0.016, 0.016),
             ((0, BY, 0.594), 0.016, 0.016), ((0, BY, 0.604), 0.020, 0.020)], DS, n=14, cap_start=True, cap_end=True)
    for z in (0.512, 0.548, 0.584):
        mb.loft([((0, BY, z), 0.0185, 0.0185), ((0, BY, z + 0.008), 0.0185, 0.0185)], BL, n=14, cap_start=True, cap_end=True)
    mb.loft([((0, BY, 0.602), 0.0115, 0.0115), ((0, BY, 0.606), 0.010, 0.010)], BK, n=14, cap_start=False, cap_end=True)
    # folded bipod under barrel/handguard
    for s in (-1, 1):
        capsule(mb, (s * 0.020, 0.010, 0.260), (s * 0.018, 0.022, 0.480), 0.006, DS, 0.005, n=8)
        mb.ellipsoid((s * 0.018, 0.022, 0.484), (0.010, 0.010, 0.016), BK, n=8, m=4)
    mb.box((0, 0.012, 0.262), (0.040, 0.020, 0.022), DS)

    # ---- handguard / forend ----
    mb.loft([((0, 0.034, 0.160), 0.036, 0.038), ((0, 0.034, 0.190), 0.040, 0.042),
             ((0, 0.034, 0.280), 0.039, 0.041), ((0, 0.036, 0.320), 0.033, 0.036)], POLY, n=14, cap_start=True, cap_end=True)
    for s in (-1, 1):
        for z in (0.200, 0.238, 0.276):
            mb.box((s * 0.037, 0.046, z), (0.006, 0.010, 0.024), BK)
        mb.box((s * 0.036, 0.022, 0.230), (0.006, 0.012, 0.070), BK)
    mb.loft([((0, 0.035, 0.312), 0.038, 0.040), ((0, 0.035, 0.326), 0.033, 0.035)], DS, n=14, cap_start=True, cap_end=True)

    # ---- large carry handle ----
    # rear support
    side(mb, [(-0.070, 0.090), (0.005, 0.090), (0.070, 0.160), (0.020, 0.166)], 0.032, POLY)
    # front support
    side(mb, [(0.175, 0.082), (0.238, 0.078), (0.250, 0.158), (0.192, 0.164)], 0.032, POLY)
    # top bar
    side(mb, [(-0.020, 0.148), (0.272, 0.148), (0.286, 0.166), (0.262, 0.186), (0.010, 0.190), (-0.050, 0.172)], 0.040, POLY)
    # upper cheek / scope rail on carry handle
    picatinny(mb, 0.000, 0.255, 0.190, width=0.024, mat=DS, pitch=0.012, gap=0.004, base_h=0.008, tooth_h=0.007)
    # integrated sights (small)
    rear_sight(mb, -0.012, 0.204, base=0.010, height=0.024, mat=DS, kind="flip")
    front_sight(mb, 0.242, 0.204, base=0.008, post=0.028, mat=DS, wings=True, width=0.016)
    # carry handle side lightening cut-outs
    for s in (-1, 1):
        side(mb, [(-0.005, 0.158), (0.040, 0.158), (0.074, 0.182), (0.026, 0.184)], 0.004, BK, x=s * 0.021)
        side(mb, [(0.190, 0.156), (0.240, 0.154), (0.248, 0.178), (0.200, 0.180)], 0.004, BK, x=s * 0.021)
        mb.box((s * 0.022, 0.166, 0.100), (0.005, 0.026, 0.060), M("OliveDark"))
    # cocking handle / charging handle under carry handle
    side(mb, [(0.060, 0.100), (0.150, 0.100), (0.150, 0.114), (0.060, 0.114)], 0.026, DS)
    capsule(mb, (-0.012, 0.132, 0.152), (-0.012, 0.150, 0.152), 0.007, ST, 0.008, n=8)
    mb.ellipsoid((-0.020, 0.146, 0.152), (0.022, 0.011, 0.011), DS, n=8, m=4)

    # ---- grip, trigger, guard ----
    pistol_grip(mb, (-0.030, -0.004), length=0.112, back_lean=0.030, width=0.046, depth_top=0.054, depth_bot=0.048,
                mat_frame=POLY, mat_panel=M("GripTape"), cap=DS)
    # oversized trigger guard (FAMAS hand guard style)
    capsule(mb, (0.0, 0.005, 0.040), (0.0, -0.058, 0.042), 0.008, DS, 0.008, n=8)
    capsule(mb, (0.0, -0.058, 0.042), (0.0, -0.060, 0.118), 0.008, DS, 0.008, n=8)
    capsule(mb, (0.0, -0.060, 0.118), (0.0, -0.020, 0.140), 0.008, DS, 0.008, n=8)
    capsule(mb, (0, 0.002, 0.030), (0, -0.026, 0.025), 0.007, ST, 0.006, n=8)
    capsule(mb, (0, -0.026, 0.025), (0, -0.046, 0.030), 0.006, ST, 0.0045, n=8)
    # fire selector near grip
    tube_x(mb, 0.030, 0.040, 0.030, -0.055, 0.012, DS, n=12)
    mb.box((0.042, 0.030, -0.055), (0.008, 0.010, 0.036), M("Red"), rot=(35, 0, 0))
    # takedown pins
    tube_x(mb, -0.040, 0.040, 0.020, 0.130, 0.011, ST, n=10)
    tube_x(mb, -0.040, 0.040, 0.020, -0.250, 0.011, ST, n=10)

    # ---- magazine (behind grip) ----
    curved_magazine(mb, (-0.128, -0.020),
                    [(-0.002, -0.038), (0.001, -0.040), (0.004, -0.040), (0.007, -0.040), (0.009, -0.040), (0.010, -0.034)],
                    M("PolymerGrey"), DS, width=0.052, depth=0.060, rib_every=2)
    # magwell collar
    mb.loft([((0, 0.000, -0.126), 0.034, 0.020), ((0, -0.030, -0.126), 0.034, 0.020)], DS, n=12, cap_start=True, cap_end=True)
    # sling loops
    mb.torus((0.032, 0.022, -0.310), (1, 0, 0), 0.015, 0.004, ST, n=10, m=5)
    mb.torus((0.032, 0.030, 0.250), (1, 0, 0), 0.015, 0.004, ST, n=10, m=5)

    return mb
