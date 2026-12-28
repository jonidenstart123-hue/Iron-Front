#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using IronFront.Core;
using IronFront.Data;
using IronFront.Presentation;

namespace IronFront.Editor
{
    /// <summary>
    /// Turns the generated rigged agent GLBs into ready-to-use Unity prefabs:
    ///   - AnimatorController with one state per baked clip (18 states, Idle default)
    ///   - Generic Animator (no Humanoid avatar mapping required) + AgentAnimationDriver
    ///   - WeaponSocket bound to the "Hand.R" bone
    ///   - Assigns the prefab to AgentData.characterPrefab when config assets exist
    ///
    /// Prerequisite: Unity glTFast (pinned in Packages/manifest.json as 6.18.0)
    /// must have imported Assets/_Project/Models/Generated/Agents/*/*.glb.
    /// Written for Unity 2022.3 LTS APIs but NOT executed inside Unity in the
    /// authoring sandbox - verify the console output after running the menu item.
    /// </summary>
    public static class AgentRigSetup
    {
        private const string AgentsRoot = "Assets/_Project/Models/Generated/Agents";
        private const string AnimationsRoot = "Assets/_Project/Animations/Generated";
        private const string PrefabsRoot = "Assets/_Project/Prefabs/Agents";
        private const string ConfigRoot = "Assets/_Project/Resources/Config/Agents";

        // Same order as Tools/ModelForge/animations.py CLIPS.
        private static readonly string[] ClipOrder =
        {
            "Idle", "Walk", "Run", "Sprint", "Jump", "Fall", "CrouchIdle", "CrouchWalk",
            "Aim", "Fire", "Reload", "WeaponSwitch", "Inspect", "HitReaction",
            "Death", "Victory", "Defeat", "Bandage"
        };

        // glTF has no loop flag. Unity glTFast 6.18 marks EVERY Mecanim clip as
        // looping on import (GltfImporter.cs), so we explicitly set both looping
        // and one-shot states here after the GLB has been imported.
        private static readonly HashSet<string> LoopingStates = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "Idle", "Walk", "Run", "Sprint", "Fall", "CrouchIdle", "CrouchWalk", "Aim", "Victory"
        };

