# IronFront — Generated Models, Rig, Animations, LODs, Hero Face, Maps & Audio

Original, procedurally generated content made by `Tools/ModelForge/` (pure Python stdlib, no Blender, no third-party assets). No geometry, textures, rigs, animations, maps or audio were copied from Standoff 2 or any other game.

> **Honest status**
> - Meshes, skinning data, 18 animation clips and GLB files are really generated and present in the repo; so are weapon LODs (44 extra meshes), Ranger's hero face geometry, 8 runtime map JSONs + OBJ/MTL and 169 WAVs.
> - All 10 agent GLBs (including the regenerated Ranger with hero face, 1,739,152 bytes) pass the Khronos `glTF-Validator` (`2.0.0-dev.3.10`) with **0 errors, 0 warnings, 0 infos, 0 hints** (report: `Docs/glb_validation_khronos.json`). That validates file/structure correctness, **not** artistic quality.
> - The animation polish pass is validated in Python by `python3 Tools/ModelForge/anim_check.py`: all leg/arm IK targets are reachable on every frame of all 18 clips, and the five weapon one-shots start/end on the exact `Aim` frame-0 pose. This checks procedural math and pose continuity, **not** how the clips read in Unity.
> - Python checks pass for the new content: `lod.py --check` (22 weapons, 66 meshes, 0 problems), `maps.py --check` (8 maps OK), `audio_synth.py --check` (169 entries, 0 problems, 7.27 MB). These are structural/statistical checks — no Unity import, LOD switch, map build or audio audition has been run.
> - The Unity-side import, editor menu items (prefabs/Animators, LODGroups, audio library, URP asset, map scenes), runtime map build/NavMesh bake, audio playback and Android build have **not** been executed in this sandbox (no Unity Editor available). Scripts target Unity 2022.3 + URP 14.0.11 + glTFast 6.18.0 and must be verified in Unity.
> - Visual previews in `Docs/Previews/` are rendered by a custom software rasterizer or plotted by Python (waveforms/plan grids); they are QA previews, not Unity screenshots.

---

## 1. Agents (10)

Location per agent: `Assets/_Project/Models/Generated/Agents/<Name>/`
- `<Name>.obj` + `<Name>.mtl` — static bind-pose mesh (A-pose), flat PBR material colors.
- `<Name>.glb` — skinned + animated glTF 2.0 binary (24-joint skeleton, 18 clips).
- `manifest.json` in `Assets/_Project/Models/Generated/` lists counts, bounds, materials, rig and GLB data for all 32 models.

| Agent | Team | Verts | Tris | Height | GLB size | Headgear / silhouette |
|---|---|---|---:|---:|---:|---|
| Viper | CT | 18,331 | 21,196 | 1.87 m | 1.34 MB | helmet + visor, heavy vest |
| Ghost | CT | 17,885 | 21,348 | 1.86 m | 1.32 MB | hood + goggles, light rig |
| Ranger | CT | **25,755** | **32,376** | 1.87 m | **1.74 MB** | **hero face**, boonie hat, backpack + bedroll |
| Falcon | CT | 19,728 | 23,136 | 1.88 m | 1.42 MB | cap + headset, compact pack |
| Titan | CT | 19,007 | 22,068 | 1.88 m | 1.38 MB | heavy helmet, pauldrons, bulk armor |
| Shadow | T | 16,321 | 19,752 | 1.86 m | 1.24 MB | balaclava, compact stealth rig |
| Rogue | T | 16,877 | 19,978 | 1.88 m | 1.27 MB | beanie + bandana, hoodie, chest rig |
| Nomad | T | 18,081 | 20,896 | 1.86 m | 1.33 MB | wrapped shemagh, backpack, bedroll |
| Hunter | T | 19,577 | 22,920 | 1.87 m | 1.41 MB | wide-brim boonie, poncho |
| Reaper | T | 19,590 | 23,176 | 1.88 m | 1.41 MB | hood + skull mask, long coat, heavy vest |
| **Total** | | **191,152** | **226,846** | | **13.85 MB** | 10 distinct silhouettes, 17–29 materials each |

**Anatomy / modeling upgrades already in the meshes**
- Shaped anatomy rather than tubes: broader deltoid caps and fuller upper arms/forearms, quadriceps and hamstring masses on the thigh, gastrocnemius calf bulge, shaped torso/chest/back/pelvis with a stand collar, bloused trouser folds over the boot collar.
- Articulated hands with glove shell, palm pad, wrist guard, knuckle plates, three-segment fingers and opposed thumb.
- Layered gear: vest/plate carrier with MOLLE webbing and side tabs, segmented heavy-vest tasset skirt, pouches, belts with keeper loops, articulated knee pads with hinge rivets, boots with rubber mudguard/toe cap and laced eyelets, packs with lid and side bottle pockets, bedrolls, per-agent headgear, masks, hoods, coats and accent panels.
- Refined simple faces on the nine non-hero agents (shallower eye sockets/lids, softer brows, subtle two-part lips, tailored beard/goatee/camo-paint/bandana variants); Ranger remains the only fully sculpted hero face.
- Original designs only; all names/materials/silhouettes are IronFront's own.
- Helmet accent stripe is seated on the helmet crown: it now follows the heavy-helmet scale (previously it floated above Titan's helmet and was buried inside Viper's).
- **Ranger hero face (new):** Ranger is the project's single fully sculpted face — brow ridge/glabella, layered eyeballs (sclera, hazel iris, pupil, catch-light) under sculpted lids and brows, full nose (bridge, dorsum, tip, alae, nostrils, columella), cheekbones/hollows/nasolabial folds, two-part lips with bow/highlight/seam, chin/jawline, ears (helix/concha/tragus/lobe), 5 o'clock stubble and an old cheek scar. All additions are built on the shared cranium/jaw so they stay 100% Head-weighted; the boonie brim was raised/shaped to clear the face. The other 9 agents keep stylised simple faces. See §8.

