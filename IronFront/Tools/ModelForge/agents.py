"""
IronFront procedural agent generator.
Builds original stylized tactical humanoid models (10 agents) with real human proportions,
full limbs, articulated fingers, layered clothing/gear, helmets/hoods/masks, vests, packs, boots.
Output: OBJ/MTL importable into Unity.
"""
import math
from mesh import (MeshBuilder, register_mat, rounded_rect, rot_euler, vadd, vsub, vmul,
                  vlen, vnorm, vlerp)

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
AGENTS = [
    dict(name="Viper", team="CT", headgear="helmet_visor", vest="heavy", bulk=1.0,
         colors=dict(cloth=0x2b3d4f, cloth2=0x22303f, armor=0x374652, plate=0x2b3742,
                     gear=0x1d252e, accent=0x35c7e8, skin=0xb98262, mask=0x212b35, hair=0x1a1512,
                     visor=0x1c6c84, hat=0x2b3d4f),
         has_backpack=False, has_bedroll=False, has_holster=True, has_knife=False,
         has_pauldrons=False, has_coat=False, has_scarf=False, has_kneepads=True, has_elbowpads=True,
         has_radio=True, has_binoculars=False, has_grenade=True, patch="chevron"),
    dict(name="Ghost", team="CT", headgear="hood_goggles", vest="light", bulk=0.97,
         colors=dict(cloth=0x8a949c, cloth2=0x5f6870, armor=0x4b5560, plate=0x3b444e,
                     gear=0x262c33, accent=0xb8d8ff, skin=0xd0a385, mask=0x2a3038, hair=0x2a211c,
                     visor=0x28536b, hat=0x6d7780),
         has_backpack=False, has_bedroll=False, has_holster=False, has_knife=True,
         has_pauldrons=False, has_coat=False, has_scarf=True, has_kneepads=True, has_elbowpads=True,
         has_radio=True, has_binoculars=False, has_grenade=True, patch="diamond"),
    dict(name="Ranger", team="CT", headgear="boonie", vest="rig", bulk=1.0,
         colors=dict(cloth=0x5c6a47, cloth2=0x465137, armor=0x3e4a35, plate=0x4a573e,
                     gear=0x2a2f25, accent=0xc9b458, skin=0xb07a56, mask=0x3c4532, hair=0x3a2a1c,
                     visor=0x1b3a2c, hat=0x4f5c3d),
         has_backpack=True, pack_color="gear", pack_scale=0.85, has_bedroll=True, has_holster=True, has_knife=False,
         has_pauldrons=False, has_coat=False, has_scarf=True, has_kneepads=True, has_elbowpads=False,
         has_radio=True, has_binoculars=True, has_grenade=True, patch="circle"),
    dict(name="Falcon", team="CT", headgear="cap_headset", vest="light", bulk=0.98,
         colors=dict(cloth=0x486075, cloth2=0x364a5c, armor=0x586b7d, plate=0x415466,
                     gear=0x222b33, accent=0xf2a93b, skin=0xc99875, mask=0x2a333c, hair=0x241b15,
                     visor=0x183a4a, hat=0x34495b),
         has_backpack=True, pack_color="gear", pack_scale=0.7, has_bedroll=False, has_holster=True, has_knife=False,
         has_pauldrons=False, has_coat=False, has_scarf=False, has_kneepads=True, has_elbowpads=True,
         has_radio=True, has_binoculars=False, has_grenade=True, patch="wing"),
    dict(name="Titan", team="CT", headgear="heavy_helmet", vest="heavy", bulk=1.10,
         colors=dict(cloth=0x3b4650, cloth2=0x2d363e, armor=0x2a3239, plate=0x20272d,
                     gear=0x1b2025, accent=0xe2733a, skin=0x7a5238, mask=0x181d21, hair=0x15100d,
                     visor=0x254a6b, hat=0x2a3239),
         has_backpack=False, has_bedroll=False, has_holster=True, has_knife=False,
         has_pauldrons=True, has_coat=False, has_scarf=False, has_kneepads=True, has_elbowpads=True,
         has_radio=True, has_binoculars=False, has_grenade=True, patch="chevron"),
    dict(name="Shadow", team="T", headgear="hood_mask", vest="stealth", bulk=0.95,
         colors=dict(cloth=0x2a2533, cloth2=0x201c29, armor=0x322b3f, plate=0x241f2e,
                     gear=0x15131c, accent=0x9d6be0, skin=0xa97f62, mask=0x1a1620, hair=0x120e16,
                     visor=0x4b2a6e, hat=0x241f2e),
         has_backpack=False, has_bedroll=False, has_holster=False, has_knife=True,
         has_pauldrons=False, has_coat=False, has_scarf=True, has_kneepads=True, has_elbowpads=False,
         has_radio=True, has_binoculars=False, has_grenade=False, patch="diamond"),
    dict(name="Rogue", team="T", headgear="beanie_bandana", vest="rig", bulk=1.04,
         colors=dict(cloth=0x5b2e2e, cloth2=0x3e2325, armor=0x3c2a2a, plate=0x4a2e2b,
                     gear=0x1e1919, accent=0xe04a4a, skin=0xc48f70, mask=0x8f2f2f, hair=0x2a1a10,
                     visor=0x4a1f1f, hat=0x2b2020),
         has_backpack=False, has_bedroll=False, has_holster=True, has_knife=True,
         has_pauldrons=False, has_coat=False, has_scarf=False, has_kneepads=False, has_elbowpads=False,
         has_radio=False, has_binoculars=False, has_grenade=True, patch="claw"),
    dict(name="Nomad", team="T", headgear="shemagh", vest="light", bulk=1.0,
         colors=dict(cloth=0xa58a5c, cloth2=0x7c653f, armor=0x6e5a3c, plate=0x5d4a30,
                     gear=0x3a3020, accent=0xf0c35a, skin=0x9c6f4e, mask=0x8f754a, hair=0x2e1e12,
                     visor=0x2c3a32, hat=0x9c8052),
         has_backpack=True, pack_color="gear", pack_scale=1.0, has_bedroll=True, has_holster=False, has_knife=True,
         has_pauldrons=False, has_coat=False, has_scarf=True, has_kneepads=True, has_elbowpads=False,
         has_radio=True, has_binoculars=True, has_grenade=True, patch="sun"),
    dict(name="Hunter", team="T", headgear="boonie_camo", vest="rig", bulk=1.0,
         colors=dict(cloth=0x45573f, cloth2=0x323f2e, armor=0x37422e, plate=0x414f37,
                     gear=0x1f261c, accent=0x74d28a, skin=0x7d5335, mask=0x2f3a2a, hair=0x1e150e,
                     visor=0x284236, hat=0x3b4a33),
         has_backpack=True, pack_color="gear", pack_scale=0.95, has_bedroll=True, has_holster=False, has_knife=True,
         has_pauldrons=False, has_coat=False, has_scarf=True, has_kneepads=True, has_elbowpads=False,
         has_radio=False, has_binoculars=True, has_grenade=True, patch="leaf"),
    dict(name="Reaper", team="T", headgear="hood_skull", vest="heavy", bulk=1.02,
         colors=dict(cloth=0x3a2430, cloth2=0x261a22, armor=0x2b1e25, plate=0x20161c,
                     gear=0x171114, accent=0xe0529c, skin=0xcfc7b8, mask=0x171114, hair=0x0e0a0d,
                     visor=0x51143a, hat=0x261a22),
         has_backpack=False, has_bedroll=False, has_holster=True, has_knife=True,
         has_pauldrons=True, has_coat=True, has_scarf=False, has_kneepads=True, has_elbowpads=True,
         has_radio=False, has_binoculars=False, has_grenade=True, patch="skull"),
]


# ---------------------------------------------------------------------------
def _mix_hex(a, b, t):
    """Blend two 0xRRGGBB colours (t=0 -> a, t=1 -> b)."""
    out = 0
    for shift in (16, 8, 0):
        ca = (a >> shift) & 0xFF
        cb = (b >> shift) & 0xFF
        out |= int(round(ca + (cb - ca) * t)) << shift
    return out


def _scale_hex(a, factor):
    out = 0
    for shift in (16, 8, 0):
        c = max(0, min(255, int(round(((a >> shift) & 0xFF) * factor))))
        out |= c << shift
    return out


def register_agent_materials(style):
    n = style["name"]
    c = style["colors"]
    P = {}
    def m(key, color, metallic=0.0, rough=0.72):
        name = f"A_{n}_{key}"
        register_mat(name, color, metallic, rough)
        P[key] = name
    m("Cloth", c["cloth"], 0.0, 0.82)
    m("Cloth2", c["cloth2"], 0.0, 0.86)
    m("ClothHi", _mix_hex(c["cloth"], 0xffffff, 0.13), 0.0, 0.78)
    m("Armor", c["armor"], 0.12, 0.62)
    m("Plate", c["plate"], 0.22, 0.52)
    m("Gear", c["gear"], 0.05, 0.74)
    m("GearHi", _mix_hex(c["gear"], 0xffffff, 0.16), 0.04, 0.7)
    m("Stitch", _mix_hex(c["cloth"], 0xffffff, 0.42), 0.0, 0.88)
    m("Accent", c["accent"], 0.15, 0.5)
    m("Skin", c["skin"], 0.0, 0.58)
    m("Mask", c["mask"], 0.0, 0.85)
    m("Hair", c["hair"], 0.0, 0.8)
    m("Hat", c["hat"], 0.0, 0.84)
    m("Visor", c["visor"], 0.82, 0.1)
    m("Glove", 0x16191d, 0.05, 0.72)
    m("Boot", 0x111316, 0.08, 0.68)
    m("Sole", 0x0a0b0d, 0.0, 0.9)
    m("Metal", 0x7a828a, 0.88, 0.32)
    m("DarkMetal", 0x2a2f34, 0.82, 0.38)
    m("Bone", 0xd9d2c1, 0.0, 0.55)
    m("Eye", 0x0b0b0d, 0.0, 0.25)
    m("EyeWhite", 0xe8e2d8, 0.0, 0.35)
    m("Scarf", c["hat"], 0.0, 0.9)
    # Detailed face palette (only referenced by the Ranger hero face).
    skin, hair = c["skin"], c["hair"]
    m("SkinShade", _scale_hex(skin, 0.82), 0.0, 0.64)
    m("SkinHi", _mix_hex(skin, 0xffffff, 0.16), 0.0, 0.52)
    m("Lips", _mix_hex(skin, 0x7d3b36, 0.56), 0.0, 0.5)
    m("LipsHi", _mix_hex(_mix_hex(skin, 0x7d3b36, 0.45), 0xffffff, 0.24), 0.0, 0.36)
    m("MouthInner", 0x351212, 0.0, 0.8)
    m("Stubble", _mix_hex(skin, hair, 0.5), 0.0, 0.86)
    m("StubbleDark", _mix_hex(skin, hair, 0.76), 0.0, 0.88)
    m("EyeIris", 0x6a4a26, 0.0, 0.28)
    m("EyePupil", 0x070606, 0.0, 0.2)
    m("EyeGlint", 0xf8f4ea, 0.0, 0.08)
    m("Nostril", 0x26120f, 0.0, 0.82)
    m("Scar", _mix_hex(skin, 0xe6a797, 0.55), 0.0, 0.46)
    return P


def band_around(mb, p0, p1, t0, t1, r0, r1, mat, n=12, inflate=1.08):
    """A ring/band loft around a segment."""
    a = vlerp(p0, p1, t0)
    b = vlerp(p0, p1, t1)
    mb.loft([(a, r0 * inflate, r0 * inflate), (b, r1 * inflate, r1 * inflate)], mat, n=n, cap_start=False, cap_end=False)


