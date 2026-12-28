"""Main-menu sandstone plaza diorama (pure Python, stdlib only).

Used by maps.py to generate Assets/_Project/Resources/Maps/MenuDiorama.json.
Framed for the menu stage camera at (-1.38, 1.52, 5.15) looking at (-0.16, 1.07, 0),
vertical FOV 31 deg: visible height at depth d is roughly 1.52 +/- 0.277 * d and the
view centre drifts to +X (~ +0.24 m per metre behind the agent). Architecture is
composed along that drifting axis so the central screen band is filled with the
gate, courtyard fountain, palace dome, palms and market props while the area around
the agent (x in [-1.6, 1.6], z in [-1.2, 1.6]) stays clear.
"""

DEF = dict(
    id="MenuDiorama", display="Armory Plaza",
    description="Warm sandstone plaza with a grand gate, market stalls, palms and a domed palace for the main-menu agent stage.",
    special="sandwall", wall_surface="Concrete", floor_surface="Sand",
    cover_surface="Wood", special_surface="Concrete",
    palette=dict(
        floor=0xc9a06e, floor_alt=0xb98b59, floor_line=0x8a6238, wall=0xd8ae74, trim=0x9c7447,
        perimeter=0xbd9160, crate=0x8a6436, crate_trim=0x5d4326, barrel=0x6f7f5a, barrier=0xa98155,
        pillar=0xe0b77e, accent=0xe8b04a, metal=0x8a857c, glass=0x3d5f6a, special=0xc79a62,
        special_trim=0xeac78e, special_top=0x5c8a4a, roof=0x7f5a3a,
    ),
    env=dict(
        fogColor=[0.80, 0.65, 0.46], fogDensity=0.007, ambientColor=[0.56, 0.47, 0.36],
        sunColor=[1.0, 0.88, 0.66], sunEuler=[42.0, -32.0, 0.0], sunIntensity=1.35,
    ),
)


def _box(ctx, name, cx, cy, cz, sx, sy, sz, mat):
    ctx.add_box(name, (cx, cy, cz), (sx, sy, sz), mat, False)


def _cyl(ctx, name, x, z, radius, height, mat, base_y=0.0, segments=12):
    ctx.add_cyl(name, x, z, radius, height, mat, segments=segments, collider=False, base_y=base_y)


def _rect(ctx, name, x0, z0, x1, z1, mat, y=0.008):
    ctx.add_box(name, ((x0 + x1) * 0.5, y, (z0 + z1) * 0.5),
                (abs(x1 - x0), 0.02, abs(z1 - z0)), mat, False)


def _lantern(ctx, name, x, y, z, s=1.0):
    _box(ctx, name + "_Glass", x, y, z, 0.24 * s, 0.34 * s, 0.24 * s, "accent")
    _box(ctx, name + "_Top", x, y + 0.21 * s, z, 0.29 * s, 0.09 * s, 0.29 * s, "metal")
    _box(ctx, name + "_Base", x, y - 0.20 * s, z, 0.29 * s, 0.08 * s, 0.29 * s, "metal")


def _palm(ctx, name, x, z, trunk_h=3.6, scale=1.0, base_y=0.0):
    _cyl(ctx, name + "_Trunk", x, z, 0.20 * scale, trunk_h, "roof", base_y=base_y, segments=8)
    _cyl(ctx, name + "_Crown", x, z, 1.65 * scale, 0.34 * scale, "special_top",
         base_y=base_y + trunk_h - 0.20, segments=10)
    _cyl(ctx, name + "_Crown2", x, z, 1.15 * scale, 0.38 * scale, "special_top",
         base_y=base_y + trunk_h + 0.08, segments=10)
    _cyl(ctx, name + "_Tip", x, z, 0.45 * scale, 0.30 * scale, "accent",
         base_y=base_y + trunk_h + 0.40, segments=8)


def _pot_palm(ctx, name, x, z, trunk_h=1.5, scale=0.42):
    _cyl(ctx, name + "_Pot", x, z, 0.62, 0.85, "special_trim", segments=12)
    _cyl(ctx, name + "_PotRim", x, z, 0.70, 0.14, "trim", base_y=0.80, segments=12)
    _palm(ctx, name, x, z, trunk_h=trunk_h, scale=scale, base_y=0.80)


def _barrel(ctx, name, x, z, r=0.46, h=1.10):
    _cyl(ctx, name, x, z, r, h, "barrel", segments=12)
    _cyl(ctx, name + "_Band0", x, z, r + 0.04, 0.10, "metal", base_y=h * 0.14, segments=12)
    _cyl(ctx, name + "_Band1", x, z, r + 0.04, 0.10, "metal", base_y=h * 0.74, segments=12)


