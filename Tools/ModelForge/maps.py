#!/usr/bin/env python3
"""
IronFront ModelForge - 10 original arena maps + main-menu diorama stage (pure Python, stdlib only).

Each map is authored as a 15x13 tile layout (4 m tiles -> 60 x 52 m playable
footprint plus boundary walls).  Tile symbols:
  C CT spawn   T T spawn   A/B bomb site cells   . open floor
  # solid wall   = theme-specific piece of cover   c crate   v barrel/cylinder
  l low barrier   p pillar

The generator builds one preview mesh (OBJ/MTL) and one runtime JSON per map:
  Assets/_Project/Resources/Maps/<Id>.json       (loaded by MapRuntimeBuilder.cs)
  Assets/_Project/Resources/Maps/MenuDiorama.json (main-menu 3D stage backdrop, not in manifest)
  Assets/_Project/Models/Generated/Maps/<Id>/<Id>.obj|.mtl
  Assets/_Project/Models/Generated/Maps/maps_manifest.json
  Docs/Previews/Maps/<Id>.png, contact_maps.png and map_plans_topdown.png (top-down QA plan sheet)

Run:  python3 Tools/ModelForge/maps.py [--no-previews]
      python3 Tools/ModelForge/maps.py --check     (validate existing maps only)
"""
import json
import math
import os
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))

import mesh
import menu_diorama

TILE = 4.0
COLS = 15
ROWS = 13
RUNTIME_DIR = os.path.join(ROOT, "Assets", "_Project", "Resources", "Maps")
MODELS_DIR = os.path.join(ROOT, "Assets", "_Project", "Models", "Generated", "Maps")
PREV_DIR = os.path.join(ROOT, "Docs", "Previews", "Maps")
MANIFEST = os.path.join(MODELS_DIR, "maps_manifest.json")
WALKABLE = set(".CTAB")
SOLID = set("#=")

# ---------------------------------------------------------------------------
# Layouts (top row = CT side / north / +Z, bottom row = T side / south / -Z)
# ---------------------------------------------------------------------------
LAYOUTS = {
    "Sandstone": """CC.##.....##.CC
C..#...c...#..C
C..##..=..##..C
#..#.......#..#
#..l.c...c.l..#
##.#..###..#.##
...#.......#...
BBc#..p.p..#cAA
BB.#...=...#.AA
BB...........AA
#..#..l.l..#..#
#.c.#.....#.c.#
TT..##...##..TT""",
    "Mirage": """#CC#.......#CC#
#...#..c..#...#
#..##..=..##.AA
#..#.......#.AA
.....c...c...AA
##....###....##
...#.......#...
BB..#..=..#..c.
BB.......c.....
BB.#..p.p..#..#
#..#..l.l..#..#
#.c.#.....#.c.#
TT..##...##..TT""",
    "DustTown": """CC..#.....#..CC
CC.##.c.c.##.CC
C..#.........#.
##...#####...##
#..#.#...#.#..#
#.c#...p...#c.#
#....#...#....#
BB.#...#...#.AA
BBc#.l...l.#cAA
BB....#.#....AA
#..##.....##..#
#c.......c...c#
TT..#.....#..TT""",
    "Terminal": """CC.###...###.CC
C..#...c...#..C
C.c..#...#..c.C
#...##.l.##...#
##..#.....#..##
...##.vv.##....
.c.#.......#.c.
BB...#...#...AA
BB.v.#.c.#.v.AA
BB...#...#...AA
#..l...#...l..#
#.c..v.#.v..c.#
TT..#.....#..TT""",
    "Factory": """CC..##...##..CC
C..c#..p..#c..C
C.###.....##.#C
#.#..c.c...#.#.
#...##...#...##
##..#..l..#..##
...c..###..c...
BB...#...#...AA
BBc.v.#p#.v.cAA
BB.....p.....AA
#.##..c.c..##.#
#....#...#....#
TT..##...##..TT""",
    "Downtown": """CC.##.....##.CC
C..#..c.c..#..C
C..##.###.##..C
#.............#
###.c#####.c###
......l........
#c#####.#####c#
BB...........AA
BB.c..##.##.cAA
BB....#p#....AA
#.##......##.##
#...c...c.....#
TT..#.....#..TT""",
    "Snowbase": """CC.###...###.CC
C..#...p...#..C
C.c..l...l....C
#...##...#...##
##..#..=..#..##
...c.......c...
==...#.c.#...==
BB.v.....v...AA
BB..=.p.=....AA
BBc.......c..AA
#..#..l.l..#..#
#.c..#...#.c..#
TT..##...##..TT""",
    "Port": """CC.#...#...#.CC
C..#.v.#.v.#..C
C..c.......c..C
##.##.===.##.##
...............
v..c.==.==.c..v
...............
BB.==.#.#.==.AA
BB....#.#....AA
BBc.v.......cAA
##...==.==...##
#..c.......c..#
TT.#...#...#.TT""",
    "Mansion": """CC.####.####.CC
C..#.......#..C
C.=..p...p..=.C
#..=.=.l.=.=..#
#...=.....=...#
##....c.c....##
...=..#.#..=...
BB.=.#.p.#.=.AA
BB...........AA
BBc.==.l.==.cAA
#.............#
#.c.=..c..=.c.#
TT..##...##..TT""",
    "Metro": """CC.##..p..##.CC
C..#.......#..C
C.c..p.c.p..c.C
#...#.....#...#
##..#.p.p.#..##
...............
.c..#.p.p.#..c.
BB.v.........AA
BB...=.p.=...AA
BBc..#...#..cAA
#.....l.l.....#
#.c..p...p.c..#
TT.##.....##.TT""",
}