def build_hand(mb, wrist, side, b, P, finger_curl=1.0):
    """Anatomically structured gloved hand: tapered cuff, lofted palm, three-bone
    fingers (proximal/middle/distal) with knuckle guards, articulated two-segment thumb.
    side=+1 right (+X), -1 left. Fingers hang down from the wrist."""
    s = side
    inward = -s                      # palm faces the thigh
    outer = s                        # back of hand faces outward
    W = wrist
    gs = 1.04 + 0.06 * b             # hand size scaling with body bulk (bulkier tactical gloves)
    # glove cuff (tapers from forearm into the wrist)
    mb.loft([((W[0] - s * 0.006 * b, W[1] + 0.072, W[2] - 0.018), 0.046 * b, 0.050 * b),
             ((W[0] - s * 0.002 * b, W[1] + 0.032, W[2] - 0.005), 0.042 * b, 0.047 * b),
             ((W[0], W[1] + 0.004, W[2] + 0.003), 0.036 * b, 0.044 * b),
             ((W[0], W[1] - 0.008, W[2] + 0.006), 0.031 * b, 0.042 * b)], P["Glove"], n=14,
            cap_start=True, cap_end=True)
    # hard wrist guard + strap with buckle
    mb.prism(rounded_rect(0.064 * gs, 0.030, 0.010, 2), 0.012, P["Armor"],
             origin=(W[0] + outer * 0.031 * b, W[1] + 0.036, W[2] - 0.004), a=(0, 0, 1), b=(0, 1, 0))
    mb.loft([((W[0] - s * 0.003 * b, W[1] + 0.036, W[2] - 0.007), 0.0445 * b, 0.0485 * b),
             ((W[0] - s * 0.002 * b, W[1] + 0.054, W[2] - 0.010), 0.0455 * b, 0.0495 * b)],
            P["Gear"], n=14, cap_start=False, cap_end=False)
    mb.box((W[0] + s * 0.034 * b, W[1] + 0.045, W[2] - 0.007), (0.010, 0.026, 0.026), P["DarkMetal"])
    # padded palm + fingerless reinforcement strip
    mb.ellipsoid((W[0] + inward * 0.017 * gs, W[1] - 0.046, W[2] + 0.013), (0.010 * gs, 0.030 * gs, 0.034 * gs),
                 P["GearHi"], n=10, m=4)
    # palm: lofted rounded slab (thickness in X, width in Z), slightly cupped
    palm = [
        ((W[0], W[1] + 0.000, W[2] + 0.005), 0.025 * b, 0.038 * b),
        ((W[0] + inward * 0.002, W[1] - 0.022, W[2] + 0.009), 0.022 * b, 0.045 * gs),
        ((W[0] + inward * 0.002, W[1] - 0.052, W[2] + 0.011), 0.0205 * b, 0.049 * gs),
        ((W[0], W[1] - 0.078, W[2] + 0.010), 0.018 * b, 0.047 * gs),
        ((W[0], W[1] - 0.088, W[2] + 0.010), 0.014 * b, 0.043 * gs),
    ]
    mb.loft(palm, P["Glove"], n=14, cap_start=True, cap_end=True)
    # thenar (thumb base) pad and hypothenar pad
    mb.ellipsoid((W[0] + inward * 0.013, W[1] - 0.038, W[2] + 0.030), (0.018 * gs, 0.032 * gs, 0.025 * gs),
                 P["Glove"], n=10, m=5)
    mb.ellipsoid((W[0] - inward * 0.004, W[1] - 0.050, W[2] - 0.030), (0.015 * gs, 0.032 * gs, 0.018 * gs),
                 P["Glove"], n=8, m=4)
    # knuckle guard (hard-shell plate over the back of the hand)
    mb.prism(rounded_rect(0.070 * gs, 0.032, 0.011, 2), 0.014 * b, P["Armor"],
             origin=(W[0] + outer * 0.020 * b, W[1] - 0.072, W[2] + 0.010), a=(0, 0, 1), b=(0, 1, 0))
    for i, zoff in enumerate((0.029, 0.010, -0.010, -0.029)):
        mb.ellipsoid((W[0] + outer * 0.016 * b, W[1] - 0.083, W[2] + 0.011 + zoff),
                     (0.011, 0.011, 0.011), P["Armor"], n=8, m=4)
    # four fingers, three segments each
    zoffs = [0.033, 0.011, -0.011, -0.031]
    lengths = [0.068, 0.077, 0.072, 0.057]
    radii = [0.0102, 0.0106, 0.0100, 0.0090]
    for i in range(4):
        z = W[2] + 0.010 + zoffs[i] * gs
        x0 = W[0] + inward * (0.003 + 0.0015 * i)
        y0 = W[1] - 0.083
        ln = lengths[i] * gs
        r = radii[i] * gs
        # cumulative flexion angles from straight-down, curling toward the palm
        a1 = 7.0 + 9.0 * finger_curl
        a2 = a1 + 12.0 + 9.0 * finger_curl
        a3 = a2 + 14.0 + 9.0 * finger_curl

        def step(p, ang, length):
            ra = math.radians(ang)
            return (p[0] + inward * math.sin(ra) * length, p[1] - math.cos(ra) * length, p[2])

        p0 = (x0, y0, z)
        p1 = step(p0, a1, ln * 0.42)
        p2 = step(p1, a2, ln * 0.32)
        p3 = step(p2, a3, ln * 0.26)
        # proximal / middle / distal phalanges, tapering, with knuckle joints
        mb.capsule(p0, p1, r, r * 0.93, P["Glove"], n=8)
        mb.ellipsoid(p0, (r * 1.12, r * 1.12, r * 1.12), P["Glove"], n=8, m=4)
        mb.capsule(p1, p2, r * 0.93, r * 0.84, P["Glove"], n=8)
        mb.ellipsoid(p1, (r * 0.98, r * 0.98, r * 0.98), P["Glove"], n=8, m=4)
        mb.capsule(p2, p3, r * 0.84, r * 0.68, P["Glove"], n=8)
        mb.ellipsoid(p3, (r * 0.70, r * 0.72, r * 0.70), P["Glove"], n=8, m=4)
        # hard knuckle / finger-back armor strip along the proximal phalanx
        mbell = ((p0[0] - inward * r * 0.55, (p0[1] + p1[1]) * 0.5, z),
                 (r * 0.55, ln * 0.15, r * 0.86))
        mb.ellipsoid(mbell[0], mbell[1], P["Armor"], n=8, m=4)
    # thumb: metacarpal, proximal, distal
    tb = (W[0] + inward * 0.014, W[1] - 0.028, W[2] + 0.040)
    tm = (tb[0] + inward * 0.016, tb[1] - 0.032, tb[2] + 0.026)
    ti = (tm[0] + inward * (0.010 + 0.003 * finger_curl), tm[1] - 0.032, tm[2] + 0.008)
    tt = (ti[0] + inward * (0.006 * finger_curl), ti[1] - 0.026, ti[2] - 0.006)
    mb.capsule(tb, tm, 0.0150 * gs, 0.0130 * gs, P["Glove"], n=8)
    mb.ellipsoid(tm, (0.0135 * gs, 0.0135 * gs, 0.0135 * gs), P["Glove"], n=8, m=4)
    mb.capsule(tm, ti, 0.0128 * gs, 0.0112 * gs, P["Glove"], n=8)
    mb.ellipsoid(ti, (0.0118 * gs, 0.0118 * gs, 0.0118 * gs), P["Glove"], n=8, m=4)
    mb.capsule(ti, tt, 0.0108 * gs, 0.0086 * gs, P["Glove"], n=8)
    mb.ellipsoid(tt, (0.0088 * gs, 0.0090 * gs, 0.0088 * gs), P["Glove"], n=8, m=4)