def _crate(ctx, name, x, z, s=1.0, y=0.0, mat="crate"):
    _box(ctx, name, x, y + 0.5 * s, z, s, s, s, mat)
    _box(ctx, name + "_Band", x, y + 0.5 * s, z, s + 0.06, 0.10 * s, s + 0.06, "crate_trim")
    _box(ctx, name + "_Lid", x, y + s - 0.04 * s, z, s + 0.08, 0.08 * s, s + 0.08, "crate_trim")


def _arch_steps(ctx, name, x0, x1, z, depth, spring_y, rise, mat="special_trim", steps=2):
    """Stepped arch haunches inside a rectangular opening [x0, x1]; opening stays clear below spring_y."""
    w = x1 - x0
    for i in range(steps):
        frac = 0.24 if i == 0 else 0.42
        bw = w * frac
        y = spring_y + rise * (i + 0.5) / steps
        _box(ctx, "%s_L%d" % (name, i), x0 + bw * 0.5, y, z, bw, rise / steps, depth, mat)
        _box(ctx, "%s_R%d" % (name, i), x1 - bw * 0.5, y, z, bw, rise / steps, depth, mat)


def _window_x(ctx, name, face_x, normal, y, z, balcony=False, shutters=True, scale=1.0):
    """Window bay on a building face whose outward normal is along +/-X."""
    fx = face_x + normal * 0.02
    _box(ctx, name + "_Frame", fx, y, z, 0.12, 1.78 * scale, 1.38 * scale, "special_trim")
    _box(ctx, name + "_Glass", face_x + normal * 0.06, y, z, 0.08, 1.38 * scale, 0.98 * scale, "glass")
    _box(ctx, name + "_Sill", face_x + normal * 0.12, y - 0.86 * scale, z, 0.30, 0.12, 1.55 * scale, "special_trim")
    if shutters:
        for s in (-1, 1):
            _box(ctx, "%s_Shutter%d" % (name, s), face_x + normal * 0.07, y,
                 z + s * 0.76 * scale, 0.08, 1.48 * scale, 0.44 * scale, "accent")
    if balcony:
        by = y - 1.12 * scale
        bx = face_x + normal * 0.46
        _box(ctx, name + "_Balcony", bx, by, z, 0.96, 0.14, 2.14 * scale, "crate")
        _box(ctx, name + "_BalconyFront", face_x + normal * 0.92, by + 0.36, z, 0.08, 0.58, 2.14 * scale, "crate_trim")
        for s in (-1, 1):
            _box(ctx, "%s_BalconySide%d" % (name, s), bx, by + 0.36, z + s * 1.04 * scale,
                 0.96, 0.58, 0.08, "crate_trim")
        for s in (-0.68, 0.0, 0.68):
            _box(ctx, "%s_BalconyPost%d" % (name, int(s * 100)), face_x + normal * 0.92, by + 0.36,
                 z + s * scale, 0.09, 0.58, 0.09, "crate_trim")
        # flower box on the rail
        _box(ctx, name + "_FlowerBox", face_x + normal * 0.96, by + 0.52, z, 0.26, 0.24, 1.1 * scale, "special_top")


def _door_x(ctx, name, face_x, normal, z, w=1.25, h=2.3):
    _box(ctx, name + "_Frame", face_x + normal * 0.015, h * 0.5 + 0.05, z, 0.08, h + 0.28, w + 0.30, "special_trim")
    _box(ctx, name + "_Recess", face_x + normal * 0.05, h * 0.5, z, 0.08, h, w, "roof")
    _box(ctx, name + "_Step", face_x + normal * 0.30, 0.07, z, 0.50, 0.14, w + 0.45, "trim")


def _awning_x(ctx, name, face_x, normal, y, z, protrude=1.10, span=2.30, stripes=3):
    cx = face_x + normal * protrude * 0.5
    _box(ctx, name + "_Canopy", cx, y, z, protrude, 0.09, span, "special_trim")
    for i in range(stripes):
        sz = z - span * 0.5 + span * (i + 0.5) / stripes
        _box(ctx, "%s_Stripe%d" % (name, i), cx, y + 0.015, sz, protrude + 0.02, 0.10, span / (stripes * 1.7), "accent")
    for s in (-1, 1):
        _box(ctx, "%s_Post%d" % (name, s), face_x + normal * (protrude - 0.06), y * 0.5,
             z + s * (span * 0.5 - 0.10), 0.08, y, 0.08, "crate_trim")


