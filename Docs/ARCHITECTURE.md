# IronFront Architecture

## Overview
IronFront is a mobile tactical FPS built with Unity 2022.3 LTS + URP + C#.
The project is data-driven (ScriptableObjects + generated JSON/audio/model assets) so map/asset content can be replaced with final imported art without rewriting systems.

> **Honest status:** all C# described here is written against Unity 2022.3 / URP 14.0.11 APIs but has **not** been compiled or executed inside Unity in the authoring sandbox. Treat runtime numbers (tri counts, clip durations, audio durations) as generated-data facts and Unity behaviour (rendering, LOD switching, audio playback, NavMesh bake) as **unverified** until tested in the Editor.

## Assembly / Folder responsibilities
- `Assets/_Project/Scripts/Core` — `Bootstrapper`, `SaveService`, `SettingsService` (quality/FPS/volume presets incl. runtime URP copy), `SceneFlowService`, `GameConfigService`, `ServiceLocator`, `EventBus`, `GameIds`.
- `Assets/_Project/Scripts/Player` — FPS-only controller, camera, look, movement, crouch, interaction, mobile input.
- `Assets/_Project/Scripts/Weapons` — `WeaponController` (hitscan, recoil, spread, reload, ADS, impact pool, audio hooks), `WeaponRuntime`, `WeaponViewModel`, `GrenadeController`, `BombSite`.
- `Assets/_Project/Scripts/Health` — health, armor, hit zones, bleeding, limb damage, bandage.
- `Assets/_Project/Scripts/AI` — bot brain/state machine, perception, navigation hooks.
- `Assets/_Project/Scripts/GameModes` — mode rules, `MatchManager`, spawn logic.
- `Assets/_Project/Scripts/Maps` — `MapRuntimeBuilder` (runtime arena builder from JSON), `SurfaceComponent` (surface type per collider).
- `Assets/_Project/Scripts/UI` — menu/HUD/inventory/settings screens (`HudController` plays hit-zone stingers).
- `Assets/_Project/Scripts/Audio` — `AudioService` (pooled playback, music/ambience, surface/weapon/UI/stinger helpers).
- `Assets/_Project/Scripts/Data` — ScriptableObject definitions (`WeaponData`, `AgentData`, `MapData`, `GameModeData`, `AudioLibrary`).
- `Assets/_Project/Scripts/Networking` — abstraction/interfaces for future authoritative multiplayer (not a fake online mode).
- `Assets/_Project/Scripts/Presentation` — `AgentAnimationDriver` (state-name bridge for the 18 generated clips), `WeaponSocket` (attaches a weapon to `Hand.R`), `WeaponViewModel`.
- `Assets/_Project/Scripts/Editor` — scene/config generation (`ProjectSetupMenu`, `DefaultConfigCreator`), `AgentRigSetup`, `WeaponPrefabSetup` (materials + LODGroups), `AudioSetup`, `OptimizationSetup`, validation.
- `Assets/_Project/Resources/Maps` — 8 runtime map JSONs consumed by `MapRuntimeBuilder`.
- `Assets/_Project/Resources/Config` — generated at editor-setup time (`Weapon_*.asset`, `Agent_*.asset`, `Map_*.asset`, `AudioLibrary.asset`, ...); not committed until the menu items run.
- `Assets/_Project/Audio/Generated` — 169 procedurally synthesised WAVs + `audio_manifest.json`.
- `Assets/_Project/Models/Generated` + `Tools/ModelForge` — generated OBJ/MTL (agents, weapons + LODs, maps), GLBs (agents with rig + clips), manifests; details in `Docs/MODELS_AND_ANIMATIONS.md`.
- `Assets/_Project/Settings` — created by `OptimizationSetup` at editor time (`URP_Mobile.asset`, `URP_Renderer.asset`); the folder is empty in the raw repo.

## Core runtime flow
1. `Boot.unity` loads `Bootstrapper`.
2. `Bootstrapper.Awake` registers `SaveService`, `SettingsService` (`ApplyAll`: graphics preset + volumes + target FPS), `SceneFlowService` (pending agent/map/mode from save), `GameConfigService` (`LoadAll`), then `AudioService` (instantiates optional assigned prefab, else creates a GameObject with `AudioService`; `DontDestroyOnLoad`; registers it; applies saved volumes).
3. Loads `MainMenu.unity` (`MainMenuController` drives menu music, UI clicks, quality/FPS settings).
4. Main menu selects mode/map/agent/loadout and loads `Match_<MapId>.unity` via `SceneFlowService`.
5. `Create Base Scenes` builds each `Match_<MapId>` scene with: `MapRuntime` (`MapRuntimeBuilder`, `mapId=<MapId>`, `autoBuildOnAwake`, `bakeNavMesh`), Player rig (`CharacterController`, `PlayerController`, `FirstPersonCamera`, `WeaponController`, `GrenadeController`, `HealthComponent`), `MatchManager` (`mapIdOverride`), HUD canvas, EventSystem.
6. `MapRuntimeBuilder.Build` (runs in `Awake` before `MatchManager.Start`) builds the generated arena from `Resources/Maps/<mapId>.json`; `MatchManager` starts the match, plays match music + map ambience, and spawns bots/player; `MapRuntimeBuilder` also self-bootstraps for any scene named `Match_<MapId>` via `SceneManager.sceneLoaded`.

