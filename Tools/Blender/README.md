# IronFront — Blender starter pipeline (placeholders)

This folder contains a Blender Python script that procedurally builds **placeholder blockout models** for all 10 agents and all required weapons, with a basic Humanoid-style armature for agents, and exports FBX files.

> Important: these are **blockouts/base meshes**, not final "beautiful" AAA art. A Blender script cannot replace the work of a 3D artist. Use these as a starting point in Blender (sculpt/model/retopo/UV/PBR textures/animations), then import the FBX into Unity per `Docs/ASSET_SPECS.md`.

## Requirements
- Blender 3.6+ / 4.x (desktop).
- No add-ons needed (uses built-in FBX exporter).

## Run (headless)
```bash
blender -b -P Tools/Blender/generate_placeholders.py -- --out Assets/_Project/Models/Generated
```

## Run (Blender UI)
1. Open Blender -> Scripting workspace.
2. Open `generate_placeholders.py` and Run Script.
3. Output defaults to `//Assets/_Project/Models/Generated`.

## Output
- `Agents/Agent_<Name>.fbx` — 10 agents (Viper, Ghost, Ranger, Falcon, Titan, Shadow, Rogue, Nomad, Hunter, Reaper), each with a basic armature + rigid vertex groups.
- `Weapons/Weapon_<Id>.fbx` — AKR, M4, M4A1, FAMAS, DesertEagle, USP, G22, P350, UMP45, MP5, MP7, P90, AWM, M40, M110, Karambit, Butterfly, M9, Kunai, FragGrenade, SmokeGrenade, FlashGrenade.
- `manifest.json` — list of exported files.
- `AllPlaceholders.blend` — combined scene with all generated assets (optional, useful for tweaking).

## After running
1. Copy/open FBX in Unity.
2. For agents: configure Humanoid rig mapping, rebuild/improve skin weights, set LODs; replace blockout meshes with sculpted models.
3. Create materials/PBR textures, prefabs, FPS arms, animations, audio.
4. Follow `Docs/SETUP_AND_BUILD.md`.