# ---------------------------------------------------------------------------
# Plaza floor inlays
# ---------------------------------------------------------------------------
def _floor(ctx):
    # main plaza field with frame and cross bands
    _rect(ctx, "Floor_PlazaField", -5.2, -14.0, 11.0, 1.2, "floor_alt")
    for k, (x0, z0, x1, z1) in enumerate((
            (-5.2, -14.0, 11.0, -13.62), (-5.2, 0.82, 11.0, 1.2),
            (-5.2, -14.0, -4.82, 1.2), (10.62, -14.0, 11.0, 1.2))):
        _rect(ctx, "Floor_PlazaFrame%d" % k, x0, z0, x1, z1, "floor_line")
    _rect(ctx, "Floor_PlazaSpineX", 2.72, -13.7, 3.08, 0.9, "floor_line")
    _rect(ctx, "Floor_PlazaSpineZ", -4.9, -6.38, 10.7, -6.02, "floor_line")
    # medallion under the agent (centred on the stage origin)
    _rect(ctx, "Floor_MedallionOuter", -2.35, -2.15, 2.55, 1.35, "floor_line")
    _rect(ctx, "Floor_MedallionMid", -2.05, -1.85, 2.25, 1.05, "special_trim")
    _rect(ctx, "Floor_MedallionInner", -1.72, -1.52, 1.92, 0.72, "floor_alt")
    _rect(ctx, "Floor_MedallionHeart", -0.72, -0.72, 0.92, -0.08, "accent")
    # paving joints across the field for scale
    for k, z in enumerate((-11.8, -9.4, -7.0, -4.6, -2.2, 0.2)):
        _rect(ctx, "Floor_JointN%d" % k, -4.7, z - 0.07, 10.55, z + 0.07, "floor_line")
    # courtyard floor beyond the gate
    _rect(ctx, "Floor_CourtField", -3.6, -23.2, 13.2, -15.4, "floor_alt")
    _rect(ctx, "Floor_CourtBorderN", -3.9, -23.5, 13.5, -23.1, "floor_line")
    _rect(ctx, "Floor_CourtBorderS", -3.9, -15.5, 13.5, -15.1, "floor_line")
    _rect(ctx, "Floor_CourtBorderW", -3.9, -23.5, -3.5, -15.1, "floor_line")
    _rect(ctx, "Floor_CourtBorderE", 13.1, -23.5, 13.5, -15.1, "floor_line")
    # fountain court inlay around (4.2, -19.0)
    _rect(ctx, "Floor_CourtInlayOuter", 1.0, -22.2, 7.4, -15.8, "floor_line")
    _rect(ctx, "Floor_CourtInlayInner", 1.4, -21.8, 7.0, -16.2, "floor_alt")
    _rect(ctx, "Floor_CourtCrossNS", 4.0, -22.0, 4.4, -16.0, "floor_line")
    _rect(ctx, "Floor_CourtCrossEW", 1.2, -19.2, 7.2, -18.8, "floor_line")
    # gate threshold steps
    _box(ctx, "GateStepLow", 3.4, 0.05, -13.35, 10.6, 0.10, 1.00, "trim")
    _box(ctx, "GateStepHigh", 3.4, 0.10, -13.88, 9.8, 0.10, 0.72, "special_trim")


# ---------------------------------------------------------------------------
# Mid-plaza props (kept out of the agent's clear zone)
# ---------------------------------------------------------------------------
def _plaza(ctx):
    _crate(ctx, "Prop_CrateR1", 2.75, -5.80, 1.45)
    _crate(ctx, "Prop_CrateR2", 2.62, -5.86, 1.02, y=1.45)
    _crate(ctx, "Prop_CrateR3", 3.78, -5.45, 0.92)
    _barrel(ctx, "Prop_BarrelR1", 3.40, -6.55, 0.47, 1.12)
    _barrel(ctx, "Prop_BarrelR2", 2.02, -6.62, 0.42, 1.00)
    _crate(ctx, "Prop_CrateL1", -4.42, -6.90, 1.22)
    _crate(ctx, "Prop_CrateL2", -4.30, -7.92, 0.95)
    _barrel(ctx, "Prop_BarrelL1", -4.52, -8.35, 0.44, 1.06)
    # stacked sacks / jars near right building foot
    _cyl(ctx, "Prop_JarDoor1", 4.85, -1.30, 0.36, 0.82, "special_trim", segments=12)
    _cyl(ctx, "Prop_JarDoor2", 4.95, -2.05, 0.29, 0.66, "special", segments=12)
    _cyl(ctx, "Prop_JarDoor2Cap", 4.95, -2.05, 0.19, 0.10, "accent", base_y=0.66, segments=10)
    # decorative sandwall fragments / bench by left building
    _box(ctx, "Prop_BenchL", -4.92, 0.42, -2.2, 0.62, 0.16, 1.9, "floor_line")
    _box(ctx, "Prop_BenchLFootA", -4.92, 0.19, -2.95, 0.48, 0.38, 0.22, "trim")
    _box(ctx, "Prop_BenchLFootB", -4.92, 0.19, -1.45, 0.48, 0.38, 0.22, "trim")