## Strict first-person rule
- Gameplay camera is always the player eye camera (`PlayerCamera`).
- No gameplay third-person camera toggle exists.
- Full body prefab exists for hitboxes/animation/network replication but its renderers are on a layer excluded from the local player camera.
- FPS arms+weapon viewmodel is a separate rig rendered by the player camera (weapon model only; arms mesh is still future work).
- Third-person viewing is only allowed in menu preview scenes (separate camera).

## Combat model
- Hitscan weapons with per-weapon stats from `WeaponData`.
- Hitboxes map to `HitZone` (Head/Torso/LeftArm/RightArm/LeftLeg/RightLeg).
- Damage pipeline: base damage * zone multiplier * distance falloff -> armor absorption -> health/limb/bleed effects.
- Armor has durability and penetration factor.
- `WeaponController` pools impact VFX (`impactPoolSize = 10`, `impactLifetime = 1.4 s`), plays `WeaponData.fireSfx/reloadSfx/emptySfx/equipSfx` via `AudioService.PlayWeapon`, and asks `SurfaceComponent.Resolve(hit.collider)` for surface impact sounds.

## Health / injury
- `HealthComponent` tracks HP, armor, bleed, limb states, bandages; plays bandage start/complete sounds through `AudioService`.
- Arm injury: accuracy/recoil/reload penalties.
- Leg injury: speed/sprint/jump penalties, hobble animation flag.
- Bandage action: 5.0 s timed action, movement/fire restrictions, interrupted by damage/death; stops bleeding and restores partial limb function (not full HP).

## Modes
Implemented as rule objects (`IGameMode`/`GameModeController` subclasses):
- Competitive5v5 (bomb, rounds, sides)
- TeamDeathmatch
- FreeForAll
- SniperDuel
- TrainingBots
- Duel2v2
All modes run locally/bots unless a real networking backend is integrated. UI labels this honestly.

## Maps (8 runtime arenas)
- Layouts are authored in `Tools/ModelForge/maps.py` as 15×13 tile grids (4 m tiles → 60×52 m playable footprint + boundary walls). IDs: `DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro`.
- Per map the generator exports:
  - `Assets/_Project/Resources/Maps/<Id>.json` — runtime schema: `ground`, `environment` (fog/ambient/sun), `materials[]`, `boxes[]`, `cylinders[]`, `spawns[]` (team/x/y/z/yaw), `sites[]` (A/B), `lights[]`, `audio {ambienceKey, musicKey}`, `stats`.
  - `Assets/_Project/Models/Generated/Maps/<Id>/<Id>.obj+.mtl` — static inspection/preview mesh (runtime uses JSON, not the OBJ).
  - `Docs/Previews/Maps/<Id>.png`, `contact_maps.png`, `map_plans_topdown.png`.
- `MapRuntimeBuilder` builds at runtime: merges visual boxes/cylinders into one mesh chunk per material (static, GPU instancing enabled), creates primitive colliders with `SurfaceComponent` for collidable pieces, spawns `SpawnPoint`s + `BombSite`s, creates directional sun + fog/ambient, point lights, audio hooks (ambience key + `SurfaceComponent` tags for footsteps/impacts), and optionally bakes a runtime `NavMeshData` from the generated colliders (`NavMeshBuilder.CollectSources` + `BuildNavMeshData` → `NavMesh.AddNavMeshData`).
- Generated totals: 32,264 tris / 58,014 verts across 8 maps; 2,114 boxes, 143 cylinders, 515 colliders; 3–7 lights per map; 2 bomb sites per map.
- **Limits:** static geometry only (no doors, lifts, destructibles), no baked lightmaps/occlusion data, NavMesh is baked at scene load (load-time cost increases with collider count), no hand-placed cover tuning in Unity yet, visual/physics parity between JSON build and OBJ preview is not verified in Unity.

