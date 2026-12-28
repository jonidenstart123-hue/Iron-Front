# Test Checklist

> Status legend: `[x]` = executed in the authoring sandbox (Python/Node checks only); `[ ]` = **not yet verified** — requires Unity Editor / Play Mode / Android device.

## Already verified outside Unity (Python / Node, current files)
- [x] Khronos `gltf-validator` 2.0.0-dev.3.10 on all 10 agent GLBs (after the model-improvement regeneration): **0 errors, 0 warnings, 0 infos, 0 hints**; report `Docs/glb_validation_khronos.json` byte sizes match the 10 GLBs on disk and `manifest.json`.
- [x] `python3 Tools/ModelForge/anim_check.py`: all leg/arm IK targets reachable on every frame of all 18 clips (tolerance 2 mm); `Fire`, `Reload`, `WeaponSwitch`, `Inspect`, `HitReaction` at t=0 and t=1 match `Aim` t=0 (worst bone rotation 0.0000°, hips translation 0.00 mm). IK/seam math check only — does not replace Play Mode review.
- [x] `python3 Tools/ModelForge/lod.py --check`: 22 weapons, 66 meshes (LOD0/LOD1/LOD2 OBJ+MTL), 0 problems; LOD0 113,140 tris → LOD1 57,057 (50.43% of LOD0, 49.57% saved) → LOD2 22,988 (79.68% saved); every LOD material exists in the LOD above; `lod_manifest.json` totals consistent.
- [x] `python3 Tools/ModelForge/maps.py --check`: 8 maps OK (DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro); runtime JSON + OBJ/MTL files exist; `validate_map` passes for every map (BFS reachability of CT/T spawns, A/B sites and FFA spawns from CT spawn; spawn/site clearance against colliders). Generated totals: 32,264 tris, 58,014 verts, 2,114 boxes, 143 cylinders, 515 colliders; each map has 2 bomb sites, 3–7 lights, 4 T spawns, 8 FFA spawns, 8–9 CT spawns.
- [x] `python3 Tools/ModelForge/audio_synth.py --check`: 169 entries, 0 problems, 7.27 MB (every file exists, duration matches the manifest within 2 ms, peak within 0.05–0.999). A separate header inspection confirmed 169 valid 16-bit mono PCM WAVs: 161 × 22,050 Hz (weapons, surface, stingers, bomb, grenades, UI, music) + 8 × 16,000 Hz (ambience); manifest counts: library 19, ambience 8, surfaces 9, weapons 22. Objective waveform/file checks only — not an audition.
- [x] `python3 Tools/ModelForge/generate_all.py`: manifest totals match files on disk (10 agents: 191,152 verts / 226,846 tris; 22 weapons: 118,678 verts / 113,140 tris; Ranger 25,755 verts / 32,376 tris; 29 materials).
- [x] Visual QA sheets regenerated with fixed headers/stat lines: `Docs/Previews/contact_agents_{roster,ct,t,posed}.png`, `Docs/Previews/Agents/*.png`, `Docs/Previews/Faces/ranger_face_sheet.png`, `Docs/Previews/Maps/map_plans_topdown.png`, `Docs/Previews/Audio/audio_sfx.png`, `Docs/Previews/Audio/audio_weapons.png`, `Docs/Previews/LOD/lod_compare.png` (software-rasterized/plotted, not Unity screenshots).

## FPS-only camera (critical)
- [ ] No third-person camera object active during gameplay.
- [ ] Camera stays at eye level in walk/run/jump/crouch/fire/ADS/reload/hit/death.
- [ ] Only FPS arms + weapon visible to local player camera.
- [ ] Full body exists but is hidden from local camera layer / shown to others.

## Player
- [ ] Move/jump/crouch/sprint work on touch + editor keys.
- [ ] Look sensitivity and ADS sensitivity apply.
- [ ] No camera clipping through walls (near clip/collider setup).

## Weapons
- [ ] Fire rate, damage, recoil, spread differ per weapon.
- [ ] Reload uses mag/reserve correctly.
- [ ] Empty mag blocks fire, plays empty click, and can reload.
- [ ] Hit marker appears on hit.
- [ ] Weapon switch works (1/2/3).
- [ ] Impact VFX pool (10 entries, 1.4 s lifetime) shows bullet impacts without leaking objects on repeated fire.