**Known modeling limits**
- Stylized low/medium-poly (16.3k–19.7k verts / 19.8k–23.2k tris for the 9 standard agents; Ranger 25.8k verts / 32.4k tris with hero face); not sculpted AAA characters.
- No UVs, no textures, no normal maps, **no agent LOD meshes** (weapon LODs only). Materials are flat-color PBR slots (base color, metallic, roughness) mapped to URP/Lit; the hero face reads through geometry and flat material zones, not textures.
- Only Ranger has a detailed face; the other nine use the simple stylised face. No facial rig/blend shapes (the face is part of the Head-weighted mesh).

---

## 2. Rig

Defined in `Tools/ModelForge/rig.py`, exported as a standard glTF 2.0 skin inside each `<Name>.glb`.

- **24 joints, 21 weighted** (`Root`, `Shoulder.L`, `Shoulder.R` are organizational/pivot joints with no skin weights).
- Hierarchy:
  `Root → Hips → Spine → Chest → Neck → Head`
  `Chest → Shoulder.L/R → UpperArm → LowerArm → Hand → Fingers`
  `Hips → UpperLeg.L/R → LowerLeg → Foot → Toe`
- **Bind pose:** the generated A-pose (arms angled out, elbows slightly bent, fingers curled) is stored both as node rest transforms and inverse bind matrices.
- **Skinning:** region/mark-driven weights from the mesh generator (body parts, gear and hands are tagged with their bone/region), normalized, **≤ 4 influences per vertex**, exported as `JOINTS_0` (UNSIGNED_BYTE VEC4) + `WEIGHTS_0` (FLOAT VEC4).
- **Sockets** are documented in GLB `extras.sockets`: `RightHand` (`Hand.R`), `LeftHand` (`Hand.L`), `Head`, `Back` (`Chest`), `Muzzle` (`Hand.R`). A real `Hand.R` / `Hand.L` bone exists for attachment.
- **All clips are in-place**: `Root` is never animated; `Hips` carries translation (bob, crouch, jump arc). Game code is expected to move the character/capsule.
- GLB structure: node 0 mesh node (`mesh:0, skin:0`), nodes 1..24 bones, scene `Agent_<Name>` with both root nodes; `Rotation` channels for all 24 bones + `Hips` translation; LINEAR interpolation.

---

## 3. Animation clips (18, baked at 30 fps)

Defined in `Tools/ModelForge/animations.py`; poses are procedurally authored (Euler/FK for spine, arms and swings, analytic 2-bone IK for planted legs and two-handed weapon holds, weapon-space targets for weapon clips). Each clip is baked into every agent GLB.

| # | Clip | Duration | Frames | Loop | What it shows |
|---:|---|---:|---:|---|---|
| 1 | Idle | 2.0 s | 60 | yes | Relaxed weight-shift stance, breathing chest, counter-swaying shoulders, drifting hands, slow head scan |
| 2 | Walk | 1.0 s | 30 | yes | Full walk cycle: heel strike → foot roll → toe-off, pelvis yaw with counter-rotating spine, relaxed arm swing |
| 3 | Run | 0.7 s | 21 | yes | Forward-leaning run with flight phase, knee drive, heel kick and bent pumping arms |
| 4 | Sprint | 0.6 s | 18 | yes | Deep forward lean, long stride, high knee drive, strong bent-arm pump |
| 5 | Jump | 0.8 s | 24 | no | Load down → explosive launch → tucked airborne arc (lead-knee tuck, asymmetric arm drive) → landing absorb → recover to standing |
| 6 | Fall | 1.0 s | 30 | yes | Airborne loop: torso pitched, lead knee tucked high, trailing leg bent and wider, arms out for balance, limbs drift/pedal, eyes on the landing spot |
| 7 | CrouchIdle | 2.0 s | 60 | yes | Low crouch on the shared aim anchor, rifle shouldered, gentle breathing sway |
| 8 | CrouchWalk | 1.1 s | 33 | yes | Low tactical crouch-walk with planted heel-to-toe feet while the rifle stays up |
| 9 | Aim | 2.0 s | 60 | yes | Canonical shouldered aim anchor: staggered stance (left foot forward, right heel raised), two-hand IK grip, breathing sway |
| 10 | Fire | 0.3 s | 9 | no | Recoil impulse out of the aim anchor: weapon kicks up/back, shoulders and chest rock, hips give, settles back onto the exact aim pose |
| 11 | Reload | 2.0 s | 60 | no | Rifle cants, right hand leaves the grip, travels to the belt, seats a fresh mag, taps and returns to the grip; torso and head track the hands |
| 12 | WeaponSwitch | 0.8 s | 24 | no | Rifle dips to the right hip, left hand opens to the left hip, body dips and reaches, then snaps back to the shoulder |
| 13 | Inspect | 1.6 s | 48 | no | Lifts and rolls the rifle to inspect it, head follows, then re-shoulders |
| 14 | HitReaction | 0.5 s | 15 | no | Torso flinches and twists, hips give, weapon dips, recovers to the aim pose |
| 15 | Death | 1.5 s | 45 | no | Hit snap → knees buckle → falls onto the back → chest/head bounce → settles: left leg slides out, right foot stays planted with knee up, arms come to rest on the floor |
| 16 | Victory | 2.0 s | 60 | yes | Rifle thrust high in the right hand and pumped twice, chest out, chin up, left fist on the hip, whole body bouncing with the pump |
| 17 | Defeat | 1.5 s | 45 | no | Hands come from the sides to rest on the hips, shoulders sag, head drops with a slow disbelieving shake, knees soften (ends slumped) |
| 18 | Bandage | 2.0 s | 60 | no | Knees soften and torso curls over, right forearm presented across the upper abdomen palm up while the left hand circles it three times, then both arms lower |