# ---------------------------------------------------------------------------
# Map definitions (original themes / palettes / lighting / layouts)
# ---------------------------------------------------------------------------
MAP_DEFS = [
    dict(
        id="Sandstone", display="Sandstone", ambience="amb_desert_wind", special="sandwall",
        description="Sun-baked sandstone town: twin attack lanes around a market courtyard, arched adobe passages, balcony sightlines and two walled bomb sites.",
        layout=LAYOUTS["Sandstone"], wall_height=3.3, perimeter_height=4.2,
        floor_surface="Sand", wall_surface="Concrete", cover_surface="Wood", special_surface="Concrete",
        palette=dict(floor=0xc9a06e, floor_alt=0xb98b59, floor_line=0x8a6238, wall=0xd2a86e, trim=0x9c7447,
                     perimeter=0xbd9160, crate=0x8a6436, crate_trim=0x5d4326, barrel=0x6f7f5a, barrier=0xa98155,
                     pillar=0xd9b179, accent=0xe0a94a, metal=0x8a857c, glass=0x5d8a8a, special=0xc79a62,
                     special_trim=0xe3bf86, special_top=0x6f8c52, roof=0x7f5a3a),
        env=dict(fogColor=[0.82, 0.68, 0.48], fogDensity=0.008, ambientColor=[0.56, 0.47, 0.36],
                 sunColor=[1.0, 0.89, 0.70], sunEuler=[48.0, -30.0, 0.0], sunIntensity=1.30),
        preview=dict(yaw=32.0, pitch=48.0, fovY=28.0, bgTint=[38, 28, 18], bgGlow=[122, 88, 48],
                     key=[1.0, 0.92, 0.78], fill=[0.78, 0.68, 0.56], rim=[1.0, 0.80, 0.52]),
    ),
    dict(
        id="Mirage", display="Mirage", ambience="amb_city_air", special="fountain",
        description="Dense Middle-Eastern city blocks around a central fountain plaza: arched alleys, courtyard bomb sites, stacked balconies and flanking lanes on multiple levels.",
        layout=LAYOUTS["Mirage"], wall_height=3.6, perimeter_height=4.4,
        floor_surface="Concrete", wall_surface="Concrete", cover_surface="Wood", special_surface="Concrete",
        palette=dict(floor=0xb99e7c, floor_alt=0xa98c6a, floor_line=0x7c6248, wall=0xd0b287, trim=0x8e6f52,
                     perimeter=0xc0a077, crate=0x7a5d3c, crate_trim=0x4a3624, barrel=0x4d7f86, barrier=0x9f7c57,
                     pillar=0xdcc196, accent=0x2fa6a0, metal=0x8f8d86, glass=0x3f7f8f, special=0xbf9a6b,
                     special_trim=0xe6cba0, special_top=0x4d8a7a, roof=0x6e5848),
        env=dict(fogColor=[0.78, 0.70, 0.58], fogDensity=0.007, ambientColor=[0.52, 0.47, 0.40],
                 sunColor=[1.0, 0.92, 0.78], sunEuler=[54.0, 26.0, 0.0], sunIntensity=1.25),
        preview=dict(yaw=-30.0, pitch=48.0, fovY=28.0, bgTint=[20, 24, 30], bgGlow=[66, 86, 86],
                     key=[1.0, 0.94, 0.82], fill=[0.64, 0.76, 0.80], rim=[0.60, 0.90, 0.86]),
    ),
    dict(
        id="DustTown", display="Dust Town", ambience="amb_desert_wind", special="adobe",
        description="Sun-baked desert town: narrow adobe lanes, a central market well and two walled bomb courtyards.",
        layout=LAYOUTS["DustTown"], wall_height=3.1, perimeter_height=3.8,
        floor_surface="Sand", wall_surface="Concrete", cover_surface="Wood", special_surface="Concrete",
        palette=dict(floor=0xb08a5c, floor_alt=0xc39a6a, floor_line=0x7c5f3d, wall=0xc49a68, trim=0x8e6a45,
                     perimeter=0xb38a5c, crate=0x8a6436, crate_trim=0x5d4326, barrel=0x6e7a4a, barrier=0x9a7a52,
                     pillar=0xbb9565, accent=0xd8b24a, metal=0x7c817f, glass=0x587b7e, special=0xa98359,
                     special_trim=0xd6b077, special_top=0x6c8046, roof=0x7b5c3a),
        env=dict(fogColor=[0.86, 0.72, 0.52], fogDensity=0.010, ambientColor=[0.60, 0.51, 0.41],
                 sunColor=[1.0, 0.89, 0.72], sunEuler=[52.0, -32.0, 0.0], sunIntensity=1.25),
        preview=dict(yaw=34.0, pitch=49.0, fovY=28.0, bgTint=[35, 27, 19], bgGlow=[108, 78, 45],
                     key=[1.0, 0.92, 0.80], fill=[0.75, 0.68, 0.62], rim=[1.0, 0.78, 0.54]),
    ),
    dict(
        id="Terminal", display="Terminal", ambience="amb_terminal_hall", special="planter",
        description="Airport cargo terminal: check-in concourse, glass service corridors, luggage crates and a control tower.",
        layout=LAYOUTS["Terminal"], wall_height=3.4, perimeter_height=4.0,
        floor_surface="Concrete", wall_surface="Metal", cover_surface="Metal", special_surface="Concrete",
        palette=dict(floor=0x8b9aa4, floor_alt=0x9dabb4, floor_line=0xd8c05a, wall=0x5c7385, trim=0x324552,
                     perimeter=0x8295a2, crate=0x5f6e79, crate_trim=0x303d47, barrel=0x8c5e3c, barrier=0x6d818e,
                     pillar=0x9aa8b1, accent=0x2db7d1, metal=0xa4b0b8, glass=0x3c7d99, special=0x77858f,
                     special_trim=0x4e5c66, special_top=0x4e7a52, roof=0x3f5362),
        env=dict(fogColor=[0.62, 0.72, 0.80], fogDensity=0.008, ambientColor=[0.44, 0.50, 0.56],
                 sunColor=[0.92, 0.96, 1.0], sunEuler=[56.0, 24.0, 0.0], sunIntensity=1.15),
        preview=dict(yaw=-32.0, pitch=49.0, fovY=28.0, bgTint=[16, 24, 32], bgGlow=[42, 68, 88],
                     key=[0.92, 0.97, 1.0], fill=[0.62, 0.74, 0.86], rim=[0.56, 0.84, 1.0]),
    ),
    dict(
        id="Factory", display="Factory", ambience="amb_factory_hum", special="machine",
        description="Industrial plant: boiler rooms, machine halls, pipes and a central loading bay between twin smokestacks.",
        layout=LAYOUTS["Factory"], wall_height=3.6, perimeter_height=4.2,
        floor_surface="Concrete", wall_surface="Concrete", cover_surface="Metal", special_surface="Metal",
        palette=dict(floor=0x696762, floor_alt=0x7b7871, floor_line=0xd99a35, wall=0x7b5d47, trim=0x3e3129,
                     perimeter=0x5e574e, crate=0x8f6b3b, crate_trim=0x46331e, barrel=0x3f7a76, barrier=0xc07a2c,
                     pillar=0x8b7c6a, accent=0xe5892f, metal=0x9aa1a5, glass=0x5c7a80, special=0x576a74,
                     special_trim=0x2f3a41, special_top=0xd68a2e, roof=0x413a34),
        env=dict(fogColor=[0.62, 0.53, 0.44], fogDensity=0.011, ambientColor=[0.44, 0.41, 0.38],
                 sunColor=[1.0, 0.86, 0.68], sunEuler=[47.0, -40.0, 0.0], sunIntensity=1.10),
        preview=dict(yaw=36.0, pitch=48.0, fovY=28.0, bgTint=[26, 21, 17], bgGlow=[86, 58, 36],
                     key=[1.0, 0.90, 0.76], fill=[0.72, 0.62, 0.54], rim=[1.0, 0.68, 0.40]),
    ),
    dict(
        id="Downtown", display="Downtown", ambience="amb_city_air", special="planter",
        description="Modern city block at dusk: asphalt lanes and crosswalks, shopfronts, plaza planters and rooftop skylines.",
        layout=LAYOUTS["Downtown"], wall_height=3.8, perimeter_height=4.4,
        floor_surface="Concrete", wall_surface="Concrete", cover_surface="Concrete", special_surface="Concrete",
        palette=dict(floor=0x3b3f4b, floor_alt=0x474c59, floor_line=0xd9c05a, wall=0x54617b, trim=0x2d3548,
                     perimeter=0x434c60, crate=0x7f6c58, crate_trim=0x3e342c, barrel=0x4d6d8d, barrier=0x9a9da6,
                     pillar=0x6e7c96, accent=0xf08a3c, metal=0xa8b1bd, glass=0x3d5f8f, special=0x6b6f7b,
                     special_trim=0x393c45, special_top=0x4d7a57, roof=0x353d51),
        env=dict(fogColor=[0.42, 0.48, 0.64], fogDensity=0.007, ambientColor=[0.38, 0.42, 0.56],
                 sunColor=[1.0, 0.80, 0.66], sunEuler=[34.0, 28.0, 0.0], sunIntensity=1.0),
        preview=dict(yaw=-35.0, pitch=49.0, fovY=28.0, bgTint=[14, 17, 32], bgGlow=[56, 52, 104],
                     key=[1.0, 0.86, 0.76], fill=[0.58, 0.64, 0.88], rim=[0.72, 0.68, 1.0]),
    ),
    dict(
        id="Snowbase", display="Snowbase", ambience="amb_snow_wind", special="snow",
        description="Snowbound military outpost: snow-packed lanes, steel-clad barracks, snow barriers and four corner watchtowers.",
        layout=LAYOUTS["Snowbase"], wall_height=3.2, perimeter_height=3.9,
        floor_surface="Snow", wall_surface="Metal", cover_surface="Wood", special_surface="Snow",
        palette=dict(floor=0xd3dee6, floor_alt=0xbfcfdb, floor_line=0x6b879e, wall=0x6f889d, trim=0x314454,
                     perimeter=0x98abb9, crate=0x8a7a62, crate_trim=0x4a4035, barrel=0xb54b3c, barrier=0x8ca2b5,
                     pillar=0x9cb0c0, accent=0x4dc3e6, metal=0xa6b3bd, glass=0x3e6e8a, special=0xe8eff4,
                     special_trim=0x9db4c6, special_top=0xd6e4ee, roof=0x3d4f5e),
        env=dict(fogColor=[0.76, 0.83, 0.89], fogDensity=0.011, ambientColor=[0.56, 0.64, 0.72],
                 sunColor=[0.88, 0.94, 1.0], sunEuler=[44.0, -26.0, 0.0], sunIntensity=1.15),
        preview=dict(yaw=33.0, pitch=49.0, fovY=28.0, bgTint=[18, 26, 37], bgGlow=[62, 90, 116],
                     key=[0.92, 0.97, 1.0], fill=[0.70, 0.80, 0.92], rim=[0.72, 0.88, 1.0]),
    ),
    dict(
        id="Port", display="Port", ambience="amb_port_waves", special="container",
        description="Sea port container yard: stacked shipping containers, gantry cranes, cargo lanes and two blast-walled quays.",
        layout=LAYOUTS["Port"], wall_height=3.3, perimeter_height=3.8,
        floor_surface="Concrete", wall_surface="Concrete", cover_surface="Metal", special_surface="Metal",
        palette=dict(floor=0x7c8585, floor_alt=0x8a9392, floor_line=0xd9b14a, wall=0x607178, trim=0x2f3c41,
                     perimeter=0x7a8382, crate=0x8e7a55, crate_trim=0x473b28, barrel=0x4d7a6a, barrier=0xd08a3c,
                     pillar=0x8c9696, accent=0x2fa9a0, metal=0x98a4a8, glass=0x4a8494, special=0xb6553a,
                     special_trim=0x7c3727, special_top=0x2f7f88, roof=0x3e4a50),
        env=dict(fogColor=[0.60, 0.72, 0.74], fogDensity=0.009, ambientColor=[0.42, 0.52, 0.54],
                 sunColor=[1.0, 0.94, 0.82], sunEuler=[50.0, 38.0, 0.0], sunIntensity=1.20),
        preview=dict(yaw=-34.0, pitch=49.0, fovY=28.0, bgTint=[15, 25, 31], bgGlow=[42, 78, 84],
                     key=[1.0, 0.95, 0.85], fill=[0.62, 0.78, 0.82], rim=[0.52, 0.86, 0.88]),
    ),
    dict(
        id="Mansion", display="Mansion", ambience="amb_mansion_garden", special="hedge",
        description="Walled garden estate: clipped hedge maze, stone colonnades, fountains and two gravel bomb courts.",
        layout=LAYOUTS["Mansion"], wall_height=3.0, perimeter_height=3.8,
        floor_surface="Concrete", wall_surface="Concrete", cover_surface="Wood", special_surface="Wood",
        palette=dict(floor=0xb9ad92, floor_alt=0xa89b7e, floor_line=0x7d6c50, wall=0xc8b99c, trim=0x7d6d55,
                     perimeter=0xa69679, crate=0x7a5d3c, crate_trim=0x47341f, barrel=0x8d7a60, barrier=0xcfc3aa,
                     pillar=0xd2c6ad, accent=0xd6a84a, metal=0x9ba0a1, glass=0x567d85, special=0x4d7a48,
                     special_trim=0x365a34, special_top=0x6d9f5f, roof=0x9b5b43),
        env=dict(fogColor=[0.78, 0.74, 0.62], fogDensity=0.008, ambientColor=[0.53, 0.54, 0.45],
                 sunColor=[1.0, 0.90, 0.72], sunEuler=[50.0, -22.0, 0.0], sunIntensity=1.20),
        preview=dict(yaw=33.0, pitch=49.0, fovY=28.0, bgTint=[24, 27, 19], bgGlow=[74, 82, 48],
                     key=[1.0, 0.94, 0.80], fill=[0.70, 0.78, 0.62], rim=[1.0, 0.84, 0.58]),
    ),
    dict(
        id="Metro", display="Metro", ambience="amb_metro_rumble", special="lowwall",
        description="Underground metro station: tiled platform spine, steel pillars, overhead lamp beams and two service alcoves.",
        layout=LAYOUTS["Metro"], wall_height=3.5, perimeter_height=4.2,
        floor_surface="Concrete", wall_surface="Concrete", cover_surface="Metal", special_surface="Concrete",
        palette=dict(floor=0x5f6470, floor_alt=0x707582, floor_line=0xe2ba3f, wall=0x4d566b, trim=0x262c3a,
                     perimeter=0x3f4759, crate=0x6f6657, crate_trim=0x38332b, barrel=0x4a6d76, barrier=0xc9a43a,
                     pillar=0x77819a, accent=0xe9c04a, metal=0xa2abb8, glass=0x4d88a8, special=0x6f7685,
                     special_trim=0xc9a43a, special_top=0x8e96a5, roof=0x2d3342),
        env=dict(fogColor=[0.32, 0.35, 0.43], fogDensity=0.015, ambientColor=[0.25, 0.28, 0.36],
                 sunColor=[0.72, 0.82, 1.0], sunEuler=[62.0, 15.0, 0.0], sunIntensity=0.78),
        preview=dict(yaw=-34.0, pitch=50.0, fovY=28.0, bgTint=[11, 13, 20], bgGlow=[42, 48, 74],
                     key=[0.84, 0.90, 1.0], fill=[0.60, 0.68, 0.90], rim=[0.94, 0.80, 0.46]),
    ),
]

# key -> (metallic, roughness, surface or None to use map defaults)
MAT_ATTR = {
    "floor": (0.0, 0.88, None), "floor_alt": (0.0, 0.86, None), "floor_line": (0.0, 0.74, None),
    "wall": (0.05, 0.84, None), "trim": (0.15, 0.62, None), "perimeter": (0.03, 0.86, None),
    "crate": (0.0, 0.82, None), "crate_trim": (0.18, 0.62, None), "barrel": (0.35, 0.52, "Metal"),
    "barrier": (0.05, 0.74, None), "pillar": (0.04, 0.80, None), "accent": (0.10, 0.58, None),
    "metal": (0.82, 0.34, "Metal"), "glass": (0.40, 0.14, "Glass"), "special": (0.05, 0.82, None),
    "special_trim": (0.15, 0.68, None), "special_top": (0.0, 0.86, None), "roof": (0.05, 0.76, None),
}


def hex_rgb(h):
    return [round(((h >> 16) & 255) / 255.0, 4), round(((h >> 8) & 255) / 255.0, 4), round((h & 255) / 255.0, 4)]


def tile_x(c):
    return (c - (COLS - 1) * 0.5) * TILE


def tile_z(r):
    return ((ROWS - 1) * 0.5 - r) * TILE


# ---------------------------------------------------------------------------
# Context helpers
# ---------------------------------------------------------------------------
class MapCtx:
    def __init__(self, defn):
        self.defn = defn
        self.id = defn["id"]
        self.W = COLS * TILE
        self.D = ROWS * TILE
        self.mb = mesh.MeshBuilder("Map_" + self.id)
        self.materials = {}
        self.mat_keys = {}
        self.boxes = []
        self.cylinders = []
        self.lights = []
        self.spawns = []
        self.sites = []
        self.names = {}
        self._build_materials()

    def _build_materials(self):
        d = self.defn
        ws = d["wall_surface"]
        for key, hexcol in d["palette"].items():
            metallic, rough, surf = MAT_ATTR[key]
            if surf is None:
                if key.startswith("floor"):
                    surf = d["floor_surface"]
                elif key in ("wall", "trim", "perimeter", "pillar", "roof"):
                    surf = ws
                elif key in ("crate", "crate_trim"):
                    surf = d["cover_surface"]
                elif key.startswith("special") and key != "special_top":
                    surf = d["special_surface"]
                elif key == "special_top":
                    surf = "Wood" if d["special"] in ("hedge", "planter") else d["cover_surface"]
                elif key == "accent" and self.id in ("Metro", "Terminal"):
                    surf = "Metal"
                else:
                    surf = d["floor_surface"]
            name = "MP_%s_%s" % (self.id, key)
            mesh.register_mat(name, hexcol, metallic, rough)
            self.mat_keys[key] = name
            c = mesh.MATERIALS[name]["color"]
            self.materials[name] = dict(name=name, color=c, metallic=metallic, roughness=rough, surface=surf)

    def m(self, key):
        return self.mat_keys[key]

    def mat_surface(self, key):
        return self.materials[self.mat_keys[key]]["surface"]

    def add_box(self, name, center, size, mat_key, collider=True, visual=True):
        m = self.m(mat_key) if mat_key in self.mat_keys else mat_key
        surf = self.materials[m]["surface"]
        self.boxes.append(dict(name=name, center=[round(float(v), 4) for v in center],
                               size=[round(float(v), 4) for v in size], material=m,
                               collider=bool(collider), surface=surf))
        if visual:
            self.mb.box(center, size, m)
        self.names[name] = self.names.get(name, 0) + 1

    def add_cyl(self, name, x, z, radius, height, mat_key, segments=12, collider=True, base_y=0.0, visual=True):
        m = self.m(mat_key) if mat_key in self.mat_keys else mat_key
        surf = self.materials[m]["surface"]
        cy = base_y + height * 0.5
        self.cylinders.append(dict(name=name, center=[round(x, 4), round(cy, 4), round(z, 4)],
                                   radius=round(radius, 4), height=round(height, 4), segments=int(segments),
                                   material=m, collider=bool(collider), surface=surf))
        if visual:
            self.mb.tube((x, base_y, z), (x, base_y + height, z), radius, radius, m, n=segments)

    def add_light(self, name, pos, color, rng=12.0, intensity=1.4):
        self.lights.append(dict(name=name, pos=[round(float(v), 3) for v in pos],
                                color=[round(float(v), 3) for v in color], range=float(rng), intensity=float(intensity)))