## Audio
- All audio is original procedural synthesis (`Tools/ModelForge/audio_synth.py`): 169 16-bit mono WAVs, 194.69 s, 7.27 MB — 161 files at 22,050 Hz (weapons, surface steps, UI, stingers, bomb, grenades, music) + 8 ambience loops at 16,000 Hz.
- `AudioSetup` editor menu (run after configs exist) sets import settings (Vorbis/CompressedInMemory for loops; ADPCM/DecompressOnLoad for short SFX), builds `Assets/_Project/Resources/Config/AudioLibrary.asset` (19 library clips, 8 ambience sets keyed by map ID, 9 surface sets with walk/run/jump/land arrays) and binds `fireSfx/reloadSfx/emptySfx/equipSfx` on the 19 `Weapon_<Id>.asset` files (the 3 grenade manifest entries are library-only, skipped by AudioSetup).
- `AudioService` (registered by `Bootstrapper`; `Resources/Config/AudioLibrary` is the default asset reference) owns: 1 music source, 1 UI source, 1 ambience source, and a 24-source pooled 3D SFX pool (`sfxPoolSize`). Optional `AudioMixer` with params `MasterVol/MusicVol/SfxVol/AmbienceVol/VoiceVol`; otherwise `AudioListener.volume` carries master volume only.
- Playback hooks: `MainMenuController` (menu music, UI click/open/select, quality/FPS select), `MatchManager` (match music, ambience by map ID, victory/defeat), `PlayerController` (surface footsteps walk/run, jump, land), `HealthComponent` (bandage start/complete), `WeaponController` (fire/reload/empty/equip, surface impact, empty click), `GrenadeController` (throw), `HudController` (hit-zone stinger: headshot/body armor/body), `MapRuntimeBuilder` (map ambience key), plus `AudioService` API for bomb/grenade events (`PlayBombPlant/Defuse/Tick/Explosion`, `PlayGrenadeExplode`, `PlaySmokeStart`, `PlayFlashBang`).
- **Limits:** no voice/radio lines, no audio occlusion/reverb zones, no auditioning in Unity (mix levels/latency unknown), `GrenadeController` explosion/smoke/flash hooks depend on gameplay events existing at runtime.

## Save data
JSON file in `Application.persistentDataPath`.
Stores settings, sensitivity, graphics preset, audio volumes, selected agent/loadout, local stats.

## Performance
- **URP asset** authored by `IronFront > Setup > 6. Optimization Setup` into `Assets/_Project/Settings/URP_Mobile.asset` + `URP_Renderer.asset` (URP 14.0.11):
  - Forward renderer, depth priming off, HDR off, depth/opaque textures off, terrain holes off.
  - Main light: per-pixel, shadows on, 1024 shadow map, 40 m shadow distance, 2 cascades; additional lights per-pixel, max 2 per object, no additional-light shadows, no soft shadows, no cookies.
  - MSAA disabled on the asset (per-preset values applied at runtime), render scale 0.9 base, SRP batcher on, dynamic batching off, LOD cross-fade off, StoreActions `Discard`, LDR color grading with 16³ LUT.
  - Assigned as Graphics default pipeline and to every quality level; Android player settings: IL2CPP, ARMv7+ARM64, OpenGLES3+Vulkan, ASTC, min SDK 24, Medium managed stripping, Linear color space.
- **Runtime presets** (`SettingsService.ApplyPreset`, applied from saved settings and menu changes): `QualitySettings` knobs + a runtime copy of the active URP asset (never dirties the project asset) with public URP 14 setters:

| Preset | Render scale | MSAA | Shadow distance | Cascades | Per-object add. lights | LOD bias | Target FPS |
|---|---:|---|---:|---:|---:|---:|---|
| Low | 0.75 | 1× (off) | 22 m | 1 | 1 | 0.7 | 30–144 (saved) |
| Medium | 0.9 | 1× (off) | 36 m | 2 | 2 | 1.0 | 30–144 (saved) |
| High | 1.0 | 2× | 52 m | 2 | 3 | 1.5 | 30–144 (saved) |
| Ultra | 1.0 | 4× | 72 m | 4 | 4 | 2.0 | 30–144 (saved) |

  Default target FPS is 60 when unset; vsync is forced off so `Application.targetFrameRate` is honoured. Anisotropic filtering, soft particles, realtime reflection probes and `QualitySettings` shadow/pixel-light values are also set. `SettingsService` requires an active URP asset at runtime for the URP-specific table (skipped otherwise); **all of this is untested in Unity**.
- **Weapon LODs**: 22 weapons × 3 levels (66 meshes): LOD1 57,057 tris (50.43% of LOD0), LOD2 22,988 tris (20.32% of LOD0); `LODGroup` screen-relative heights `0.55 / 0.22 / 0.06` built by `WeaponPrefabSetup`. Vertex-clustered LODs can lose small parts at LOD2.
- **Runtime pooling/merging**: impact VFX pool (10), audio 24-source pool, map visual geometry merged per material with static flags + GPU instancing, runtime NavMesh from colliders.
- **Not done / not measured**: no agent LODs, no baked occlusion culling or lightmaps, no device profiling (FPS/RAM/thermals), no dynamic resolution, no Addressables/asset stripping audit. Performance claims remain to be proven on target Android hardware.