        [MenuItem("IronFront/Setup/3. Build Rigged Agent Prefabs & Animators")]
        public static void BuildAll()
        {
            EnsureFolder("Assets/_Project/Animations");
            EnsureFolder(AnimationsRoot);
            EnsureFolder("Assets/_Project/Prefabs");
            EnsureFolder(PrefabsRoot);
            AssetDatabase.Refresh();

            // URP/Lit palette materials (agent A_* slots included). glTFast imports GLBs
            // with Built-In shaders whenever no URP pipeline asset is assigned yet (fresh
            // CI checkout), and URP skips those ForwardBase passes -> invisible agents.
            var materials = WeaponPrefabSetup.EnsureGeneratedMaterials();

            int built = 0;
            int skipped = 0;
            int remappedTotal = 0;
            int slotsTotal = 0;
            foreach (var id in GameIds.Agents.All)
            {
                try
                {
                    int remapped, slots;
                    if (BuildAgent(id, materials, out remapped, out slots))
                    {
                        built++;
                        remappedTotal += remapped;
                        slotsTotal += slots;
                    }
                    else skipped++;
                }
                catch (Exception e)
                {
                    skipped++;
                    Debug.LogError($"[IronFront] Rigged agent setup failed for {id}: {e}");
                }
            }
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[IronFront] Rigged agent setup finished: {built} prefabs built, {skipped} skipped, " +
                      $"URP material slots remapped {remappedTotal}/{slotsTotal}. " +
                      "If everything was skipped, make sure glTFast imported the GLBs without errors first.");
        }

        [MenuItem("IronFront/Setup/Validate Generated Model Set")]
        public static void ValidateGeneratedSet()
        {
            string manifestPath = "Assets/_Project/Models/Generated/manifest.json";
            if (!File.Exists(manifestPath))
            {
                Debug.LogError("[IronFront] Missing manifest: " + manifestPath);
                return;
            }
            int agents = 0, weapons = 0, missing = 0;
            foreach (var id in GameIds.Agents.All)
            {
                string dir = $"{AgentsRoot}/{id}";
                bool ok = File.Exists($"{dir}/{id}.obj") && File.Exists($"{dir}/{id}.mtl") && File.Exists($"{dir}/{id}.glb");
                if (ok) agents++;
                else { missing++; Debug.LogError($"[IronFront] Missing agent files for {id} in {dir}"); }
            }
            foreach (var id in GameIds.Weapons.All)
            {
                string dir = $"Assets/_Project/Models/Generated/Weapons/{id}";
                bool ok = File.Exists($"{dir}/{id}.obj") && File.Exists($"{dir}/{id}.mtl");
                if (ok) weapons++;
                else { missing++; Debug.LogError($"[IronFront] Missing weapon files for {id} in {dir}"); }
            }
            Debug.Log($"[IronFront] Generated model set: agents {agents}/10 (OBJ+MTL+GLB), weapons {weapons}/22 (OBJ+MTL), missing {missing}.");
        }

        private static bool BuildAgent(string id, Dictionary<string, Material> materials, out int remapped, out int slots)
        {
            remapped = 0;
            slots = 0;
            string glbPath = $"{AgentsRoot}/{id}/{id}.glb";
            var modelAsset = AssetDatabase.LoadAssetAtPath<GameObject>(glbPath);
            if (modelAsset == null)
            {
                Debug.LogWarning($"[IronFront] {id}: no imported GLB GameObject at {glbPath}. " +
                                 "Check that Unity glTFast is installed and the GLB imported without errors.");
                return false;
            }

            var clips = AssetDatabase.LoadAllAssetsAtPath(glbPath)
                .OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview__"))
                .ToList();
            if (clips.Count == 0)
            {
                Debug.LogWarning($"[IronFront] {id}: no AnimationClips found inside {glbPath}; " +
                                 "enable animation import in the glTFast importer settings.");
                return false;
            }

            // ---- AnimatorController: one state per baked clip ----
            string controllerPath = $"{AnimationsRoot}/Agent_{id}.controller";
            if (File.Exists(controllerPath)) AssetDatabase.DeleteAsset(controllerPath);
            var controller = AnimatorController.CreateAnimatorControllerAtPath(controllerPath);
            var stateMachine = controller.layers[0].stateMachine;
            AnimatorState idleState = null;
            var missingStates = new List<string>();
            foreach (var stateName in ClipOrder)
            {
                var clip = FindClip(clips, stateName);
                if (clip == null)
                {
                    missingStates.Add(stateName);
                    continue;
                }
                var state = stateMachine.AddState(stateName);
                state.motion = clip;
                ConfigureLoop(clip, LoopingStates.Contains(stateName));
                if (stateName == "Idle") idleState = state;
            }
            if (idleState != null) stateMachine.defaultState = idleState;
            EditorUtility.SetDirty(controller);
            if (missingStates.Count > 0)
                Debug.LogWarning($"[IronFront] {id}: {missingStates.Count} clip names not found in GLB ({string.Join(", ", missingStates)}). " +
                                 "Inspect imported clip names if animations do not play.");

            // ---- Prefab: model + generic Animator + driver + right-hand socket ----
            var instance = PrefabUtility.InstantiatePrefab(modelAsset) as GameObject;
            if (instance == null) instance = UnityEngine.Object.Instantiate(modelAsset);
            // Unpack so the saved prefab is standalone and its added components are editable.
            if (PrefabUtility.IsPartOfPrefabInstance(instance))
                PrefabUtility.UnpackPrefabInstance(instance, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            instance.name = "Agent_" + id;

            // Swap the glTFast-imported materials for the generated URP/Lit palette set.
            // glTFast picks its Built-In "glTF/*" shaders if no URP pipeline asset was
            // assigned at import time; those passes are skipped by URP (invisible mesh).
            remapped = RemapAgentMaterials(instance, materials, out slots);

            var animator = instance.GetComponent<Animator>();
            if (animator == null) animator = instance.AddComponent<Animator>();
            animator.runtimeAnimatorController = controller;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;

            var driver = instance.GetComponent<AgentAnimationDriver>();
            if (driver == null) driver = instance.AddComponent<AgentAnimationDriver>();
            driver.animator = animator;

            var hand = WeaponSocket.FindBone(instance.transform, "Hand.R");
            if (hand != null)
            {
                var socket = instance.GetComponent<WeaponSocket>();
                if (socket == null) socket = instance.AddComponent<WeaponSocket>();
                socket.attachBone = hand;
                socket.boneName = "Hand.R";
            }
            else
            {
                Debug.LogWarning($"[IronFront] {id}: bone 'Hand.R' was not found under the imported GLB hierarchy; WeaponSocket not bound.");
            }

            string prefabPath = $"{PrefabsRoot}/Agent_{id}.prefab";
            PrefabUtility.SaveAsPrefabAsset(instance, prefabPath);
            UnityEngine.Object.DestroyImmediate(instance);

            // ---- Wire into AgentData when config assets already exist ----
            var config = AssetDatabase.LoadAssetAtPath<AgentData>($"{ConfigRoot}/Agent_{id}.asset");
            if (config != null)
            {
                config.characterPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
                config.menuPreviewPrefab = config.characterPrefab;
                EditorUtility.SetDirty(config);
            }
            Debug.Log($"[IronFront] {id}: prefab '{prefabPath}' created with {clips.Count} imported clips -> {ClipOrder.Length - missingStates.Count} states, {remapped}/{slots} URP material slots remapped.");
            return true;
        }

        private static int RemapAgentMaterials(GameObject root, Dictionary<string, Material> materials, out int slots)
        {
            int remapped = 0;
            slots = 0;
            foreach (var renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                var mats = renderer.sharedMaterials;
                if (mats == null || mats.Length == 0) continue;
                for (int i = 0; i < mats.Length; i++)
                {
                    slots++;
                    var src = mats[i];
                    if (src == null) continue;
                    string key = CleanMaterialName(src.name);
                    Material target = null;
                    if (materials != null && !string.IsNullOrEmpty(key))
                        materials.TryGetValue(key, out target);
                    if (target == null) target = GetOrCreateFallbackMaterial(key, src);
                    if (target == null) continue;
                    mats[i] = target;
                    remapped++;
                }
                renderer.sharedMaterials = mats;
            }
            return remapped;
        }

        private static string CleanMaterialName(string raw)
        {
            if (string.IsNullOrEmpty(raw)) return "";
            int idx = raw.IndexOf(" (Instance)", StringComparison.Ordinal);
            return (idx >= 0 ? raw.Substring(0, idx) : raw).Trim();
        }

        /// <summary>URP/Lit conversion for any imported agent material whose name is missing from the palette.</summary>
        private static Material GetOrCreateFallbackMaterial(string key, Material src)
        {
            var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            if (shader == null) return null;
            string safe = string.IsNullOrEmpty(key) ? "AgentDefault" : key.Replace('/', '_').Replace('\\', '_');
            string dir = "Assets/_Project/Materials/Generated";
            EnsureFolder("Assets/_Project/Materials");
            EnsureFolder(dir);
            string path = $"{dir}/Mat_Auto_{safe}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader) { name = safe };
                AssetDatabase.CreateAsset(mat, path);
            }
            else if (mat.shader != shader)
            {
                mat.shader = shader;
            }
            Color c = Color.gray;
            if (src.HasProperty("_BaseColor")) c = src.GetColor("_BaseColor");
            else if (src.HasProperty("_Color")) c = src.GetColor("_Color");
            else if (src.HasProperty("baseColorFactor")) c = src.GetColor("baseColorFactor");
            float metallic = src.HasProperty("_Metallic") ? src.GetFloat("_Metallic")
                : (src.HasProperty("metallicFactor") ? src.GetFloat("metallicFactor") : 0f);
            float smooth = 0.35f;
            if (src.HasProperty("_Smoothness")) smooth = src.GetFloat("_Smoothness");
            else if (src.HasProperty("_Glossiness")) smooth = src.GetFloat("_Glossiness");
            else if (src.HasProperty("roughnessFactor")) smooth = 1f - src.GetFloat("roughnessFactor");
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", c);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", c);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", Mathf.Clamp01(metallic));
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", Mathf.Clamp01(smooth));
            if (mat.HasProperty("_Glossiness")) mat.SetFloat("_Glossiness", Mathf.Clamp01(smooth));
            mat.enableInstancing = true;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// <summary>Set looping / one-shot explicitly (Mecanim clip settings + legacy wrap mode).</summary>
        private static void ConfigureLoop(AnimationClip clip, bool shouldLoop)
        {
            try
            {
                var settings = AnimationUtility.GetAnimationClipSettings(clip);
                if (settings.loopTime != shouldLoop)
                {
                    settings.loopTime = shouldLoop;
                    AnimationUtility.SetAnimationClipSettings(clip, settings);
                }
                clip.wrapMode = shouldLoop ? WrapMode.Loop : WrapMode.ClampForever;
                EditorUtility.SetDirty(clip);
            }
            catch (Exception e)
            {
                Debug.LogWarning($"[IronFront] Could not set loop={shouldLoop} on clip '{clip.name}': {e.Message} " +
                                 "Set Loop Time manually in the clip's inspector settings.");
            }
        }

        /// <summary>
        /// Match animation clip names across importers. Exact name first, then common
        /// prefixes used by importers ("Viper_Idle", "Armature|Idle", ...). Never uses
        /// a bare suffix match because "CrouchIdle" also ends with "Idle".
        /// </summary>
        private static AnimationClip FindClip(List<AnimationClip> clips, string stateName)
        {
            var exact = clips.FirstOrDefault(c => string.Equals(c.name, stateName, StringComparison.OrdinalIgnoreCase));
            if (exact != null) return exact;
            char[] separators = { '_', '-', '|', '/', '.', ' ' };
            return clips.FirstOrDefault(c =>
            {
                if (string.IsNullOrEmpty(c.name)) return false;
                foreach (var sep in separators)
                {
                    if (c.name.EndsWith(sep + stateName, StringComparison.OrdinalIgnoreCase)) return true;
                }
                return false;
            });
        }

        private static void EnsureFolder(string path)
        {
            if (!Directory.Exists(path)) Directory.CreateDirectory(path);
        }
    }
}
#endif
