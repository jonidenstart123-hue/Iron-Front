#!/usr/bin/env python3
"""
IronFront ModelForge preview renderer.

Renders final beauty shots and labeled contact sheets for every generated model
using the pure-Python software rasterizer (render.py) and sheet composer (sheet.py).

Outputs (relative to project root):
  Docs/Previews/Weapons/<id>.png        individual weapon renders (760x440)
  Docs/Previews/Agents/<Name>.png       individual agent renders (480x680)
  Docs/Previews/contact_*.png           labeled contact sheets

Usage:
  python3 Tools/ModelForge/preview.py                 # everything, parallel workers
  python3 Tools/ModelForge/preview.py --weapons       # weapon renders + weapon sheets
  python3 Tools/ModelForge/preview.py --agents        # agent renders + agent sheets
  python3 Tools/ModelForge/preview.py --sheets        # rebuild sheets from existing PNGs
  python3 Tools/ModelForge/preview.py --only AKR Viper
  python3 Tools/ModelForge/preview.py --jobs 4
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
PREV_DIR = os.path.join(ROOT, "Docs", "Previews")
WEAPON_DIR = os.path.join(PREV_DIR, "Weapons")
AGENT_DIR = os.path.join(PREV_DIR, "Agents")
MANIFEST = os.path.join(ROOT, "Assets", "_Project", "Models", "Generated", "manifest.json")

W_SIZE = (760, 440)
A_SIZE = (480, 680)

WEAPON_CAM = {
    "AssaultRifle": dict(yaw=42, pitch=10, fov_y=24, margin=1.08),
    "SMG": dict(yaw=42, pitch=10, fov_y=24, margin=1.08),
    "Sniper": dict(yaw=42, pitch=10, fov_y=24, margin=1.08),
    "Pistol": dict(yaw=46, pitch=14, fov_y=24, margin=1.10),
    "Knife": dict(yaw=50, pitch=16, fov_y=24, margin=1.12),
    "Grenade": dict(yaw=56, pitch=10, fov_y=24, margin=1.12),
}
AGENT_CAM = dict(yaw=28, pitch=5, fov_y=22, margin=1.06, floor_y=0.0, floor_shadow=True)
BG = dict(bg_tint=(16, 19, 26), bg_glow=(36, 46, 62))


def _weapon_path(wid):
    return os.path.join(WEAPON_DIR, wid + ".png")


def _agent_path(name):
    return os.path.join(AGENT_DIR, name + ".png")


def _build_weapon(wid):
    import generate_all as ga
    for w in ga.WEAPONS:
        if w[0] == wid:
            return w[2], w[4]()
    raise KeyError(wid)


def _build_agent(name):
    import agents
    for s in agents.AGENTS:
        if s["name"] == name:
            return agents.build_agent(s)
    raise KeyError(name)


def _job(task):
    kind, name, a = task
    import render
    t0 = time.time()
    if kind == "weapon":
        cls, mb = _build_weapon(name)
        kw = dict(width=W_SIZE[0], height=W_SIZE[1], **WEAPON_CAM[cls], **BG)
        out = _weapon_path(name)
    else:
        mb = _build_agent(name)
        kw = dict(width=A_SIZE[0], height=A_SIZE[1], **AGENT_CAM, **BG)
        out = _agent_path(name)
    render.render_mesh(mb, out, **kw)
    return kind, name, mb.stats(), round(time.time() - t0, 1)


def load_manifest():
    with open(MANIFEST, "r", encoding="utf-8") as f:
        return json.load(f)


def render_all(weapon_ids=None, agent_names=None, jobs=8, log=print):
    os.makedirs(WEAPON_DIR, exist_ok=True)
    os.makedirs(AGENT_DIR, exist_ok=True)
    tasks = []
    if weapon_ids:
        tasks += [("weapon", w, None) for w in weapon_ids]
    if agent_names:
        tasks += [("agent", a, None) for a in agent_names]
    if not tasks:
        return
    if jobs <= 1:
        for t in tasks:
            log("rendered", _job(t), flush=True)
        return
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for r in ex.map(_job, tasks):
            log("rendered", r, flush=True)


def _sheet_items(entries, kind="weapon", scale=1.0):
    items = []
    for e in entries:
        path = _weapon_path(e["id"]) if kind == "weapon" else _agent_path(e["id"])
        if kind == "weapon":
            sub = "{}  |  {} TRIS  |  {} VERTS  |  {:.2f} M".format(
                e["class"].upper(), e["tris"], e["verts"], e["length_m"])
            label = e["display_name"]
        else:
            sub = "{} / {} TRIS / {} VERTS / {:.2f}M".format(
                e["team"], e["tris"], e["verts"], e["height_m"])
            label = "{} / {}".format(e["id"], e["team"])
        items.append({"path": path, "label": label, "sub": sub})
    return items


def build_sheets(log=print):
    import sheet
    m = load_manifest()
    wp = {w["id"]: w for w in m["weapons"]}
    ag = {a["id"]: a for a in m["agents"]}

    def pick(ids):
        return [wp[i] for i in ids if os.path.exists(_weapon_path(i))]

    def pick_agents(names):
        return [ag[n] for n in names if os.path.exists(_agent_path(n))]

    groups = [
        ("contact_rifles.png", "ASSAULT RIFLES", ["AKR", "M4", "M4A1", "FAMAS"], 2),
        ("contact_pistols.png", "PISTOLS", ["DesertEagle", "USP", "G22", "P350"], 2),
        ("contact_smgs.png", "SUBMACHINE GUNS", ["UMP45", "MP5", "MP7", "P90"], 2),
        ("contact_snipers.png", "SNIPER RIFLES", ["AWM", "M40", "M110"], 3),
        ("contact_knives.png", "MELEE", ["Karambit", "Butterfly", "M9", "Kunai"], 2),
        ("contact_grenades.png", "GRENADES", ["FragGrenade", "SmokeGrenade", "FlashGrenade"], 3),
    ]
    made = []
    for fname, title, ids, cols in groups:
        entries = pick(ids)
        if len(entries) != len(ids):
            log("skip", fname, "(missing renders)")
            continue
        out = os.path.join(PREV_DIR, fname)
        sheet.compose_sheet(_sheet_items(entries, "weapon"), cols, out, title=title,
                            subtitle="IRONFRONT  /  MODELFORGE  /  ORIGINAL PROCEDURAL MESHES")
        made.append(out)
        log("sheet", fname)

    ct = ["Viper", "Ghost", "Ranger", "Falcon", "Titan"]
    tt = ["Shadow", "Rogue", "Nomad", "Hunter", "Reaper"]
    for fname, title, names in (("contact_agents_ct.png", "CT AGENTS", ct),
                                ("contact_agents_t.png", "T AGENTS", tt)):
        entries = pick_agents(names)
        if len(entries) != len(names):
            log("skip", fname, "(missing renders)")
            continue
        out = os.path.join(PREV_DIR, fname)
        sheet.compose_sheet(_sheet_items(entries, "agent"), len(names), out, title=title,
                            subtitle="IRONFRONT  /  MODELFORGE  /  STATIC STYLIZED CHARACTER MESHES")
        made.append(out)
        log("sheet", fname)

    all_names = ct + tt
    entries = pick_agents(all_names)
    if len(entries) == len(all_names):
        out = os.path.join(PREV_DIR, "contact_agents_roster.png")
        sheet.compose_sheet(_sheet_items(entries, "agent"), 5, out,
                            title="AGENT ROSTER", subtitle="CT  /  T  /  10 ORIGINAL CHARACTERS")
        made.append(out)
        log("sheet", "contact_agents_roster.png")
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render IronFront ModelForge previews")
    ap.add_argument("--weapons", action="store_true", help="render weapon previews and weapon sheets")
    ap.add_argument("--agents", action="store_true", help="render agent previews and agent sheets")
    ap.add_argument("--sheets", action="store_true", help="only rebuild contact sheets from existing PNGs")
    ap.add_argument("--only", nargs="+", default=None, help="render only these model IDs")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    ap.add_argument("--no-sheets", action="store_true")
    args = ap.parse_args(argv)

    m = load_manifest()
    all_w = [w["id"] for w in m["weapons"]]
    all_a = [a["id"] for a in m["agents"]]
    t0 = time.time()

    if args.only:
        wid = [i for i in args.only if i in all_w]
        an = [i for i in args.only if i in all_a]
        unknown = [i for i in args.only if i not in all_w and i not in all_a]
        if unknown:
            print("unknown model ids:", ", ".join(unknown))
        render_all(wid, an, jobs=args.jobs)
        if not args.no_sheets:
            build_sheets()
    elif args.sheets:
        build_sheets()
    elif args.weapons or args.agents:
        if args.weapons:
            render_all(all_w, [], jobs=args.jobs)
        if args.agents:
            render_all([], all_a, jobs=args.jobs)
        if not args.no_sheets:
            build_sheets()
    else:
        render_all(all_w, all_a, jobs=args.jobs)
        if not args.no_sheets:
            build_sheets()
    print("total {:.1f}s".format(time.time() - t0))


if __name__ == "__main__":
    main()