# ---------------------------------------------------------------------------
# Core geometry
# ---------------------------------------------------------------------------
def _floor_rect(ctx, name, x0, z0, x1, z1, mat_key, y=0.008, thick=0.02, collider=False):
    c = ((x0 + x1) * 0.5, y, (z0 + z1) * 0.5)
    s = (abs(x1 - x0), thick, abs(z1 - z0))
    ctx.add_box(name, c, s, mat_key, collider=collider, visual=True)


def _add_ground(ctx, floor_details):
    W, D = ctx.W, ctx.D
    # visual ground slab (not part of boxes list; runtime creates a dedicated ground collider)
    ctx.mb.box((0, -0.25, 0), (W, 0.5, D), ctx.m("floor"))
    floor_details(ctx)


def _add_floor_details(ctx):
    i = ctx.id
    W, D = ctx.W, ctx.D
    half_w, half_d = W * 0.5, D * 0.5
    if i == "Sandstone":
        _floor_rect(ctx, "Floor_MarketLane", -2.6, -half_d + 1.5, 2.6, half_d - 1.5, "floor_alt")
        for k, x in enumerate((-1.9, 1.9)):
            _floor_rect(ctx, "Floor_LaneEdge_%d" % k, x - 0.14, -half_d + 2.0, x + 0.14, half_d - 2.0, "floor_line")
        for k, z in enumerate((-16.0, -4.0, 4.0, 16.0)):
            _floor_rect(ctx, "Floor_CrossStreet_%d" % k, -half_w + 3.0, z - 0.9, half_w - 3.0, z + 0.9, "floor_alt")
        _floor_rect(ctx, "Floor_CourtInlayOuter", -2.2, -1.8, 2.2, 1.8, "floor_line")
        _floor_rect(ctx, "Floor_CourtInlayInner", -1.6, -1.2, 1.6, 1.2, "floor_alt")
        for k in range(6):
            _floor_rect(ctx, "Floor_TileBand_%d" % k, -7.0 + k * 2.8, -half_d + 2.5, -6.85 + k * 2.8, half_d - 2.5, "floor_line")
    elif i == "Mirage":
        _floor_rect(ctx, "Floor_Plaza", -8.0, -8.0, 8.0, 8.0, "floor_alt")
        _floor_rect(ctx, "Floor_PlazaBorderN", -8.2, 7.8, 8.2, 8.2, "floor_line")
        _floor_rect(ctx, "Floor_PlazaBorderS", -8.2, -8.2, 8.2, -7.8, "floor_line")
        _floor_rect(ctx, "Floor_PlazaBorderW", -8.2, -8.2, -7.8, 8.2, "floor_line")
        _floor_rect(ctx, "Floor_PlazaBorderE", 7.8, -8.2, 8.2, 8.2, "floor_line")
        _floor_rect(ctx, "Floor_PlazaCrossNS", -2.8, -half_d + 1.5, 2.8, half_d - 1.5, "floor_alt")
        _floor_rect(ctx, "Floor_PlazaCrossEW", -half_w + 1.5, -2.8, half_w - 1.5, 2.8, "floor_alt")
        for k, z in enumerate((-18.0, -10.0, 10.0, 18.0)):
            _floor_rect(ctx, "Floor_AlleyBand_%d" % k, -half_w + 2.5, z - 0.16, half_w - 2.5, z + 0.16, "floor_line")
        _floor_rect(ctx, "Floor_FountainRing", -2.4, -2.4, 2.4, 2.4, "floor_line")
    elif i == "DustTown":
        _floor_rect(ctx, "Floor_MarketLane", -2.2, -half_d + 2.0, 2.2, half_d - 2.0, "floor_alt")
        for k, x in enumerate((-1.2, 0.0, 1.2)):
            _floor_rect(ctx, "Floor_MarketPlank_%d" % k, x - 0.12, -16.0, x + 0.12, 16.0, "floor_line")
        for k, z in enumerate((-14.0, -4.0, 6.0, 16.0)):
            _floor_rect(ctx, "Floor_MarketCross_%d" % k, -half_w + 3.0, z - 0.5, half_w - 3.0, z + 0.5, "floor_alt")
    elif i == "Terminal":
        _floor_rect(ctx, "Floor_Concourse", -6.0, -half_d + 1.0, 6.0, half_d - 1.0, "floor_alt")
        for k, x in enumerate((-9.4, 0.0, 9.4)):
            _floor_rect(ctx, "Floor_GuideLine_%d" % k, x - 0.16, -half_d + 4.0, x + 0.16, half_d - 4.0, "floor_line")
        for k, z in enumerate((-19.0, 19.0)):
            for j in range(5):
                _floor_rect(ctx, "Floor_Crosswalk_%d_%d" % (k, j), -7.0 + j * 3.0, z - 1.4, -5.8 + j * 3.0, z + 1.4, "floor_line")
    elif i == "Factory":
        _floor_rect(ctx, "Floor_LoadingLane", -3.4, -half_d + 1.5, 3.4, half_d - 1.5, "floor_alt")
        _floor_rect(ctx, "Floor_HazardL", -3.1, -half_d + 1.5, -2.8, half_d - 1.5, "floor_line")
        _floor_rect(ctx, "Floor_HazardR", 2.8, -half_d + 1.5, 3.1, half_d - 1.5, "floor_line")
        for k, z in enumerate((-16.0, -8.0, 0.0, 8.0, 16.0)):
            _floor_rect(ctx, "Floor_BayMark_%d" % k, -half_w + 2.0, z - 0.14, half_w - 2.0, z + 0.14, "floor_line")
    elif i == "Downtown":
        _floor_rect(ctx, "Floor_AsphaltSpine", -3.2, -half_d + 1.0, 3.2, half_d - 1.0, "floor_alt")
        for k in range(-6, 7):
            z = k * 4.0
            _floor_rect(ctx, "Floor_CenterDash_%d" % (k + 6), -0.14, z - 1.2, 0.14, z + 1.2, "floor_line")
        for k, z in enumerate((-19.5, 19.5)):
            for j in range(6):
                _floor_rect(ctx, "Floor_Zebra_%d_%d" % (k, j), -4.8 + j * 1.6, z - 1.7, -3.8 + j * 1.6, z + 1.7, "floor_line")
    elif i == "Snowbase":
        _floor_rect(ctx, "Floor_TrackedLane", -2.8, -half_d + 1.5, 2.8, half_d - 1.5, "floor_alt")
        for k, x in enumerate((-8.0, 8.0)):
            _floor_rect(ctx, "Floor_RunwayLine_%d" % k, x - 0.18, -half_d + 4.0, x + 0.18, half_d - 4.0, "floor_line")
        for k, z in enumerate((-12.0, 12.0)):
            _floor_rect(ctx, "Floor_HelipadBar_%d" % k, -1.8, z - 0.25, 1.8, z + 0.25, "floor_line")
    elif i == "Port":
        _floor_rect(ctx, "Floor_CargoLane", -4.0, -half_d + 1.0, 4.0, half_d - 1.0, "floor_alt")
        for k, x in enumerate((-11.5, -4.4, 4.4, 11.5)):
            _floor_rect(ctx, "Floor_QuayLine_%d" % k, x - 0.16, -half_d + 2.5, x + 0.16, half_d - 2.5, "floor_line")
        for k, z in enumerate((-17.5, -6.0, 6.0, 17.5)):
            _floor_rect(ctx, "Floor_BayStripe_%d" % k, -half_w + 2.0, z - 0.22, half_w - 2.0, z + 0.22, "floor_alt")
    elif i == "Mansion":
        _floor_rect(ctx, "Floor_GrandWalkNS", -1.8, -half_d + 1.0, 1.8, half_d - 1.0, "floor_alt")
        _floor_rect(ctx, "Floor_GrandWalkEW", -half_w + 1.0, -1.6, half_w - 1.0, 1.6, "floor_alt")
        _floor_rect(ctx, "Floor_CourtBorderN", -8.0, 3.0, 8.0, 3.35, "floor_line")
        _floor_rect(ctx, "Floor_CourtBorderS", -8.0, -3.35, 8.0, -3.0, "floor_line")
        _floor_rect(ctx, "Floor_CourtCenter", -4.0, -4.0, 4.0, 4.0, "floor_line")
    elif i == "Metro":
        _floor_rect(ctx, "Floor_PlatformSpine", -5.5, -half_d + 0.8, 5.5, half_d - 0.8, "floor_alt")
        for k, x in enumerate((-6.4, 6.4)):
            _floor_rect(ctx, "Floor_TactileStrip_%d" % k, x - 0.28, -half_d + 2.5, x + 0.28, half_d - 2.5, "floor_line")
        for k, z in enumerate((-16.0, -8.0, 0.0, 8.0, 16.0)):
            _floor_rect(ctx, "Floor_TileBand_%d" % k, -half_w + 1.5, z - 0.18, half_w - 1.5, z + 0.18, "floor_line")


def _add_walls_and_covers(ctx):
    d = ctx.defn
    rows = d["layout"].split("\n")
    wh = d["wall_height"]
    special = d["special"]
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, z = tile_x(c), tile_z(r)
            if ch == "#":
                ctx.add_box("Wall_%d_%d" % (r, c), (x, wh * 0.5, z), (TILE - 0.06, wh, TILE - 0.06), "wall", True)
                ctx.add_box("WallCap_%d_%d" % (r, c), (x, wh + 0.075, z), (TILE - 0.02, 0.15, TILE - 0.02), "trim", False)
                ctx.add_box("WallBase_%d_%d" % (r, c), (x, 0.16, z), (TILE + 0.04, 0.32, TILE + 0.04), "trim", False)
            elif ch == "c":
                ctx.add_box("Crate_%d_%d" % (r, c), (x, 0.75, z), (1.55, 1.50, 1.55), "crate", True)
                ctx.add_box("CrateBand_%d_%d" % (r, c), (x, 1.06, z), (1.61, 0.16, 1.61), "crate_trim", False)
                ctx.add_box("CrateLid_%d_%d" % (r, c), (x, 1.53, z), (1.64, 0.12, 1.64), "crate_trim", False)
            elif ch == "v":
                ctx.add_cyl("Barrel_%d_%d" % (r, c), x, z, 0.56, 1.32, "barrel", segments=12, collider=True)
                for bi, by in enumerate((0.20, 1.02)):
                    ctx.add_cyl("BarrelRing_%d_%d_%d" % (r, c, bi), x, z, 0.61, 0.11, "metal", segments=12,
                                collider=False, base_y=by)
            elif ch == "l":
                ctx.add_box("Barrier_%d_%d" % (r, c), (x, 0.53, z), (2.9, 1.06, 0.72), "barrier", True)
                ctx.add_box("BarrierCap_%d_%d" % (r, c), (x, 1.10, z), (3.02, 0.14, 0.82), "trim", False)
            elif ch == "p":
                ph = wh + 0.55
                ctx.add_box("Pillar_%d_%d" % (r, c), (x, ph * 0.5, z), (1.08, ph, 1.08), "pillar", True)
                ctx.add_box("PillarBase_%d_%d" % (r, c), (x, 0.20, z), (1.34, 0.40, 1.34), "trim", False)
                ctx.add_box("PillarCap_%d_%d" % (r, c), (x, ph + 0.14, z), (1.40, 0.28, 1.40), "trim", False)
            elif ch == "=":
                _add_special_cover(ctx, r, c, x, z, special)
    _add_perimeter(ctx)


