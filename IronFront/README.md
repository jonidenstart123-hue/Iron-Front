# IronFront (original mobile tactical FPS, Unity)

Original mobile-first tactical FPS project for Android (**Unity 2022.3 LTS + C# + URP**).

> **Honest status:** this repo is a real Unity project foundation with gameplay systems, scripts, configs, scene/bootstrap scaffolding, editor tooling, CI config, **plus a complete original generated content set**: 10 agents (Ranger carries the single fully sculpted hero face), 22 weapons with 3 LOD levels, a 24-bone rig with 18 procedural animation clips baked into validated `.glb` files, 8 original runtime arenas, 169 procedurally synthesised WAVs, and many preview images. It is **not** a finished or “AAA” game, no assets were copied from Standoff 2 or any other game, and the Unity-side import/compile/playback/editor-setup/build has **not** been run in this authoring sandbox (no Unity Editor here).

## Implemented now (code/systems)
- Boot + service bootstrap (`SaveService`, `SettingsService`, `SceneFlowService`, `GameConfigService`, `AudioService`; `Bootstrapper` creates an `AudioService` if no prefab is assigned)
- Strict FPS-only player controller (CharacterController, eye camera, no gameplay 3rd person)
- Mobile input (virtual joystick + look area + action buttons) + editor keyboard/mouse fallback
- Weapon system (ScriptableObject data, fire/reload/ADS/recoil/spread/ammo, raycast hits, pooled impact VFX, empty-click handling, surface impact SFX)
- Health system: HP/armor, hit zones (head/torso/arms/legs), armor durability/penetration, bleeding, limb injuries, 5-second bandage with interruption and partial recovery
- Basic bot AI (patrol/chase/attack/reload/death, NavMeshAgent hook) with optional rigged-agent animation hooks
- Rigged-agent runtime bridge: `AgentAnimationDriver` (18-state locomotion + one-shots + death/victory locks), `WeaponSocket` (right-hand attach), editor tool `IronFront > Setup > 3. Build Rigged Agent Prefabs & Animators`
- FPS weapon presentation: `WeaponViewModel` (hip/ADS blend, sway, bob, fire kick, reload dip) spawned by `WeaponController`; editor tool `IronFront > Setup > 4. Build Weapon Prefabs & Materials` creates URP/Lit materials and weapon prefabs with `LODGroup` chains (LOD0/LOD1/LOD2)
- **8 original arenas** built at runtime from `Resources/Maps/<MapId>.json` by `MapRuntimeBuilder`: per-material merged mesh chunks, primitive colliders + `SurfaceComponent`, spawn points, A/B bomb sites, sun/fog/ambient + point lights, runtime NavMesh bake, ambience/music hooks; `Create Base Scenes` creates 8 `Match_<MapId>` scenes
- **Audio**: 100% procedural library (169 WAVs); `AudioLibrary` ScriptableObject + pooled `AudioService` (24 3D SFX voices + music/ambience/UI sources); menu/match music, per-map ambience, 9 surface footstep sets, weapon fire/reload/empty/equip, surface impacts, hit-zone stingers, bomb/grenade, UI; editor tool `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)`
- **Optimization**: editor tool `IronFront > Setup > 6. Optimization Setup` authors `Assets/_Project/Settings/URP_Mobile.asset` (+ renderer data), assigns it to Graphics and all quality levels, sets Android build options (IL2CPP, ARMv7+ARM64, OpenGLES3/Vulkan, ASTC, min SDK 24, Medium stripping, Linear), and applies Low mesh compression to weapon OBJs. `SettingsService` applies Low/Medium/High/Ultra presets at runtime (render scale, MSAA, shadow distance/cascades, per-object lights, LOD bias, anisotropic filtering, vSync off, target FPS 30–144)
- **Hero face**: Ranger is the only agent with a fully sculpted face (`agents.build_ranger_face`); the other 9 keep stylised simple faces
- Match manager (local mode rules/timer/score/spawn/round hooks), HUD/main menu/mobile UI scripts
- Networking abstraction stub (honest: local-only until real backend integrated)
- GitHub Actions Android APK workflow + structure/validation workflow

## Generated original content (real files in the repo)
Produced by `Tools/ModelForge/` (pure Python stdlib, no Blender):

- **10 agents** — Viper, Ghost, Ranger, Falcon, Titan (CT); Shadow, Rogue, Nomad, Hunter, Reaper (T)
  - 191,152 verts / 226,846 tris total; improved anatomy and silhouette (fuller deltoids/upper arms/forearms, thigh/quad panels, calf/boot blousing, stand collar, bulkier tactical gloves) and layered gear (vest/rig with MOLLE webbing, segmented heavy-vest tasset skirt, pouches, articulated knee pads, boots with mudguard/eyelets, packs with lid and side pockets, distinct headgear/masks/coats)
  - **Ranger hero face**: 25,755 verts / 32,376 tris (GLB 1.74 MB) — brow ridge, layered eyes (sclera/iris/pupil/catch-light) under lids, full nose, cheekbones/nasolabial folds, two-part lips, chin/jawline, ears, 5 o'clock stubble, old cheek scar; boonie brim clears the face. Other 9 agents keep simple stylised faces (refined eyes/brows/lips/beards/bandana, no second hero sculpt): 16,321–19,728 verts / 19,752–23,176 tris
  - `Assets/_Project/Models/Generated/Agents/<Name>/<Name>.obj+.mtl` (static bind pose) and `<Name>.glb` (skinned + animated glTF 2.0; 13.85 MB total)
- **24-bone rig** — `Root, Hips, Spine, Chest, Neck, Head`, arms `Shoulder/UpperArm/LowerArm/Hand/Fingers.L/R`, legs `UpperLeg/LowerLeg/Foot/Toe.L/R`; ≤4 weights per vertex; sockets `RightHand, LeftHand, Head, Back, Muzzle` in GLB extras
- **18 baked clips per agent (30 fps, in-place)** — Idle, Walk, Run, Sprint, Jump, Fall, CrouchIdle, CrouchWalk, Aim, Fire, Reload, WeaponSwitch, Inspect, HitReaction, Death, Victory, Defeat, Bandage (polished pass: smoothstep/pulse poses, IK-planted feet, shared aim anchor, full stagger→fall→settle death, etc.)
  - `python3 Tools/ModelForge/anim_check.py` — all IK targets reachable on every frame of all 18 clips; `Fire/Reload/WeaponSwitch/Inspect/HitReaction` start/end exactly on the `Aim` pose (0.0000° worst bone, 0.00 mm hips)
- **22 weapons + LODs** — AKR, M4, M4A1, FAMAS; DesertEagle, USP, G22, P350; UMP45, MP5, MP7, P90; AWM, M40, M110; Karambit, Butterfly, M9, Kunai; FragGrenade, SmokeGrenade, FlashGrenade
  - LOD0 118,678 verts / 113,140 tris; LOD1 26,514 verts / 57,057 tris (50.43% of LOD0, 49.57% saved); LOD2 8,729 verts / 22,988 tris (20.32% of LOD0, 79.68% saved); 66 weapon meshes (`<Id>.obj`, `<Id>_LOD1.obj`, `<Id>_LOD2.obj` + `.mtl`); `lod.py --check`: “22 weapons, 66 meshes, 0 problems”
  - `WeaponPrefabSetup` builds `LODGroup`s with screen-relative heights `0.55 / 0.22 / 0.06`
- **8 maps** — DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro: 15×13 tile layouts (4 m tiles → 60×52 m playable footprint), 32,264 tris / 58,014 verts total, 2,114 boxes, 143 cylinders, 515 colliders; each has 2 bomb sites (A/B), 3–7 point lights, CT 8–9 / T 4 / FFA 8 spawns, theme palette, sun/fog/ambient and ambience key; runtime JSON in `Assets/_Project/Resources/Maps/`, OBJ/MTL + `maps_manifest.json` in `Assets/_Project/Models/Generated/Maps/`
- **169 audio WAVs** — 194.69 s, 7.27 MB, all original procedural synthesis (161 files at 22,050 Hz: weapons/UI/stingers/bomb/grenade/surface/music; 8 ambience loops at 16,000 Hz); 19 library clips, 8 per-map ambience loops, 9 surface sets (walk/run/jump/land), 22 weapon sets (fire/reload/empty/equip)
- **GLB validation**: all 10 GLBs checked with Khronos `gltf-validator` 2.0.0-dev.3.10 — **0 errors, 0 warnings, 0 infos, 0 hints** (`Docs/glb_validation_khronos.json`)

Visual QA previews (software-rasterized / plotted from generated data, not Unity screenshots):
- `Docs/Previews/Agents/*.png` + `contact_agents_{roster,ct,t}.png`
- `Docs/Previews/Faces/Ranger_face_{front,threequarter,profile,threequarter_r}.png` + `ranger_face_sheet.png`
- `Docs/Previews/Animations/anim_{movement,combat,actions}.png`, `<Clip>.png` strips, `posed/*.png`, `contact_agents_posed.png`
- `Docs/Previews/Weapons/*.png` + `contact_{rifles,pistols,smgs,snipers,knives,grenades}.png`
- `Docs/Previews/LOD/lod_compare.png` (+ `AKR/M4A1/AWM/P350_LOD{0,1,2}.png`)
- `Docs/Previews/Maps/<MapId>.png`, `contact_maps.png`, `map_plans_topdown.png`
- `Docs/Previews/Audio/audio_sfx.png`, `audio_weapons.png` (waveform QA sheets)

Full inventory, rig/animation details, LOD/face/map/audio notes and Unity integration steps: **`Docs/MODELS_AND_ANIMATIONS.md`**.

## Content defined by config (IDs/names/stats)
- 10 agents: CT (Viper, Ghost, Ranger, Falcon, Titan), T (Shadow, Rogue, Nomad, Hunter, Reaper)
- 22 weapons in 6 classes (19 `WeaponData` configs: AR/pistol/SMG/sniper/knife; 3 grenades handled by `GrenadeController` + library clips)
- 6 modes: Competitive 5v5, Team Deathmatch, Free For All, Sniper Duel, Training with Bots, Duel 2v2
- 8 maps: DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro

## Not yet production-complete (honest list)
- Unity verification: C# compile, glTFast import, `AgentRigSetup` / `WeaponPrefabSetup` / `AudioSetup` / `OptimizationSetup` menu items, URP asset creation & rendering, animation playback, runtime map build + NavMesh bake, LOD switching, audio import/playback, Android build — **none executed yet in the sandbox**
- Textures, UVs, normal maps: models still use flat-colour PBR material slots; no baked lighting/occlusion/lightmaps (maps use realtime lights + runtime NavMesh bake)
- Hand-authored LODs: only weapons have LODs (vertex-clustered; small details can collapse at LOD2); **agents have no LODs**; no separate weapon parts (mag/slide) for reload animation
- FPS arms/hands mesh and authored first-person weapon animations (only the weapon model with a procedural view model)
- Audio: no voice/radio lines; per-bus volumes require assigning an optional `AudioMixer` (otherwise master `AudioListener.volume` only); actual audio quality/latency not auditioned in Unity
- Agent face: only Ranger is detailed; the other 9 keep simple stylised faces; no textures, so the face is flat-colour geometry
- UI art/layout polish in Unity scenes, real online multiplayer backend (local/bots only; interface provided)

## Regenerate & validate content (Python 3 stdlib only)
```bash
python3 Tools/ModelForge/generate_all.py        # 32 OBJ/MTL + 10 GLB + 44 LOD OBJ/MTL + manifests
python3 Tools/ModelForge/lod.py --check         # rebuild + validate weapon LODs (66 meshes, 0 problems)
python3 Tools/ModelForge/lod.py --previews      # + Docs/Previews/LOD/lod_compare.png
python3 Tools/ModelForge/anim_check.py          # IK reachability + one-shot seam self-check
python3 Tools/ModelForge/maps.py                # 8 runtime JSON + OBJ/MTL + manifest + previews
python3 Tools/ModelForge/maps.py --check        # validate the 8 runtime maps (read-only)
python3 Tools/ModelForge/audio_synth.py         # 169 WAVs + manifest + waveform sheets
python3 Tools/ModelForge/audio_synth.py --check # validate 169 entries / 0 problems
python3 Tools/ModelForge/face_preview.py        # Ranger face close-ups + sheet
python3 Tools/ModelForge/anim_preview.py        # animation frames, strips, sheets, posed roster (slow)
python3 Tools/ModelForge/preview.py --sheets    # static contact sheets from existing PNGs
```
Khronos validation report: `Docs/glb_validation_khronos.json` (re-run with Node `gltf-validator` on `Assets/_Project/Models/Generated/Agents` after regenerating GLBs).

## Quick start (Unity)
1. Open `IronFront` in Unity **2022.3.45f1** (LTS) with Android Build Support. Let UPM resolve packages (includes `com.unity.cloud.gltfast` 6.18.0, URP 14.0.11) and import the GLBs.
2. `IronFront > Setup > Create Base Scenes` — Boot, MainMenu + 8 `Match_<MapId>` scenes, registered in Build Settings.
3. `IronFront > Setup > Create Default Config Assets` — agents, weapons, maps, modes.
4. `IronFront > Setup > 3. Build Rigged Agent Prefabs & Animators`.
5. `IronFront > Setup > 4. Build Weapon Prefabs & Materials` (URP/Lit materials, weapon prefabs + LODGroups).
6. `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)` (import settings, `Resources/Config/AudioLibrary.asset`, weapon SFX binding).
7. `IronFront > Setup > 6. Optimization Setup` (creates `Assets/_Project/Settings/URP_Mobile.asset`, assigns it to Graphics + all quality levels, Android build settings, Low mesh compression on weapon OBJs).
8. Open `Assets/_Project/Scenes/Boot/Boot.unity` and press Play (check the Console; match scenes build their arena at runtime).
9. Build Android: File > Build Settings > Android, confirm Boot/MainMenu/Match scenes are in Build Settings (step 2 registers them), Build APK (or use the GitHub Actions workflow).

Details: `Docs/SETUP_AND_BUILD.md`.

## GitHub / APK
- Workflows (repo root `.github/workflows/`): `android-build.yml`, `validate.yml`
- `android-build.yml` uses Buildalon actions (`unity-setup@v3`, `activate-unity-license@v3`, `unity-action@v4`): installs Unity 2022.3.45f1 + Android module via the official Unity CLI (no Unity Hub, no `.ulf`), activates a Unity Personal license from a free Unity ID, runs `IronFront.Editor.CiBuild.BuildAndroid` (full setup chain + `BuildPipeline.BuildPlayer`) and uploads `build/Android/IronFront.apk`.
- Add repository secrets `UNITY_USERNAME` (Unity account e-mail) and `UNITY_PASSWORD`. No secrets are needed for Pro-only fields; `UNITY_SERIAL` is not required for Personal.
- Run the workflow manually (Actions → Android APK Build → Run workflow) or push a change under `IronFront/Assets|Packages|ProjectSettings`, then download the `IronFront-Android-APK` artifact.

## Docs
- `Docs/MODELS_AND_ANIMATIONS.md` — generated models, rig, 18 clips, LODs, Ranger hero face, 8 maps, procedural audio, validation, Unity integration
- `Docs/ARCHITECTURE.md` — systems, runtime flow, optimization/audio/maps architecture
- `Docs/ASSET_SPECS.md` — current generated assets + target production specs
- `Docs/SETUP_AND_BUILD.md` — Unity setup steps, Android build, CI
- `Docs/TEST_CHECKLIST.md` — what is Python-verified vs what must be verified in Unity
- `Docs/MAP_OBJECT_LIST_TEMPLATE.md`

## Legal
Use only original or properly licensed assets you created/have rights to. No copied game assets.