# ---------------------------------------------------------------------------
# Grand gate at z = -15 (view centre x ~ 3.4), top kept under the 5.25 m frame line
# ---------------------------------------------------------------------------
def _gate(ctx):
    gz = -15.0
    cx = 3.4
    for side, px in ((0, 0.4), (1, 6.4)):
        _box(ctx, "GatePylon%d" % side, px, 2.10, gz, 2.40, 4.20, 2.40, "wall")
        _box(ctx, "GatePylonPlinth%d" % side, px, 0.45, gz, 2.78, 0.90, 2.78, "trim")
        _box(ctx, "GatePylonBand%d" % side, px, 2.68, gz, 2.56, 0.26, 2.56, "special_trim")
        _box(ctx, "GatePylonCap%d" % side, px, 4.12, gz, 2.76, 0.28, 2.76, "special_trim")
        # framed blue-glass niche on the camera-facing face (front face z = -13.8)
        _box(ctx, "GateNicheFrame%d" % side, px, 1.72, -13.78, 1.26, 1.78, 0.10, "special_trim")
        _box(ctx, "GateNicheGlass%d" % side, px, 1.72, -13.72, 0.94, 1.44, 0.08, "glass")
        _box(ctx, "GateNicheSill%d" % side, px, 0.78, -13.68, 1.42, 0.12, 0.22, "trim")
        # bracket lantern beside the niche
        lx = px + (-0.85 if side == 0 else 0.85)
        _box(ctx, "GateLampArm%d" % side, lx, 3.12, -13.55, 0.08, 0.08, 0.50, "metal")
        _lantern(ctx, "GateLamp%d" % side, lx, 2.86, -13.32, 0.92)

    # stepped arch inside opening x in [1.6, 5.2] (clear height 3.2 m)
    _box(ctx, "GateArchL0", 2.025, 3.45, gz, 0.85, 0.50, 2.44, "special_trim")
    _box(ctx, "GateArchR0", 4.775, 3.45, gz, 0.85, 0.50, 2.44, "special_trim")
    _box(ctx, "GateArchL1", 2.300, 3.95, gz, 1.40, 0.50, 2.44, "special_trim")
    _box(ctx, "GateArchR1", 4.500, 3.95, gz, 1.40, 0.50, 2.44, "special_trim")

    # lintel + cornice
    _box(ctx, "GateLintel", cx, 4.60, gz, 8.40, 0.80, 2.40, "wall")
    _box(ctx, "GateCornice", cx, 5.10, gz, 9.00, 0.22, 2.72, "special_trim")
    _box(ctx, "GateCorniceTop", cx, 5.26, gz, 8.56, 0.12, 2.50, "trim")
    # keystone medallion on the lintel front
    _box(ctx, "GateMedallionFrame", cx, 4.64, -13.78, 1.60, 0.64, 0.10, "trim")
    _box(ctx, "GateMedallion", cx, 4.64, -13.71, 1.18, 0.36, 0.06, "accent")

    # arcade wings (left x -9.0..-0.8, right x 7.6..15.8), mirrored about cx
    for wing, mirror in ((0, False), (1, True)):
        mx = (lambda x: 2 * cx - x) if mirror else (lambda x: x)
        wz = -15.2
        # piers
        piers = ((-2.6, 1.4), (-5.4, 1.4), (-8.2, 1.6))
        for k, (pcx, pw) in enumerate(piers):
            _box(ctx, "GateWing%dPier%d" % (wing, k), mx(pcx), 2.0, wz, pw, 4.0, 1.8, "wall")
            _box(ctx, "GateWing%dPierBase%d" % (wing, k), mx(pcx), 0.30, wz, pw + 0.22, 0.60, 2.0, "trim")
            _box(ctx, "GateWing%dPierCap%d" % (wing, k), mx(pcx), 3.90, wz, pw + 0.18, 0.20, 1.96, "special_trim")
        # lintel across x -9.0..-0.8 (centre -4.9, width 8.2), y 3.55..4.45
        _box(ctx, "GateWing%dLintel" % wing, mx(-4.9), 4.00, wz, 8.2, 0.90, 1.8, "wall")
        _box(ctx, "GateWing%dCornice" % wing, mx(-4.9), 4.53, wz, 8.5, 0.18, 2.0, "special_trim")
        for k, ox in enumerate((-7.0, -4.9, -2.8)):
            _box(ctx, "GateWing%dCrenel%d" % (wing, k), mx(ox), 4.76, wz, 0.62, 0.30, 1.5, "special_trim")
        # stepped arches above the openings (clear height 2.9 m)
        for k, (ax0, ax1) in enumerate(((-1.9, -0.8), (-4.7, -3.3), (-7.4, -6.1))):
            lx0, rx1 = min(mx(ax0), mx(ax1)), max(mx(ax0), mx(ax1))
            _arch_steps(ctx, "GateWing%dArch%d" % (wing, k), lx0, rx1, wz, 1.84, 2.90, 0.65)
        # lanterns under the wing lintel at the two outer openings
        _box(ctx, "GateWing%dLampCord" % wing, mx(-4.0), 3.68, -14.55, 0.04, 0.36, 0.04, "metal")
        _lantern(ctx, "GateWing%dLamp" % wing, mx(-4.0), 3.34, -14.55, 0.88)
        _box(ctx, "GateWing%dLampCordB" % wing, mx(-6.7), 3.68, -14.55, 0.04, 0.36, 0.04, "metal")
        _lantern(ctx, "GateWing%dLampB" % wing, mx(-6.7), 3.34, -14.55, 0.80)

    # outer wall stubs fading into the fog
    _box(ctx, "GateSideWallL", -13.2, 2.2, -15.4, 8.0, 4.4, 1.7, "wall")
    _box(ctx, "GateSideWallR", 19.8, 2.2, -15.4, 8.0, 4.4, 1.7, "wall")
    _box(ctx, "GateSideCapL", -13.2, 4.48, -15.4, 8.2, 0.22, 1.9, "special_trim")
    _box(ctx, "GateSideCapR", 19.8, 4.48, -15.4, 8.2, 0.22, 1.9, "special_trim")