def build_legs(mb, style, P, b):
    name = style["name"]
    for side, s in (("L", -1), ("R", 1)):
        hx = s * 0.095 * b
        kx = s * 0.108 * b
        ax = s * 0.110 * b
        # thigh: glute/hip fullness, quadriceps curve, taper to the knee
        thigh = [
            ((hx, 0.950, -0.004), 0.084 * b, 0.096 * b),
            ((hx + s * 0.004, 0.875, 0.006), 0.093 * b, 0.103 * b),
            ((hx + s * 0.008, 0.780, 0.013), 0.090 * b, 0.098 * b),
            ((hx + s * 0.011, 0.670, 0.016), 0.080 * b, 0.086 * b),
            ((kx, 0.585, 0.014), 0.073 * b, 0.078 * b),
            ((kx, 0.535, 0.012), 0.070 * b, 0.075 * b),
        ]
        mb.loft(thigh, P["Cloth2"], n=16, cap_start=True, cap_end=True)
        # quad reinforcement band above the knee (lighter ripstop panel)
        mb.loft([((kx, 0.594, 0.014), 0.0760 * b, 0.0810 * b),
                 ((kx, 0.618, 0.014), 0.0775 * b, 0.0825 * b)], P["ClothHi"], n=16, cap_start=False, cap_end=False)
        # cargo pocket on the outer thigh with flap and button
        outer_x = kx + s * 0.094 * b
        mb.prism(rounded_rect(0.108, 0.125, 0.020, 2), 0.030, P["Cloth2"],
                 origin=(outer_x, 0.735, 0.016), a=(0, 0, 1), b=(0, 1, 0))
        mb.prism(rounded_rect(0.114, 0.036, 0.012, 2), 0.036, P["Gear"],
                 origin=(outer_x, 0.790, 0.016), a=(0, 0, 1), b=(0, 1, 0))
        mb.ellipsoid((outer_x + s * 0.014 * b, 0.782, 0.016), (0.008, 0.014, 0.014), P["Metal"], n=8, m=4)
        # knee joint
        mb.ellipsoid((kx, 0.532, 0.010), (0.070 * b, 0.078, 0.074 * b), P["Cloth2"], n=14, m=6)
        if style["has_kneepads"]:
            mb.ellipsoid((kx, 0.535, 0.064), (0.060 * b, 0.078, 0.044), P["Armor"], n=14, m=6)
            mb.prism(rounded_rect(0.088, 0.066, 0.014, 2), 0.018, P["Plate"],
                     origin=(kx, 0.540, 0.101), a=(1, 0, 0), b=(0, 1, 0))
            mb.box((kx, 0.558, 0.112), (0.032, 0.011, 0.008), P["Accent"])
            for sx in (-1, 1):
                mb.ellipsoid((kx + sx * 0.060 * b, 0.537, 0.058), (0.009, 0.015, 0.014), P["DarkMetal"], n=8, m=4)
            for sy in (0.502, 0.566):
                mb.loft([((kx, sy - 0.008, 0.008), 0.0745 * b, 0.080 * b),
                         ((kx, sy + 0.008, 0.008), 0.0735 * b, 0.079 * b)], P["Gear"], n=14, cap_start=False, cap_end=False)
        # shin with calf bulge toward the back
        shin = [
            ((kx, 0.522, 0.012), 0.070 * b, 0.076 * b),
            ((kx - s * 0.002, 0.470, 0.006), 0.065 * b, 0.074 * b),
            ((ax, 0.390, -0.008), 0.068 * b, 0.084 * b),
            ((ax, 0.305, -0.004), 0.058 * b, 0.068 * b),
            ((ax, 0.220, 0.000), 0.050 * b, 0.058 * b),
            ((ax, 0.150, 0.002), 0.047 * b, 0.054 * b),
        ]
        mb.loft(shin, P["Cloth2"], n=16, cap_start=True, cap_end=True)
        # bloused trouser fold bunching over the boot collar
        mb.loft([((ax, 0.320, 0.002), 0.0600 * b, 0.0715 * b),
                 ((ax, 0.344, 0.002), 0.0625 * b, 0.0745 * b)], P["ClothHi"], n=16, cap_start=False, cap_end=False)
        mb.loft([((ax, 0.300, 0.001), 0.0585 * b, 0.0685 * b),
                 ((ax, 0.322, 0.002), 0.0615 * b, 0.0735 * b)], P["Cloth2"], n=16, cap_start=False, cap_end=False)

        # ---- tactical boot ----
        mb.loft([
            ((ax, 0.098, -0.002), 0.049 * b, 0.064 * b),
            ((ax, 0.140, -0.004), 0.047 * b, 0.058 * b),
            ((ax, 0.200, -0.003), 0.048 * b, 0.056 * b),
            ((ax, 0.265, -0.001), 0.053 * b, 0.060 * b),
            ((ax, 0.292, 0.000), 0.056 * b, 0.063 * b),
        ], P["Boot"], n=16, cap_start=True, cap_end=True)
        # padded collar
        mb.loft([((ax, 0.272, -0.001), 0.058 * b, 0.066 * b), ((ax, 0.300, 0.000), 0.060 * b, 0.067 * b)],
                P["Armor"], n=16, cap_start=False, cap_end=False)
        # ankle strap + buckle
        mb.loft([((ax, 0.180, -0.002), 0.0515 * b, 0.061 * b), ((ax, 0.200, -0.002), 0.0515 * b, 0.061 * b)],
                P["Gear"], n=16, cap_start=False, cap_end=False)
        mb.box((ax + s * 0.051 * b, 0.190, 0.004), (0.012, 0.024, 0.024), P["DarkMetal"])
        # foot upper (side profile, extruded across X)
        foot_profile = [
            (-0.080, 0.030), (-0.090, 0.060), (-0.078, 0.094), (-0.044, 0.114),
            (0.016, 0.110), (0.066, 0.096), (0.116, 0.080), (0.164, 0.066),
            (0.194, 0.056), (0.210, 0.042), (0.204, 0.030), (0.060, 0.030),
        ]
        mb.prism(foot_profile, 0.102 * b, P["Boot"], origin=(ax, 0.0, 0.0), a=(0, 0, 1), b=(0, 1, 0))
        # rubber sole with toe spring
        sole_profile = [
            (-0.086, 0.002), (-0.095, 0.018), (-0.091, 0.036), (0.040, 0.034),
            (0.150, 0.030), (0.206, 0.034), (0.220, 0.026), (0.216, 0.010),
            (0.196, 0.002), (0.120, 0.002), (0.060, 0.002), (-0.040, 0.002),
        ]
        mb.prism(sole_profile, 0.110 * b, P["Sole"], origin=(ax, 0.0, 0.0), a=(0, 0, 1), b=(0, 1, 0))
        # heel block + forefoot lug block
        mb.prism(rounded_rect(0.088, 0.038, 0.010, 2), 0.110 * b, P["Sole"], origin=(ax, 0.010, -0.044), a=(0, 0, 1), b=(0, 1, 0))
        mb.prism(rounded_rect(0.166, 0.026, 0.009, 2), 0.108 * b, P["Sole"], origin=(ax, 0.012, 0.120), a=(0, 0, 1), b=(0, 1, 0))
        # rubber mudguard around the lower boot
        mb.loft([((ax, 0.090, -0.002), 0.0515 * b, 0.0670 * b),
                 ((ax, 0.114, -0.002), 0.0505 * b, 0.0650 * b)], P["Gear"], n=16, cap_start=False, cap_end=False)
        # rubber toe cap + heel counter
        mb.ellipsoid((ax, 0.049, 0.170), (0.050 * b, 0.031, 0.042), P["Gear"], n=12, m=6)
        mb.ellipsoid((ax, 0.068, -0.066), (0.049 * b, 0.046, 0.034), P["Gear"], n=12, m=6)
        mb.box((ax, 0.110, -0.097), (0.030, 0.040, 0.012), P["Accent"])
        # laces / instep straps with metal eyelets
        for lz, ly in ((0.036, 0.112), (0.068, 0.101), (0.100, 0.088), (0.130, 0.077)):
            mb.box((ax, ly, lz), (0.072 * b, 0.011, 0.015), P["GearHi"], rot=(24, 0, 0))
            for sx in (-1, 1):
                mb.ellipsoid((ax + sx * 0.035 * b, ly + 0.004, lz), (0.0055, 0.0060, 0.0060), P["Metal"], n=6, m=3)
        # side quarter panel seam (outer side)
        mb.box((ax + s * 0.050 * b, 0.062, 0.020), (0.012, 0.030, 0.115), P["Armor"], rot=(4, 0, 0))
        # thigh strap (for holster / knife drop-leg platforms)
        if (style["has_holster"] and s == 1) or (style["has_knife"] and s == -1 and style["name"] in ("Ghost", "Shadow", "Hunter")):
            for sy in (0.79, 0.84):
                mb.loft([((kx, sy - 0.010, 0.010), 0.0875 * b, 0.094 * b),
                         ((kx, sy + 0.010, 0.010), 0.087 * b, 0.0935 * b)], P["Gear"], n=16, cap_start=False, cap_end=False)

    # crotch/pelvis cloth under belt (kept shallow so it blends into the thighs without bulging)
    mb.marks["pelvis"] = (len(mb.verts), None)
    mb.ellipsoid((0, 0.936, -0.006), (0.156 * b, 0.088, 0.094 * b), P["Cloth2"], n=14, m=6)
    v0, _ = mb.marks["pelvis"]
    mb.marks["pelvis"] = (v0, len(mb.verts))


def build_arms(mb, style, P, b):
    for side, s in (("L", -1), ("R", 1)):
        arm_v0 = len(mb.verts)
        shoulder = (s * 0.205 * b, 1.445, 0.0)
        elbow = (s * 0.292 * b, 1.165, 0.018)
        wrist = (s * 0.335 * b, 0.905, 0.055)
        # deltoid: rounded cap wrapping the shoulder joint, sitting below the trapezius line
        mb.ellipsoid((shoulder[0] - s * 0.008 * b, shoulder[1] - 0.012, 0.004),
                     (0.078 * b, 0.094, 0.086 * b), P["Cloth"], n=14, m=7)
        # upper arm loft (deltoid insertion -> biceps/triceps belly -> elbow)
        up = []
        for t, rx, rz, dz in [(0.04, 0.068, 0.073, 0.000), (0.20, 0.065, 0.072, 0.002),
                              (0.42, 0.060, 0.066, 0.004), (0.66, 0.053, 0.058, 0.001),
                              (0.88, 0.047, 0.051, -0.002), (1.0, 0.045, 0.048, 0.0)]:
            c = vlerp(shoulder, elbow, t)
            up.append(((c[0], c[1], c[2] + dz), rx * b, rz * b))
        mb.loft(up, P["Cloth"], n=14, cap_start=True, cap_end=True)
        # soft fold band just above the elbow
        c0 = vlerp(shoulder, elbow, 0.74)
        c1 = vlerp(shoulder, elbow, 0.81)
        mb.loft([(c0, 0.0530 * b, 0.0580 * b), (c1, 0.0508 * b, 0.0556 * b)], P["ClothHi"], n=14, cap_start=False, cap_end=False)
        # elbow joint
        mb.ellipsoid((elbow[0], elbow[1], elbow[2] - 0.004), (0.047 * b, 0.058, 0.049 * b), P["Cloth"], n=12, m=6)
        if style["has_elbowpads"]:
            mb.ellipsoid((elbow[0], elbow[1], elbow[2] - 0.024), (0.048 * b, 0.064, 0.042), P["Armor"], n=12, m=6)
            mb.prism(rounded_rect(0.068, 0.076, 0.016, 2), 0.014, P["Plate"],
                     origin=(elbow[0], elbow[1] + 0.002, elbow[2] - 0.060), a=(1, 0, 0), b=(0, 1, 0))
            for sy in (-0.034, 0.036):
                mb.loft([((elbow[0], elbow[1] + sy - 0.007, elbow[2] - 0.004), 0.049 * b, 0.051 * b),
                         ((elbow[0], elbow[1] + sy + 0.007, elbow[2] - 0.004), 0.049 * b, 0.051 * b)],
                        P["Gear"], n=12, cap_start=False, cap_end=False)
        # forearm (brachioradialis bulge tapering to the wrist)
        fore = []
        for t, rx, rz, dz in [(0.0, 0.045, 0.049, 0.0), (0.14, 0.053, 0.058, 0.003),
                              (0.34, 0.051, 0.056, 0.003), (0.58, 0.045, 0.049, 0.001),
                              (0.80, 0.038, 0.042, 0.0), (1.0, 0.034, 0.037, 0.0)]:
            c = vlerp(elbow, wrist, t)
            fore.append(((c[0], c[1], c[2] + dz), rx * b, rz * b))
        mb.loft(fore, P["Cloth"], n=14, cap_start=True, cap_end=True)
        # sleeve cuff / forearm strap
        c0 = vlerp(elbow, wrist, 0.60)
        c1 = vlerp(elbow, wrist, 0.68)
        mb.loft([(c0, 0.0460 * b, 0.0500 * b), (c1, 0.0440 * b, 0.0480 * b)], P["Gear"], n=14, cap_start=False, cap_end=False)
        if side == "R":
            # zippered forearm utility pocket (outer side) with flap and stitch line
            cp = vlerp(elbow, wrist, 0.30)
            mb.prism(rounded_rect(0.050, 0.066, 0.012, 2), 0.016, P["Cloth2"],
                     origin=(cp[0] + s * 0.051 * b, cp[1], cp[2] + 0.004), a=(0, 0, 1), b=(0, 1, 0))
            mb.prism(rounded_rect(0.054, 0.022, 0.008, 2), 0.020, P["ClothHi"],
                     origin=(cp[0] + s * 0.052 * b, cp[1] + 0.027, cp[2] + 0.004), a=(0, 0, 1), b=(0, 1, 0))
            mb.box((cp[0] + s * 0.061 * b, cp[1] - 0.010, cp[2] + 0.004), (0.006, 0.046, 0.006), P["Stitch"])
        if side == "L":
            # wrist-mounted GPS / wristwatch on the top-front of the forearm
            cg = vlerp(elbow, wrist, 0.66)
            mb.box((cg[0] - s * 0.004, cg[1], cg[2] + 0.043), (0.040, 0.050, 0.022), P["DarkMetal"], rot=(18, 0, 0))
            mb.box((cg[0] - s * 0.004, cg[1] - 0.002, cg[2] + 0.056), (0.026, 0.032, 0.006), P["Accent"], rot=(18, 0, 0))
            mb.box((cg[0] - s * 0.004, cg[1] - 0.030, cg[2] + 0.040), (0.034, 0.012, 0.020), P["Gear"], rot=(18, 0, 0))

        # shoulder pauldrons (heavy armor styles)
        if style["has_pauldrons"]:
            mb.ellipsoid((shoulder[0] + s * 0.006 * b, 1.470, 0.0), (0.090 * b, 0.064, 0.094 * b), P["Armor"], n=14, m=6)
            mb.ellipsoid((shoulder[0] + s * 0.030 * b, 1.418, 0.0), (0.076 * b, 0.052, 0.086 * b), P["Plate"], n=12, m=5)
            mb.prism(rounded_rect(0.110, 0.062, 0.020, 2), 0.018, P["Accent"],
                     origin=(shoulder[0] + s * 0.090 * b, 1.466, 0.014), a=(0, 0, 1), b=(0, 1, 0))
            # rivets on pauldron
            for sy in (1.442, 1.492):
                mb.ellipsoid((shoulder[0] + s * 0.088 * b, sy, -0.040), (0.012, 0.012, 0.012), P["Metal"], n=8, m=4)

        if side == "L":
            # team armband on left upper arm
            band_around(mb, shoulder, elbow, 0.31, 0.42, 0.058 * b, 0.055 * b, P["Accent"], n=14, inflate=1.07)
        else:
            # team patch on right shoulder sleeve
            c = vlerp(shoulder, elbow, 0.32)
            mb.prism(rounded_rect(0.055, 0.060, 0.012, 2), 0.012, P["Gear"],
                     origin=(shoulder[0] + 0.090 * b, c[1], c[2]), a=(0, 0, 1), b=(0, 1, 0))
            mb.prism(rounded_rect(0.036, 0.040, 0.008, 2), 0.006, P["Accent"],
                     origin=(shoulder[0] + 0.097 * b, c[1], c[2]), a=(0, 0, 1), b=(0, 1, 0))

        build_hand(mb, wrist, s, b, P, finger_curl=1.0)
        mb.marks["arm_" + side] = (arm_v0, len(mb.verts))


