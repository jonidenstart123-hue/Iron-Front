#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace IronFront.Editor
{
    /// <summary>
    /// One-click mobile optimization pass: IronFront &gt; Setup &gt; 6. Optimization Setup.
    ///   1. Creates Assets/_Project/Settings/URP_Mobile.asset (+ URP_Renderer.asset, URP 14)
    ///      with mobile-friendly render knobs: Forward renderer, depth priming off, HDR off,
    ///      MSAA disabled on the asset (per-preset values are applied at runtime by SettingsService),
    ///      render scale 0.9, 1024 main-light shadow map, 2 cascades / 40 m distance,
    ///      max 2 additional lights per object, no additional-light shadows, no soft shadows/LOD cross-fade,
    ///      SRP batcher on, dynamic batching off, depth/opaque textures off, 16px LDR color-grading LUT,
    ///      Discard store-actions (tile-friendly), no light cookies.
    ///   2. Assigns URP_Mobile.asset to Graphics (default pipeline) and to every quality level.
    ///   3. Android player settings: IL2CPP + ARMv7/ARM64, OpenGLES3 + Vulkan, ASTC,
    ///      min SDK 24, Medium managed stripping, Linear color space.
    ///   4. Reimports generated weapon OBJ meshes (LOD0/LOD1/LOD2) with Low mesh compression.
    /// Per-preset budgets (render scale, MSAA, shadow distance/cascades, per-object lights, LOD bias,
    /// target FPS) are applied on top at runtime by SettingsService.ApplyPreset / ApplyFrameRate.
    ///
    /// Written against Unity 2022.3 LTS + URP 14.0.11 APIs (property names/values checked against the
    /// Unity Graphics 2022.3 source) but NOT executed inside Unity in the authoring sandbox.
    /// Check the Console after running the menu item.
    /// </summary>
    public static class OptimizationSetup
    {
        private const string SettingsDir = "Assets/_Project/Settings";
        private const string RendererPath = SettingsDir + "/URP_Renderer.asset";
        private const string PipelinePath = SettingsDir + "/URP_Mobile.asset";
        private const string GeneratedWeaponsRoot = "Assets/_Project/Models/Generated/Weapons";
        private const string DefaultPostProcessDataPath =
            "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset";
        private const string KeywordKeeperDir = "Assets/_Project/Resources/Materials";
        private const string KeywordKeeperMatPath = KeywordKeeperDir + "/RuntimeLitNormalKeeper.mat";
        private const string KeywordKeeperTexPath = KeywordKeeperDir + "/RuntimeLitNormalDummy.asset";

        [MenuItem("IronFront/Setup/6. Optimization Setup")]
        public static void Apply()
        {
            Directory.CreateDirectory(SettingsDir);
            AssetDatabase.Refresh();

            var pipeline = GetOrCreatePipeline(out bool created);
            if (pipeline == null)
            {
                Debug.LogError("[IronFront] Optimization setup could not create the URP pipeline asset.");
                return;
            }

            // Use the URP asset everywhere (Graphics default + every quality level).
            GraphicsSettings.defaultRenderPipeline = pipeline;
            PersistGraphicsPipeline(pipeline);

            int qualityCount = QualitySettings.names != null ? QualitySettings.names.Length : 0;
            int previousQuality = QualitySettings.GetQualityLevel();
            for (int i = 0; i < qualityCount; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.renderPipeline = pipeline;
            }
            if (qualityCount > 0)
                QualitySettings.SetQualityLevel(Mathf.Clamp(previousQuality, 0, qualityCount - 1), false);
            int serializedLevels = PersistQualityPipelines(pipeline);

            ApplyAndroidPlayerSettings();
            EnsureLitNormalVariantKeeper();
            int compressed = ApplyWeaponMeshCompression();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[IronFront] Optimization setup finished: '{PipelinePath}' {(created ? "created" : "updated")} and assigned " +
                      $"to Graphics + {qualityCount} quality levels ({serializedLevels} serialized in QualitySettings.asset); " +
                      $"Android: IL2CPP ARMv7/ARM64, OpenGLES3/Vulkan, ASTC, min SDK 24, stripping Medium, " +
                      $"color space {PlayerSettings.colorSpace}; weapon OBJ meshes reimported with Low compression: {compressed}.");
        }

        /// <summary>
        /// Keeps the URP/Lit "_NORMALMAP" shader variant in the Android build. Runtime map materials
        /// (MapRuntimeBuilder + ProceduralMaterials) bind normal maps generated in code, but URP strips
        /// variants that no material asset references. This harmless Resources material references the
        /// normal-mapped Lit variant (base map + shadows like the runtime materials).
        /// </summary>
        private static void EnsureLitNormalVariantKeeper()
        {
            var urpLit = Shader.Find("Universal Render Pipeline/Lit");
            if (urpLit == null) return;
            Directory.CreateDirectory(KeywordKeeperDir);
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(KeywordKeeperTexPath);
            if (tex == null)
            {
                tex = new Texture2D(4, 4, TextureFormat.RGBA32, false, true) { name = "RuntimeLitNormalDummy" };
                var px = new Color32[16];
                for (int i = 0; i < 16; i++) px[i] = new Color32(128, 128, 255, 255);
                tex.SetPixels32(px);
                tex.Apply(false, false);
                AssetDatabase.CreateAsset(tex, KeywordKeeperTexPath);
            }
            var mat = AssetDatabase.LoadAssetAtPath<Material>(KeywordKeeperMatPath);
            if (mat == null)
            {
                mat = new Material(urpLit) { name = "RuntimeLitNormalKeeper" };
                AssetDatabase.CreateAsset(mat, KeywordKeeperMatPath);
            }
            if (mat.shader != urpLit) mat.shader = urpLit;
            mat.SetTexture("_BumpMap", tex);
            mat.SetFloat("_BumpScale", 1f);
            mat.SetFloat("_Smoothness", 0.4f);
            mat.EnableKeyword("_NORMALMAP");
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssets();
        }

        private static UniversalRenderPipelineAsset GetOrCreatePipeline(out bool created)
        {
            created = false;
            var rendererData = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
            if (rendererData == null)
            {
                rendererData = ScriptableObject.CreateInstance<UniversalRendererData>();
                // PostProcessData.GetDefaultPostProcessData() is internal in URP 14, so load the same
                // package asset it loads (AssetDatabase resolves "Packages/..." paths).
                rendererData.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(DefaultPostProcessDataPath);
                AssetDatabase.CreateAsset(rendererData, RendererPath);
                // Fill every [Reload] shader/resource reference expected by UniversalRendererData.
                ResourceReloader.ReloadAllNullIn(rendererData, UniversalRenderPipelineAsset.packagePath);
                EditorUtility.SetDirty(rendererData);
            }
            else if (rendererData.postProcessData == null)
            {
                rendererData.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(DefaultPostProcessDataPath);
                EditorUtility.SetDirty(rendererData);
            }
            if (rendererData.postProcessData == null)
            {
                Debug.LogWarning("[IronFront] Default URP PostProcessData was not found at '" + DefaultPostProcessDataPath +
                                 "'; post-processing may need it assigned manually on " + RendererPath + ".");
            }
            ConfigureRenderer(rendererData);

            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
            if (pipeline == null)
            {
                // URP fills default shaders/resources inside Create() via ResourceReloader.
                pipeline = UniversalRenderPipelineAsset.Create(rendererData);
                AssetDatabase.CreateAsset(pipeline, PipelinePath);
                created = true;
            }
            ConfigurePipeline(pipeline);
            EditorUtility.SetDirty(pipeline);
            return pipeline;
        }

        private static void ConfigureRenderer(UniversalRendererData data)
        {
            var so = new SerializedObject(data);
            // RenderingMode.Forward = 0 (cheaper than Forward+ on low-end mobile GPUs).
            SetInt(so, "m_RenderingMode", 0);
            // DepthPrimingMode.Disabled = 0 (avoids an extra depth prepass).
            SetInt(so, "m_DepthPrimingMode", 0);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void ConfigurePipeline(UniversalRenderPipelineAsset pipeline)
        {
            var so = new SerializedObject(pipeline);
            // Enum values below are the numeric enum values used by intValue (URP 14):
            //   MsaaQuality.Disabled = 1, LightRenderingMode.PerPixel = 1 (Disabled = 0, PerVertex = 2),
            //   StoreActionsOptimization.Discard = 1, ColorGradingMode.LowDynamicRange = 0,
            //   ShadowResolution._1024 = 1024.
            SetBool(so, "m_RequireDepthTexture", false);
            SetBool(so, "m_RequireOpaqueTexture", false);
            SetBool(so, "m_SupportsHDR", false);                 // LDR: less bandwidth on tile-based GPUs
            SetInt(so, "m_MSAA", 1);                             // Disabled on asset; SettingsService raises it per preset at runtime
            SetFloat(so, "m_RenderScale", 0.9f);                 // base value; runtime preset applies 0.75-1.0
            SetBool(so, "m_SupportsTerrainHoles", false);
            SetInt(so, "m_MainLightRenderingMode", 1);           // PerPixel
            SetBool(so, "m_MainLightShadowsSupported", true);
            SetInt(so, "m_MainLightShadowmapResolution", 1024);
            SetInt(so, "m_AdditionalLightsRenderingMode", 1);    // PerPixel
            SetInt(so, "m_AdditionalLightsPerObjectLimit", 2);   // runtime preset applies 1-4
            SetBool(so, "m_AdditionalLightShadowsSupported", false);
            SetFloat(so, "m_ShadowDistance", 40f);               // runtime preset applies 22-72 m
            SetInt(so, "m_ShadowCascadeCount", 2);               // runtime preset applies 1-4
            SetBool(so, "m_EnableLODCrossFade", false);
            SetBool(so, "m_SoftShadowsSupported", false);
            SetBool(so, "m_UseSRPBatcher", true);
            SetBool(so, "m_SupportsDynamicBatching", false);
            SetBool(so, "m_SupportsLightCookies", false);
            SetInt(so, "m_StoreActionsOptimization", 1);         // Discard: tile-friendly, skips storing unused targets
            SetInt(so, "m_ColorGradingMode", 0);                 // LowDynamicRange
            SetInt(so, "m_ColorGradingLutSize", 16);             // smallest URP LUT (16^3)
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        /// <summary>Also writes m_CustomRenderPipeline into ProjectSettings/GraphicsSettings.asset so the assignment persists.</summary>
        private static void PersistGraphicsPipeline(UniversalRenderPipelineAsset pipeline)
        {
            var assets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
            if (assets == null || assets.Length == 0) return;
            var so = new SerializedObject(assets[0]);
            var prop = so.FindProperty("m_CustomRenderPipeline");
            if (prop == null || prop.propertyType != SerializedPropertyType.ObjectReference) return;
            if (prop.objectReferenceValue == pipeline) return;
            prop.objectReferenceValue = pipeline;
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        /// <summary>Writes customRenderPipeline on every quality level in ProjectSettings/QualitySettings.asset.</summary>
        private static int PersistQualityPipelines(UniversalRenderPipelineAsset pipeline)
        {
            var assets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
            if (assets == null || assets.Length == 0) return 0;
            var so = new SerializedObject(assets[0]);
            var levels = so.FindProperty("m_QualitySettings");
            if (levels == null || !levels.isArray) return 0;
            int changed = 0;
            for (int i = 0; i < levels.arraySize; i++)
            {
                var level = levels.GetArrayElementAtIndex(i);
                var rp = level.FindPropertyRelative("customRenderPipeline");
                if (rp == null || rp.propertyType != SerializedPropertyType.ObjectReference) continue;
                if (rp.objectReferenceValue == pipeline) continue;
                rp.objectReferenceValue = pipeline;
                changed++;
            }
            if (changed > 0)
            {
                so.ApplyModifiedPropertiesWithoutUndo();
                AssetDatabase.SaveAssets();
            }
            return changed;
        }

        private static void ApplyAndroidPlayerSettings()
        {
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7 | AndroidArchitecture.ARM64;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[]
            {
                GraphicsDeviceType.OpenGLES3, GraphicsDeviceType.Vulkan
            });
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel24;
            PlayerSettings.SetManagedStrippingLevel(BuildTargetGroup.Android, ManagedStrippingLevel.Medium);
            EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;
            if (PlayerSettings.colorSpace != ColorSpace.Linear)
                PlayerSettings.colorSpace = ColorSpace.Linear;
        }

        /// <summary>Enables Low mesh compression on the generated weapon LOD OBJ files (reduces mesh memory).</summary>
        private static int ApplyWeaponMeshCompression()
        {
            if (!Directory.Exists(GeneratedWeaponsRoot)) return 0;
            int changed = 0;
            foreach (var dir in Directory.GetDirectories(GeneratedWeaponsRoot))
            {
                foreach (var file in Directory.GetFiles(dir, "*.obj"))
                {
                    string assetPath = file.Replace('\\', '/');
                    int idx = assetPath.IndexOf("Assets/", StringComparison.Ordinal);
                    if (idx < 0) continue;
                    assetPath = assetPath.Substring(idx);
                    var importer = AssetImporter.GetAtPath(assetPath) as ModelImporter;
                    if (importer == null || importer.meshCompression == ModelImporterMeshCompression.Low) continue;
                    importer.meshCompression = ModelImporterMeshCompression.Low;
                    importer.SaveAndReimport();
                    changed++;
                }
            }
            return changed;
        }

        // Serialized-property helpers: silently skip fields that a different URP patch version may have renamed.
        private static void SetBool(SerializedObject so, string name, bool value)
        {
            var p = so.FindProperty(name);
            if (p != null && p.propertyType == SerializedPropertyType.Boolean) p.boolValue = value;
        }

        private static void SetInt(SerializedObject so, string name, int value)
        {
            var p = so.FindProperty(name);
            if (p == null) return;
            // Both Integer and Enum properties store their underlying numeric value in intValue.
            // Do NOT use enumValueIndex: it is the popup index, not the enum value (e.g. in URP 14
            // MsaaQuality.Disabled has index 0 / value 1, LightRenderingMode.PerPixel has index 2 / value 1).
            if (p.propertyType == SerializedPropertyType.Integer || p.propertyType == SerializedPropertyType.Enum)
                p.intValue = value;
        }

        private static void SetFloat(SerializedObject so, string name, float value)
        {
            var p = so.FindProperty(name);
            if (p != null && p.propertyType == SerializedPropertyType.Float) p.floatValue = value;
        }
    }
}
#endif