# ---------------------------------------------------------------------------
# Courtyard behind the gate: fountain, palms, planters
# ---------------------------------------------------------------------------
def _courtyard(ctx):
    fx, fz = 4.2, -19.0
    _cyl(ctx, "FountainBasin", fx, fz, 1.90, 0.65, "special", segments=18)
    _cyl(ctx, "FountainRim", fx, fz, 2.08, 0.16, "special_trim", base_y=0.60, segments=18)
    _cyl(ctx, "FountainColumn", fx, fz, 0.42, 2.10, "special_trim", base_y=0.70, segments=12)
    _cyl(ctx, "FountainBowl", fx, fz, 1.25, 0.22, "special", base_y=2.80, segments=16)
    _cyl(ctx, "FountainWater", fx, fz, 1.02, 0.06, "accent", base_y=3.02, segments=16)
    _cyl(ctx, "FountainSpout", fx, fz, 0.11, 0.55, "special_trim", base_y=3.06, segments=8)
    _cyl(ctx, "FountainJet", fx, fz, 0.055, 0.34, "glass", base_y=3.62, segments=8)
    # planter boxes with clipped hedges
    for k, (x, z, w) in enumerate(((-1.0, -16.6, 3.0), (9.4, -21.4, 3.2), (10.0, -16.2, 2.4))):
        _box(ctx, "CourtPlanter%d" % k, x, 0.35, z, w, 0.70, 1.15, "special")
        _box(ctx, "CourtPlanterRim%d" % k, x, 0.74, z, w + 0.16, 0.12, 1.31, "special_trim")
        _box(ctx, "CourtPlanterHedge%d" % k, x, 1.25, z, w - 0.30, 0.90, 0.92, "special_top")
    _palm(ctx, "CourtPalm1", 0.7, -17.6, trunk_h=3.8, scale=0.95)
    _palm(ctx, "CourtPalm2", 8.3, -17.6, trunk_h=3.5, scale=0.88)
    _palm(ctx, "CourtPalm3", -0.3, -21.9, trunk_h=3.2, scale=0.82)
    _palm(ctx, "CourtPalm4", 9.7, -21.2, trunk_h=3.7, scale=0.90)
    # two wall lanterns on the palace face
    for k, lx in enumerate((2.0, 9.4)):
        _box(ctx, "CourtLampArm%d" % k, lx, 3.05, -22.80, 0.08, 0.08, 0.44, "metal")
        _lantern(ctx, "CourtLamp%d" % k, lx, 2.78, -22.58, 0.85)