def build_torso(mb, style, P, b):
    # main torso (shirt)
    sections = [
        ((0, 0.920, 0.0), 0.148 * b, 0.104 * b),
        ((0, 0.985, 0.006), 0.166 * b, 0.118 * b),
        ((0, 1.045, 0.006), 0.156 * b, 0.108 * b),
        ((0, 1.110, 0.006), 0.148 * b, 0.102 * b),
        ((0, 1.185, 0.010), 0.164 * b, 0.113 * b),
        ((0, 1.265, 0.012), 0.190 * b, 0.127 * b),
        ((0, 1.345, 0.012), 0.210 * b, 0.135 * b),
        ((0, 1.415, 0.008), 0.215 * b, 0.128 * b),
        ((0, 1.458, 0.002), 0.198 * b, 0.112 * b),
        ((0, 1.488, -0.002), 0.160 * b, 0.098 * b),
        ((0, 1.506, -0.004), 0.096 * b, 0.084 * b),
    ]
    mb.loft(sections, P["Cloth"], n=18, cap_start=True, cap_end=True)
    # trapezius / shoulder blending from neck to deltoid
    for s in (-1, 1):
        mb.ellipsoid((s * 0.106 * b, 1.486, -0.006), (0.090 * b, 0.030, 0.062 * b), P["Cloth"], n=12, m=5)
        mb.ellipsoid((s * 0.178 * b, 1.458, 0.0), (0.040 * b, 0.034, 0.070 * b), P["Cloth"], n=10, m=5)
    # shirt wrinkles at waist (subtle bands)
    for y, rx, rz in ((1.075, 0.158, 0.108), (1.04, 0.164, 0.112)):
        mb.loft([((0, y - 0.012, 0.006), rx * b, rz * b), ((0, y + 0.012, 0.006), rx * b * 0.99, rz * b * 0.99)],
                P["Cloth2"], n=18, cap_start=False, cap_end=False)
    # stand collar around the neck (sits under scarves / heavy-vest collars)
    mb.loft([((0, 1.486, -0.004), 0.090 * b, 0.086), ((0, 1.536, -0.006), 0.078 * b, 0.076)],
            P["Cloth2"], n=18, cap_start=False, cap_end=False)


def build_vest(mb, style, P, b):
    vest = style["vest"]
    if vest == "stealth":
        # slim harness with narrow chest straps and plate
        for s in (-1, 1):
            mb.box((s * 0.115 * b, 1.36, 0.143), (0.052, 0.22, 0.022), P["Gear"])
            mb.box((s * 0.115 * b, 1.36, -0.140), (0.052, 0.22, 0.022), P["Gear"])
            mb.box((s * 0.115 * b, 1.497, 0.0), (0.056, 0.024, 0.27), P["Gear"])
        mb.prism(rounded_rect(0.22, 0.24, 0.035, 3), 0.038, P["Plate"], origin=(0, 1.30, 0.146), a=(1, 0, 0), b=(0, 1, 0))
        for x in (-0.07, 0.0, 0.07):
            mb.prism(rounded_rect(0.06, 0.105, 0.014, 2), 0.044, P["Gear"], origin=(x, 1.19, 0.166), a=(1, 0, 0), b=(0, 1, 0))
            mb.prism(rounded_rect(0.064, 0.03, 0.01, 2), 0.05, P["Plate"], origin=(x, 1.232, 0.166), a=(1, 0, 0), b=(0, 1, 0))
        mb.prism(rounded_rect(0.17, 0.25, 0.04, 3), 0.036, P["Plate"], origin=(0, 1.30, -0.148), a=(1, 0, 0), b=(0, 1, 0))
        # chest strap
        mb.box((0, 1.16, 0.152), (0.35, 0.03, 0.018), P["Gear"])
        return

    bt = b * (1.02 if vest == "heavy" else (0.99 if vest == "light" else 0.96))
    # outer plate carrier shell
    shell = [
        ((0, 1.10, 0.004), 0.163 * bt, 0.120 * bt),
        ((0, 1.16, 0.008), 0.176 * bt, 0.134 * bt),
        ((0, 1.25, 0.010), 0.196 * bt, 0.144 * bt),
        ((0, 1.34, 0.010), 0.219 * bt, 0.148 * bt),
        ((0, 1.415, 0.008), 0.221 * bt, 0.140 * bt),
        ((0, 1.462, 0.004), 0.190 * bt, 0.120 * bt),
    ]
    mb.loft(shell, P["Armor"], n=18, cap_start=True, cap_end=True)
    # shoulder straps
    for s in (-1, 1):
        x = s * 0.118 * b
        mb.box((x, 1.405, 0.132), (0.060, 0.135, 0.028), P["Gear"])
        mb.box((x, 1.505, 0.0), (0.062, 0.026, 0.275), P["Gear"])
        mb.box((x, 1.400, -0.130), (0.060, 0.14, 0.026), P["Gear"])
        mb.box((x, 1.50, 0.0), (0.066, 0.03, 0.05), P["Armor"])
    # front chest plate
    pw, ph = (0.262, 0.292) if vest == "heavy" else (0.24, 0.26)
    pz = 0.156 * bt
    mb.prism(rounded_rect(pw, ph, 0.035, 3), 0.050, P["Plate"], origin=(0, 1.295, pz), a=(1, 0, 0), b=(0, 1, 0))
    mb.prism(rounded_rect(pw * 0.62, ph * 0.22, 0.022, 2), 0.060, P["Armor"], origin=(0, 1.395, pz), a=(1, 0, 0), b=(0, 1, 0))
    # exposed MOLLE webbing rows + side tabs on the chest plate
    for wy in (1.252, 1.281):
        mb.box((0, wy, pz + 0.027), (0.192, 0.013, 0.010), P["GearHi"])
    for s in (-1, 1):
        mb.box((s * 0.098, 1.352, pz + 0.028), (0.020, 0.064, 0.010), P["GearHi"])
    # mag pouches
    pouch_y = 1.175
    pouch_z = pz + 0.040
    for x in (-0.085, 0.0, 0.085):
        mb.prism(rounded_rect(0.073, 0.115, 0.015, 2), 0.055, P["Gear"], origin=(x, pouch_y, pouch_z), a=(1, 0, 0), b=(0, 1, 0))
        mb.prism(rounded_rect(0.077, 0.035, 0.010, 2), 0.062, P["Armor"], origin=(x, pouch_y + 0.050, pouch_z), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((x, pouch_y + 0.006, pouch_z + 0.052), (0.022, 0.032, 0.016), P["Accent"])
        # magazine top hint
        mb.box((x, pouch_y + 0.062, pouch_z + 0.005), (0.045, 0.02, 0.028), P["DarkMetal"])
    # admin pouch
    mb.prism(rounded_rect(0.16, 0.075, 0.02, 2), 0.036, P["Armor"], origin=(0, 1.352, pz + 0.036), a=(1, 0, 0), b=(0, 1, 0))
    mb.box((0, 1.352, pz + 0.072), (0.06, 0.03, 0.014), P["Accent"])
    # side straps / buckles
    for s in (-1, 1):
        mb.box((s * 0.205 * bt, 1.25, 0.0), (0.03, 0.23, 0.17), P["Gear"])
        mb.box((s * 0.222 * bt, 1.30, 0.0), (0.014, 0.06, 0.08), P["Metal"])
    # back plate
    mb.prism(rounded_rect(0.235, 0.30, 0.035, 3), 0.044, P["Plate"], origin=(0, 1.30, -pz), a=(1, 0, 0), b=(0, 1, 0))
    if vest == "heavy":
        # segmented armoured tasset skirt hanging under the belt (centre groin flap + two hip plates)
        mb.prism(rounded_rect(0.132, 0.128, 0.022, 3), 0.026, P["Plate"], origin=(0, 0.893, 0.118), a=(1, 0, 0), b=(0, 1, 0))
        mb.prism(rounded_rect(0.116, 0.038, 0.012, 2), 0.034, P["Armor"], origin=(0, 0.927, 0.118), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0, 0.888, 0.134), (0.034, 0.014, 0.008), P["Accent"])
        for s in (-1, 1):
            mb.prism(rounded_rect(0.082, 0.116, 0.016, 2), 0.024, P["Armor"], origin=(s * 0.110, 0.896, 0.116), a=(1, 0, 0), b=(0, 1, 0))
            mb.box((s * 0.110, 0.924, 0.131), (0.048, 0.018, 0.008), P["Plate"])
            mb.ellipsoid((s * 0.110, 0.860, 0.130), (0.007, 0.007, 0.005), P["Metal"], n=6, m=3)
        # high collar
        mb.loft([((0, 1.475, -0.024), 0.118 * b, 0.095), ((0, 1.535, -0.030), 0.108 * b, 0.088)], P["Armor"], n=16, cap_start=False, cap_end=True)
    if vest == "rig":
        # chest rig: fewer/thinner shell effect + shell pouches on sides
        for s in (-1, 1):
            mb.prism(rounded_rect(0.08, 0.11, 0.016, 2), 0.055, P["Gear"], origin=(s * 0.17 * b, 1.17, 0.075), a=(1, 0, 0), b=(0, 1, 0))
    # radio on left strap
    if style["has_radio"]:
        mb.box((-0.142, 1.395, 0.150), (0.062, 0.105, 0.038), P["DarkMetal"])
        mb.box((-0.142, 1.425, 0.172), (0.032, 0.026, 0.008), P["Accent"])
        mb.tube((-0.162, 1.445, 0.148), (-0.168, 1.635, 0.135), 0.010, 0.006, P["DarkMetal"], n=8)
        mb.ellipsoid((-0.168, 1.642, 0.134), (0.012, 0.018, 0.012), P["Gear"], n=8, m=4)
    # shoulder patch
    mb.prism(rounded_rect(0.055, 0.065, 0.012, 2), 0.014, P["Accent"], origin=(0.146, 1.37, 0.148), a=(1, 0, 0), b=(0, 1, 0))