Weapon-holding clips use the M4A1 as the reference prop in previews (`RightHand`, `LeftHand` targets). `Defeat` and `Bandage` are authored without an attached rifle (hands free); `Death` keeps the rifle in hand.

**Animation polish pass (current build)**
- **Richer motion curves** — timing envelopes built from `smoothstep`/`pulse`, a keyed pose blender (`_key_mix`: smoothstep positions, matrix slerp for rotations, lerped finger curl) and quadratic Bezier hand paths, so every clip accelerates, overshoots and settles instead of moving linearly.
- **Grounded feet** — legs are re-solved with analytic 2-bone IK after any hips/torso change, using a shared stance/plant helper (heel-toe rolls in locomotion, raised right heel in the aim stance, soft knees in gestures). Hips are dropped no further than the legs can reach, which removed the old over-stretched/collapsed leg frames.
- **One shared aim anchor** — `clip_aim(0)` defines the pelvis offset, torso lean and staggered stance. `Fire`, `Reload`, `WeaponSwitch`, `Inspect`, `HitReaction` are authored as additive torso/hips deltas on top of that anchor, re-plant the feet and re-solve both arms, so every one-shot starts and ends on the exact aim pose (no crossfade pop in the Animator).
- **Readable weapon handling** — recoil impulse, canted mag swap with the right hand tracking the mag well, dip-to-hip weapon switch, roll-and-inspect, and a flinch-and-recover hit reaction that always return through the aim anchor.
- **Outcomes** — two-pump victory with fist on hip, hands-on-hips defeat with sag and slow head shake, and a full stagger → buckle → fall → bounce → settle death ending flat on the floor.
- **Self-check** (`python3 Tools/ModelForge/anim_check.py`, reference skeleton): 18/18 clips, every frame — all IK targets reachable (tolerance 2 mm); `Fire/Reload/WeaponSwitch/Inspect/HitReaction` at t=0 and t=1 vs `Aim` at t=0 — worst bone rotation difference 0.0000°, hips translation difference 0.00 mm.
- Clip names, durations, frame counts and loop flags are unchanged; all GLBs, the manifest, the Khronos report and the preview images were regenerated from the polished sources.
- Preview framing: `Jump`, `Fall` and `Victory` strips use the taller `HIGH` camera so raised arms/weapons are fully in frame.

**Preview files** (`Docs/Previews/Animations/`):
- `anim_movement.png` — Idle, Walk, Run, Sprint, Jump, Fall (6-frame strips, timecodes).
- `anim_combat.png` — CrouchIdle, CrouchWalk, Aim, Fire, Reload, HitReaction.
- `anim_actions.png` — WeaponSwitch, Inspect, Bandage, Victory, Defeat, Death.
- `<Clip>.png` — individual 6-frame strip per clip.
- `frames/<Clip>_<frame>.png` — cached raw 300×380 posed frames (software rasterizer).
- `posed/<Agent>.png` + `Docs/Previews/contact_agents_posed.png` — all 10 agents in their signature weapon pose.
- `Docs/Previews/contact_agents_roster.png`, `contact_agents_ct.png`, `contact_agents_t.png` — static bind-pose rosters.

---

## 4. Weapons (22)

Location per weapon: `Assets/_Project/Models/Generated/Weapons/<Id>/{<Id>.obj,<Id>.mtl,<Id>_LOD1.obj,<Id>_LOD1.mtl,<Id>_LOD2.obj,<Id>_LOD2.mtl}`. Axes: +Z muzzle/forward, Y up, origin at grip/center, 1 unit = 1 m. The table below lists LOD0; LOD1/LOD2 are generated from it (see §7).