# ---------------------------------------------------------------------------
# Domed palace facade closing the view at z = -23 .. -26
# ---------------------------------------------------------------------------
def _palace(ctx):
    px, fz = 5.7, -23.0
    # main body + plinth + cornice band
    _box(ctx, "PalaceBody", px, 2.80, -24.5, 15.0, 5.60, 3.0, "wall")
    _box(ctx, "PalacePlinth", px, 0.40, -24.5, 15.35, 0.80, 3.32, "trim")
    _box(ctx, "PalaceBand", px, 4.78, -24.5, 15.16, 0.26, 3.16, "special_trim")
    _box(ctx, "PalaceParapet", px, 5.72, -24.5, 15.60, 0.26, 3.40, "special_trim")
    # central portal
    _box(ctx, "PalacePortalFrame", px, 1.72, -22.94, 2.75, 3.44, 0.14, "special_trim")
    _box(ctx, "PalacePortalRecess", px, 1.55, -22.86, 2.05, 3.10, 0.10, "roof")
    _box(ctx, "PalacePortalArchL", px - 0.82, 3.28, -22.88, 0.55, 0.42, 0.10, "special_trim")
    _box(ctx, "PalacePortalArchR", px + 0.82, 3.28, -22.88, 0.55, 0.42, 0.10, "special_trim")
    _box(ctx, "PalacePortalKeystone", px, 3.34, -22.82, 0.36, 0.50, 0.10, "accent")
    for k, cx in enumerate((px - 1.35, px + 1.35)):
        _cyl(ctx, "PalaceColumn%d" % k, cx, -22.45, 0.26, 3.30, "special_trim", segments=12)
        _cyl(ctx, "PalaceColumnBase%d" % k, cx, -22.45, 0.38, 0.28, "trim", segments=12)
        _cyl(ctx, "PalaceColumnCap%d" % k, cx, -22.45, 0.36, 0.24, "trim", base_y=3.06, segments=12)
    # tall arched windows with frames + sills
    for k, wx in enumerate((0.9, 3.15, 8.25, 10.5)):
        _box(ctx, "PalaceWinFrame%d" % k, wx, 3.35, -22.95, 1.26, 1.96, 0.12, "special_trim")
        _box(ctx, "PalaceWinGlass%d" % k, wx, 3.35, -22.88, 0.94, 1.62, 0.08, "glass")
        _box(ctx, "PalaceWinSill%d" % k, wx, 2.42, -22.84, 1.48, 0.12, 0.26, "trim")
    # central drum + dome (top ~7.0 m, exactly the visible frame line at this depth)
    _cyl(ctx, "PalaceDrum", px, -24.5, 3.05, 0.48, "special", base_y=5.82, segments=18)
    _cyl(ctx, "PalaceDrumBand", px, -24.5, 3.18, 0.14, "special_trim", base_y=6.22, segments=18)
    _cyl(ctx, "PalaceDome", px, -24.5, 2.72, 0.78, "special_trim", base_y=6.32, segments=18)
    _cyl(ctx, "PalaceDomeFinial", px, -24.5, 0.11, 0.50, "accent", base_y=7.08, segments=8)
    # corner towers with caps and small domes
    for k, tx in enumerate((-1.0, 12.4)):
        _box(ctx, "PalaceTower%d" % k, tx, 3.35, -24.2, 2.25, 6.70, 2.45, "wall")
        _box(ctx, "PalaceTowerPlinth%d" % k, tx, 0.42, -24.2, 2.50, 0.84, 2.70, "trim")
        _box(ctx, "PalaceTowerBand%d" % k, tx, 4.72, -24.2, 2.38, 0.22, 2.58, "special_trim")
        _box(ctx, "PalaceTowerCap%d" % k, tx, 6.76, -24.2, 2.56, 0.24, 2.76, "special_trim")
        _cyl(ctx, "PalaceTowerDome%d" % k, tx, -24.2, 0.98, 0.52, "special_trim", base_y=6.88, segments=14)
        _cyl(ctx, "PalaceTowerTip%d" % k, tx, -24.2, 0.07, 0.34, "accent", base_y=7.38, segments=6)
        _box(ctx, "PalaceTowerWin%d" % k, tx, 3.55, -22.94, 0.82, 1.55, 0.08, "glass")
        _box(ctx, "PalaceTowerWinFrame%d" % k, tx, 3.55, -22.98, 1.10, 1.86, 0.08, "special_trim")
    # minaret rising on the right
    _box(ctx, "PalaceMinaretShaft", 14.6, 4.2, -23.6, 1.9, 8.4, 1.9, "wall")
    _box(ctx, "PalaceMinaretBase", 14.6, 0.45, -23.6, 2.2, 0.9, 2.2, "trim")
    _box(ctx, "PalaceMinaretBandL", 14.6, 6.20, -23.6, 2.72, 0.24, 2.72, "crate")
    _box(ctx, "PalaceMinaretBandT", 14.6, 6.42, -23.6, 2.05, 0.20, 2.05, "special_trim")
    for k, my in enumerate((2.4, 4.6)):
        _box(ctx, "PalaceMinaretSlit%d" % k, 14.6, my, -22.64, 0.34, 0.86, 0.08, "glass")
    # wide palace steps
    _box(ctx, "PalaceStepLow", px, 0.06, -21.75, 5.0, 0.12, 1.1, "trim")
    _box(ctx, "PalaceStepHigh", px, 0.12, -22.35, 3.9, 0.12, 0.9, "special_trim")