## Health / damage
- [ ] Head/torso/arm/leg hitboxes take different damage.
- [ ] Armor absorbs partial damage and degrades.
- [ ] Bleeding starts on heavy/unarmored hits and drains HP.
- [ ] Leg injury slows movement / blocks sprint+jump when critical.
- [ ] Arm injury increases spread / reload time.
- [ ] Bandage takes exactly 5 s, blocks shooting, interrupts on hit, restores partial limb state, stops bleeding.

## AI
- [ ] Bot patrols, detects player, chases, attacks, reloads, dies.
- [ ] Bot death grants score.
- [ ] On every `Match_<MapId>` scene, the runtime-baked NavMesh is valid and bots path around cover instead of falling back to direct movement (Console warnings from `MapRuntimeBuilder.BakeNavMesh` mean fallback).

## Generated models, rig & animations (verify in Unity — not yet run in sandbox)
- [ ] UPM resolves `com.unity.cloud.gltfast` 6.18.0 and `com.unity.render-pipelines.universal` 14.0.11; all 10 GLBs import without console errors and expose 18 `AnimationClip` sub-assets with names matching the clips.
- [ ] `IronFront > Setup > 3. Build Rigged Agent Prefabs & Animators` builds 10 controllers + 10 prefabs, logs 18/18 states per agent and finds `Hand.R`.
- [ ] In Play Mode / Animation window: all 18 clips play; looping vs one-shot behavior is correct (glTFast marks all clips looping by default; the setup tool resets flags).
- [ ] One-shots Fire, Reload, WeaponSwitch, Inspect, HitReaction blend from/to Aim without a visible pop (start/end poses are seam-checked in Python, crossfade timing is not).
- [ ] Reworked clips read correctly in engine: Jump/Fall clear the frame, Death ends flat on the floor without the body sinking through it, Victory rifle stays clear of the head, Defeat/Bandage hands do not clip the torso.
- [ ] Skinning deforms cleanly at shoulders, elbows, hips, knees (no collapsed/exploded vertices) in Unity.
- [ ] **Ranger hero face:** torso/head renders with the sculpted face (brow, layered eyes, nose, cheekbones, lips, chin, ears, stubble, scar); boonie brim does not clip the forehead/eyes; face stays rigidly attached during all 18 clips (Head weights); the other 9 agents still use stylised simple faces; Ranger does not look broken/over-scaled in the roster. Compare with `Docs/Previews/Faces/ranger_face_sheet.png`.
- [ ] Materials render correctly in URP (flat colors, no pink shaders); tune per-weapon `WeaponSocket` offsets.
- [ ] `AgentAnimationDriver` + `BotController.animationDriver` drive bot states visibly in a match scene.

## FPS weapon view model + weapon LODs (verify in Unity — not yet run in sandbox)
- [ ] `IronFront > Setup > 4. Build Weapon Prefabs & Materials` creates 22 prefabs + weapon materials; Console shows no unmapped material slots (for any weapon, including LOD1/LOD2 materials).
- [ ] Each `Weapon_<Id>.prefab` has a `LODGroup` with 3 `LOD` entries: LOD0 `<Id>` mesh, LOD1 `<Id>_LOD1`, LOD2 `<Id>_LOD2`, heights 0.55 / 0.22 / 0.06 (verify in Inspector; LODGroup may report a warning if a renderer has no `MeshFilter`/materials).
- [ ] In Scene/Game view the weapon visibly switches LOD0 → LOD1 → LOD2 with distance; LOD2 silhouettes of AKR, M4A1, AWM, P350 (and all others) are acceptable in first person (clustered LODs can lose sights/muzzle details; compare `Docs/Previews/LOD/lod_compare.png`).
- [ ] Equipping slot 1/2/3 spawns only the active weapon under `WeaponMount`; previous view model is destroyed; the weapon does not block shots (colliders disabled).
- [ ] Weapon appears lower-right in hip pose, centres on ADS (`adsPosition`) with FOV zoom; hip/ADS defaults tuned per class if needed.
- [ ] Firing produces a visible kick, reloading dips/tilts the weapon, movement bobs it, look input sways it.
- [ ] Knife and sniper ADS poses look acceptable (may need manual offset tuning in `WeaponViewModel`).