def build_belt(mb, style, P, b):
    belt_v0 = len(mb.verts)
    # belt band
    mb.loft([((0, 0.955, 0.0), 0.178 * b, 0.126 * b), ((0, 1.012, 0.0), 0.174 * b, 0.123 * b)], P["Gear"], n=18, cap_start=True, cap_end=True)
    # belt keeper loops
    for kx in (-0.110, -0.050, 0.050, 0.110):
        mb.box((kx, 0.984, 0.122 * b), (0.014, 0.066, 0.012), P["GearHi"])
    # buckle
    mb.prism(rounded_rect(0.062, 0.056, 0.014, 2), 0.02, P["Metal"], origin=(0, 0.983, 0.127), a=(1, 0, 0), b=(0, 1, 0))
    mb.box((0, 0.983, 0.139), (0.03, 0.028, 0.01), P["Accent"])
    # belt pouches
    for s in (-1, 1):
        mb.prism(rounded_rect(0.075, 0.095, 0.02, 2), 0.10, P["Gear"], origin=(s * 0.145, 0.978, 0.035), a=(0, 0, 1), b=(0, 1, 0))
        mb.prism(rounded_rect(0.078, 0.03, 0.012, 2), 0.105, P["Armor"], origin=(s * 0.145, 1.012, 0.035), a=(0, 0, 1), b=(0, 1, 0))
    mb.prism(rounded_rect(0.10, 0.085, 0.02, 2), 0.065, P["Gear"], origin=(-0.07, 0.978, -0.125), a=(1, 0, 0), b=(0, 1, 0))
    mb.prism(rounded_rect(0.085, 0.08, 0.02, 2), 0.07, P["Cloth2"], origin=(0.085, 0.975, -0.120), a=(1, 0, 0), b=(0, 1, 0))
    # canteen pouch
    mb.ellipsoid((0.18 * b, 0.96, -0.02), (0.045, 0.075, 0.06), P["Gear"], n=10, m=5)

    mb.marks["belt_band"] = (belt_v0, len(mb.verts))
    # holster right thigh
    hv0 = len(mb.verts)
    if style["has_holster"]:
        kx = 0.108 * b
        hx = kx + 0.088 * b
        # drop-leg holster body + retention hood + belt hanger strap
        mb.box((hx, 0.800, 0.015), (0.038, 0.170, 0.088), P["Gear"])
        mb.box((hx, 0.872, 0.015), (0.042, 0.036, 0.094), P["Plate"])
        mb.box((hx - 0.010 * b, 0.938, 0.005), (0.014, 0.130, 0.042), P["Gear"], rot=(0, 0, -6))
        # pistol grip sticking out
        mb.box((hx, 0.902, -0.008), (0.032, 0.078, 0.046), P["DarkMetal"], rot=(-22, 0, 0))
        mb.box((hx, 0.905, 0.002), (0.034, 0.030, 0.052), P["Gear"])
        mb.box((hx + 0.006, 0.800, 0.064), (0.018, 0.100, 0.012), P["Plate"])
        mb.ellipsoid((hx + 0.020 * b, 0.872, 0.015), (0.010, 0.014, 0.014), P["Metal"], n=8, m=4)

    mb.marks["holster"] = (hv0, len(mb.verts))
    # knife sheath left hip/thigh
    kv0 = len(mb.verts)
    if style["has_knife"]:
        kx = -0.202 * b
        mb.box((kx, 0.850, 0.00), (0.030, 0.200, 0.068), P["Gear"], rot=(0, 0, 6))
        mb.box((kx, 0.852, 0.00), (0.034, 0.120, 0.022), P["Plate"], rot=(0, 0, 6))
        mb.box((kx + 0.004 * b, 0.968, 0.004), (0.034, 0.086, 0.044), P["DarkMetal"], rot=(0, 0, 6))
        mb.box((kx, 0.978, 0.004), (0.030, 0.050, 0.040), P["Gear"], rot=(0, 0, 6))
        mb.box((kx + 0.006 * b, 1.014, 0.006), (0.038, 0.020, 0.058), P["Accent"], rot=(0, 0, 6))
        mb.box((kx - 0.004 * b, 0.925, -0.004), (0.014, 0.150, 0.030), P["Gear"], rot=(0, 0, 6))
        for sy in (0.925, 0.835):
            mb.loft([((-0.112 * b, sy - 0.012, 0.006), 0.116 * b, 0.112 * b), ((-0.112 * b, sy + 0.012, 0.006), 0.115 * b, 0.111 * b)],
                    P["Gear"], n=16, cap_start=False, cap_end=False)

    mb.marks["knife"] = (kv0, len(mb.verts))
    # grenade on belt left back
    gv0 = len(mb.verts)
    if style["has_grenade"]:
        mb.ellipsoid((-0.11, 0.94, -0.13), (0.035, 0.05, 0.035), P["Armor"], n=10, m=6)
        mb.loft([((-0.11, 0.985, -0.13), 0.02, 0.02), ((-0.11, 1.015, -0.13), 0.016, 0.016)], P["DarkMetal"], n=8, cap_start=True, cap_end=True)
        mb.box((-0.08, 1.02, -0.13), (0.05, 0.012, 0.02), P["Metal"])
        mb.torus((-0.075, 1.035, -0.13), (0, 0, 1), 0.016, 0.004, P["Metal"], n=10, m=5)
    mb.marks["grenade"] = (gv0, len(mb.verts))


def build_back_gear(mb, style, P, b):
    mv0 = len(mb.verts)
    if style["has_binoculars"]:
        # binocular pouch on chest right side
        mb.prism(rounded_rect(0.085, 0.08, 0.02, 2), 0.045, P["Gear"], origin=(0.135, 1.33, 0.176), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0.135, 1.372, 0.18), (0.065, 0.018, 0.02), P["Plate"])

    mb.marks["binocular"] = (mv0, len(mb.verts))
    pv0 = len(mb.verts)
    if style["has_backpack"]:
        sc = style.get("pack_scale", 1.0)
        w, h, r = 0.24 * sc, 0.30 * sc, 0.05
        # main pack
        mb.prism(rounded_rect(w, h, r, 3), 0.125, P["Gear"], origin=(0, 1.29, -0.23), a=(1, 0, 0), b=(0, 1, 0))
        # top lid + side bottle pockets
        mb.prism(rounded_rect(w * 0.96, 0.078 * sc, 0.026, 2), 0.138, P["Armor"], origin=(0, 1.29 + h * 0.5 - 0.040, -0.226), a=(1, 0, 0), b=(0, 1, 0))
        for s in (-1, 1):
            mb.prism(rounded_rect(0.060, 0.160 * sc, 0.020, 2), 0.050, P["Gear"], origin=(s * (w * 0.5 + 0.014), 1.238, -0.232), a=(0, 0, 1), b=(0, 1, 0))
            mb.prism(rounded_rect(0.066, 0.036, 0.012, 2), 0.058, P["GearHi"], origin=(s * (w * 0.5 + 0.014), 1.238 + 0.074 * sc, -0.232), a=(0, 0, 1), b=(0, 1, 0))
        # front (back-facing) pocket
        mb.prism(rounded_rect(w * 0.68, h * 0.42, 0.035, 2), 0.035, P["Armor"], origin=(0, 1.23, -0.302), a=(1, 0, 0), b=(0, 1, 0))
        # horizontal straps
        for sy in (1.24, 1.33):
            mb.box((0, sy, -0.222), (w + 0.02, 0.028, 0.02), P["Cloth2"])
            mb.box((0, sy, -0.305), (0.035, 0.034, 0.015), P["Accent"])
        # top grab handle
        mb.box((0, 1.29 + h * 0.5 + 0.012, -0.225), (0.07, 0.018, 0.035), P["Gear"])
        # shoulder straps (front)
        for s in (-1, 1):
            mb.box((s * 0.12, 1.38, 0.146), (0.048, 0.16, 0.022), P["Gear"])
        # side compression straps
        for s in (-1, 1):
            mb.box((s * (w * 0.5 + 0.006), 1.29, -0.23), (0.018, 0.16, 0.08), P["Cloth2"])
        if style["has_bedroll"]:
            # rolled sleeping mat on top
            mb.tube((-0.14, 1.29 + h * 0.5 + 0.055, -0.235), (0.14, 1.29 + h * 0.5 + 0.055, -0.235), 0.048, 0.048, P["Cloth2"], n=12)
            for sx in (-0.085, 0.085):
                mb.torus((sx, 1.29 + h * 0.5 + 0.055, -0.235), (1, 0, 0), 0.049, 0.011, P["Accent"], n=12, m=6)
            # roll end caps spiral hint
            mb.loft([((-0.142, 1.29 + h * 0.5 + 0.055, -0.235), 0.036, 0.036), ((-0.148, 1.29 + h * 0.5 + 0.055, -0.235), 0.032, 0.032)], P["Cloth"], n=12)
            mb.loft([((0.148, 1.29 + h * 0.5 + 0.055, -0.235), 0.032, 0.032), ((0.142, 1.29 + h * 0.5 + 0.055, -0.235), 0.036, 0.036)], P["Cloth"], n=12)

    mb.marks["pack"] = (pv0, len(mb.verts))
    cv0 = len(mb.verts)
    if style["has_coat"]:
        # long coat tails / back flaps
        prof = [(-0.115, 0.95), (0.115, 0.95), (0.135, 0.62), (0.10, 0.44), (0.0, 0.40), (-0.10, 0.44), (-0.135, 0.62)]
        mb.prism(prof, 0.03, P["Cloth"], origin=(0, 0.0, -0.128), a=(1, 0, 0), b=(0, 1, 0))
        for s in (-1, 1):
            side_prof = [(s * 0.126, 0.94), (s * 0.20, 0.93), (s * 0.22, 0.60), (s * 0.17, 0.50), (s * 0.115, 0.58)]
            mb.prism(side_prof, 0.028, P["Cloth"], origin=(0, 0.0, -0.09), a=(1, 0, 0), b=(0, 1, 0))
        # collar
        mb.loft([((0, 1.46, -0.02), 0.14, 0.115), ((0, 1.535, -0.03), 0.132, 0.105)], P["Cloth"], n=16, cap_start=False, cap_end=True)
    mb.marks["coat"] = (cv0, len(mb.verts))


def build_scarf(mb, style, P, b):
    if not style["has_scarf"]:
        return
    # neck scarf wraps
    if style["headgear"] == "shemagh":
        # wrapped scarf around head/neck
        wrap = P["Scarf"]
        mb.loft([((0, 1.455, 0.0), 0.17 * b, 0.145), ((0, 1.50, -0.005), 0.155, 0.140),
                 ((0, 1.545, -0.015), 0.128, 0.125), ((0, 1.575, -0.022), 0.118, 0.115)], wrap, n=16, cap_start=True, cap_end=True)
        # scarf tail hanging over chest left
        tail = [(-0.06, 1.46), (0.01, 1.46), (0.02, 1.20), (-0.025, 1.17), (-0.07, 1.23)]
        mb.prism(tail, 0.028, wrap, origin=(0.05, 0.0, 0.165), a=(1, 0, 0), b=(0, 1, 0))
        mb.prism([(-0.05, 1.44), (0.04, 1.44), (0.035, 1.30), (-0.02, 1.27), (-0.055, 1.32)], 0.024, P["Accent"], origin=(-0.075, 0.0, 0.172), a=(1, 0, 0), b=(0, 1, 0))
    else:
        # simple neck gaiter / tactical scarf
        col = P["Gear"] if style["name"] in ("Viper", "Falcon") else P["Cloth2"]
        mb.loft([((0, 1.47, 0.0), 0.122 * b, 0.108), ((0, 1.53, 0.0), 0.106, 0.100), ((0, 1.575, 0.0), 0.094, 0.094)], col, n=16, cap_start=False, cap_end=True)
        if style["name"] in ("Ghost", "Shadow"):
            # draped cowl folds over shoulders
            mb.loft([((0, 1.43, 0.0), 0.185, 0.130), ((0, 1.47, 0.0), 0.165, 0.126), ((0, 1.51, 0.0), 0.125, 0.108)], P["Cloth"], n=18, cap_start=True, cap_end=True)
            tail = [(-0.045, 1.44), (0.025, 1.44), (0.05, 1.22), (0.0, 1.16), (-0.05, 1.24)]
            mb.prism(tail, 0.022, P["Cloth"], origin=(-0.10, 0.0, 0.12), a=(1, 0, 0), b=(0, 1, 0))