# ---------------------------------------------------------------------------
# Market stalls, crates and greenery in the plaza
# ---------------------------------------------------------------------------
def _stall(ctx, name, cx, cz):
    _box(ctx, name + "_Counter", cx, 0.48, cz, 1.90, 0.96, 1.40, "crate")
    _box(ctx, name + "_CounterTop", cx, 1.02, cz, 2.08, 0.12, 1.58, "crate_trim")
    _box(ctx, name + "_CounterBand", cx, 0.30, cz, 1.96, 0.14, 1.46, "crate_trim")
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(ctx, "%s_Post%d%d" % (name, sx, sz), cx + sx * 0.94, 1.24, cz + sz * 0.67,
                 0.09, 2.48, 0.09, "crate_trim")
    _box(ctx, name + "_Canopy", cx, 2.52, cz, 2.55, 0.09, 2.05, "special_trim")
    for i, ox in enumerate((-0.80, 0.0, 0.80)):
        _box(ctx, "%s_CanopyStripe%d" % (name, i), cx + ox, 2.565, cz, 0.52, 0.10, 2.07, "accent")
    # goods on the counter
    _cyl(ctx, name + "_JarA", cx - 0.55, cz - 0.10, 0.17, 0.36, "special_top", base_y=1.08, segments=10)
    _cyl(ctx, name + "_JarB", cx - 0.10, cz + 0.18, 0.15, 0.30, "accent", base_y=1.08, segments=10)
    _cyl(ctx, name + "_JarC", cx + 0.42, cz - 0.05, 0.18, 0.40, "roof", base_y=1.08, segments=10)
    _crate(ctx, name + "_CrateSmall", cx + 0.66, cz + 0.30, 0.62, y=1.08)
    _lantern(ctx, name + "_Lamp", cx, 2.16, cz + 0.74, 0.80)
    _box(ctx, name + "_LampCord", cx, 2.36, cz + 0.74, 0.035, 0.22, 0.035, "metal")


def _market(ctx):
    _stall(ctx, "StallLeft", -2.4, -9.4)
    _crate(ctx, "StallCrateA", -0.85, -10.0, 0.82)
    _barrel(ctx, "StallBarrelA", -1.1, -10.9, 0.40, 1.00)
    _crate(ctx, "GateCrateL", -1.65, -12.55, 1.05)
    _crate(ctx, "GateCrateLTop", -1.72, -12.60, 0.72, y=1.05)
    _crate(ctx, "GateCrateR", 5.02, -12.05, 1.10)
    _barrel(ctx, "GateBarrelR", 4.62, -12.95, 0.42, 1.05)
    _cyl(ctx, "GateJarR", 6.95, -13.05, 0.34, 0.80, "special_trim", segments=12)
    _cyl(ctx, "GateJarRCap", 6.95, -13.05, 0.22, 0.10, "accent", base_y=0.80, segments=10)
    # greenery
    _pot_palm(ctx, "PotPalmA", -2.0, -5.1, trunk_h=1.55, scale=0.44)
    _pot_palm(ctx, "PotPalmB", 4.65, -8.3, trunk_h=1.45, scale=0.42)
    _pot_palm(ctx, "PotPalmC", -4.55, -1.0, trunk_h=1.30, scale=0.38)
    _palm(ctx, "PlazaPalmA", 0.85, -12.15, trunk_h=3.55, scale=0.86)
    _palm(ctx, "PlazaPalmB", -3.6, -13.0, trunk_h=3.30, scale=0.80)