## Optimization / quality presets (verify in Unity — not yet run in sandbox)
- [ ] `IronFront > Setup > 6. Optimization Setup` creates `Assets/_Project/Settings/URP_Renderer.asset` and `URP_Mobile.asset`; Console shows `Optimization setup finished` with 0 errors.
- [ ] `URP_Renderer.asset` has `Rendering Mode = Forward`, depth priming disabled, `PostProcessData` assigned (not missing); `URP_Mobile.asset` Inspector shows HDR off, MSAA disabled, render scale 0.9, 1024 main shadow map, 2 cascades, 40 m shadow distance, 2 additional lights per object, additional-light shadows off, SRP batcher on, dynamic batching off, depth/opaque textures off, LOD cross-fade off.
- [ ] `Project Settings > Graphics > Scriptable Render Pipeline Settings` and every `Project Settings > Quality` level reference `URP_Mobile.asset`; no pink materials in Game view after switching to URP.
- [ ] `Optimization Setup` reimported 66 weapon OBJ files with Low mesh compression; weapon prefabs still reference meshes/materials and LODGroups (re-run step 4 if references break, then check Console).
- [ ] Android Player settings after step 6: IL2CPP, ARMv7 + ARM64, OpenGLES3 + Vulkan, ASTC, min SDK 24, Medium stripping, Linear color space.
- [ ] Menu quality presets Low/Medium/High/Ultra visibly change render scale (0.75 / 0.9 / 1.0), MSAA (off / off / 2× / 4×), shadow distance (22 / 36 / 52 / 72 m), cascade count (1 / 2 / 2 / 4), per-object additional lights (1 / 2 / 3 / 4), LOD bias and anisotropic filtering; `AudioService`/`SettingsService` log no errors.
- [ ] FPS cap (30–144; default 60) is honored on device (vsync off); confirm the runtime-cloned URP asset really switches the pipeline at runtime and does not dirty `URP_Mobile.asset` in the Editor.
- [ ] On a real Android device: measure frame time/FPS, memory, thermals on at least one Low preset run; none of this has been profiled yet.
- [ ] No per-frame GC allocations in WeaponController/AudioService/MapRuntimeBuilder during sustained firing/movement (Profiler).

## CI-verified baseline (commit `7fd98b0`, 2026-12-28)
- [x] Unity 2022.3.62f3 CI compiled all scripts (0 errors, 13 build warnings), ran the full setup chain and built `IronFront.apk` (44.6 MB artifact zip, 45.7 MB APK) with 12 scenes: Boot, MainMenu + 10 match scenes.
- [x] `DefaultConfigCreator` created configs; `ProjectSetupMenu` created Boot/MainMenu/10 match scenes; `AudioSetup` imported 169 clips (0 missing); `AgentRigSetup` built 10 rigged agent prefabs (18 states each, 203/203 material slots remapped to generated URP/Lit materials); `WeaponPrefabSetup` built 22 weapon prefabs using 381 generated URP materials; `OptimizationSetup` created `URP_Mobile.asset` and applied Android settings.
- [x] Previous runs `9f89f30` and `c72368d` also built (`c72368d`: PBR albedo/normal textures + UVs + `_NORMALMAP` variant keeper). In the `7fd98b0` APK the glTFast Built-In material GUI/shader is gone and agents reference URP/Lit materials.
- [ ] Everything below is **not yet verified at runtime** (no device attached during authoring): install `IronFront.apk` on the phone and check.

## Main menu + HUD + bots (verify on device)
- [ ] Boot → MainMenu opens without exceptions; top bar `INVENTORY | LOADOUT | PLAY | STORE | NEWS` with `PLAY` highlighted; left ARMORY PASS / NEW & POPULAR; right roster list; center 3D agent (visible, URP/Lit palette materials — not missing/invisible) holds selected weapon on the MenuDiorama stage.
- [ ] Diorama stage: sandstone plaza, gate, palace dome, market stalls, crates, palms, string lights visible; warm fog/sun/ambient lighting; no pink/missing material surfaces; agent framed by the camera, feet near the lower third; subtle camera drift/sway alive; no obvious load hitch (procedural textures generated at startup).
- [ ] Tabs switch panels (INVENTORY / LOADOUT / PLAY / STORE / NEWS) with hover/press highlights and animations; settings modal opens/slides and applies quality/FPS/sensitivity/volume values; mode/map/agent/weapon selectors update dock text, thumbnails and persist after returning to menu.
- [ ] PLAY starts the selected map/mode/agent; scene loads Sandstone by default; match music + map ambience start.
- [ ] Touch HUD: joystick moves, right-side drag looks around, fire/aim/jump/crouch/reload/interact/bandage/weapon-slot/grenade buttons respond; pause overlay appears and freezes input; result screen shows and returns to menu.
- [ ] Bots spawn with rigged models + weapons (not capsules unless prefab missing), navigate around walls via NavMesh, aim/shoot/reload, can be damaged/killed via hitboxes, respawn per mode, and round ends with CT win when all bots are dead.
- [ ] No NullReferenceException/exception spam in `adb logcat` while in menu and in a match.

