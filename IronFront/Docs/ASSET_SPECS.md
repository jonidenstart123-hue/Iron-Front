# Asset Specs (Original assets required)

The code expects original assets. Do not copy assets from Standoff 2 or other games.

> **Current generated set (see `Docs/MODELS_AND_ANIMATIONS.md`):**
> - **Agents:** 10 original OBJ+MTL + rigged/animated GLB (24-bone skin, 21 weighted joints, 18 clips at 30 fps, Generic animator approach rather than Unity Humanoid avatar). 191,152 verts / 226,846 tris total (13.85 MB GLB). Ranger has the single fully sculpted hero face (25,755 verts / 32,376 tris, 1.74 MB GLB); the other 9 keep refined stylised simple faces (16.3k–19.7k verts / 19.8k–23.2k tris). No UVs/textures/normal maps, no agent LODs yet.
> - **Weapons:** 22 original OBJ+MTL at LOD0 (118,678 verts / 113,140 tris) + 44 generated LOD meshes: LOD1 26,514 verts / 57,057 tris (50.43% of LOD0), LOD2 8,729 verts / 22,988 tris (20.32% of LOD0). Single static mesh per weapon, no separate mag/slide/bolt yet. No UVs/textures/normal maps yet.
> - **Maps:** 8 original arenas (DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro) as runtime JSON (`Assets/_Project/Resources/Maps/`), plus OBJ/MTL (`Assets/_Project/Models/Generated/Maps/`). 15×13 tiles of 4 m = 60×52 m; 32,264 tris total; 2,114 boxes, 143 cylinders, 515 colliders; spawns, bomb sites, lights and audio hooks. Static geometry only: no baked lighting/occlusion/lightmaps, no light probes, no minimap markers yet.
> - **Audio:** 169 original procedural WAVs (`Assets/_Project/Audio/Generated/`, 194.69 s, 7.27 MB): 161 files at 22,050 Hz (22 weapons × fire/reload/empty/equip = 88, 9 surface sets × 6 = 54, 6 stingers, 4 bomb, 4 grenade, 3 UI, 2 music loops) + 8 ambience loops at 16,000 Hz. 16-bit mono PCM. No voice/radio lines, no reverb zones.
> - **Not yet provided:** FPS arms/hands viewmodel, authored first-person weapon animations, textures/UVs/normal maps, agent LODs, separate weapon parts, voice-over, baked lighting/occlusion, real online backend. The sections below remain the target spec for reaching production quality.

## Agents (10)
Names: CT (Viper, Ghost, Ranger, Falcon, Titan), T (Shadow, Rogue, Nomad, Hunter, Reaper).
- Format: FBX/GLB source + imported prefab (current: OBJ+MTL + GLB with rig/clips).
- Rig: current Generic 24-bone rig; target Humanoid Unity Mecanim avatar for retargeting.
- Full anatomy: head/neck/shoulders/arms/hands/fingers/torso/pelvis/legs/feet (current: single `Fingers` bone per hand, no per-finger rig).
- Separate skinned meshes allowed (body/clothes/gear), single skeleton.
- Poly budget mobile: 15k–35k tris LOD0 (current 19.8k–32.4k tris; Ranger 32.4k), LOD1/LOD2 **not yet generated for agents**.
- Textures: 1k/2k PBR (albedo/normal/metallic-smoothness/AO) — current materials are flat-color slots only.
- Required bones/map: hips/spine/chest/neck/head/arms/legs/fingers.
- Hitbox colliders (capsules/boxes) bound to bones for Head/Torso/Arms/Legs.
- Weapon attach points: RightHand weapon socket, LeftHand IK target.
- Animator controller compatible with `CharacterAnimator.controller` params.
- Hero face: only Ranger has a sculpted face; target production quality would texture/normal-map it and add face LODs.

## FPS Viewmodel
- Separate arms-only model (no full body visible to player camera) — **not yet generated**.
- High-quality hand/finger rig for reload/inspect/grenade/bandage.
- Weapon sockets aligned to weapon prefabs (current: weapon-only `WeaponViewModel` procedural hip/ADS/sway/bob/kick/reload dip).
- Camera-bob/recoil animation layers supported.
- Suggested budget: 6k–12k tris, 1k–2k textures.

