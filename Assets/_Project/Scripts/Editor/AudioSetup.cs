#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using IronFront.Core;
using IronFront.Data;

namespace IronFront.Editor
{
    /// <summary>
    /// Wires the procedurally synthesized audio library (169 WAVs + manifest from
    /// Tools/ModelForge/audio_synth.py) into Unity:
    ///   1. imports/refreshes the WAVs and sets mobile-friendly import settings
    ///      (Vorbis / CompressedInMemory for music + ambience loops, ADPCM /
    ///       DecompressOnLoad for short SFX)
    ///   2. creates/updates Assets/_Project/Resources/Config/AudioLibrary.asset
    ///   3. binds fire/reload/empty/equip clips on every Weapon_&lt;Id&gt;.asset
    /// Run "Create Default Config Assets" first so weapon assets exist.
    /// Written for Unity 2022.3 APIs but NOT executed inside Unity in the
    /// authoring sandbox - check the Console after running the menu item.
    /// </summary>
    public static class AudioSetup
    {
        private const string ManifestPath = "Assets/_Project/Audio/Generated/audio_manifest.json";
        private const string LibraryAssetPath = "Assets/_Project/Resources/Config/AudioLibrary.asset";
        private const string WeaponConfigDir = "Assets/_Project/Resources/Config/Weapons";

        [Serializable]
        private class LibraryJson
        {
            public string uiClick, uiOpen, uiSelect;
            public string victory, defeat, hitMarker, headshot, bodyHit, armorHit;
            public string bombPlant, bombDefuse, bombTick, bombExplosion;
            public string grenadeThrow, grenadeExplode, smokeStart, flashBang;
            public string menuMusic, matchMusic;
        }

        [Serializable]
        private class AmbienceJson
        {
            public string theme;
            public string map;
            public string path;
        }

        [Serializable]
        private class WeaponJson
        {
            public string id;
            public string fire;
            public string reload;
            public string empty;
            public string equip;
        }

        [Serializable]
        private class SurfaceJson
        {
            public string surface;
            public string[] walk;
            public string[] run;
            public string[] jump;
            public string[] land;
        }

        [Serializable]
        private class EntryJson
        {
            public string path;
            public string category;
            public bool loop;
        }

        [Serializable]
        private class ManifestJson
        {
            public LibraryJson library;
            public AmbienceJson[] ambience;
            public WeaponJson[] weapons;
            public SurfaceJson[] surfaces;
            public EntryJson[] entries;
        }