| Class | ID | Verts | Tris | Length | Design notes |
|---|---|---:|---:|---:|---|
| Assault Rifle | AKR | 5,124 | 4,592 | 1.06 m | 7.62 rifle, wood furniture, curved magazine, front sight block |
| Assault Rifle | M4 | 6,394 | 4,726 | 1.01 m | 5.56 carbine, carry handle, collapsible stock, ribbed handguard |
| Assault Rifle | M4A1 | 7,351 | 5,758 | 1.15 m | Suppressed carbine, holo sight, vertical foregrip, laser module |
| Assault Rifle | FAMAS | 5,134 | 4,352 | 0.98 m | Bullpup, tall carry handle, integrated bipod |
| Pistol | DesertEagle | 3,815 | 3,210 | 0.36 m | Large-caliber pistol, accessory rail, muzzle brake |
| Pistol | USP | 4,192 | 3,244 | 0.29 m | Compact polymer-frame pistol, threaded barrel |
| Pistol | G22 | 4,532 | 3,360 | 0.31 m | Service polymer pistol, boxy slide, rail |
| Pistol | P350 | 4,285 | 3,378 | 0.35 m | Two-tone pistol with micro red-dot optic |
| SMG | UMP45 | 6,332 | 4,690 | 0.84 m | .45 SMG, skeleton folding stock, straight mag |
| SMG | MP5 | 5,720 | 4,972 | 0.94 m | Cocking tube, curved magazine, fixed stock |
| SMG | MP7 | 6,314 | 4,902 | 0.67 m | Compact PDW, folded foregrip, sliding stock |
| SMG | P90 | 6,302 | 5,028 | 0.63 m | Bullpup PDW, top-mounted horizontal magazine |
| Sniper | AWM | 11,502 | 11,442 | 1.37 m | Bolt-action magnum, olive thumbhole chassis, big brake, large scope |
| Sniper | M40 | 7,460 | 8,040 | 1.15 m | Bolt-action, walnut stock, classic scope, bipod studs |
| Sniper | M110 | 10,891 | 11,210 | 1.42 m | Semi-auto precision rifle, tan chassis, suppressor, bipod |
| Knife | Karambit | 3,014 | 3,384 | 0.43 m | Hooked talon blade, finger ring, curved wrapped handle |
| Knife | Butterfly | 2,620 | 2,128 | 0.53 m | Balisong, two-tone handles, clip-point blade |
| Knife | M9 | 2,328 | 2,692 | 0.48 m | Bayonet, sawback spine, muzzle ring, ribbed grip |
| Knife | Kunai | 1,600 | 2,208 | 0.44 m | Diamond-section blade, wrapped handle, pommel ring |
| Grenade | FragGrenade | 4,562 | 7,324 | 0.09 m | Segmented body, spoon, pin ring |
| Grenade | SmokeGrenade | 3,822 | 5,856 | 0.08 m | Canister, cyan ID band, spoon, pin ring |
| Grenade | FlashGrenade | 5,384 | 6,644 | 0.08 m | Perforated body, hazard bands, spoon, pin ring |
| **Total** | 22 | **118,678** | **113,140** | | 7–12 materials per weapon |

Polish details already applied in the generators: scope tubes/rings/lenses, rails/sights, ejection ports, charging handles, trigger guards, mag wells, sling loops, lanyard holes, beveled blade edges and inlays, faceted pommels, layered grips, grenade spoons/pins/fuze assemblies. Previews: `Docs/Previews/Weapons/<Id>.png` and `Docs/Previews/contact_{rifles,pistols,smgs,snipers,knives,grenades}.png`.

**Weapon LODs:** every weapon has two additional generated meshes — LOD1 (57,057 tris total, 50.43% of LOD0) and LOD2 (22,988 tris total, 20.32% of LOD0), see §7. `WeaponPrefabSetup` wires them into a `LODGroup` (heights 0.55 / 0.22 / 0.06). Per-weapon ratio: 48.7–51.9% (LOD1) and 16.7–21.8% (LOD2).

**Known weapon limits:** no UVs/textures/normal maps, no separate magazine/bolt/slide sub-objects (single static mesh per weapon, each LOD), no authored muzzle/eject/sight transforms, no FPS viewmodel/arms yet. Materials are flat-color PBR slots in the `.mtl`/manifest. LODs are automatic vertex-clustered meshes (not hand-authored); bevels, sights and small details can merge at LOD2, and LOD switching has not been checked in Unity.

---

## 5. Regenerate / validate

Run from the project root (repository root), Python 3 standard library only:

```bash
python3 Tools/ModelForge/generate_all.py            # 32 OBJ/MTL + 10 GLB + 44 LOD OBJ/MTL + manifests
python3 Tools/ModelForge/preview.py --weapons       # weapon previews + sheets (LOD0)
python3 Tools/ModelForge/preview.py --agents        # static agent previews + sheets
python3 Tools/ModelForge/anim_preview.py            # clip frames, strips, sheets, posed roster
python3 Tools/ModelForge/anim_preview.py --only Aim Reload   # re-render selected clips
python3 Tools/ModelForge/anim_check.py              # IK reachability + one-shot seam self-check (no rendering)
python3 Tools/ModelForge/lod.py --check             # rebuild + validate all LODs and lod_manifest.json
python3 Tools/ModelForge/lod.py --previews          # + Docs/Previews/LOD/lod_compare.png
python3 Tools/ModelForge/face_preview.py --jobs 4   # Ranger face close-ups + sheet
python3 Tools/ModelForge/maps.py                    # 8 runtime maps + OBJ/MTL + previews
python3 Tools/ModelForge/maps.py --check            # read-only validation of the 8 maps
python3 Tools/ModelForge/audio_synth.py             # 169 WAVs + manifest + waveform sheets
python3 Tools/ModelForge/audio_synth.py --check     # read-only validation of the 169 entries
```