def _add_special_cover(ctx, r, c, x, z, kind):
    tag = "%d_%d" % (r, c)
    if kind == "container":
        ctx.add_box("Container_" + tag, (x, 1.20, z), (3.45, 2.36, 2.48), "special", True)
        ctx.add_box("ContainerTop_" + tag, (x, 2.43, z), (3.52, 0.12, 2.55), "special_trim", False)
        ctx.add_box("ContainerBand_" + tag, (x, 0.42, z), (3.48, 0.22, 2.52), "special_top", False)
        for sx in (-1, 1):
            for sz in (-1, 1):
                ctx.add_box("ContainerPost_%s_%d_%d" % (tag, sx, sz), (x + sx * 1.68, 1.20, z + sz * 1.21),
                            (0.14, 2.34, 0.14), "special_trim", False)
        for k, sx in enumerate((-1.05, -0.35, 0.35, 1.05)):
            for sz in (-1, 1):
                ctx.add_box("ContainerRib_%s_%d_%d" % (tag, k, sz), (x + sx, 1.20, z + sz * 1.26),
                            (0.16, 1.70, 0.05), "special_trim", False)
    elif kind == "hedge":
        ctx.add_box("Hedge_" + tag, (x, 0.82, z), (3.45, 1.64, 2.70), "special", True)
        ctx.add_box("HedgeTop_" + tag, (x, 1.72, z), (3.15, 0.24, 2.40), "special_top", False)
        ctx.add_box("HedgeCurb_" + tag, (x, 0.08, z), (3.55, 0.16, 2.80), "trim", False)
    elif kind == "snow":
        ctx.add_box("SnowBarrier_" + tag, (x, 0.60, z), (3.15, 1.20, 1.10), "special", True)
        ctx.add_box("SnowCap_" + tag, (x, 1.28, z), (3.28, 0.20, 1.24), "special_trim", False)
        ctx.add_box("SnowSkirt_" + tag, (x, 0.07, z), (3.30, 0.14, 1.38), "special_top", False)
    elif kind == "planter":
        ctx.add_box("PlanterBase_" + tag, (x, 0.44, z), (3.15, 0.88, 1.25), "special", True)
        ctx.add_box("PlanterRim_" + tag, (x, 0.91, z), (3.25, 0.14, 1.35), "special_trim", False)
        ctx.add_box("PlanterShrub_" + tag, (x, 1.30, z), (2.85, 0.78, 1.00), "special_top", False)
        ctx.add_box("PlanterShrubTop_" + tag, (x, 1.74, z), (2.35, 0.16, 0.74), "special", False)
    elif kind == "machine":
        ctx.add_box("Machine_" + tag, (x, 0.95, z), (2.65, 1.90, 1.38), "special", True)
        ctx.add_box("MachineTop_" + tag, (x, 1.96, z), (2.82, 0.16, 1.52), "special_trim", False)
        ctx.add_box("MachinePanel_" + tag, (x, 1.10, z + 0.70), (1.15, 0.64, 0.06), "special_top", False)
        for sx in (-1, 1):
            ctx.add_box("MachineFoot_%s_%d" % (tag, sx), (x + sx * 1.20, 0.10, z), (0.28, 0.20, 1.46), "special_trim", False)
        ctx.add_cyl("MachineStack_" + tag, x - 0.78, z - 0.15, 0.16, 0.70, "special_top", segments=10,
                    collider=False, base_y=2.02)
    elif kind == "sandwall":
        ctx.add_box("SandWall_" + tag, (x, 0.78, z), (3.20, 1.56, 1.00), "special", True)
        ctx.add_box("SandWallPlinth_" + tag, (x, 0.10, z), (3.34, 0.20, 1.14), "trim", False)
        ctx.add_box("SandWallCap_" + tag, (x, 1.64, z), (3.36, 0.18, 1.14), "special_trim", False)
        ctx.add_box("SandWallNiche_" + tag, (x, 0.92, z + 0.51), (1.35, 0.66, 0.06), "special_trim", False)
        ctx.add_box("SandWallNicheIn_" + tag, (x, 0.92, z + 0.545), (1.05, 0.44, 0.04), "roof", False)
    elif kind == "fountain":
        ctx.add_cyl("FountainBasin_" + tag, x, z, 1.55, 0.62, "special", segments=16, collider=True)
        ctx.add_cyl("FountainRim_" + tag, x, z, 1.68, 0.16, "special_trim", segments=16, collider=False, base_y=0.58)
        ctx.add_cyl("FountainColumn_" + tag, x, z, 0.34, 1.45, "special_trim", segments=12, collider=False, base_y=0.70)
        ctx.add_cyl("FountainBowl_" + tag, x, z, 0.95, 0.22, "special", segments=14, collider=False, base_y=1.98)
        ctx.add_cyl("FountainWater_" + tag, x, z, 0.78, 0.06, "accent", segments=14, collider=False, base_y=2.20)
        ctx.add_cyl("FountainSpout_" + tag, x, z, 0.12, 0.55, "special_trim", segments=8, collider=False, base_y=2.24)
    elif kind == "adobe":
        ctx.add_box("AdobeWall_" + tag, (x, 0.66, z), (3.20, 1.32, 1.08), "special", True)
        ctx.add_box("AdobeCap_" + tag, (x, 1.38, z), (3.32, 0.16, 1.20), "special_trim", False)
        ctx.add_box("AdobeNiche_" + tag, (x, 0.72, z + 0.56), (1.20, 0.44, 0.05), "special_trim", False)
    else:  # lowwall
        ctx.add_box("LowWall_" + tag, (x, 0.66, z), (3.18, 1.32, 1.04), "special", True)
        ctx.add_box("LowWallCap_" + tag, (x, 1.39, z), (3.30, 0.16, 1.16), "special_trim", False)
        ctx.add_box("LowWallStripe_" + tag, (x, 0.72, z + 0.54), (2.40, 0.12, 0.05), "special_top", False)


def _add_perimeter(ctx):
    W, D, ph = ctx.W, ctx.D, ctx.defn["perimeter_height"]
    t = 0.72
    # four boundary walls, slightly overlapping corners
    ctx.add_box("Perimeter_N", (0, ph * 0.5, D * 0.5 + t * 0.5), (W + t * 2, ph, t), "perimeter", True)
    ctx.add_box("Perimeter_S", (0, ph * 0.5, -D * 0.5 - t * 0.5), (W + t * 2, ph, t), "perimeter", True)
    ctx.add_box("Perimeter_E", (W * 0.5 + t * 0.5, ph * 0.5, 0), (t, ph, D), "perimeter", True)
    ctx.add_box("Perimeter_W", (-W * 0.5 - t * 0.5, ph * 0.5, 0), (t, ph, D), "perimeter", True)
    # trims
    ctx.add_box("PerimeterTrim_N", (0, ph + 0.08, D * 0.5 + t * 0.5), (W + t * 2 + 0.12, 0.16, t + 0.12), "trim", False)
    ctx.add_box("PerimeterTrim_S", (0, ph + 0.08, -D * 0.5 - t * 0.5), (W + t * 2 + 0.12, 0.16, t + 0.12), "trim", False)
    ctx.add_box("PerimeterTrim_E", (W * 0.5 + t * 0.5, ph + 0.08, 0), (t + 0.12, 0.16, D + 0.12), "trim", False)
    ctx.add_box("PerimeterTrim_W", (-W * 0.5 - t * 0.5, ph + 0.08, 0), (t + 0.12, 0.16, D + 0.12), "trim", False)
    # corner posts
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W * 0.5 + 0.42), sz * (D * 0.5 + 0.42)
            ctx.add_box("CornerPost_%d_%d" % (sx, sz), (x, (ph + 0.7) * 0.5, z), (1.25, ph + 0.7, 1.25), "pillar", False)
            ctx.add_box("CornerPostCap_%d_%d" % (sx, sz), (x, ph + 0.86, z), (1.45, 0.22, 1.45), "trim", False)


# ---------------------------------------------------------------------------
# Theme-specific outside/overhead decor (does not block any playable cell)
# ---------------------------------------------------------------------------
def _decor_dusttown(ctx):
    W, D = ctx.W, ctx.D
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W * 0.5 + 2.6), sz * (D * 0.5 + 2.2)
            ctx.add_box("AdobeTower_%d_%d" % (sx, sz), (x, 3.1, z), (3.2, 6.2, 3.2), "wall", False)
            ctx.add_box("AdobeTowerTrim_%d_%d" % (sx, sz), (x, 6.45, z), (3.7, 0.35, 3.7), "trim", False)
            ctx.add_box("AdobeTowerBeam_%d_%d" % (sx, sz), (x, 5.55, z), (3.85, 0.22, 3.85), "crate", False)
            ctx.add_box("AdobeTowerTop_%d_%d" % (sx, sz), (x, 7.0, z), (2.2, 0.7, 2.2), "wall", False)
            # stylised palms flanking each tower
            px = x - sx * 1.9
            pz = z + sz * 0.4
            ctx.add_cyl("PalmTrunk_%d_%d" % (sx, sz), px, pz, 0.20, 3.6, "crate", segments=8, collider=False)
            ctx.add_cyl("PalmCrown_%d_%d" % (sx, sz), px, pz, 1.15, 0.30, "special_top", segments=10, collider=False, base_y=3.6)
            ctx.add_cyl("PalmCrownHi_%d_%d" % (sx, sz), px, pz, 0.72, 0.22, "barrel", segments=10, collider=False, base_y=3.9)
    # market awnings over the E/W perimeter walls
    for sz in (-1, 1):
        z = sz * (D * 0.5 + 2.0)
        ctx.add_box("AwningFrame_%d" % sz, (0, 4.6, z), (6.4, 0.24, 1.8), "crate", False)
        ctx.add_box("AwningCloth_%d" % sz, (0, 4.78, z), (6.0, 0.08, 1.6), "accent", False)


def _decor_terminal(ctx):
    W, D = ctx.W, ctx.D
    # control tower NE
    x, z = W * 0.5 + 2.8, D * 0.5 + 1.8
    ctx.add_box("TowerBase", (x, 3.5, z), (4.2, 7.0, 4.2), "wall", False)
    ctx.add_box("TowerCabin", (x, 7.9, z), (5.2, 1.8, 5.2), "glass", False)
    ctx.add_box("TowerRoof", (x, 8.95, z), (5.8, 0.32, 5.8), "roof", False)
    ctx.add_cyl("TowerMast", x, z, 0.10, 3.2, "metal", segments=8, collider=False, base_y=9.1)
    ctx.add_cyl("TowerRadar", x, z, 1.05, 0.20, "accent", segments=14, collider=False, base_y=11.0)
    for k, sx in enumerate((-1, 1)):
        fx, fz = sx * (W * 0.5 - 3.0), -D * 0.5 - 2.4
        ctx.add_cyl("FuelTank_%d" % k, fx, fz, 1.35, 3.6, "wall", segments=16, collider=False)
        ctx.add_cyl("FuelTankBand_%d" % k, fx, fz, 1.42, 0.26, "accent", segments=16, collider=False, base_y=2.4)
        ctx.add_cyl("FuelTankTop_%d" % k, fx, fz, 0.9, 0.22, "metal", segments=16, collider=False, base_y=3.6)
    # jet-bridge / gate piers outside E/W
    for sx in (-1, 1):
        for sz in (-1, 1):
            px, pz = sx * (W * 0.5 + 1.5), sz * 12.0
            ctx.add_box("GatePier_%d_%d" % (sx, sz), (px, 2.2, pz), (1.2, 4.4, 1.6), "wall", False)
            ctx.add_box("GateGlass_%d_%d" % (sx, sz), (px - sx * 0.62, 2.3, pz), (0.10, 2.8, 1.2), "glass", False)
            ctx.add_box("GateSign_%d_%d" % (sx, sz), (px, 4.6, pz), (1.4, 0.55, 1.8), "accent", False)