## Maps — 10 runtime arenas + MenuDiorama (verify on device/Unity — not yet run)
- [ ] `IronFront > Setup > Create Base Scenes` creates Boot, MainMenu and 10 `Match_<MapId>` scenes: Sandstone, Mirage, DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro.
- [ ] After `Create Base Scenes`, File > Build Settings lists Boot, MainMenu and all 10 `Match_<MapId>` scenes in order (registered via `EditorBuildSettings.scenes`; add manually if the list is empty). CI log for `9f89f30` confirms 12 scenes built.
- [ ] Sandstone: sandstone buildings, narrow streets, courtyards, arches, balconies, stairs, passages; two main attack directions plus alternatives; height/cover control; CT/T spawns separated; A/B sites reachable; PBR brick/slab/wood/metal textures visible and tiling across walls/floors; no pink surfaces.
- [ ] Mirage: dense city blocks, central plaza, courtyards, arches, stairs, narrow corridors, sandstone elements, multiple height levels; A/B sites with cover/crates; flanking routes and mid control; textures/normal maps render.
- [ ] Legacy 8 maps still load and are traversable (DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro).
- [ ] In each Match scene: `MapRuntimeBuilder` builds geometry before `MatchManager.Start`; per-material mesh chunks appear with the right palette; sun, ambient, fog and point lights match the map theme; no missing-material/pink surfaces.
- [ ] `ProceduralMaterials` runs without `fell back to flat color` warnings; `_NORMALMAP` variant renders lit normal detail (else check the Resources keeper material was generated by step 6).
- [ ] Colliders match visible walls/crates; player cannot leave the 60×52 m bounds or fall through the floor; `SurfaceComponent` gives different footstep/impact sets on concrete/metal/wood/sand/snow/dirt/water/glass.
- [ ] CT/T/FFA spawn points exist (Sandstone 8/4/8; Mirage 4/4/8; DustTown 9/4/8; others 8/4/8) and the player/bots spawn on the floor, not inside geometry; spawn orientation faces the play area.
- [ ] A/B bomb sites are present and reachable; plants/defuses work near them in Competitive mode.
- [ ] Runtime NavMesh bake completes per map without warnings; bots navigate around obstacles.
- [ ] Map ambience key triggers the correct loop (desert wind, terminal hall, factory hum, city air, snow wind, port waves, garden, metro rumble) and match music starts.
- [ ] Load cost/memory per map on device is acceptable; map JSONs are in `Resources` so all 10 + MenuDiorama are included in the build.
- [ ] No stuck spots / out-of-bounds gaps in any map (bot-path walkthrough).

## Audio (verify in Unity — not yet run in sandbox)
- [ ] `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)` reports `169 clips imported (0 missing)`, `8 ambience loops`, `9 surfaces`, `weapon SFX bound on 19 weapons (3 grenade entries are library-only)`; `Assets/_Project/Resources/Config/AudioLibrary.asset` exists with all clip fields assigned.
- [ ] Import settings: long loops (menuMusic, matchMusic, 8 ambience) are Vorbis/CompressedInMemory/streaming as intended; short SFX are ADPCM/DecompressOnLoad; audio loads without errors on Android.
- [ ] In Play Mode: menu music loops; UI click/open/select play; match music starts and victory/defeat stingers play; ambience loop for selected map plays; volume sliders mute/scale correctly (with no mixer assigned master only).
- [ ] Footsteps vary by surface for walk/run and land/jump; weapon fire/reload/empty/equip clips match weapon class; empty click plays when the magazine is empty; surface impacts play at hit points; hit-zone stingers differ for headshot/armored/body; grenade throw and bomb hooks fire where gameplay triggers them.
- [ ] No clipping/pops on loops, no silent clips, no obvious latency on Android touch-to-fire; overall loudness is balanced between music, ambience, weapons and UI (requires listening in Unity/device — not tested).

## Modes/UI
- [ ] Main menu buttons switch panels and start match.
- [ ] Mode/map/agent selection persists.
- [ ] HUD shows HP/armor/ammo/timer/score/messages.
- [ ] Inventory shows the 10 agents / 22 weapons with previews and descriptions.
- [ ] Leaving a match and re-entering keeps services/events consistent (`GameEvents.ClearAll` on cold start, re-subscribed in `OnEnable`).

## Android
- [ ] Landscape only.
- [ ] Touch controls usable on phone/tablet.
- [ ] 30/60 FPS stable on target device.
- [ ] APK installs, launches, reaches MainMenu and enters a match.