Validation performed for the current package:
- Khronos `gltf-validator` 2.0.0-dev.3.10 via Node: **10/10 GLBs — 0 errors, 0 warnings, 0 infos, 0 hints** (`Docs/glb_validation_khronos.json`, re-run after the model-improvement GLB regeneration; recorded byte sizes match the 10 GLBs on disk, Ranger 1,739,152 bytes).
- Internal checks in `generate_all.py`: triangle/vertex counts, weight normalization, clip counts. Manifest totals: agents 191,152 verts / 226,846 tris; weapons 118,678 verts / 113,140 tris.
- `anim_check.py` (pure Python, reference skeleton Viper): **IK reachability PASS** — all leg/arm targets reachable on every frame of all 18 clips; **one-shot seams PASS** — `Fire`, `Reload`, `WeaponSwitch`, `Inspect`, `HitReaction` match `Aim` frame 0 at t=0 and t=1 (0.0000° worst bone rotation difference, 0.00 mm hips translation difference). Re-run after the model-improvement regeneration: still PASS.
- `lod.py --check`: **22 weapons, 66 meshes, 0 problems**; LOD0 113,140 tris → LOD1 57,057 tris (ratios 0.5043, 49.57% saved) → LOD2 22,988 tris (ratio 0.2032, 79.68% saved); LOD1 26,514 verts, LOD2 8,729 verts; every LOD material exists in the LOD above.
- `maps.py --check`: **8 maps, OK** (32,264 tris, 58,014 verts, 2,114 boxes, 143 cylinders, 515 colliders; BFS reachability of CT/T spawns, FFA spawns, A/B sites and spawn/site clearance pass for all 8).
- `audio_synth.py --check`: **169 entries, 0 problems, 7.27 MB**; all WAV files exist, durations/peaks valid; 169 valid 16-bit mono PCM files (161 × 22,050 Hz + 8 × 16,000 Hz).
- The validator reports inflated `totalVertexCount` because glTFast-style material primitives reference shared vertex accessors with index subsets; actual triangle counts match the manifest (e.g. Viper 21,196 tris, Ranger 32,376 tris).

---

## 6. Unity integration (written, not yet run in Unity)

The project pins **`com.unity.cloud.gltfast` 6.18.0** in `Packages/manifest.json` (Unity 2022.3 compatible; it pulls Burst 1.8.24, Collections 1.2.4, Mathematics 1.2.6).

### Editor workflow
1. Open the project and let UPM resolve glTFast; let Unity import the `.glb` files.
   - glTFast's scripted importer defaults to Mecanim animation import and (in 6.18.0) marks **all** clips looping — our setup tool corrects loop flags.
2. Run `IronFront > Setup > Create Default Config Assets` (creates `Agent_<Id>.asset`, etc.).
3. Run `IronFront > Setup > 3. Build Rigged Agent Prefabs & Animators` (`Assets/_Project/Scripts/Editor/AgentRigSetup.cs`). For each agent it:
   - reads the imported GLB and its `AnimationClip` sub-assets,
   - creates `Assets/_Project/Animations/Generated/Agent_<Id>.controller` with 18 states (`Idle` default), setting loop flags (looping: `Idle, Walk, Run, Sprint, Fall, CrouchIdle, CrouchWalk, Aim, Victory`; one-shot: the rest),
   - unpacked prefab `Assets/_Project/Prefabs/Agents/Agent_<Id>.prefab` with `Animator` (Generic, no Humanoid avatar), `AgentAnimationDriver`, and `WeaponSocket` bound to the `Hand.R` bone,
   - assigns the prefab to `AgentData.characterPrefab`.
4. Run `IronFront > Setup > 4. Build Weapon Prefabs & Materials` (`Assets/_Project/Scripts/Editor/WeaponPrefabSetup.cs`). For each of the 22 weapons it:
   - creates URP/Lit materials in `Assets/_Project/Materials/Generated/Mat_<W_* / G_*>.mat` from `materials_palette_flat.json` (sRGB → linear conversion in Linear color space, metallic + smoothness = 1 − roughness; falls back to the Standard shader if URP/Lit is missing),
   - remaps the imported OBJ renderer materials by name and saves `Assets/_Project/Prefabs/Weapons/Weapon_<Id>.prefab`,
   - loads `<Id>_LOD1.obj` / `<Id>_LOD2.obj` from the same generated folder, parents them as `LOD1`/`LOD2` under the prefab root, remaps their materials, strips physics, and adds a `LODGroup` with 3 LODs at screen-relative heights `0.55 / 0.22 / 0.06` (if LOD files are missing it silently falls back to a single LOD0),
   - assigns the prefab to `WeaponData.weaponPrefab` and `WeaponData.viewModelPrefab` for the 19 non-grenade weapons (and strips Colliders/Rigidbodies from the prefab).
5. Run `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)` (`Assets/_Project/Scripts/Editor/AudioSetup.cs`): imports the 169 generated WAVs with mobile-friendly settings, creates `Assets/_Project/Resources/Config/AudioLibrary.asset` and binds weapon SFX on `Weapon_<Id>.asset` (see §10).
6. Run `IronFront > Setup > 6. Optimization Setup` (`Assets/_Project/Scripts/Editor/OptimizationSetup.cs`): creates `Assets/_Project/Settings/URP_Renderer.asset` + `URP_Mobile.asset` (URP 14), assigns the pipeline to Graphics + every quality level, sets Android player settings (IL2CPP, ARMv7+ARM64, OpenGLES3/Vulkan, ASTC, min SDK 24, Medium stripping, Linear) and reimports the weapon OBJs with Low mesh compression. Run it after step 4 and before Play/Build.
7. Optional: `IronFront > Setup > Validate Generated Model Set` checks that 10×(OBJ+MTL+GLB) agents and 22×(OBJ+MTL) weapons exist.