def _decor_factory(ctx):
    W, D = ctx.W, ctx.D
    for k, sx in enumerate((-1, 1)):
        x, z = sx * (W * 0.5 - 6.0), D * 0.5 + 2.6
        ctx.add_cyl("Smokestack_%d" % k, x, z, 1.15, 11.0, "wall", segments=16, collider=False)
        for bi, by in enumerate((2.2, 5.2, 8.2)):
            ctx.add_cyl("SmokestackBand_%d_%d" % (k, bi), x, z, 1.22, 0.36, "barrier", segments=16, collider=False, base_y=by)
        ctx.add_cyl("SmokestackLip_%d" % k, x, z, 1.30, 0.45, "metal", segments=16, collider=False, base_y=10.8)
    # boiler house west & pipe runs
    x, z = -W * 0.5 - 2.4, -6.0
    ctx.add_box("BoilerHouse", (x, 2.1, z), (3.6, 4.2, 9.0), "wall", False)
    ctx.add_box("BoilerRoof", (x, 4.35, z), (4.0, 0.30, 9.4), "trim", False)
    ctx.add_box("BoilerWindowA", (x + 1.84, 2.5, z - 2.2), (0.10, 1.1, 1.8), "glass", False)
    ctx.add_box("BoilerWindowB", (x + 1.84, 2.5, z + 2.2), (0.10, 1.1, 1.8), "glass", False)
    ctx.add_cyl("BoilerPipe_A", x + 0.8, z, 0.34, 5.8, "metal", segments=10, collider=False)
    ctx.add_cyl("BoilerPipe_B", x + 0.8, z + 3.0, 0.26, 6.4, "barrier", segments=10, collider=False)
    # storage tanks outside east
    for k, zz in enumerate((-8.0, 2.0, 11.0)):
        tx = W * 0.5 + 2.4
        ctx.add_cyl("StorageTank_%d" % k, tx, zz, 1.6, 4.6, "metal", segments=18, collider=False)
        ctx.add_cyl("StorageTankBand_%d" % k, tx, zz, 1.66, 0.30, "barrier", segments=18, collider=False, base_y=2.5)
        ctx.add_cyl("StorageTankCap_%d" % k, tx, zz, 1.25, 0.24, "trim", segments=18, collider=False, base_y=4.6)


def _decor_downtown(ctx):
    W, D = ctx.W, ctx.D
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W * 0.5 + 2.8), sz * (D * 0.5 + 2.4)
            h = 11.0 if sz > 0 else 8.5
            ctx.add_box("CityTower_%d_%d" % (sx, sz), (x, h * 0.5, z), (4.4, h, 4.4), "wall", False)
            ctx.add_box("CityTowerCrown_%d_%d" % (sx, sz), (x, h + 0.25, z), (4.8, 0.5, 4.8), "trim", False)
            ctx.add_box("CityTowerMast_%d_%d" % (sx, sz), (x, h + 1.5, z), (0.18, 2.2, 0.18), "metal", False)
            for k in range(3):
                y = 2.4 + k * 2.3
                ctx.add_box("CityTowerBandA_%d_%d_%d" % (sx, sz, k), (x - sx * 1.30, y, z + sz * 1.35), (2.1, 0.65, 0.10), "glass", False)
                ctx.add_box("CityTowerBandB_%d_%d_%d" % (sx, sz, k), (x - sx * 1.35, y, z - sz * 1.30), (0.10, 0.65, 2.1), "glass", False)
    # street lamps outside E/W perimeter
    for sx in (-1, 1):
        for k, zz in enumerate((-15.0, -5.0, 5.0, 15.0)):
            px = sx * (W * 0.5 + 1.25)
            ctx.add_cyl("StreetLampPole_%d_%d" % (sx, k), px, zz, 0.11, 5.4, "metal", segments=8, collider=False)
            ctx.add_box("StreetLampArm_%d_%d" % (sx, k), (px - sx * 0.55, 5.35, zz), (1.2, 0.12, 0.12), "metal", False)
            ctx.add_box("StreetLampHead_%d_%d" % (sx, k), (px - sx * 1.10, 5.24, zz), (0.55, 0.18, 0.34), "accent", False)
    # rooftop billboard frame north
    z = D * 0.5 + 3.2
    ctx.add_box("BillboardPanel", (0, 7.2, z), (8.0, 2.4, 0.30), "accent", False)
    ctx.add_box("BillboardFrame", (0, 7.2, z - 0.18), (8.4, 2.8, 0.22), "trim", False)
    for sx in (-1, 1):
        ctx.add_box("BillboardPost_%d" % sx, (sx * 3.2, 3.0, z), (0.35, 6.0, 0.35), "metal", False)


def _decor_snowbase(ctx):
    W, D = ctx.W, ctx.D
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W * 0.5 + 2.4), sz * (D * 0.5 + 2.4)
            ctx.add_box("WatchLegs_%d_%d" % (sx, sz), (x, 2.3, z), (2.6, 4.6, 2.6), "wall", False)
            ctx.add_box("WatchCabin_%d_%d" % (sx, sz), (x, 5.35, z), (3.4, 1.7, 3.4), "perimeter", False)
            ctx.add_box("WatchGlass_%d_%d" % (sx, sz), (x, 5.50, z), (3.50, 0.62, 3.50), "glass", False)
            ctx.add_box("WatchRoof_%d_%d" % (sx, sz), (x, 6.38, z), (4.2, 0.36, 4.2), "roof", False)
            ctx.add_cyl("WatchAntenna_%d_%d" % (sx, sz), x + 0.8 * sx, z, 0.08, 2.2, "metal", segments=6, collider=False, base_y=6.55)
            ctx.add_box("WatchBeacon_%d_%d" % (sx, sz), (x + 0.8 * sx, 8.80, z), (0.22, 0.22, 0.22), "barrier", False)
    # snow drift discs outside south/north walls
    for k, xx in enumerate((-22.0, -10.0, 10.0, 22.0)):
        ctx.add_cyl("SnowDrift_S_%d" % k, xx, -D * 0.5 - 2.4, 2.2, 0.42, "special", segments=14, collider=False)
        ctx.add_cyl("SnowDrift_N_%d" % k, xx + 4.0, D * 0.5 + 2.4, 2.0, 0.36, "special", segments=14, collider=False)
    # floodlight masts at E/W midpoints
    for sx in (-1, 1):
        px = sx * (W * 0.5 + 2.3)
        ctx.add_cyl("FloodMast_%d" % sx, px, 0.0, 0.14, 6.2, "metal", segments=8, collider=False)
        ctx.add_box("FloodHead_%d" % sx, (px - sx * 0.3, 6.15, 0.0), (0.8, 0.34, 1.8), "accent", False)


def _decor_port(ctx):
    W, D = ctx.W, ctx.D
    for sx in (-1, 1):
        px = sx * (W * 0.5 + 3.1)
        # gantry crane: two A-frame legs + top girder + boom towards the map
        for sz in (-1, 1):
            ctx.add_box("CraneLeg_%d_%d" % (sx, sz), (px, 3.6, sz * 3.6), (0.55, 7.2, 0.55), "barrier", False)
            ctx.add_box("CraneFoot_%d_%d" % (sx, sz), (px, 0.25, sz * 3.6), (1.1, 0.5, 1.4), "trim", False)
        ctx.add_box("CraneGirder_%d" % sx, (px, 7.35, 0.0), (0.65, 0.60, 8.6), "barrier", False)
        ctx.add_box("CraneBoom_%d" % sx, (px - sx * 3.6, 7.20, 0.0), (7.4, 0.46, 0.56), "barrier", False)
        ctx.add_box("CraneCab_%d" % sx, (px - sx * 1.0, 6.55, 0.0), (1.5, 1.15, 1.4), "accent", False)
        ctx.add_box("CraneCable_%d" % sx, (px - sx * 6.6, 5.2, 0.0), (0.08, 3.7, 0.08), "metal", False)
        ctx.add_box("CraneHook_%d" % sx, (px - sx * 6.6, 3.25, 0.0), (0.55, 0.45, 0.55), "trim", False)
    # stacked containers outside the N/S corners
    cols = ["special", "special_top", "barrier", "accent"]
    for k, (cx, cz, levels, rot) in enumerate([
        (-20.0, D * 0.5 + 2.2, 3, 0), (-10.0, D * 0.5 + 2.2, 2, 2), (15.0, -D * 0.5 - 2.2, 3, 1),
        (24.0, -D * 0.5 - 2.2, 2, 3), (0.0, D * 0.5 + 2.2, 2, 1), (4.0, -D * 0.5 - 2.2, 2, 0)]):
        for lv in range(levels):
            ck = cols[(k + lv) % len(cols)]
            ctx.add_box("ContainerStack_%d_%d" % (k, lv), (cx, 0.75 + lv * 1.50, cz), (4.2, 1.46, 2.15), ck, False)


def _decor_mansion(ctx):
    W, D = ctx.W, ctx.D
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W * 0.5 + 2.2), sz * (D * 0.5 + 2.2)
            # garden pavilion: four columns, layered roof
            for px in (-0.85, 0.85):
                for pz in (-0.85, 0.85):
                    ctx.add_cyl("PavilionColumn_%d_%d_%d_%d" % (sx, sz, int(px * 10), int(pz * 10)),
                                x + px, z + pz, 0.24, 3.5, "pillar", segments=10, collider=False)
            ctx.add_box("PavilionRoofLow_%d_%d" % (sx, sz), (x, 3.70, z), (2.8, 0.28, 2.8), "roof", False)
            ctx.add_box("PavilionRoofMid_%d_%d" % (sx, sz), (x, 4.05, z), (2.1, 0.34, 2.1), "roof", False)
            ctx.add_box("PavilionRoofTop_%d_%d" % (sx, sz), (x, 4.42, z), (1.2, 0.36, 1.2), "roof", False)
            ctx.add_cyl("PavilionFinial_%d_%d" % (sx, sz), x, z, 0.16, 0.55, "accent", segments=8, collider=False, base_y=4.6)
    # long hedge borders outside E/W walls
    for sx in (-1, 1):
        for k, zz in enumerate((-14.0, 0.0, 14.0)):
            ctx.add_box("OuterHedge_%d_%d" % (sx, k), (sx * (W * 0.5 + 1.8), 0.95, zz), (1.5, 1.9, 9.5), "special", False)
            ctx.add_box("OuterHedgeTop_%d_%d" % (sx, k), (sx * (W * 0.5 + 1.8), 1.98, zz), (1.2, 0.18, 9.1), "special_top", False)
    # stone urns outside N/S center
    for sz in (-1, 1):
        for k, xx in enumerate((-7.5, 0.0, 7.5)):
            ctx.add_cyl("UrnBase_%d_%d" % (sz, k), xx, sz * (D * 0.5 + 1.6), 0.62, 1.3, "pillar", segments=12, collider=False)
            ctx.add_cyl("UrnCrown_%d_%d" % (sz, k), xx, sz * (D * 0.5 + 1.6), 0.46, 0.42, "special_top", segments=12, collider=False, base_y=1.3)


def _decor_metro(ctx):
    W, D = ctx.W, ctx.D
    # overhead station beams + lamp bars + side columns (above head height, non-blocking)
    for k, zz in enumerate((-18.0, -9.0, 0.0, 9.0, 18.0)):
        ctx.add_box("StationBeam_%d" % k, (0.0, 4.75, zz), (W + 3.2, 0.38, 0.56), "trim", False)
        ctx.add_box("StationLamp_%d" % k, (0.0, 4.50, zz), (W - 8.0, 0.10, 0.24), "accent", False)
        for sx in (-1, 1):
            px = sx * (W * 0.5 + 1.2)
            ctx.add_box("StationColumn_%d_%d" % (k, sx), (px, 2.35, zz), (0.64, 4.7, 0.64), "pillar", False)
            ctx.add_box("StationColumnBase_%d_%d" % (k, sx), (px, 0.22, zz), (0.86, 0.44, 0.86), "trim", False)
        # point lights under alternating beams
        if k in (1, 2, 3):
            ctx.add_light("StationLight_%d" % k, (0.0, 4.2, zz), (1.0, 0.86, 0.60), 22.0, 1.5)
    # tunnel portal frames outside N/S
    for sz in (-1, 1):
        zz = sz * (D * 0.5 + 2.2)
        for sx in (-1, 1):
            ctx.add_box("TunnelJamb_%d_%d" % (sz, sx), (sx * 7.2, 2.5, zz), (1.5, 5.0, 1.8), "wall", False)
            ctx.add_box("TunnelJambStripe_%d_%d" % (sz, sx), (sx * 7.2, 1.2, zz - sz * 0.92), (1.1, 0.35, 0.08), "accent", False)
        ctx.add_box("TunnelLintel_%d" % sz, (0.0, 5.55, zz), (16.0, 1.3, 1.8), "trim", False)
        ctx.add_box("TunnelSign_%d" % sz, (0.0, 5.55, zz - sz * 0.94), (5.4, 0.55, 0.08), "accent", False)
        ctx.add_box("TunnelDark_%d" % sz, (0.0, 2.45, zz + sz * 0.50), (12.9, 4.8, 0.30), "roof", False)