def _side_buildings(ctx):
    # ---- left building: body x [-8.8, -5.4], z [-13.7, -1.1], face x = -5.4 (normal +X)
    lx, lz = -7.10, -7.40
    _box(ctx, "LeftBldgBody", lx, 2.65, lz, 3.40, 5.30, 12.60, "wall")
    _box(ctx, "LeftBldgPlinth", lx, 0.35, lz, 3.70, 0.70, 12.90, "trim")
    _box(ctx, "LeftBldgBand", lx, 2.15, lz, 3.52, 0.22, 12.72, "special_trim")
    _box(ctx, "LeftBldgCornice", lx, 5.42, lz, 3.78, 0.28, 12.95, "special_trim")
    _box(ctx, "LeftBldgRoof", lx, 5.60, lz, 3.30, 0.16, 12.40, "roof")
    for k, bz in enumerate((-2.8, -8.4, -11.4)):
        _window_x(ctx, "LeftWin%d" % k, -5.4, 1, 3.15, bz, balcony=False)
    _window_x(ctx, "LeftWinBalcony", -5.4, 1, 3.15, -5.6, balcony=True)
    _door_x(ctx, "LeftDoorA", -5.4, 1, -4.3, w=1.25, h=2.25)
    _door_x(ctx, "LeftDoorB", -5.4, 1, -10.1, w=1.25, h=2.25)
    _awning_x(ctx, "LeftAwning", -5.4, 1, 2.55, -10.1, protrude=1.05, span=2.10, stripes=3)
    _box(ctx, "LeftLampArm", -5.15, 2.92, -7.05, 0.44, 0.07, 0.07, "metal")
    _lantern(ctx, "LeftLamp", -4.95, 2.66, -7.05, 0.85)

    # ---- right building: body x [5.6, 9.0], z [-13.4, 0.6], face x = 5.6 (normal -X)
    rx, rz = 7.30, -6.40
    _box(ctx, "RightBldgBody", rx, 2.55, rz, 3.40, 5.10, 14.00, "wall")
    _box(ctx, "RightBldgPlinth", rx, 0.35, rz, 3.70, 0.70, 14.30, "trim")
    _box(ctx, "RightBldgBand", rx, 2.05, rz, 3.52, 0.22, 14.12, "special_trim")
    _box(ctx, "RightBldgCornice", rx, 5.22, rz, 3.78, 0.28, 14.35, "special_trim")
    _box(ctx, "RightBldgRoof", rx, 5.40, rz, 3.30, 0.16, 13.80, "roof")
    _box(ctx, "RightBldgRoofDome", rx, 5.62, -9.6, 2.20, 0.30, 2.20, "special")
    _cyl(ctx, "RightBldgDome", rx, -9.6, 1.20, 0.52, "special_trim", base_y=5.76, segments=14)
    for k, bz in enumerate((-2.2, -8.4)):
        _window_x(ctx, "RightWin%d" % k, 5.6, -1, 3.00, bz, balcony=False)
    _window_x(ctx, "RightWinBalconyA", 5.6, -1, 3.00, -4.9, balcony=True)
    _window_x(ctx, "RightWinBalconyB", 5.6, -1, 3.00, -11.4, balcony=True)
    _door_x(ctx, "RightDoorA", 5.6, -1, -3.2, w=1.20, h=2.20)
    _door_x(ctx, "RightDoorB", 5.6, -1, -9.2, w=1.20, h=2.20)
    _awning_x(ctx, "RightAwning", 5.6, -1, 2.45, -9.2, protrude=1.00, span=2.00, stripes=3)
    _box(ctx, "RightLampArm", 5.35, 2.92, -6.85, 0.44, 0.07, 0.07, "metal")
    _lantern(ctx, "RightLamp", 5.15, 2.66, -6.85, 0.85)


def _string_lights(ctx):
    # wire 1 across the plaza at z = -4.4 (between building faces x -5.4 and 5.6)
    _box(ctx, "WireA", 0.10, 3.15, -4.40, 11.00, 0.045, 0.045, "crate_trim")
    for k, wx in enumerate((-2.6, -0.4, 1.8, 4.0)):
        _box(ctx, "WireALampCord%d" % k, wx, 2.95, -4.40, 0.035, 0.40, 0.035, "crate_trim")
        _lantern(ctx, "WireALamp%d" % k, wx, 2.66, -4.40, 0.86)
    # wire 2 at z = -9.0
    _box(ctx, "WireB", 0.10, 3.74, -9.00, 11.00, 0.045, 0.045, "crate_trim")
    for k, wx in enumerate((-2.4, -0.2, 2.0, 4.2)):
        _box(ctx, "WireBLampCord%d" % k, wx, 3.54, -9.00, 0.035, 0.40, 0.035, "crate_trim")
        _lantern(ctx, "WireBLamp%d" % k, wx, 3.25, -9.00, 0.86)


def _lights(ctx):
    warm = (1.0, 0.78, 0.50)
    deep = (1.0, 0.82, 0.55)
    ctx.add_light("PlazaLampL", (-2.2, 2.5, -4.5), warm, 7.5, 1.20)
    ctx.add_light("PlazaLampR", (2.2, 2.5, -4.5), warm, 7.5, 1.20)
    ctx.add_light("WireLampB", (0.9, 2.9, -9.0), deep, 8.5, 1.25)
    ctx.add_light("StallLamp", (-2.4, 2.0, -9.5), warm, 7.0, 1.10)
    ctx.add_light("GateLampL", (0.4, 3.0, -13.1), deep, 8.5, 1.20)
    ctx.add_light("GateLampR", (6.4, 3.0, -13.1), deep, 8.5, 1.20)
    ctx.add_light("CourtLamp", (4.2, 3.4, -18.4), deep, 11.0, 1.30)
    ctx.add_light("PalaceLampL", (2.0, 2.8, -22.2), warm, 9.0, 1.05)
    ctx.add_light("PalaceLampR", (9.4, 2.8, -22.2), warm, 9.0, 1.05)


def build(ctx):
    """Populate a MapCtx (ground slab is added by maps.build_menu_diorama)."""
    _floor(ctx)
    _plaza(ctx)
    _gate(ctx)
    _courtyard(ctx)
    _palace(ctx)
    _side_buildings(ctx)
    _market(ctx)
    _string_lights(ctx)
    _lights(ctx)