### Runtime scripts (`Assets/_Project/Scripts/Presentation/`)
- `AgentAnimationDriver` — state-name bridge (no Animator parameters needed). API:
  - `SetLocomotion(planarSpeed, crouched, sprinting, aiming, grounded)` — picks Idle/Walk/Run/Sprint/CrouchIdle/CrouchWalk/Aim/Fall from intent.
  - `PlayFire()`, `PlayReload()`, `PlayWeaponSwitch()`, `PlayInspect()`, `PlayHitReaction()`, `PlayBandage()`, `PlayJump()` — one-shots that auto-return to locomotion.
  - `PlayDeath()`, `PlayVictory()`, `PlayDefeat()`, `ClearLock()` — terminal states and respawn reset.
  - Works with a Mecanim `Animator` (states named like the clips) or a legacy `Animation` component.
- `WeaponSocket` — attaches a weapon `Transform` to `Hand.R` (or another bone) with configurable local position/Euler offsets; default offsets are zero and **must be tuned per weapon class in Unity**.
- `WeaponViewModel` — procedural first-person weapon presentation (hip/ADS pose blend per weapon class, look sway, movement bob, fire kick, reload dip). `WeaponController` now spawns `WeaponData.viewModelPrefab` under the camera's `weaponMount` (which it resets to camera origin) when a slot is equipped, disables the clone's colliders so it cannot block the player's own hitscan shots, and drives `SetAiming`, `SetReloading`, `AddKick`. A `WeaponViewModel` component placed on a prefab keeps its `Inspector`-tuned offsets; otherwise component defaults per weapon class are used. `SpawnViewModel` toggle (`spawnViewModel`) disables the whole feature.
- `BotController` (`Scripts/AI`) now has an optional `animationDriver` field: patrol/chase → Walk/Run, attack → Aim + `PlayFire()`, reload → `PlayReload()`, death → `PlayDeath()`. It is a no-op when the field is empty, so existing scene setups keep working.

### Honest integration caveats
- None of the C# added for rigged agents, weapon prefabs, LODGroups, the FPS weapon view model, audio setup, optimization setup, runtime maps or the hero face has been compiled or executed inside Unity in this sandbox; treat the menu items and scripts as “ready to verify”, not “verified”.
- View-model hip/ADS offsets are starting values (weapon origin = grip, +Z muzzle); sniper scope alignment, knife hold and per-weapon ADS sight alignment need eyeballing in Play Mode. Reload/ADS use procedural transform motion only — no per-weapon animations yet.
- The first-person arms/hands mesh is still missing; only the weapon model is visible in first person.
- `AgentRigSetup`'s state list and `WeaponViewModel` expect the generated clip/weapon IDs; custom renames require editing the lists.
- Import uses a **Generic** Animator, not Unity Humanoid (no avatar mapping). `AgentRigSetup` names states after the clips and logs warnings if a clip name is not found.
- glTFast creates materials with its own glTF shaders (URP ShaderGraph generator included in the package); material/URP appearance must be checked visually in the editor. There are no textures/UVs. The URP asset (`OptimizationSetup`) must exist before generated URP/Lit materials render correctly.
- The rig has a single finger bone per hand (`Fingers.L/R`), so there is no per-finger grip animation.
- `Defeat`/`Bandage` have no weapon in hand; attached weapons via `WeaponSocket` stay in the hand during those clips unless gameplay detaches/hides them.
- Weapon LODs are automatic vertex-clustered meshes, not hand-authored; LODGroup switching, material remapping on LOD1/LOD2 and mobile benefit are unverified in Unity. **Agents have no LODs.**
- Hero face: only Ranger; it is flat-colour geometry without texture/normal map, part of the single skinned Head-weighted mesh (no facial rig/blend shapes). Its look in Unity/glTFast vs the software preview is unverified.
- FPS viewmodel arms, per-weapon Animator layers, hitboxes bound to bones, textures, agent LODs and real mobile performance profiling are still future work.

---

## 7. Weapon LODs

Generated by `Tools/ModelForge/lod.py` (pure Python, stdlib only); `generate_all.py` calls `lod.export_weapon_lods` automatically.

- **Method:** uniform-grid vertex clustering with material preservation, winding kept consistent, degenerate/duplicate triangles removed; grid resolution is binary-searched per weapon until the triangle count reaches the target ratio.
- **Targets:** LOD1 ≈ 52% of LOD0 triangles (mid distance), LOD2 ≈ 22% (far distance).
- **Result (per current `lod_manifest.json`):**

| Level | Meshes | Verts | Tris | Ratio vs LOD0 | Saved |
|---|---:|---:|---:|---:|---:|
| LOD0 | 22 | 118,678 | 113,140 | 100% | — |
| LOD1 | 22 | 26,514 | 57,057 | 50.43% | 49.57% |
| LOD2 | 22 | 8,729 | 22,988 | 20.32% | 79.68% |

  Per weapon: LOD1 lands at 48.7–51.9%, LOD2 at 16.7–21.8% (FragGrenade is the lowest at 16.7%).