def _decor_sandstone(ctx):
    W, D = ctx.W, ctx.D
    # corner adobe watch towers with timber beams, slit windows and palace roofs
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W * 0.5 + 3.0), sz * (D * 0.5 + 2.6)
            h = 7.0 if sz > 0 else 5.8
            ctx.add_box("SandTower_%d_%d" % (sx, sz), (x, h * 0.5, z), (3.8, h, 3.8), "wall", False)
            ctx.add_box("SandTowerBand_%d_%d" % (sx, sz), (x, h * 0.66, z), (4.05, 0.26, 4.05), "crate", False)
            ctx.add_box("SandTowerCrown_%d_%d" % (sx, sz), (x, h + 0.20, z), (4.3, 0.40, 4.3), "trim", False)
            for k, (ox, oz) in enumerate(((-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6))):
                ctx.add_box("SandTowerCrenel_%d_%d_%d" % (sx, sz, k), (x + ox, h + 0.62, z + oz), (0.85, 0.5, 0.85), "special", False)
            ctx.add_cyl("SandTowerDome_%d_%d" % (sx, sz), x, z, 1.05, 0.95, "special_trim", segments=12, collider=False, base_y=h + 0.40)
            ctx.add_cyl("SandTowerFinial_%d_%d" % (sx, sz), x, z, 0.10, 0.75, "accent", segments=6, collider=False, base_y=h + 1.35)
            # slit windows on the outward faces
            for row in range(2):
                wy = h * 0.42 + row * 1.35
                ctx.add_box("SandTowerWinA_%d_%d_%d" % (sx, sz, row), (x - sx * 1.93, wy, z), (0.08, 0.72, 0.34), "glass", False)
                ctx.add_box("SandTowerWinB_%d_%d_%d" % (sx, sz, row), (x, wy, z - sz * 1.93), (0.34, 0.72, 0.08), "glass", False)
    # minaret outside the north-east corner
    mx, mz = W * 0.5 - 4.0, D * 0.5 + 3.0
    ctx.add_box("SandMinaretBase", (mx, 4.0, mz), (2.2, 8.0, 2.2), "wall", False)
    ctx.add_box("SandMinaretBalcony", (mx, 8.1, mz), (3.0, 0.26, 3.0), "crate", False)
    ctx.add_box("SandMinaretRing", (mx, 8.35, mz), (2.4, 0.28, 2.4), "trim", False)
    ctx.add_cyl("SandMinaretDome", mx, mz, 1.25, 1.35, "special_trim", segments=12, collider=False, base_y=8.45)
    ctx.add_cyl("SandMinaretSpike", mx, mz, 0.10, 1.6, "accent", segments=6, collider=False, base_y=9.8)
    for k, zz in enumerate((-8.0, 8.0)):
        ctx.add_box("SandMinaretSlit_%d" % k, (mx - 1.12, 3.6 + k * 2.2, mz), (0.08, 0.85, 0.32), "glass", False)
    # low ridge walls and palms outside east/west walls
    for sx in (-1, 1):
        for k, zz in enumerate((-15.0, 0.0, 15.0)):
            ctx.add_box("SandRidge_%d_%d" % (sx, k), (sx * (W * 0.5 + 2.3), 1.6, zz), (2.4, 3.2, 10.5), "wall", False)
            ctx.add_box("SandRidgeCap_%d_%d" % (sx, k), (sx * (W * 0.5 + 2.3), 3.28, zz), (2.62, 0.20, 10.7), "trim", False)
    # striped market awnings over the north and south walls
    for sz in (-1, 1):
        z = sz * (D * 0.5 + 2.0)
        ctx.add_box("SandAwningBeam_%d" % sz, (0, 4.5, z), (8.2, 0.22, 1.9), "crate", False)
        for k, ox in enumerate((-3.0, -1.0, 1.0, 3.0)):
            ctx.add_box("SandAwningStripe_%d_%d" % (sz, k), (ox, 4.66, z), (1.9, 0.08, 1.7), "accent" if k % 2 == 0 else "special_trim", False)


def _decor_mirage(ctx):
    W, D = ctx.W, ctx.D
    # dense outer city blocks with balconies, shuttered windows, rooftop tanks and parapets
    blocks = [
        (-W * 0.5 - 3.6, D * 0.5 - 8.0, 8.4, 5.8, 11.0), (W * 0.5 + 3.6, D * 0.5 - 8.0, 8.8, 6.4, 10.0),
        (-W * 0.5 - 3.4, 0.0, 7.6, 5.2, 12.5), (W * 0.5 + 3.4, 0.0, 7.2, 5.6, 12.0),
        (-W * 0.5 - 3.8, -D * 0.5 + 6.0, 9.2, 6.2, 11.5), (W * 0.5 + 3.8, -D * 0.5 + 6.0, 8.6, 5.4, 12.5),
        (-16.0, D * 0.5 + 3.2, 9.5, 4.8, 9.0), (20.0, D * 0.5 + 3.2, 8.5, 5.6, 8.0),
        (-18.0, -D * 0.5 - 3.2, 10.5, 5.0, 8.6), (16.0, -D * 0.5 - 3.2, 9.0, 5.8, 9.5),
    ]
    for bi, (cx, cz, depth, height, width) in enumerate(blocks):
        ctx.add_box("CityBlock_%d" % bi, (cx, height * 0.5, cz), (depth, height, width), "wall", False)
        ctx.add_box("CityBlockBase_%d" % bi, (cx, 0.35, cz), (depth + 0.24, 0.7, width + 0.24), "trim", False)
        ctx.add_box("CityBlockParapet_%d" % bi, (cx, height + 0.18, cz), (depth + 0.34, 0.36, width + 0.34), "special_trim", False)
        ctx.add_box("CityBlockBand_%d" % bi, (cx, height * 0.62, cz), (depth + 0.12, 0.22, width + 0.12), "special", False)
        # roof water tank on two legs
        tx, tz = cx + (1.1 if cx < 0 else -1.1), cz + 1.0
        ctx.add_cyl("RoofTank_%d" % bi, tx, tz, 0.85, 1.7, "metal", segments=10, collider=False, base_y=height + 0.55)
        ctx.add_cyl("RoofTankCap_%d" % bi, tx, tz, 0.92, 0.18, "special_trim", segments=10, collider=False, base_y=height + 2.25)
        ctx.add_box("RoofTankLeg_%d" % bi, (tx, height + 0.32, tz), (1.4, 0.28, 1.4), "trim", False)
    # coordinated inner-facing facades: balconies + shuttered windows looking onto the play field
    for sx in (-1, 1):
        fx = sx * (W * 0.5 + 1.62)
        for k, zz in enumerate((-16.0, -5.0, 6.0, 17.0)):
            ctx.add_box("StreetBalcony_%d_%d" % (sx, k), (fx - sx * 1.15, 3.05, zz), (1.10, 0.16, 3.0), "crate", False)
            ctx.add_box("StreetBalconyRail_%d_%d" % (sx, k), (fx - sx * 1.68, 3.45, zz), (0.08, 0.62, 3.0), "crate_trim", False)
            for j in (-1.2, 0.0, 1.2):
                ctx.add_box("StreetBalconyPost_%d_%d_%d" % (sx, k, int(j * 10)), (fx - sx * 1.65, 3.40, zz + j), (0.10, 0.62, 0.10), "crate_trim", False)
            ctx.add_box("StreetWindow_%d_%d" % (sx, k), (fx - sx * 0.04, 2.25, zz), (0.08, 1.25, 1.25), "glass", False)
            ctx.add_box("StreetShutterL_%d_%d" % (sx, k), (fx - sx * 0.08, 2.25, zz - 0.92), (0.07, 1.30, 0.56), "accent", False)
            ctx.add_box("StreetShutterR_%d_%d" % (sx, k), (fx - sx * 0.08, 2.25, zz + 0.92), (0.07, 1.30, 0.56), "accent", False)
            ctx.add_box("StreetWindowSill_%d_%d" % (sx, k), (fx - sx * 0.16, 1.58, zz), (0.26, 0.12, 1.60), "special_trim", False)
    # grand arched gate frames outside north & south walls
    for sz in (-1, 1):
        zz = sz * (D * 0.5 + 2.4)
        for sx in (-1, 1):
            ctx.add_box("CityGatePier_%d_%d" % (sz, sx), (sx * 4.2, 3.2, zz), (1.7, 6.4, 2.0), "wall", False)
            ctx.add_box("CityGatePierCap_%d_%d" % (sz, sx), (sx * 4.2, 6.55, zz), (1.95, 0.30, 2.25), "trim", False)
            ctx.add_cyl("CityGateFinial_%d_%d" % (sz, sx), sx * 4.2, zz, 0.32, 0.75, "accent", segments=10, collider=False, base_y=6.7)
        ctx.add_box("CityGateLintel_%d" % sz, (0, 6.0, zz), (10.2, 0.95, 2.0), "wall", False)
        ctx.add_box("CityGateTrim_%d" % sz, (0, 5.5, zz - sz * 1.02), (8.6, 0.28, 0.10), "accent", False)
        for k, ox in enumerate((-3.0, -1.5, 0.0, 1.5, 3.0)):
            ctx.add_box("CityGateArch_%d_%d" % (sz, k), (ox, 5.02 - abs(ox) * 0.14, zz - sz * 0.2), (0.55, 0.95, 1.9), "special_trim", False)
        ctx.add_cyl("CityGateDome_%d" % sz, 0, zz, 2.2, 1.4, "special_top", segments=14, collider=False, base_y=6.45)
        ctx.add_cyl("CityGateDomeSpike_%d" % sz, 0, zz, 0.09, 1.1, "accent", segments=6, collider=False, base_y=7.8)
    # corner minarets
    for sx in (-1, 1):
        for sz in (-1, 1):
            mx, mz = sx * (W * 0.5 + 2.6), sz * (D * 0.5 + 2.8)
            ctx.add_cyl("CityMinaret_%d_%d" % (sx, sz), mx, mz, 0.85, 10.5, "wall", segments=12, collider=False)
            ctx.add_cyl("CityMinaretBand_%d_%d" % (sx, sz), mx, mz, 0.95, 0.35, "special_trim", segments=12, collider=False, base_y=6.4)
            ctx.add_cyl("CityMinaretRing_%d_%d" % (sx, sz), mx, mz, 1.35, 0.30, "crate", segments=12, collider=False, base_y=9.2)
            ctx.add_cyl("CityMinaretDome_%d_%d" % (sx, sz), mx, mz, 0.95, 1.0, "special_top", segments=12, collider=False, base_y=10.5)
            ctx.add_cyl("CityMinaretTip_%d_%d" % (sx, sz), mx, mz, 0.07, 1.4, "accent", segments=6, collider=False, base_y=11.5)
    # string of lanterns over E/W alleys (above head height, non-blocking)
    for sx in (-1, 1):
        for k, zz in enumerate((-10.0, 2.0, 14.0)):
            ctx.add_box("AlleyString_%d_%d" % (sx, k), (sx * (W * 0.5 - 2.4), 4.55, zz), (3.2, 0.06, 0.06), "crate_trim", False)
            for j, ox in enumerate((-1.0, 0.0, 1.0)):
                ctx.add_box("AlleyLantern_%d_%d_%d" % (sx, k, j), (sx * (W * 0.5 - 2.4) + ox, 4.28, zz), (0.24, 0.36, 0.24), "accent", False)


DECOR = {
    "Sandstone": _decor_sandstone, "Mirage": _decor_mirage,
    "DustTown": _decor_dusttown, "Terminal": _decor_terminal, "Factory": _decor_factory,
    "Downtown": _decor_downtown, "Snowbase": _decor_snowbase, "Port": _decor_port,
    "Mansion": _decor_mansion, "Metro": _decor_metro,
}


def _add_site_pads(ctx):
    for site in ctx.sites:
        x, z = site["x"], site["z"]
        ctx.add_box("SitePad_" + site["name"], (x, 0.011, z), (5.2, 0.022, 5.2), "accent", False)
        for sx in (-1, 1):
            for sz in (-1, 1):
                ctx.add_box("SitePost_%s_%d_%d" % (site["name"], sx, sz),
                            (x + sx * 2.45, 0.50, z + sz * 2.45), (0.20, 1.0, 0.20), "trim", False)
                ctx.add_box("SitePostCap_%s_%d_%d" % (site["name"], sx, sz),
                            (x + sx * 2.45, 1.04, z + sz * 2.45), (0.30, 0.10, 0.30), "accent", False)