def build_ranger_face(mb, P, b=1.0):
    """Original detailed hero face for Ranger (the project's single fully sculpted face).

    +Z forward, +X right, +Y up; head centre at y=1.685 m, face front around z=0.10-0.13 m.
    Built directly on the shared stylised cranium/jaw so it stays 100% Head-weighted:
    brow ridge + glabella, layered eyeballs (sclera / hazel iris / pupil / catch-light)
    under sculpted lids, full nose (bridge, dorsum, tip, alae, nostrils, columella),
    cheekbones + hollows + nasolabial folds, two-part lips with bow/highlight/seam,
    chin + jawline, ears with helix/concha/lobe, 5 o'clock stubble and an old cheek scar.
    All additive geometry is kept within a few millimetres of the base skull so the
    union reads as one face instead of separate blobs.
    """
    CX, CY, CZ = 0.0, 1.685, 0.010
    RX, RY, RZ = 0.094, 0.116, 0.102
    JY, JZ, JRX, JRY, JRZ = 1.618, 0.032, 0.068, 0.060, 0.075

    def fz(x, y):
        q = 1.0 - (x / RX) ** 2 - ((y - CY) / RY) ** 2
        zc = CZ + RZ * math.sqrt(q) if q > 0.0 else CZ
        qj = 1.0 - (x / JRX) ** 2 - ((y - JY) / JRY) ** 2
        zj = JZ + JRZ * math.sqrt(qj) if qj > 0.0 else JZ
        return max(zc, zj)

    # ---- ears: base, helix rim, concha, tragus, lobe ----
    for s in (-1, 1):
        mb.ellipsoid((s * 0.095, 1.688, 0.005), (0.018, 0.034, 0.023), P["Skin"], n=14, m=7)
        mb.capsule((s * 0.103, 1.713, 0.002), (s * 0.110, 1.690, 0.010), 0.0050, 0.0055, P["Skin"], n=8)
        mb.capsule((s * 0.110, 1.690, 0.010), (s * 0.101, 1.668, 0.012), 0.0055, 0.0045, P["Skin"], n=8)
        mb.ellipsoid((s * 0.109, 1.688, 0.010), (0.0050, 0.020, 0.012), P["SkinShade"], n=10, m=5)
        mb.ellipsoid((s * 0.104, 1.678, 0.019), (0.0050, 0.007, 0.006), P["Skin"], n=8, m=4)
        mb.ellipsoid((s * 0.099, 1.661, 0.008), (0.010, 0.010, 0.009), P["Skin"], n=10, m=5)

    # ---- jawline (flush capsules), mandible angle, chin ----
    for s in (-1, 1):
        mb.capsule((s * 0.062, 1.614, 0.034), (s * 0.036, 1.587, 0.074), 0.0072, 0.0052, P["Skin"], n=10)
        mb.ellipsoid((s * 0.063, 1.609, 0.030), (0.0060, 0.016, 0.014), P["Skin"], n=12, m=6)
    mb.ellipsoid((0, 1.586, 0.080), (0.026, 0.015, 0.017), P["Skin"], n=16, m=7)
    mb.ellipsoid((0, 1.576, 0.095), (0.0075, 0.0055, 0.0045), P["SkinShade"], n=8, m=4)  # chin cleft

    # ---- cheekbones, zygomatic arch, cheek hollows, nasolabial folds ----
    for s in (-1, 1):
        mb.ellipsoid((s * 0.049, 1.674, fz(0.049, 1.674) - 0.005), (0.018, 0.0085, 0.010), P["Skin"], n=14, m=6)
        mb.ellipsoid((s * 0.072, 1.679, fz(0.072, 1.679) - 0.004), (0.017, 0.0055, 0.0075), P["Skin"], n=12, m=6)
        mb.ellipsoid((s * 0.060, 1.643, fz(0.060, 1.643) - 0.006), (0.011, 0.016, 0.007), P["SkinShade"], n=12, m=6)
        mb.capsule((s * 0.0225, 1.646, fz(0.0225, 1.646) + 0.0010), (s * 0.0300, 1.622, fz(0.0300, 1.622) + 0.0005),
                   0.0016, 0.0013, P["SkinShade"], n=6)

    # ---- nose: bridge, dorsum, tip, alae, nostrils, columella, highlight ----
    mb.capsule((0, 1.713, 0.101), (0, 1.679, 0.111), 0.0090, 0.0105, P["Skin"], n=12)
    mb.ellipsoid((0, 1.690, 0.106), (0.0105, 0.021, 0.0105), P["Skin"], n=12, m=6)
    mb.ellipsoid((0, 1.666, 0.117), (0.0155, 0.0140, 0.0150), P["Skin"], n=16, m=8)
    for s in (-1, 1):
        mb.ellipsoid((s * 0.0135, 1.659, 0.109), (0.0095, 0.0085, 0.0100), P["Skin"], n=12, m=6)
        mb.ellipsoid((s * 0.0075, 1.6510, 0.1205), (0.0035, 0.0024, 0.0040), P["Nostril"], n=8, m=4)
    mb.capsule((0, 1.6555, 0.124), (0, 1.648, 0.117), 0.0032, 0.0032, P["SkinShade"], n=8)
    mb.ellipsoid((0, 1.680, 0.1135), (0.0042, 0.014, 0.0045), P["SkinHi"], n=10, m=4)

    # ---- brow ridge / glabella ----
    mb.ellipsoid((0, 1.722, fz(0, 1.722) - 0.004), (0.012, 0.010, 0.008), P["Skin"], n=12, m=6)
    for s in (-1, 1):
        mb.ellipsoid((s * 0.036, 1.723, fz(0.036, 1.723) - 0.004), (0.034, 0.0095, 0.010), P["Skin"], n=14, m=6)

    # ---- eyes, lids, brows ----
    for s in (-1, 1):
        ex, ey = s * 0.036, 1.703
        surf = fz(ex, ey)
        ix = ex - s * 0.0008  # slight convergence
        # orbital shadow + eyeball layers
        mb.ellipsoid((ex, ey - 0.001, surf - 0.011), (0.027, 0.017, 0.012), P["SkinShade"], n=14, m=6)
        mb.ellipsoid((ex, ey, surf - 0.006), (0.0180, 0.0090, 0.0100), P["EyeWhite"], n=16, m=8)
        mb.ellipsoid((ix, ey, surf + 0.0024), (0.0068, 0.0068, 0.0028), P["EyeIris"], n=14, m=6)
        mb.ellipsoid((ix, ey, surf + 0.0038), (0.0031, 0.0034, 0.0018), P["EyePupil"], n=10, m=5)
        mb.ellipsoid((ix - 0.0023, ey + 0.0025, surf + 0.0050), (0.0013, 0.0013, 0.0009), P["EyeGlint"], n=8, m=4)
        # upper / lower eyelids, crease, under-eye
        mb.ellipsoid((ex, ey + 0.0078, surf + 0.0015), (0.0195, 0.0042, 0.0105), P["Skin"], n=14, m=6)
        mb.ellipsoid((ex, ey - 0.0082, surf - 0.0005), (0.0185, 0.0030, 0.0095), P["Skin"], n=14, m=5)
        mb.ellipsoid((ex, ey + 0.0110, surf - 0.0020), (0.0195, 0.0020, 0.0080), P["SkinShade"], n=12, m=4)
        mb.ellipsoid((ex, ey - 0.0120, surf - 0.0040), (0.0170, 0.0035, 0.0075), P["SkinShade"], n=12, m=4)
        # eyebrow: three-segment arch hugging the brow ridge
        p0 = (s * 0.011, 1.7240, fz(0.011, 1.7240) + 0.0025)
        p1 = (s * 0.030, 1.7300, fz(0.030, 1.7300) + 0.0035)
        p2 = (s * 0.048, 1.7285, fz(0.048, 1.7285) + 0.0025)
        p3 = (s * 0.061, 1.7225, fz(0.061, 1.7225) + 0.0010)
        mb.capsule(p0, p1, 0.0052, 0.0056, P["Hair"], n=8)
        mb.capsule(p1, p2, 0.0056, 0.0042, P["Hair"], n=8)
        mb.capsule(p2, p3, 0.0042, 0.0022, P["Hair"], n=8)

    # ---- lips, mouth seam, corners, philtrum, labiomental crease ----
    zm = fz(0, 1.617)
    mb.ellipsoid((0, 1.6235, zm + 0.0010), (0.0190, 0.0048, 0.0060), P["Lips"], n=16, m=7)
    for s in (-1, 1):
        mb.ellipsoid((s * 0.0085, 1.6255, zm + 0.0015), (0.0085, 0.0038, 0.0060), P["Lips"], n=12, m=5)
    mb.ellipsoid((0, 1.6120, zm + 0.0015), (0.0180, 0.0060, 0.0070), P["Lips"], n=16, m=7)
    mb.ellipsoid((0, 1.6132, zm + 0.0058), (0.0090, 0.0022, 0.0030), P["LipsHi"], n=10, m=4)
    for s in (-1, 1):
        mb.capsule((0, 1.6178, zm + 0.0058), (s * 0.0210, 1.6182, zm + 0.0022), 0.0013, 0.0010,
                   P["MouthInner"], n=6)
        mb.ellipsoid((s * 0.0245, 1.6180, zm - 0.0005), (0.0034, 0.0040, 0.0042), P["SkinShade"], n=8, m=4)
    mb.capsule((0, 1.640, zm + 0.0015), (0, 1.6310, zm + 0.0020), 0.0022, 0.0026, P["SkinShade"], n=6)
    mb.ellipsoid((0, 1.6010, zm - 0.0060), (0.0200, 0.0026, 0.0042), P["SkinShade"], n=12, m=4)

    # ---- 5 o'clock stubble: chin pad, flush jaw strips, mustache, sideburns ----
    mb.ellipsoid((0, 1.5845, fz(0, 1.5845) - 0.0035), (0.0225, 0.0100, 0.0140), P["Stubble"], n=14, m=6)
    for s in (-1, 1):
        mb.capsule((s * 0.059, 1.606, fz(0.059, 1.606) - 0.0018), (s * 0.037, 1.589, fz(0.037, 1.589) - 0.0018),
                   0.0044, 0.0036, P["Stubble"], n=8)
        mb.capsule((s * 0.083, 1.716, fz(0.083, 1.716) - 0.0012), (s * 0.085, 1.684, fz(0.085, 1.684) - 0.0012),
                   0.0042, 0.0032, P["Stubble"], n=8)
        mb.capsule((s * 0.004, 1.6330, fz(0.004, 1.6330) + 0.0008), (s * 0.025, 1.6285, fz(0.025, 1.6285) + 0.0008),
                   0.0030, 0.0021, P["Stubble"], n=7)

    # ---- old cheek scar with two small stitches (right cheek) ----
    scar = [(0.039, 1.664), (0.047, 1.654), (0.043, 1.645), (0.051, 1.636)]
    for (ax, ay), (bx, by) in zip(scar, scar[1:]):
        mb.capsule((ax, ay, fz(ax, ay) + 0.0022), (bx, by, fz(bx, by) + 0.0022), 0.0018, 0.0016, P["Scar"], n=6)
    mb.capsule((0.040, 1.6585, fz(0.040, 1.6585) + 0.0038), (0.047, 1.6605, fz(0.047, 1.6605) + 0.0038),
               0.0010, 0.0010, P["SkinShade"], n=6)
    mb.capsule((0.043, 1.6485, fz(0.043, 1.6485) + 0.0038), (0.050, 1.6505, fz(0.050, 1.6505) + 0.0038),
               0.0010, 0.0010, P["SkinShade"], n=6)