        [MenuItem("IronFront/Setup/5. Audio Setup (Library + Weapon SFX)")]
        public static void SetupAll()
        {
            if (!File.Exists(ManifestPath))
            {
                Debug.LogError("[IronFront] Missing audio manifest '" + ManifestPath +
                               "'. Run: python3 Tools/ModelForge/audio_synth.py");
                return;
            }
            AssetDatabase.Refresh();
            var manifest = JsonUtility.FromJson<ManifestJson>(File.ReadAllText(ManifestPath));
            if (manifest == null || manifest.library == null)
            {
                Debug.LogError("[IronFront] Could not parse audio manifest: " + ManifestPath);
                return;
            }

            // 1. Import settings (loops from library + entries marked loop).
            int configured = 0, missing = 0;
            var loops = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (manifest.entries != null)
                foreach (var e in manifest.entries)
                    if (e != null && e.loop && !string.IsNullOrEmpty(e.path)) loops.Add(e.path);
            AddIf(loops, manifest.library.menuMusic);
            AddIf(loops, manifest.library.matchMusic);
            if (manifest.ambience != null)
                foreach (var a in manifest.ambience) if (a != null) AddIf(loops, a.path);

            if (manifest.entries != null)
            {
                foreach (var e in manifest.entries)
                {
                    if (e == null || string.IsNullOrEmpty(e.path)) continue;
                    if (ConfigureImport(e.path, loops.Contains(e.path) || e.loop)) configured++;
                    else missing++;
                }
            }

            // 2. Library asset.
            EnsureFolder("Assets/_Project/Resources/Config");
            var lib = AssetDatabase.LoadAssetAtPath<AudioLibrary>(LibraryAssetPath);
            if (lib == null)
            {
                lib = ScriptableObject.CreateInstance<AudioLibrary>();
                AssetDatabase.CreateAsset(lib, LibraryAssetPath);
            }
            var lj = manifest.library;
            lib.uiClick = LoadClip(lj.uiClick);
            lib.uiOpen = LoadClip(lj.uiOpen);
            lib.uiSelect = LoadClip(lj.uiSelect);
            lib.victory = LoadClip(lj.victory);
            lib.defeat = LoadClip(lj.defeat);
            lib.hitMarker = LoadClip(lj.hitMarker);
            lib.headshot = LoadClip(lj.headshot);
            lib.bodyHit = LoadClip(lj.bodyHit);
            lib.armorHit = LoadClip(lj.armorHit);
            lib.bombPlant = LoadClip(lj.bombPlant);
            lib.bombDefuse = LoadClip(lj.bombDefuse);
            lib.bombTick = LoadClip(lj.bombTick);
            lib.bombExplosion = LoadClip(lj.bombExplosion);
            lib.grenadeThrow = LoadClip(lj.grenadeThrow);
            lib.grenadeExplode = LoadClip(lj.grenadeExplode);
            lib.smokeStart = LoadClip(lj.smokeStart);
            lib.flashBang = LoadClip(lj.flashBang);
            lib.menuMusic = LoadClip(lj.menuMusic);
            lib.matchMusic = LoadClip(lj.matchMusic);

            lib.ambience = new List<AmbienceAudioSet>();
            if (manifest.ambience != null)
            {
                foreach (var a in manifest.ambience)
                {
                    if (a == null) continue;
                    lib.ambience.Add(new AmbienceAudioSet { mapId = a.map, clip = LoadClip(a.path) });
                }
            }

            lib.surfaces = new List<SurfaceAudioSet>();
            if (manifest.surfaces != null)
            {
                foreach (var s in manifest.surfaces)
                {
                    if (s == null || string.IsNullOrEmpty(s.surface)) continue;
                    SurfaceType parsed;
                    if (!Enum.TryParse(s.surface, true, out parsed))
                    {
                        Debug.LogWarning("[IronFront] Unknown surface in audio manifest: " + s.surface);
                        continue;
                    }
                    lib.surfaces.Add(new SurfaceAudioSet
                    {
                        surface = parsed,
                        walk = LoadClips(s.walk),
                        run = LoadClips(s.run),
                        jump = LoadClips(s.jump),
                        land = LoadClips(s.land),
                    });
                }
            }
            EditorUtility.SetDirty(lib);

            // 3. WeaponData SFX binding. Grenades are not WeaponData assets (GrenadeController uses
            //    library grenadeThrow / grenadeExplode / smokeStart / flashBang), so skip their entries.
            int weaponsBound = 0, weaponsMissing = 0, grenadesSkipped = 0;
            if (manifest.weapons != null)
            {
                foreach (var w in manifest.weapons)
                {
                    if (w == null || string.IsNullOrEmpty(w.id)) continue;
                    if (w.id == GameIds.Weapons.FragGrenade || w.id == GameIds.Weapons.SmokeGrenade ||
                        w.id == GameIds.Weapons.FlashGrenade)
                    {
                        grenadesSkipped++;
                        continue;
                    }
                    string assetPath = WeaponConfigDir + "/Weapon_" + w.id + ".asset";
                    var data = AssetDatabase.LoadAssetAtPath<WeaponData>(assetPath);
                    if (data == null) { weaponsMissing++; continue; }
                    data.fireSfx = LoadClip(w.fire);
                    data.reloadSfx = LoadClip(w.reload);
                    data.emptySfx = LoadClip(w.empty);
                    data.equipSfx = LoadClip(w.equip);
                    EditorUtility.SetDirty(data);
                    weaponsBound++;
                }
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            int surfaceCount = lib.surfaces.Count;
            int ambienceCount = lib.ambience.Count;
            string msg = $"[IronFront] Audio setup finished: {configured} clips imported ({missing} missing), " +
                         $"library '{LibraryAssetPath}' with {ambienceCount} ambience loops and {surfaceCount} surfaces, " +
                         $"weapon SFX bound on {weaponsBound} weapons ({grenadesSkipped} grenade entries are library-only)";
            if (weaponsMissing > 0)
                Debug.LogWarning(msg + $" ({weaponsMissing} weapon assets not found - run IronFront > Setup > Create Default Config Assets first).");
            else
                Debug.Log(msg + ".");
        }

        private static void AddIf(HashSet<string> set, string path)
        {
            if (!string.IsNullOrEmpty(path)) set.Add(path);
        }

        private static bool ConfigureImport(string path, bool loop)
        {
            var importer = AssetImporter.GetAtPath(path) as AudioImporter;
            if (importer == null) return false;
            var s = importer.defaultSampleSettings;
            var wantLoad = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            var wantFormat = loop ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            float wantQuality = loop ? 0.62f : 0.75f;
            bool changed = s.loadType != wantLoad || s.compressionFormat != wantFormat ||
                           Mathf.Abs(s.quality - wantQuality) > 0.001f || !s.preloadAudioData;
            if (!changed) return true;
            s.loadType = wantLoad;
            s.compressionFormat = wantFormat;
            s.quality = wantQuality;
            s.preloadAudioData = true;
            importer.defaultSampleSettings = s;
            importer.SaveAndReimport();
            return true;
        }

        private static AudioClip LoadClip(string path)
        {
            if (string.IsNullOrEmpty(path)) return null;
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (clip == null) Debug.LogWarning("[IronFront] Audio clip not found: " + path);
            return clip;
        }

        private static AudioClip[] LoadClips(string[] paths)
        {
            if (paths == null || paths.Length == 0) return Array.Empty<AudioClip>();
            var list = new List<AudioClip>(paths.Length);
            foreach (var p in paths)
            {
                var c = LoadClip(p);
                if (c != null) list.Add(c);
            }
            return list.ToArray();
        }

        private static void EnsureFolder(string path)
        {
            if (!Directory.Exists(path)) Directory.CreateDirectory(path);
        }
    }
}
#endif