def _make_lights(ctx):
    # Map-wide reading lights: theme-specific warm/cool pools
    i = ctx.id
    if i == "Sandstone":
        for k, (x, z) in enumerate(((-10, 10), (10, -10), (0, 0), (10, 14), (-10, -14))):
            ctx.add_light("SandLamp_%d" % k, (x, 3.1, z), (1.0, 0.80, 0.54), 17.0, 1.25)
    elif i == "Mirage":
        for k, (x, z) in enumerate(((-10, -12), (10, 12), (0, 0), (8, -16), (-8, 16))):
            ctx.add_light("BazaarLamp_%d" % k, (x, 3.2, z), (1.0, 0.84, 0.62), 17.0, 1.2)
    elif i == "DustTown":
        for k, (x, z) in enumerate(((-9, 9), (9, -9), (0, 0))):
            ctx.add_light("MarketLamp_%d" % k, (x, 3.0, z), (1.0, 0.82, 0.58), 16.0, 1.2)
    elif i == "Terminal":
        for k, (x, z) in enumerate(((-10, 10), (10, -10), (0, 16), (0, -16))):
            ctx.add_light("ConcourseLamp_%d" % k, (x, 3.3, z), (0.80, 0.92, 1.0), 18.0, 1.15)
    elif i == "Factory":
        for k, (x, z) in enumerate(((-9, -10), (9, 10), (0, 0), (0, 18))):
            ctx.add_light("PlantLamp_%d" % k, (x, 3.3, z), (1.0, 0.74, 0.48), 16.0, 1.3)
    elif i == "Downtown":
        for k, (x, z) in enumerate(((-12, 12), (12, -12), (0, -16), (0, 16))):
            ctx.add_light("StreetLampLight_%d" % k, (x, 3.2, z), (1.0, 0.76, 0.54), 16.0, 1.1)
    elif i == "Snowbase":
        for k, (x, z) in enumerate(((-10, 0), (10, 0), (0, 16), (0, -16))):
            ctx.add_light("FloodLight_%d" % k, (x, 3.4, z), (0.78, 0.90, 1.0), 18.0, 1.25)
    elif i == "Port":
        for k, (x, z) in enumerate(((-10, -14), (10, 14), (0, 0), (-12, 12), (12, -12))):
            ctx.add_light("DockLamp_%d" % k, (x, 3.2, z), (1.0, 0.82, 0.60), 17.0, 1.2)
    elif i == "Mansion":
        for k, (x, z) in enumerate(((-9, 12), (9, -12), (0, 0), (0, 14), (0, -14))):
            ctx.add_light("Lantern_%d" % k, (x, 3.0, z), (1.0, 0.78, 0.48), 14.0, 1.15)
    elif i == "Metro":
        for k, (x, z) in enumerate(((-12, 14), (12, -14), (0, -18), (0, 18))):
            ctx.add_light("PlatformLamp_%d" % k, (x, 3.4, z), (0.78, 0.84, 1.0), 18.0, 1.15)


def _pick_ffa_spawns(rows, blocked=None):
    # only open cells reachable on foot from the CT spawn side
    starts = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "C"]
    seen = {starts[0]}
    dq = deque([starts[0]])
    while dq:
        r, c = dq.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS and (nr, nc) not in seen and rows[nr][nc] in WALKABLE:
                seen.add((nr, nc))
                dq.append((nr, nc))
    open_cells = []
    for r in range(ROWS):
        for c in range(COLS):
            if rows[r][c] == "." and (r, c) in seen:
                open_cells.append((r, c))
    # prefer cells away from CT/T/site neighbourhoods
    preferred = []
    for (r, c) in open_cells:
        near_special = False
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = r + dr, c + dc
                if 0 <= rr < ROWS and 0 <= cc < COLS and rows[rr][cc] in "CTAB":
                    near_special = True
        if not near_special:
            preferred.append((r, c))
    pool = preferred if len(preferred) >= 8 else open_cells
    # deterministic farthest-point sampling from the centre
    cr, cc = ROWS // 2, COLS // 2
    pool_sorted = sorted(pool, key=lambda rc: (abs(rc[0] - cr) + abs(rc[1] - cc), rc))
    chosen = [pool_sorted[0]]
    while len(chosen) < 8 and len(chosen) < len(pool):
        best, best_d = None, -1
        for rc in pool:
            if rc in chosen:
                continue
            d = min((rc[0] - q[0]) ** 2 + (rc[1] - q[1]) ** 2 for q in chosen)
            if d > best_d:
                best, best_d = rc, d
        if best is None:
            break
        chosen.append(best)
    out = []
    for k, (r, c) in enumerate(chosen):
        yaw = [0.0, 90.0, 180.0, 270.0][k % 4]
        out.append(dict(team="None", x=round(tile_x(c), 3), y=0.05, z=round(tile_z(r), 3), yaw=yaw))
    return out


# ---------------------------------------------------------------------------
# Build one map
# ---------------------------------------------------------------------------
def build_menu_diorama():
    """Main-menu 3D backdrop exported only as Resources/Maps/MenuDiorama.json."""
    defn = menu_diorama.DEF
    ctx = MapCtx(defn)
    ctx.mb.box((0, -0.25, 0), (ctx.W, 0.5, ctx.D), ctx.m("floor"))
    menu_diorama.build(ctx)
    data = dict(
        id="MenuDiorama", displayName=defn["display"], description=defn["description"], theme="MenuDiorama",
        tileSize=TILE, cols=COLS, rows=ROWS, width=ctx.W, depth=ctx.D,
        ground=dict(material=ctx.m("floor"), surface=defn["floor_surface"]),
        audio=dict(ambienceKey="", musicKey=""),
        environment=dict(**defn["env"]),
        materials=list(ctx.materials.values()),
        boxes=ctx.boxes, cylinders=ctx.cylinders,
        spawns=[], sites=[], lights=ctx.lights,
    )
    lo, hi = ctx.mb.bounds()
    data["boundsMin"] = [round(v, 3) for v in lo]
    data["boundsMax"] = [round(v, 3) for v in hi]
    data["stats"] = dict(
        boxes=len(ctx.boxes), cylinders=len(ctx.cylinders), lights=len(ctx.lights),
        vertices=len(ctx.mb.verts), triangles=len(ctx.mb.faces), colliders=0,
        spawnsCT=0, spawnsT=0, spawnsFFA=0,
    )
    env = data["environment"]
    if not (env["fogColor"][0] > 0.7 and env["fogColor"][1] > 0.55 and env["fogColor"][2] < 0.6):
        raise ValueError("MenuDiorama fogColor must stay warm sand (menu background tint)")
    if len(ctx.boxes) < 100 or len(ctx.lights) < 4:
        raise ValueError("MenuDiorama is unexpectedly sparse")
    return ctx, data


def build_map(defn):
    rows = defn["layout"].split("\n")
    if len(rows) != ROWS or any(len(r) != COLS for r in rows):
        raise ValueError("Map %s layout must be %dx%d" % (defn["id"], COLS, ROWS))
    ctx = MapCtx(defn)
    _add_ground(ctx, _add_floor_details)

    # spawns and sites from layout
    ct_cells = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "C"]
    t_cells = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "T"]
    a_cells = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "A"]
    b_cells = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "B"]
    spawns = []
    for k, (r, c) in enumerate(ct_cells):
        spawns.append(dict(team="CT", x=round(tile_x(c), 3), y=0.05, z=round(tile_z(r), 3), yaw=180.0))
    for k, (r, c) in enumerate(t_cells):
        spawns.append(dict(team="T", x=round(tile_x(c), 3), y=0.05, z=round(tile_z(r), 3), yaw=0.0))
    ffa = _pick_ffa_spawns(rows, set())
    spawns.extend(ffa)
    sites = []
    for name, cells in (("A", a_cells), ("B", b_cells)):
        x = sum(tile_x(c) for _, c in cells) / len(cells)
        z = sum(tile_z(r) for r, _ in cells) / len(cells)
        sites.append(dict(name=name, x=round(x, 3), y=1.0, z=round(z, 3), radius=5.0))
    ctx.spawns = spawns
    ctx.sites = sites

    _add_site_pads(ctx)
    _add_walls_and_covers(ctx)
    DECOR[ctx.id](ctx)
    _make_lights(ctx)

    data = dict(
        id=ctx.id, displayName=defn["display"], description=defn["description"], theme=ctx.id,
        tileSize=TILE, cols=COLS, rows=ROWS, width=ctx.W, depth=ctx.D,
        ground=dict(material=ctx.m("floor"), surface=defn["floor_surface"]),
        audio=dict(ambienceKey=defn["ambience"], musicKey="matchMusic"),
        environment=dict(**defn["env"]),
        preview=dict(**defn["preview"]),
        materials=list(ctx.materials.values()),
        boxes=ctx.boxes, cylinders=ctx.cylinders,
        spawns=spawns, sites=sites, lights=ctx.lights,
    )
    lo, hi = ctx.mb.bounds()
    data["boundsMin"] = [round(v, 3) for v in lo]
    data["boundsMax"] = [round(v, 3) for v in hi]
    data["stats"] = dict(
        boxes=len(ctx.boxes), cylinders=len(ctx.cylinders), lights=len(ctx.lights),
        vertices=len(ctx.mb.verts), triangles=len(ctx.mb.faces),
        colliders=sum(1 for b in ctx.boxes if b["collider"]) + sum(1 for c in ctx.cylinders if c["collider"]) + 1,
        spawnsCT=len(ct_cells), spawnsT=len(t_cells), spawnsFFA=len(ffa),
    )
    validate_map(data, rows)
    return ctx, data


def validate_map(data, rows=None):
    """Hard checks: dimensions, spawn/site reachability, cover clearance."""
    if rows is None:
        rows = LAYOUTS[data["id"]].split("\n")
    # BFS over open tiles (covers and specials block the cell centre; players can still
    # squeeze around props in-engine, so this is the conservative reachability test).
    ct = [(s["z"], s["x"]) for s in data["spawns"] if s["team"] == "CT"]

    def rc_of(x, z):
        c = int(round(x / TILE + (COLS - 1) * 0.5))
        r = int(round((ROWS - 1) * 0.5 - z / TILE))
        return r, c

    ct_cells = [rc_of(s["x"], s["z"]) for s in data["spawns"] if s["team"] == "CT"]
    tt_cells = [rc_of(s["x"], s["z"]) for s in data["spawns"] if s["team"] == "T"]
    a_cells = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "A"]
    b_cells = [(r, c) for r in range(ROWS) for c in range(COLS) if rows[r][c] == "B"]
    start = ct_cells[0]
    seen = {start}
    dq = deque([start])
    while dq:
        r, c = dq.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS and (nr, nc) not in seen and rows[nr][nc] in WALKABLE:
                seen.add((nr, nc))
                dq.append((nr, nc))
    for label, cells in (("CT", ct_cells), ("T", tt_cells), ("A", a_cells), ("B", b_cells)):
        bad = [rc for rc in cells if rc not in seen]
        if bad:
            raise ValueError("%s: %s cells unreachable from CT spawn: %s" % (data["id"], label, bad[:5]))
    # FFA spawns must be on open cells reachable too
    for s in data["spawns"]:
        if s["team"] == "None":
            rc = rc_of(s["x"], s["z"])
            if rc not in seen:
                raise ValueError("%s: FFA spawn %s unreachable" % (data["id"], rc))
    # spawn / site clearance against colliders
    for s in data["spawns"]:
        for b in data["boxes"]:
            if not b["collider"]:
                continue
            cx, cy, cz = b["center"]
            sx, sy, sz = b["size"]
            if (cy - sy * 0.5) >= 1.5:
                continue
            if abs(s["x"] - cx) < sx * 0.5 + 0.45 and abs(s["z"] - cz) < sz * 0.5 + 0.45:
                raise ValueError("%s: spawn %s intersects collider %s" % (data["id"], s, b["name"]))
    for site in data["sites"]:
        for b in data["boxes"]:
            if not b["collider"]:
                continue
            cx, cy, cz = b["center"]
            sx, sy, sz = b["size"]
            if abs(site["x"] - cx) < sx * 0.5 + 0.8 and abs(site["z"] - cz) < sz * 0.5 + 0.8:
                raise ValueError("%s: site %s intersects collider %s" % (data["id"], site["name"], b["name"]))
    return True