def build_head(mb, style, P, b):
    hg = style["headgear"]
    name = style["name"]
    covered_full = hg in ("helmet_visor", "heavy_helmet", "hood_mask", "hood_skull", "hood_goggles")
    lower_covered = covered_full or hg in ("beanie_bandana", "shemagh")
    face_skin = not covered_full and hg != "shemagh"
    mask_color = P["Mask"]

    # neck
    mb.loft([((0, 1.475, 0.0), 0.060 * b, 0.064 * b), ((0, 1.57, 0.004), 0.055, 0.058)], P["Mask"] if covered_full else P["Skin"], n=14, cap_start=True, cap_end=True)

    # cranium + jaw (shared base skull)
    head_mat = P["Mask"] if covered_full else (P["Scarf"] if hg == "shemagh" else P["Skin"])
    mb.ellipsoid((0, 1.685, 0.010), (0.094, 0.116, 0.102), head_mat, n=16, m=8)
    mb.ellipsoid((0, 1.618, 0.032), (0.068, 0.060, 0.075),
                 P["Scarf"] if hg == "shemagh" else (P["Mask"] if lower_covered else P["Skin"]), n=14, m=6)

    if name == "Ranger":
        # The one fully sculpted hero face in the project (original geometry, see function above).
        build_ranger_face(mb, P, b)
    else:
        # nose (simple ridge; masks / veils cover it in cloth colour)
        if not lower_covered:
            mb.ellipsoid((0, 1.662, 0.106), (0.016, 0.032, 0.022), P["Skin"], n=10, m=5)
            mb.ellipsoid((0, 1.656, 0.120), (0.011, 0.010, 0.011), P["Skin"], n=8, m=4)
        # ears
        for s in (-1, 1):
            mb.ellipsoid((s * 0.094, 1.684, 0.006), (0.014, 0.028, 0.020), P["Skin"] if face_skin else head_mat, n=8, m=5)

        # face (visible variants: deliberately simple stylised features for the other nine agents;
        # the fully sculpted hero face belongs to Ranger alone)
        if face_skin:
            for s in (-1, 1):
                # shallow socket, sclera, iris, upper lid and brow
                mb.ellipsoid((s * 0.034, 1.703, 0.089), (0.020, 0.011, 0.009), P["SkinShade"], n=10, m=4)
                mb.ellipsoid((s * 0.033, 1.704, 0.0955), (0.0135, 0.0062, 0.0080), P["EyeWhite"], n=10, m=5)
                mb.ellipsoid((s * 0.032, 1.704, 0.1022), (0.0062, 0.0064, 0.0032), P["Eye"], n=8, m=4)
                mb.ellipsoid((s * 0.033, 1.7092, 0.0975), (0.0155, 0.0032, 0.0085), P["Skin"], n=10, m=4)
                mb.ellipsoid((s * 0.036, 1.7225, 0.0945), (0.0220, 0.0044, 0.0085), P["Hair"], n=10, m=4)
            # nose bridge highlight
            mb.ellipsoid((0, 1.675, 0.103), (0.005, 0.014, 0.008), P["SkinHi"], n=8, m=4)
            if not lower_covered:
                # subtle two-part lips with a thin seam
                mb.ellipsoid((0, 1.6355, 0.1020), (0.0165, 0.0030, 0.0055), P["Lips"], n=12, m=5)
                mb.ellipsoid((0, 1.6290, 0.1010), (0.0145, 0.0040, 0.0058), P["Lips"], n=12, m=5)
                mb.ellipsoid((0, 1.6322, 0.1035), (0.0145, 0.0011, 0.0040), P["MouthInner"], n=10, m=4)
            # individual character notes (kept simple, no hero sculpt)
            if name == "Hunter":
                # short beard hugging the jaw + moustache (camo paint added in boonie_camo)
                mb.ellipsoid((0, 1.604, 0.060), (0.054, 0.030, 0.050), P["Stubble"], n=12, m=5)
                mb.ellipsoid((0, 1.642, 0.096), (0.024, 0.0038, 0.0075), P["Stubble"], n=10, m=4)
            if name == "Falcon":
                # trimmed goatee and moustache under the shades
                mb.ellipsoid((0, 1.597, 0.092), (0.019, 0.021, 0.014), P["Stubble"], n=10, m=4)
                mb.ellipsoid((0, 1.642, 0.098), (0.023, 0.0036, 0.0072), P["Stubble"], n=10, m=4)
        else:
            # shadowed eye area under helmet/hood
            mb.ellipsoid((0, 1.70, 0.086), (0.070, 0.022, 0.020), P["Eye"], n=12, m=4)

    # ----- headgear variants -----
    if hg in ("helmet_visor", "heavy_helmet"):
        heavy = hg == "heavy_helmet"
        hs = 1.10 if heavy else 1.0
        # helmet dome (upper cranium)
        mb.ellipsoid((0, 1.775, 0.002), (0.124 * hs, 0.086 * hs, 0.136 * hs), P["Armor"], n=18, m=8)
        # helmet rim/band
        mb.loft([((0, 1.735, 0.004), 0.121 * hs, 0.131 * hs), ((0, 1.752, 0.004), 0.123 * hs, 0.133 * hs)], P["Plate"], n=18, cap_start=False, cap_end=False)
        # front brim / mount
        mb.prism(rounded_rect(0.085, 0.055, 0.012, 2), 0.028, P["Plate"], origin=(0, 1.758, 0.128), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0, 1.752, 0.144), (0.032, 0.032, 0.012), P["DarkMetal"])
        # side rails
        for s in (-1, 1):
            mb.box((s * 0.114 * hs, 1.746, 0.005), (0.018, 0.028, 0.095), P["Gear"])
            # ear protection cups
            mb.loft([((s * 0.104 * hs, 1.69, 0.01), 0.040, 0.048), ((s * 0.132 * hs, 1.69, 0.01), 0.044, 0.052)], P["Gear"], n=14, cap_start=True, cap_end=True)
            mb.loft([((s * 0.132 * hs, 1.69, 0.01), 0.030, 0.036), ((s * 0.136 * hs, 1.69, 0.01), 0.026, 0.032)], P["Plate"], n=12, cap_start=True, cap_end=True)
        # accent stripe seated on the crown of the dome (follows the heavy-helmet scale)
        mb.prism(rounded_rect(0.065, 0.016, 0.007, 2), 0.01, P["Accent"],
                 origin=(0, 1.775 + 0.0852 * hs, 0.02), a=(1, 0, 0), b=(0, 0, 1))
        # visor
        if heavy:
            # multi-panel heavy face shield
            mb.prism(rounded_rect(0.185, 0.125, 0.03, 3), 0.034, P["Visor"], origin=(0, 1.678, 0.100), a=(1, 0, 0), b=(0, 1, 0))
            mb.box((0, 1.742, 0.112), (0.19, 0.02, 0.03), P["Plate"])
            mb.box((0, 1.612, 0.102), (0.15, 0.026, 0.038), P["Plate"])
            mb.box((0, 1.62, 0.122), (0.055, 0.036, 0.03), P["Gear"])  # breather
            mb.box((0, 1.62, 0.142), (0.03, 0.02, 0.012), P["Accent"])
            for s in (-1, 1):
                mb.box((s * 0.088, 1.678, 0.106), (0.018, 0.11, 0.038), P["Plate"])
        else:
            # visor band
            mb.prism(rounded_rect(0.158, 0.052, 0.022, 3), 0.028, P["Visor"], origin=(0, 1.702, 0.100), a=(1, 0, 0), b=(0, 1, 0))
            mb.box((0, 1.735, 0.10), (0.172, 0.018, 0.034), P["Plate"])
            mb.box((0, 1.669, 0.100), (0.15, 0.016, 0.034), P["Plate"])
            # lower face mask
            mb.ellipsoid((0, 1.635, 0.040), (0.074, 0.060, 0.078), P["Mask"], n=14, m=6)
            mb.prism(rounded_rect(0.08, 0.03, 0.01, 2), 0.028, P["Plate"], origin=(0, 1.628, 0.103), a=(1, 0, 0), b=(0, 1, 0))
            for s in (-1, 1):
                mb.box((s * 0.074, 1.66, 0.03), (0.022, 0.085, 0.045), P["Armor"])

    elif hg == "hood_goggles":
        # hood shell (shifted back so face remains visible)
        mb.ellipsoid((0, 1.70, -0.028), (0.122, 0.150, 0.130), P["Cloth"], n=18, m=8)
        mb.ellipsoid((0, 1.73, 0.012), (0.112, 0.095, 0.118), P["Cloth"], n=16, m=8)
        # hood rim around face
        mb.torus((0, 1.69, 0.066), (0, 0, 1), 0.100, 0.020, P["Cloth2"], n=20, m=7)
        # goggles frame + lens
        mb.torus((0, 1.705, 0.098), (0, 0, 1), 0.096, 0.018, P["Gear"], n=20, m=6)
        mb.prism(rounded_rect(0.145, 0.052, 0.024, 3), 0.024, P["Visor"], origin=(0, 1.705, 0.105), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0, 1.708, 0.119), (0.018, 0.05, 0.01), P["Gear"])
        mb.box((0, 1.735, 0.10), (0.16, 0.018, 0.034), P["Plate"])
        # lower mask
        mb.ellipsoid((0, 1.63, 0.045), (0.072, 0.060, 0.074), P["Mask"], n=14, m=6)
        mb.prism(rounded_rect(0.06, 0.032, 0.012, 2), 0.02, P["Plate"], origin=(0, 1.628, 0.10), a=(1, 0, 0), b=(0, 1, 0))
        # hood neck drape
        mb.loft([((0, 1.50, -0.01), 0.155, 0.135), ((0, 1.56, -0.02), 0.132, 0.122), ((0, 1.62, -0.025), 0.115, 0.112)], P["Cloth"], n=16, cap_start=False, cap_end=False)

    elif hg == "hood_mask":
        # deep cowl hood
        mb.ellipsoid((0, 1.70, -0.030), (0.120, 0.150, 0.128), P["Cloth"], n=18, m=8)
        mb.ellipsoid((0, 1.735, 0.008), (0.110 * 1.02, 0.092, 0.118), P["Cloth2"], n=16, m=8)
        mb.torus((0, 1.69, 0.060), (0, 0, 1), 0.097, 0.022, P["Cloth2"], n=20, m=7)
        mb.loft([((0, 1.49, -0.012), 0.160, 0.138), ((0, 1.56, -0.022), 0.134, 0.124), ((0, 1.63, -0.028), 0.116, 0.112)], P["Cloth"], n=16, cap_start=False, cap_end=False)
        # full dark face mask
        mb.ellipsoid((0, 1.64, 0.045), (0.082, 0.082, 0.085), P["Mask"], n=16, m=7)
        # narrow visor strip
        mb.prism(rounded_rect(0.135, 0.032, 0.014, 3), 0.024, P["Visor"], origin=(0, 1.706, 0.101), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0, 1.727, 0.096), (0.148, 0.016, 0.03), P["Gear"])
        mb.box((0, 1.685, 0.096), (0.135, 0.014, 0.028), P["Gear"])
        # breather mask
        mb.prism(rounded_rect(0.055, 0.045, 0.014, 2), 0.032, P["Plate"], origin=(0, 1.627, 0.106), a=(1, 0, 0), b=(0, 1, 0))
        for s in (-1, 1):
            mb.loft([((s * 0.038, 1.622, 0.122), 0.014, 0.014), ((s * 0.038, 1.622, 0.136), 0.011, 0.011)], P["Gear"], n=8, cap_start=True, cap_end=True)

    elif hg == "hood_skull":
        # hood
        mb.ellipsoid((0, 1.70, -0.035), (0.124, 0.155, 0.130), P["Cloth"], n=18, m=8)
        mb.loft([((0, 1.49, -0.015), 0.175, 0.145), ((0, 1.56, -0.028), 0.142, 0.132), ((0, 1.64, -0.036), 0.122, 0.118)], P["Cloth"], n=16, cap_start=False, cap_end=False)
        mb.torus((0, 1.69, 0.056), (0, 0, 1), 0.100, 0.023, P["Cloth2"], n=20, m=7)
        # skull mask
        mb.ellipsoid((0, 1.678, 0.028), (0.098, 0.118, 0.104), P["Bone"], n=18, m=8)
        mb.ellipsoid((0, 1.62, 0.052), (0.068, 0.062, 0.075), P["Bone"], n=14, m=6)
        for s in (-1, 1):
            mb.ellipsoid((s * 0.038, 1.705, 0.104), (0.026, 0.022, 0.015), P["Eye"], n=10, m=5)
            mb.ellipsoid((s * 0.06, 1.678, 0.094), (0.018, 0.024, 0.014), P["Gear"], n=8, m=4)
            # cheekbone ridge
            mb.ellipsoid((s * 0.060, 1.664, 0.090), (0.022, 0.012, 0.018), P["Bone"], n=8, m=4)
        # nose cavity
        mb.prism([(0.0, 1.662), (-0.016, 1.632), (0.016, 1.632)], 0.012, P["Eye"], origin=(0, 0, 0.122), a=(1, 0, 0), b=(0, 1, 0))
        # teeth
        for i in range(-2, 3):
            mb.box((i * 0.016, 1.605, 0.116), (0.009, 0.028, 0.012), P["Eye"])
        mb.box((0, 1.586, 0.108), (0.09, 0.012, 0.018), P["Bone"])
        # hood top point
        mb.ellipsoid((0, 1.82, -0.03), (0.07, 0.05, 0.09), P["Cloth"], n=12, m=5)

    elif hg == "boonie":
        # crown + brim
        mb.ellipsoid((0, 1.79, 0.0), (0.112, 0.072, 0.122), P["Hat"], n=16, m=7)
        mb.ellipsoid((0, 1.752, 0.0), (0.198, 0.016, 0.208), P["Hat"], n=22, m=5)
        mb.loft([((0, 1.756, 0.0), 0.116, 0.127), ((0, 1.778, 0.0), 0.115, 0.126)], P["Gear"], n=18, cap_start=False, cap_end=False)
        # scrim strips (Ranger's hero face keeps the front brim clear so the face stays visible)
        for i, (ang, ln) in enumerate([(0.5, 0.11), (1.3, 0.13), (2.2, 0.10), (2.9, 0.12), (3.8, 0.11), (4.6, 0.13), (5.5, 0.10)]):
            x = math.cos(ang) * 0.17
            z = math.sin(ang) * 0.18
            if name == "Ranger" and z > 0.05:
                continue
            mb.prism([(-0.012, 0.0), (0.012, 0.0), (0.008, -ln), (-0.01, -ln * 0.93)], 0.006, P["Cloth2"],
                     origin=(x, 1.752, z), a=(math.cos(ang), 0, math.sin(ang)), b=(0, 1, 0))
        # hair / sideburns visible under hat (kept behind the ear)
        for s in (-1, 1):
            mb.ellipsoid((s * 0.086, 1.702, -0.018), (0.014, 0.040, 0.045), P["Hair"], n=10, m=5)
        # lower scarf on neck handled in scarf section

    elif hg == "boonie_camo":
        mb.ellipsoid((0, 1.79, 0.0), (0.114, 0.074, 0.124), P["Hat"], n=16, m=7)
        mb.ellipsoid((0, 1.752, 0.0), (0.200, 0.017, 0.210), P["Hat"], n=22, m=5)
        mb.loft([((0, 1.756, 0.0), 0.118, 0.129), ((0, 1.779, 0.0), 0.117, 0.128)], P["Cloth2"], n=18, cap_start=False, cap_end=False)
        # leafy ghillie loops around brim/crown
        for i in range(9):
            ang = 2 * math.pi * i / 9 + 0.3
            x, z = math.cos(ang) * 0.165, math.sin(ang) * 0.175
            mb.prism([(-0.018, 0.02), (0.02, 0.02), (0.006, -0.115 - 0.02 * (i % 3)), (-0.02, -0.09)], 0.007,
                     P["Cloth2"] if i % 2 else P["Hat"], origin=(x, 1.756, z), a=(math.cos(ang), 0, math.sin(ang)), b=(0, 1, 0))
        for s in (-1, 1):
            mb.ellipsoid((s * 0.09, 1.70, 0.0), (0.02, 0.05, 0.065), P["Hair"], n=10, m=5)
        # camo face paint stripe
        for s in (-1, 1):
            mb.box((s * 0.055, 1.665, 0.088), (0.04, 0.012, 0.014), P["Cloth2"], rot=(0, 0, s * 28))

    elif hg == "cap_headset":
        # crown + bill
        mb.ellipsoid((0, 1.792, 0.0), (0.105, 0.074, 0.120), P["Hat"], n=16, m=7)
        mb.box((0, 1.758, 0.132), (0.168, 0.016, 0.115), P["Hat"], rot=(-8, 0, 0))
        mb.ellipsoid((0, 1.768, 0.052), (0.086, 0.012, 0.072), P["Gear"], n=14, m=4)
        mb.prism(rounded_rect(0.05, 0.04, 0.01, 2), 0.012, P["Accent"], origin=(0, 1.79, 0.116), a=(1, 0, 0), b=(0, 1, 0))
        # headset band + ear cups
        mb.torus((0, 1.705, 0.0), (0, 0, 1), 0.135, 0.014, P["Gear"], n=20, m=6)
        for s in (-1, 1):
            mb.loft([((s * 0.106, 1.69, 0.012), 0.042, 0.050), ((s * 0.136, 1.69, 0.012), 0.046, 0.054)], P["Gear"], n=14, cap_start=True, cap_end=True)
            mb.loft([((s * 0.136, 1.69, 0.012), 0.031, 0.038), ((s * 0.141, 1.69, 0.012), 0.026, 0.033)], P["Accent"], n=12, cap_start=True, cap_end=True)
        # mic boom
        mb.capsule((0.10, 1.665, 0.075), (0.025, 1.638, 0.118), 0.007, 0.006, P["DarkMetal"], n=8)
        mb.ellipsoid((0.02, 1.636, 0.12), (0.014, 0.012, 0.014), P["Gear"], n=8, m=4)
        # sunglasses
        mb.prism(rounded_rect(0.155, 0.045, 0.018, 3), 0.022, P["Visor"], origin=(0, 1.705, 0.095), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0, 1.708, 0.111), (0.018, 0.042, 0.01), P["Gear"])
        for s in (-1, 1):
            mb.box((s * 0.092, 1.708, 0.03), (0.012, 0.018, 0.14), P["Gear"])

    elif hg == "beanie_bandana":
        # beanie crown + cuff (sits above the brows so the eyes stay readable)
        mb.ellipsoid((0, 1.795, 0.0), (0.104, 0.078, 0.115), P["Hat"], n=16, m=7)
        mb.loft([((0, 1.728, 0.0), 0.103, 0.113), ((0, 1.752, 0.0), 0.107, 0.118), ((0, 1.770, 0.0), 0.100, 0.111)], P["Cloth2"], n=18, cap_start=False, cap_end=True)
        # bandana over lower face with a folded top hem
        mb.ellipsoid((0, 1.624, 0.032), (0.076, 0.068, 0.078), P["Mask"], n=16, m=6)
        mb.prism([(-0.076, 1.652), (0.076, 1.652), (0.058, 1.690), (-0.058, 1.690)], 0.022, P["Mask"], origin=(0, 0, 0.096), a=(1, 0, 0), b=(0, 1, 0))
        mb.prism([(-0.074, 1.676), (0.074, 1.676), (0.062, 1.690), (-0.062, 1.690)], 0.026, P["Cloth2"], origin=(0, 0, 0.096), a=(1, 0, 0), b=(0, 1, 0))
        # knot / tails at back
        mb.ellipsoid((0, 1.64, -0.092), (0.032, 0.03, 0.03), P["Mask"], n=10, m=5)
        for s in (-1, 1):
            mb.prism([(-0.018, 0), (0.02, 0), (0.028, -0.11), (0.004, -0.13), (-0.016, -0.09)], 0.012, P["Mask"],
                     origin=(s * 0.02, 1.63, -0.10), a=(1, 0, 0), b=(0, 1, 0))

    elif hg == "shemagh":
        # head wrap cloth (back/top)
        mb.ellipsoid((0, 1.73, -0.026), (0.122, 0.125, 0.126), P["Scarf"], n=18, m=8)
        # wrap folds across forehead
        mb.loft([((0, 1.745, -0.01), 0.112, 0.124), ((0, 1.775, -0.005), 0.114, 0.126), ((0, 1.80, 0.0), 0.095, 0.105)], P["Scarf"], n=16, cap_start=False, cap_end=True)
        mb.loft([((0, 1.705, 0.004), 0.106, 0.116), ((0, 1.722, 0.004), 0.110, 0.120)], P["Cloth2"], n=18, cap_start=False, cap_end=False)
        # goggles
        mb.prism(rounded_rect(0.148, 0.048, 0.022, 3), 0.024, P["Visor"], origin=(0, 1.688, 0.102), a=(1, 0, 0), b=(0, 1, 0))
        mb.box((0, 1.713, 0.112), (0.155, 0.016, 0.02), P["Gear"])
        mb.box((0, 1.663, 0.111), (0.14, 0.016, 0.018), P["Gear"])
        # lower face veil
        mb.ellipsoid((0, 1.625, 0.034), (0.078, 0.075, 0.086), P["Scarf"], n=16, m=6)
        mb.prism([(-0.08, 1.67), (0.08, 1.67), (0.06, 1.64), (-0.06, 1.64)], 0.026, P["Cloth2"], origin=(0, 0, 0.102), a=(1, 0, 0), b=(0, 1, 0))
        # head wrap tail down side/back
        mb.prism([(-0.055, 1.74), (0.04, 1.74), (0.085, 1.50), (0.02, 1.44), (-0.06, 1.52)], 0.028, P["Scarf"], origin=(0.0, 0.0, -0.108), a=(1, 0, 0), b=(0, 1, 0))

    # chin strap for helmets/hoods (subtle)
    if hg in ("helmet_visor", "heavy_helmet", "cap_headset", "boonie", "boonie_camo"):
        for s in (-1, 1):
            mb.capsule((s * 0.088, 1.655, 0.02), (s * 0.03, 1.575, 0.062), 0.008, 0.007, P["Gear"], n=6)


def build_agent(style):
    name = style["name"]
    P = register_agent_materials(style)
    b = style["bulk"]
    mb = MeshBuilder(f"Agent_{name}")
    mb.marks = {}
    mb.sections = {}
    for key, fn in (("legs", build_legs), ("torso", build_torso), ("arms", build_arms),
                    ("belt", build_belt), ("vest", build_vest), ("back", build_back_gear),
                    ("head", build_head), ("scarf", build_scarf)):
        v0 = len(mb.verts)
        fn(mb, style, P, b)
        mb.sections[key] = (v0, len(mb.verts))
    return mb


def build_all_agents():
    return [(s["name"], build_agent(s)) for s in AGENTS]
