# Setup & Build (IronFront)

> **Honest status:** none of the editor menu items, runtime scripts, URP asset generation, audio import, map runtime build or Android build below has been executed inside Unity in the authoring sandbox (no Unity Editor available). They are written against Unity 2022.3 LTS + URP 14.0.11 + glTFast 6.18.0 APIs. Watch the Console after each step.

## 1) Open project
1. Install **Unity Hub** + **Unity 2022.3.62f3** (or compatible 2022.3 LTS).
2. Add Android Build Support (SDK/NDK/OpenJDK) via Unity Hub.
3. Open folder: `/IronFront`.
4. Let Unity import packages (URP 14.0.11, glTFast 6.18.0, AI Navigation 1.1.5, ...). First import may take a while (GLBs, OBJs, 169 WAVs).

## 2) Run the setup menu in order (Editor)
1. `IronFront > Setup > Create Base Scenes`
   - Creates `Boot.unity`, `MainMenu.unity` and 8 match scenes `Assets/_Project/Scenes/Maps/Match_<MapId>.unity` (`DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro`), and registers all 10 scenes in Build Settings in order (Boot → MainMenu → Match_*).
   - Each match scene gets `MapRuntime` (`MapRuntimeBuilder`, map ID, auto-build, runtime NavMesh), player rig/camera/weapons, `MatchManager` with `mapIdOverride`, basic HUD and EventSystem.
2. `IronFront > Setup > Create Default Config Assets`
   - Creates/updates ScriptableObjects under `Assets/_Project/Resources/Config/`: 19 `WeaponData` assets (AR/pistol/SMG/sniper/knife), 10 `AgentData`, 8 `MapData` (60×52 m), game modes. Grenades (Frag/Smoke/Flash) are handled by `GrenadeController` and have no `WeaponData` asset.
3. `IronFront > Setup > 3. Build Rigged Agent Prefabs & Animators`
   - Reads the imported agent GLBs + clips, builds 18-state `AnimatorController`s and `Agent_<Id>.prefab` (24-bone Generic rig, `AgentAnimationDriver`, `WeaponSocket`), assigns `AgentData.characterPrefab` (see `Docs/MODELS_AND_ANIMATIONS.md` §6).
4. `IronFront > Setup > 4. Build Weapon Prefabs & Materials`
   - Creates URP/Lit materials and 22 weapon prefabs from the generated OBJs, remaps materials, strips physics, builds `LODGroup` chains from `<Id>_LOD1.obj` / `<Id>_LOD2.obj` (heights 0.55 / 0.22 / 0.06), and assigns `weaponPrefab` / `viewModelPrefab` on existing `WeaponData` assets.
   - 22 prefabs are built (including grenades); only the 19 non-grenade `WeaponData` assets get references assigned.
5. `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)`
   - Reads `Assets/_Project/Audio/Generated/audio_manifest.json`; refreshes 169 WAV import settings (Vorbis/CompressedInMemory for music + ambience loops; ADPCM/DecompressOnLoad for short SFX); creates `Assets/_Project/Resources/Config/AudioLibrary.asset` (19 library clips, 8 ambience loops, 9 surface sets); binds `fireSfx/reloadSfx/emptySfx/equipSfx` on the 19 `Weapon_<Id>.asset` files.
   - Expected Console line: `169 clips imported (0 missing)`, `8 ambience loops`, `9 surfaces`, `weapon SFX bound on 19 weapons (3 grenade entries are library-only)`.
   - Run **Create Default Config Assets** first, otherwise weapon assets are missing and the tool logs a warning.
6. `IronFront > Setup > 6. Optimization Setup`
   - Creates `Assets/_Project/Settings/URP_Renderer.asset` + `URP_Mobile.asset` (URP 14; Forward, HDR off, MSAA off on asset, render scale 0.9, 1024 shadow map, 2 cascades / 40 m, max 2 additional lights per object, no additional-light shadows/soft shadows/cookies, SRP batcher on, dynamic batching off, depth/opaque textures off, LOD cross-fade off, Discard store actions, LDR 16³ LUT).
   - Assigns `URP_Mobile.asset` as Graphics default pipeline and to every quality level (both via API and `ProjectSettings/*.asset` SerializedObjects).
   - Sets Android Player settings: IL2CPP scripting backend, ARMv7 + ARM64, OpenGLES3 + Vulkan, ASTC texture compression, min SDK 24, Medium managed stripping, Linear color space.
   - Sets Low mesh compression on generated weapon OBJ files and reimports them (run this **after** step 4; prefab mesh references survive reimport, but verify no material remap warnings in the Console).
   - Also run this before the first Play session so URP/Lit shaders render the generated materials instead of falling back to the built-in pipeline.
7. Optional: `IronFront > Setup > Validate Generated Model Set` — checks 10 agents (OBJ+MTL+GLB) and 22 weapons (OBJ+MTL) exist on disk.

> The GLBs are imported by **Unity glTFast 6.18.0**, pinned in `Packages/manifest.json` (Unity 2022.3). Wait for package resolution, GLB import and script compilation to finish before running the setup steps.
> If the Console shows compile errors, fix those first — none of the C# in this repo has been compiled in Unity yet.

Then check/adjust references:
- `Boot/Bootstrapper`: optional `AudioService` prefab (leave empty to auto-create one; `AudioService` loads `Resources/Config/AudioLibrary` automatically if its `library` field is empty).
- `MainMenu/MainMenuController`: panels/buttons/texts/preview spawn; quality/FPS controls call `SettingsService.SetQualityPreset/SetFps`.
- `Match_* / Player`: camera root, weapon mount, health/weapon refs (already wired by `Create Base Scenes`; tune per prefab).
- `Match_* / MapRuntime`: `mapId`, `autoBuildOnAwake`, `bakeNavMesh`, `mergeMeshesByMaterial`.
- `Match_* / HUDCanvas`: bind HUD texts/icons.
- Spawned bot prefabs: add `BotController` with `animationDriver` pointing to the prefab's `AgentAnimationDriver` (optional; AI works without it).
- Optional: create an `AudioMixer` with exposed parameters `MasterVol`, `MusicVol`, `SfxVol`, `AmbienceVol`, `VoiceVol` and assign it to `AudioService.mixer` for per-bus volume control; without it only `AudioListener.volume` (master) is applied.