- **Files:** `<Id>_LOD1.obj/.mtl` and `<Id>_LOD2.obj/.mtl` next to LOD0 in `Assets/_Project/Models/Generated/Weapons/<Id>/`; stats in `Assets/_Project/Models/Generated/lod_manifest.json`.
- **Unity wiring:** `WeaponPrefabSetup.BuildLodGroup` adds `LOD1`/`LOD2` child meshes to each weapon prefab and a `LODGroup` with screen-relative heights `0.55 / 0.22 / 0.06` (kept in sync with `lod.py`'s `TRANSITION_HEIGHTS`).
- **Previews:** `Docs/Previews/LOD/lod_compare.png` (AKR, M4A1, AWM, P350 × LOD0/1/2 with tri counts) and `Docs/Previews/LOD/<Id>_LOD{0,1,2}.png` for those four weapons.
- **Validation:** `python3 Tools/ModelForge/lod.py --check` → “22 weapons, 66 meshes, 0 problems” (OBJ/MTL exist, manifest consistent, every LOD material exists in the LOD above). `lod.py --previews` re-renders the comparison sheet.

**Limits:** automatic clustering can collapse bevels, rails, scope details or trigger guards at LOD2 (visible in `lod_compare.png`); LODs are static meshes (single mesh per LOD), there are **no agent LODs**, and material remapping/LODGroup switching/visual quality in Unity are unverified. LODGroup heights are starting values and may need tuning per weapon class.

---

## 8. Ranger hero face

Ranger is the only agent with a fully sculpted face (`agents.build_ranger_face` in `Tools/ModelForge/agents.py`); the other 9 agents keep their stylised simple faces.

- **Built features:** brow ridge + glabella; layered eyeballs (sclera / hazel iris / pupil / catch-light) under sculpted lids and brows; full nose (bridge, dorsum, tip, alae, nostrils, columella); cheekbones, hollows and nasolabial folds; two-part lips with bow, highlight and seam; chin and jawline; ears with helix, concha, tragus and lobe; 5 o'clock stubble; an old cheek scar.
- **Integration:** additive geometry sits on the shared cranium/jaw so the whole face stays 100% weighted to `Head`; the boonie hat brim was reshaped to clear the face.
- **Cost:** Ranger is 25,755 verts / 32,376 tris / 29 materials / 1.74 MB GLB (after the earlier hero-face pass: 23,623 verts / 30,300 tris / 26 materials / 1.63 MB; base model before the hero face: 16,753 verts / 19,856 tris / 1.26 MB). In the close-up renderer the head portion is 8,792 verts / 13,020 tris. The other 9 agents were also upgraded in the latest model pass (total 191,152 verts / 226,846 tris / 13.85 MB GLB for 10 agents).
- **Validation:** Ranger GLB re-validated with Khronos glTF-Validator: 0 errors / 0 warnings / 0 infos / 0 hints; `anim_check.py` still passes after regeneration; `generate_all.py` manifest weight/clip checks pass.
- **Previews:** `Docs/Previews/Faces/Ranger_face_front.png`, `_threequarter.png`, `_profile.png`, `_threequarter_r.png`, and `Docs/Previews/Faces/ranger_face_sheet.png` (2×2 sheet with angles). Regenerate with `python3 Tools/ModelForge/face_preview.py --jobs 4` (~25 s on 4 workers); rendered by the software rasterizer, not Unity.
- **Limits:** flat-colour materials only (no skin texture/normal map); no facial rig, blend shapes or eyeball animation (eyes are static geometry); the nine other agents have no comparable face; Unity/glTFast visual appearance, material grouping and Head weights in animation are unverified in Engine.

---

## 9. Maps (8 original arenas)

Generated by `Tools/ModelForge/maps.py`; runtime JSON is consumed by `Assets/_Project/Scripts/Maps/MapRuntimeBuilder.cs`. All maps are original layouts authored as 15×13 tile grids (4 m tiles → 60×52 m playable footprint) with theme palettes, sun/fog/ambient, point lights, spawns, A/B bomb sites and an ambience key.

| Map | Theme / setting | Boxes | Cylinders | Tris | Colliders | Lights | Spawns CT/T/FFA | Ambience key |
|---|---|---:|---:|---:|---:|---:|---|---|
| DustTown | desert town | 240 | 12 | 3,340 | 65 | 3 | 9 / 4 / 8 | `amb_desert_wind` |
| Terminal | transit terminal | 219 | 26 | 3,976 | 64 | 4 | 8 / 4 / 8 | `amb_terminal_hall` |
| Factory | industrial plant | 234 | 27 | 4,476 | 70 | 4 | 8 / 4 / 8 | `amb_factory_hum` |
| Downtown | city streets | 316 | 8 | 4,060 | 72 | 4 | 8 / 4 / 8 | `amb_city_air` |
| Snowbase | arctic base | 222 | 20 | 3,572 | 62 | 4 | 8 / 4 / 8 | `amb_snow_wind` |
| Port | docks / harbour | 405 | 15 | 5,592 | 60 | 5 | 8 / 4 / 8 | `amb_port_waves` |
| Mansion | walled estate | 241 | 32 | 4,248 | 65 | 5 | 8 / 4 / 8 | `amb_mansion_garden` |
| Metro | underground metro | 237 | 3 | 3,000 | 57 | 7 | 8 / 4 / 8 | `amb_metro_rumble` |
| **Total** | 8 maps | **2,114** | **143** | **32,264** | **515** | **36** | | |

- **Files:** `Assets/_Project/Resources/Maps/<Id>.json` (runtime), `Assets/_Project/Models/Generated/Maps/<Id>/<Id>.obj+.mtl` (inspection/preview mesh), `Assets/_Project/Models/Generated/Maps/maps_manifest.json`; previews `Docs/Previews/Maps/<Id>.png`, `contact_maps.png`, `map_plans_topdown.png`.
- **Runtime JSON schema:** `id, displayName, description, theme, tileSize, cols, rows, width, depth, ground, audio {ambienceKey, musicKey}, environment {fogColor, fogDensity, ambientColor, sunColor, sunEuler, sunIntensity}, materials[], boxes[] (center, size, material, collider, surface), cylinders[] (center, radius, height, segments, material, collider, surface), spawns[] (team, x, y, z, yaw), sites[] (name A/B, x, y, z, radius), lights[] (name, pos, color, range, intensity), stats`.
- **Runtime builder (`MapRuntimeBuilder`):** merges all visual boxes/cylinders into one mesh chunk per material with static flags + GPU instancing; creates primitive colliders tagged with `SurfaceComponent` (Concrete, Metal, Wood, Sand, Snow, Dirt, Water, Glass, Default); spawns `SpawnPoint`s and `BombSite`s; creates the sun/fog/ambient and point lights; triggers map ambience; optionally bakes a NavMesh at load from the generated colliders (`NavMeshBuilder.CollectSources` → `BuildNavMeshData` → `NavMesh.AddNavMeshData`). `Create Base Scenes` creates `Match_<MapId>` scenes with this component for all 8 IDs.
- **Validation:** `python3 Tools/ModelForge/maps.py --check` → “Maps check: 8 maps, OK” (JSON + OBJ/MTL exist; BFS reachability of CT/T/FFA spawns and A/B sites from CT spawn; spawn and bomb-site clearance against colliders; `validate_map` raises on failure for every map during generation as well).
- **Preview sheets:** `<Id>.png` software-rendered perspective view per map; `contact_maps.png` 8-map contact sheet; `map_plans_topdown.png` 2×4 tile plan sheet (CT north, T south, A/B and cover cells colour-coded).
- **Limits:** static arena geometry only (no doors, lifts, breakables), no baked lightmaps, reflection/light probes, occlusion culling or audio reverb zones; NavMesh is baked at runtime (load cost, untested in Unity); visuals use flat-colour URP/Lit materials; spawn/site coordinates and reachability are validated on the tile grid, not by walking in Unity; runtime map build, collider parity, lighting and performance on device are unverified.

---

## 10. Procedural audio (169 WAVs)

All audio is original 16-bit mono PCM WAV synthesised from oscillators, noise, envelopes and simple filters by `Tools/ModelForge/audio_synth.py` (pure Python stdlib). No samples are taken from any game or library.

- **Totals:** 169 files, 194.69 s, 7.27 MB (7,625,040 bytes). 161 files at 22,050 Hz + 8 ambience loops at 16,000 Hz. 10 loops (2 music + 8 ambience), 159 one-shots.
- **Contents:**

| Category | Files | Details |
|---|---:|---|
| Weapons | 88 | 22 weapon IDs × fire / reload / empty / equip (`Weapons/<Id>_<clip>.wav`) |
| Surface | 54 | 9 surfaces (Concrete, Metal, Wood, Sand, Snow, Dirt, Water, Glass, Default) × walk×2, run×2, jump, land |
| Stingers | 6 | victory, defeat, hitMarker, headshot, bodyHit, armorHit |
| UI | 3 | click, open, select |
| Bomb | 4 | plant, defuse, tick, explosion |
| Grenades | 4 | throw, explode, smokeStart, flashBang |
| Music | 2 | menu loop, match loop (22,050 Hz) |
| Ambience | 8 | one loop per map (`amb_desert_wind`, `amb_terminal_hall`, `amb_factory_hum`, `amb_city_air`, `amb_snow_wind`, `amb_port_waves`, `amb_mansion_garden`, `amb_metro_rumble`, 16,000 Hz) |

- **Files:** `Assets/_Project/Audio/Generated/<Category>/*.wav` + `Assets/_Project/Audio/Generated/audio_manifest.json` (entries, library map, ambience list, surface sets, weapon sets, stats); waveform QA sheets `Docs/Previews/Audio/audio_sfx.png` and `audio_weapons.png`.
- **Validation:** `python3 Tools/ModelForge/audio_synth.py --check` → “Audio check: 169 entries, 0 problems, 7.27 MB” (files exist, durations within 2 ms, peaks 0.05–0.999). WAV headers inspected separately: 161 files 22,050 Hz + 8 files 16,000 Hz, all 16-bit mono.
- **Unity wiring:** `IronFront > Setup > 5. Audio Setup (Library + Weapon SFX)` (`Assets/_Project/Scripts/Editor/AudioSetup.cs`) refreshes WAV import settings (Vorbis/CompressedInMemory for loops, ADPCM/DecompressOnLoad for short SFX), creates `Assets/_Project/Resources/Config/AudioLibrary.asset` (19 library clips, 8 ambience sets keyed by map, 9 surface sets) and binds `fireSfx/reloadSfx/emptySfx/equipSfx` on the 19 `WeaponData` assets. Runtime playback goes through `AudioService` (registered by `Bootstrapper`; 24-source 3D SFX pool + music/UI/ambience sources; optional `AudioMixer` with `MasterVol/MusicVol/SfxVol/AmbienceVol/VoiceVol`). Hooks live in `MainMenuController`, `MatchManager`, `PlayerController`, `HealthComponent`, `WeaponController`, `GrenadeController`, `HudController` and `MapRuntimeBuilder`.
- **Limits:** no voice/radio lines, no separate indoor weapon layers or reverb zones; no listening/audition in Unity (mix balance, loop seams, spatial falloff and Android latency are unverified); per-bus volumes require assigning an optional AudioMixer. `GrenadeController` explosion/smoke/flash/bomb playback depends on gameplay events calling the `AudioService` API.