## Weapons
Required list:
AR: AKR, M4, M4A1, FAMAS
Pistol: Desert Eagle, USP, G22, P350
SMG: UMP45, MP5, MP7, P90
Sniper: AWM, M40, M110
Knives: Karambit, Butterfly, M9, Kunai
Grenades: Frag, Smoke, Flash

Current generated set: 22 OBJ+MTL at LOD0 + `<Id>_LOD1.obj/.mtl` + `<Id>_LOD2.obj/.mtl` (66 meshes; `lod_manifest.json`; LODGroup heights 0.55 / 0.22 / 0.06). 19 weapons have `WeaponData` configs; 3 grenades are runtime gear.

Per weapon prefab (target):
- Model (original), muzzle point, shell eject point, magazine (separate mesh for reload), optic/sight reference — current models are single static meshes; muzzle/eject/sight points are **not authored** in the OBJ/GLB (runtime uses class defaults).
- Colliders for pickup (optional).
- Animator with states: Idle, Fire, Reload, EmptyReload (if any), Draw, Holster, Inspect, ADS.
- Audio clips: fire, fireIndoor, reload, magOut, magIn, bolt, empty, equip (current procedural set: fire, reload, empty, equip bound via `WeaponData`; indoor variants/mag layers not separated).
- ScriptableObject `WeaponData` entry.
- Textures/UVs/normal maps: **not yet** (flat-color PBR slots).
- LOD target ratios: generated LOD1 ≈ 52% and LOD2 ≈ 22% of LOD0 triangles; hand-authored LODs recommended for scopes/sights if clustered LOD2 loses silhouettes.

## Maps (8)
DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro.
For each map provide:
- Unity scene `Match_<Name>.unity` (created by `Create Base Scenes`; arena built at runtime from `Resources/Maps/<Name>.json` by `MapRuntimeBuilder`).
- NavMesh baked — current: runtime bake at scene load (`bakeNavMesh=true`); no saved NavMesh asset yet.
- Spawn points (CT/T/FFA) — current: 8–9 CT / 4 T / 8 FFA per map.
- Bomb sites A/B (where mode uses) — current: 2 sites per map.
- Cover objects with colliders — current: 515 primitive colliders total tagged with `SurfaceComponent` (9 surface types).
- Light probes/reflection probes — **not yet** (realtime directional sun + 3–7 point lights + ambient/fog per map).
- Audio zones/reverb volumes — **not yet** (one ambience loop per map; footsteps/impacts use surface tags).
- Minimap bounds marker — **not yet** (bounds exist in runtime JSON: `boundsMin/boundsMax`).
- Performance: occlusion culling baked, LODs, mobile textures — **not yet**; maps are 3,000–5,592 tris each, merged per material at runtime with GPU instancing.

## Audio
Original/royalty-free licensed audio.
Folders: `Audio/SFX/Weapons`, `Audio/SFX/Footsteps/<Surface>`, `Audio/SFX/Character`, `Audio/SFX/Environment`, `Audio/SFX/UI`, `Audio/Voice/<Agent>`, `Audio/Ambience`.
Current generated layout: `Assets/_Project/Audio/Generated/{Weapons,Surface,Stingers,UI,Bomb,Grenades,Music,Ambience}/` + `audio_manifest.json`; Unity import via `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)` builds `Resources/Config/AudioLibrary.asset` and binds weapon SFX. Voice lines and per-surface indoor foley variations remain future work.
Format: WAV source, import as compressed mobile (Vorbis/ADPCM) per use.

## Animations
Humanoid (characters): Idle, Walk, Run, Sprint, Jump, Fall, CrouchIdle, CrouchWalk, Aim, Fire, Reload, WeaponSwitch, Inspect, HitReaction, Death, Victory, Defeat, Bandage (generated: 18 clips per agent at 30 fps, baked into GLB).
FPS arms: per-weapon-class idle/fire/ADS/reload/draw/holster/inspect; grenade throw; bandage — **not yet**.
Knife: idle/attack1/attack2/inspect/draw — **not yet**.

## Naming
Use exact IDs from `GameIds.cs` to avoid mismatches.