## 3) Generated and custom assets
- **Agents**: 10 × OBJ+MTL and rigged/animated GLB under `Assets/_Project/Models/Generated/Agents/` (191,152 verts / 226,846 tris total; Ranger has the single detailed hero face, 25,755 verts / 32,376 tris).
- **Weapons**: 22 × LOD0/LOD1/LOD2 OBJ+MTL under `Assets/_Project/Models/Generated/Weapons/` (113,140 / 57,057 / 22,988 tris), `lod_manifest.json`.
- **Maps**: 8 runtime JSONs in `Assets/_Project/Resources/Maps/` + OBJ/MTL + previews under `Assets/_Project/Models/Generated/Maps/` and `Docs/Previews/Maps/`.
- **Audio**: 169 procedurally synthesised WAVs in `Assets/_Project/Audio/Generated/` (7.27 MB) + `audio_manifest.json` + waveform QA sheets.
- Replace or extend them with your own original/imported assets following `Docs/ASSET_SPECS.md`.
- Still missing for a production release: textures/UVs/normal maps, FPS arms/hands viewmodel, authored first-person weapon animations, agent LODs, separate weapon parts, baked lighting/occlusion, voice/radio audio, UI art wiring, real online multiplayer backend.

## 4) Android local build
1. Run step 6 (`Optimization Setup`) first; it sets most Player settings below.
2. `File > Build Settings` -> Android -> Switch Platform.
3. Verify `Player Settings`:
   - Company/Product: IronFront; Package: `com.ironfront.game`; Orientation: Landscape.
   - Min API 24+, Target latest installed; Scripting Backend: IL2CPP; Target Architectures: ARMv7 + ARM64 (use ARM64 only for a smaller Play Store build once ARMv7 is not needed).
   - Graphics APIs: OpenGLES3, Vulkan; Texture compression: ASTC; Managed Stripping Level: Medium; Color Space: Linear.
   - Active Input Handling: both or Input Manager (old) if the legacy `Input` fallback is used by `PlayerInputMobile`.
4. Verify Build Settings scene list: `Create Base Scenes` registers `Boot`, `MainMenu`, then the 8 `Match_<MapId>` scenes in that order via `EditorBuildSettings.scenes` (check File > Build Settings after running it; if the list is empty, add `Assets/_Project/Scenes/Boot/Boot.unity`, `Assets/_Project/Scenes/MainMenu/MainMenu.unity`, `Assets/_Project/Scenes/Maps/Match_*.unity` manually in that order).
5. Build APK (or AAB for Play Store).

## 5) GitHub Actions build
1. Push this project to a GitHub repo. The repository root **is** the Unity project root (`Assets/`, `Packages/`, `ProjectSettings/`, `Tools/`, `Docs/` and `.github/workflows/` all live at the top level).
2. Add repository secrets `UNITY_USERNAME` (the e-mail of a free Unity ID) and `UNITY_PASSWORD` in repo Settings > Secrets and variables > Actions.
   - `android-build.yml` installs Unity 2022.3.62f3 + Android Build Support with `buildalon/unity-setup@v3` (official Unity CLI, no Unity Hub, no `.ulf`), activates a Personal license with `buildalon/activate-unity-license@v3`, runs `IronFront.Editor.CiBuild.BuildAndroid` via `buildalon/unity-action@v4` (configs -> scenes -> audio -> prefabs -> URP/Android settings -> APK) and uploads `build/Android/IronFront.apk`.
   - Manual personal `.alf` activation is no longer offered by Unity; the account-based activation above is used instead.
3. Run workflow `Android APK Build` manually (workflow_dispatch) or push a change under `Assets/`, `Packages/` or `ProjectSettings/`.
4. Download artifact `IronFront-Android-APK` (plus `Unity-Android-Build-Log` for diagnostics).
5. `validate.yml` runs structure checks and the Python content checks (`maps.py --check`, `audio_synth.py --check`, `anim_check.py`, `lod.py --check`).

## 6) Install APK on Android
- Copy APK to phone and install (allow unknown sources), or use:
  `adb install -r IronFront.apk`

## Honest limitations of this repo state
- Core gameplay code and architecture are present; scenes/configs/prefabs/audio library/URP asset are generated by the editor menu items above.
- Generated original content (not fabricated “AAA” claims): 10 agents with shaped anatomy + 24-bone rig + 18 baked clips in GLB (Khronos-validated, 0 issues; Ranger hero face), 22 weapons with 3 LOD levels, 8 runtime arenas, 169 procedural WAVs, preview images in `Docs/Previews/`.
- **Not verified in Unity in the authoring sandbox:** C# compile, glTFast import, all menu items (3/4/5/6 + base scenes/configs), URP asset creation & rendering, Animator playback, LOD switching, audio import/playback, runtime map build + NavMesh bake, and Android build. Do a Console check after every step.
- Runtime map scenes are generated from JSON at load; there are no baked lightmaps/occlusion/NavMesh assets in the repo.
- Still missing for a production release: textures/UVs/normal maps, FPS arms viewmodel + authored animations, agent LODs, separate weapon parts, baked lighting, voice/radio audio, UI art wiring, real online multiplayer (interface/stub only, no fake online).