# ---------------------------------------------------------------------------
# Export + previews
# ---------------------------------------------------------------------------
def export_map(ctx, data):
    rid = data["id"]
    runtime_path = os.path.join(RUNTIME_DIR, rid + ".json")
    os.makedirs(RUNTIME_DIR, exist_ok=True)
    with open(runtime_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    model_dir = os.path.join(MODELS_DIR, rid)
    os.makedirs(model_dir, exist_ok=True)
    obj_path = os.path.join(model_dir, rid + ".obj")
    info = ctx.mb.export_obj(obj_path)
    rel = "Assets/_Project/Models/Generated/Maps/" + rid
    return dict(id=rid, displayName=data["displayName"], description=data["description"],
                runtimeJson="Assets/_Project/Resources/Maps/%s.json" % rid,
                obj=rel + "/%s.obj" % rid, mtl=rel + "/%s.mtl" % rid,
                verts=info["verts"], tris=info["tris"],
                sizeMeters=[data["width"], data["depth"]], boundsMin=data["boundsMin"], boundsMax=data["boundsMax"],
                materials=len(data["materials"]), stats=data["stats"], audio=data["audio"])


def render_previews(ctxs, manifest, log=print):
    import render
    import sheet
    os.makedirs(PREV_DIR, exist_ok=True)
    paths = []
    # pre-render isometric-ish views
    for ctx, data in ctxs:
        pv = data["preview"]
        out = os.path.join(PREV_DIR, data["id"] + ".png")
        lo = (data["boundsMin"][0] - 1.0, -0.5, data["boundsMin"][2] - 1.0)
        hi = (data["boundsMax"][0] + 1.0, 6.0, data["boundsMax"][2] + 1.0)
        render.render_mesh(ctx.mb, out, width=560, height=430, yaw=pv["yaw"], pitch=pv["pitch"],
                           fov_y=pv["fovY"], margin=1.03, bg_tint=tuple(pv["bgTint"]), bg_glow=tuple(pv["bgGlow"]),
                           floor_shadow=False, rim_color=tuple(pv["rim"]), key_color=tuple(pv["key"]),
                           fill_color=tuple(pv["fill"]), fit_bounds=(lo, hi))
        paths.append(out)
        log("map preview:", data["id"])
    # contact sheet 4x2
    items = []
    for entry in manifest["maps"]:
        st = entry["stats"]
        items.append({"path": os.path.join(PREV_DIR, entry["id"] + ".png"), "label": entry["id"].upper(),
                      "sub": "%d TRIS  CT %d  T %d  A/B SITES" % (entry["tris"], st["spawnsCT"], st["spawnsT"])})
    sheet.compose_sheet(items, 4, os.path.join(PREV_DIR, "contact_maps.png"),
                        title="IRONFRONT - %d ORIGINAL ARENA MAPS" % len(manifest["maps"]),
                        subtitle="60 X 52 M PLAYABLE / 4 M TILES / SOFTWARE PREVIEW", pad=14, header=70, footer=10,
                        label_scale=2, sub_scale=1, accent=(238, 178, 86))
    # schematic top-down QA plan sheet (8 grids)
    _make_plan_sheet(log)
    log("map sheets: contact_maps.png, map_plans_topdown.png")


def _plan_image(defn, data, cell=28):
    import render
    cols, rows = COLS, ROWS
    pad, top, legend_h = 16, 34, 40
    W = cols * cell + pad * 2
    H = rows * cell + top + legend_h + pad
    buf = bytearray([12, 15, 22] * (W * H))
    # title
    for i in range((W - 2 * pad) * 5):
        x = pad + i % (W - 2 * pad)
        y = 8 + i // (W - 2 * pad)
        idx = (y * W + x) * 3
        buf[idx], buf[idx + 1], buf[idx + 2] = 40, 48, 66
    lines = defn["layout"].split("\n")
    colors = {
        "#": (74, 84, 104), "=": (182, 126, 62), "c": (146, 108, 64), "v": (72, 134, 142),
        "l": (160, 160, 166), "p": (114, 128, 158), ".": (30, 36, 48),
        "C": (52, 148, 200), "T": (196, 76, 70), "A": (224, 178, 66), "B": (224, 178, 66),
    }
    for r in range(rows):
        for c in range(cols):
            ch = lines[r][c]
            col = colors.get(ch, (40, 44, 54))
            x0, y0 = pad + c * cell, top + r * cell
            for y in range(y0 + 1, y0 + cell - 1):
                for x in range(x0 + 1, x0 + cell - 1):
                    idx = (y * W + x) * 3
                    if ch == "A":
                        col2 = (230, 184, 70) if (r + c) % 2 else (204, 160, 58)
                    elif ch == "B":
                        col2 = (206, 150, 64) if (r + c) % 2 else (182, 130, 54)
                    elif ch == "C":
                        col2 = (52, 148, 200) if (r + c) % 2 else (44, 128, 178)
                    elif ch == "T":
                        col2 = (196, 76, 70) if (r + c) % 2 else (170, 62, 58)
                    elif ch == "#":
                        col2 = (74, 84, 104) if (r + c) % 2 else (66, 75, 94)
                    else:
                        col2 = (34, 40, 54) if (r + c) % 2 else (30, 36, 49)
                    buf[idx], buf[idx + 1], buf[idx + 2] = col2
    for y in range(top + rows * cell, top + rows * cell + legend_h + 6):
        for x in range(W):
            idx = (y * W + x) * 3
            buf[idx], buf[idx + 1], buf[idx + 2] = 12, 15, 22
    # legend swatches
    lx = pad
    for label, col in (("CT", (52, 148, 200)), ("T", (196, 76, 70)), ("A/B", (224, 178, 66)),
                       ("WALL", (74, 84, 104)), ("COVER", (182, 126, 62))):
        ly = top + rows * cell + 12
        for y in range(ly, ly + 10):
            for x in range(lx, lx + 10):
                idx = (y * W + x) * 3
                buf[idx], buf[idx + 1], buf[idx + 2] = col
        import sheet as _sheet
        _sheet.draw_text(buf, W, H, lx + 14, ly + 1, label, (200, 210, 224), scale=1)
        lx += 20 + _sheet.text_width(label, 1) + 8
    import sheet as _sheet
    _sheet.draw_text(buf, W, H, pad, 12, "%s  NORTH=CT / SOUTH=T" % defn["id"].upper(), (230, 236, 246), scale=2)
    return W, H, bytes(buf)


def _make_plan_sheet(log=print):
    import render
    import sheet
    tiles = []
    for defn in MAP_DEFS:
        data = json.load(open(os.path.join(RUNTIME_DIR, defn["id"] + ".json"), encoding="utf-8"))
        W, H, pixels = _plan_image(defn, data)
        tmp = os.path.join(PREV_DIR, "_plan_%s.png" % defn["id"])
        render.write_png(tmp, W, H, pixels)
        tiles.append(tmp)
    # 2 columns, dynamic row count, manually blitted into one master sheet
    p0 = render.read_png(tiles[0])
    tw, th, _ = p0
    cols, pad, header, footer = 2, 14, 64, 12
    plan_rows = (len(tiles) + cols - 1) // cols
    SW = cols * tw + (cols + 1) * pad
    SH = header + plan_rows * th + (plan_rows + 1) * pad + footer
    buf = bytearray(SW * SH * 3)
    for i in range(SW * SH):
        buf[i * 3], buf[i * 3 + 1], buf[i * 3 + 2] = 11, 14, 20
    sheet.fill_rect(buf, SW, SH, 0, 0, SW, header - 6, (15, 19, 28))
    sheet.fill_rect(buf, SW, SH, 0, header - 8, SW, header - 6, (238, 178, 86))
    sheet.draw_text(buf, SW, SH, pad + 8, 18, "IRONFRONT - MAP PLANS", (236, 241, 248), scale=3)
    plans_sub = "CT NORTH / T SOUTH / 15 X 13 TILES"
    sheet.draw_text(buf, SW, SH, SW - pad - sheet.text_width(plans_sub, 2), 26, plans_sub, (132, 148, 168), scale=2)
    for i, tp in enumerate(tiles):
        tw2, th2, src = render.read_png(tp)
        r, c = divmod(i, cols)
        ox = pad + c * (tw + pad)
        oy = header + pad + r * (th + pad)
        sheet.blit(buf, SW, SH, src, tw2, th2, ox, oy)
    out = os.path.join(PREV_DIR, "map_plans_topdown.png")
    render.write_png(out, SW, SH, buf)
    for tp in tiles:
        try:
            os.remove(tp)
        except OSError:
            pass
    return out


def build_all(log=print, previews=True):
    t0 = time.time()
    os.makedirs(RUNTIME_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    entries = []
    ctxs = []
    for defn in MAP_DEFS:
        ctx, data = build_map(defn)
        entry = export_map(ctx, data)
        entries.append(entry)
        ctxs.append((ctx, data))
        st = data["stats"]
        log("Map {:<9} boxes={:3d} cyl={:2d} tris={:4d} colliders={:3d} spawns CT/T/FFA={}/{}/{} lights={}".format(
            defn["id"], st["boxes"], st["cylinders"], st["triangles"], st["colliders"],
            st["spawnsCT"], st["spawnsT"], st["spawnsFFA"], st["lights"]))
    dctx, ddata = build_menu_diorama()
    with open(os.path.join(RUNTIME_DIR, "MenuDiorama.json"), "w", encoding="utf-8") as f:
        json.dump(ddata, f, indent=1, ensure_ascii=False)
    dst = ddata["stats"]
    log("MenuDiorama   boxes={:3d} cyl={:2d} tris={:4d} lights={} (menu stage only)".format(
        dst["boxes"], dst["cylinders"], dst["triangles"], dst["lights"]))
    manifest = dict(
        generator="IronFront ModelForge maps.py (pure Python procedural maps)",
        license_note="All ten arena maps and the menu diorama are original layout + geometry generated by this project's tooling.",
        tileSizeMeters=TILE, cols=COLS, rows=ROWS, playableSizeMeters=[COLS * TILE, ROWS * TILE],
        schemaNote="Runtime JSON is consumed by Assets/_Project/Scripts/Maps/MapRuntimeBuilder.cs (Unity JsonUtility friendly: lists/arrays only, no dictionaries).",
        menuDiorama="Assets/_Project/Resources/Maps/MenuDiorama.json",
        menuDioramaStats=dst,
        totals=dict(maps=len(entries), tris=sum(e["tris"] for e in entries), verts=sum(e["verts"] for e in entries),
                    boxes=sum(e["stats"]["boxes"] for e in entries), cylinders=sum(e["stats"]["cylinders"] for e in entries),
                    colliders=sum(e["stats"]["colliders"] for e in entries)),
        maps=entries,
    )
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    log("Maps: %d maps, %d tris, %.2fs" % (len(entries), manifest["totals"]["tris"], time.time() - t0))
    if previews:
        render_previews(ctxs, manifest, log=log)
    return manifest


def check_existing(log=print):
    ok = True
    if not os.path.exists(MANIFEST):
        log("MISSING maps manifest")
        return False
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    for defn in MAP_DEFS:
        rid = defn["id"]
        rp = os.path.join(RUNTIME_DIR, rid + ".json")
        if not os.path.exists(rp):
            log("MISSING", rp)
            ok = False
            continue
        data = json.load(open(rp, encoding="utf-8"))
        try:
            validate_map(data)
        except Exception as e:
            log("INVALID", rid, e)
            ok = False
        for p in (os.path.join(MODELS_DIR, rid, rid + ".obj"), os.path.join(MODELS_DIR, rid, rid + ".mtl")):
            if not os.path.exists(p):
                log("MISSING", p)
                ok = False
    dp = os.path.join(RUNTIME_DIR, "MenuDiorama.json")
    if not os.path.exists(dp):
        log("MISSING", dp)
        ok = False
    else:
        dd = json.load(open(dp, encoding="utf-8"))
        env = dd.get("environment") or {}
        fc = env.get("fogColor") or []
        gaps = [b.get("name") for b in dd.get("boxes", []) if b.get("collider")]
        if len(fc) < 3 or not (fc[0] > 0.7 and fc[1] > 0.55 and fc[2] < 0.6):
            log("INVALID MenuDiorama fogColor", fc)
            ok = False
        if gaps:
            log("INVALID MenuDiorama must not create colliders", gaps[:3])
            ok = False
        if len(dd.get("boxes", [])) < 100 or len(dd.get("lights", [])) < 4:
            log("INVALID MenuDiorama too sparse")
            ok = False
    log("Maps check: %d maps + menu diorama, %s" % (len(manifest["maps"]), "OK" if ok else "PROBLEMS"))
    return ok


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--check" in argv:
        return 0 if check_existing() else 1
    build_all(previews="--no-previews" not in argv)
    check_existing()
    return 0


if __name__ == "__main__":
    sys.exit(main())
