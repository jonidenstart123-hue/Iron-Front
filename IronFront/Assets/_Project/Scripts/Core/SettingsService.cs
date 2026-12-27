using UnityEngine;
using UnityEngine.Rendering;

namespace IronFront.Core
{
    /// <summary>
    /// Applies player settings at runtime. Quality presets drive Unity QualitySettings knobs
    /// (shadows, cascade count, MSAA, pixel lights, anisotropic filtering, LOD bias, probes) and,
    /// when a URP asset is active, a runtime copy of that asset whose URP-specific budget is set
    /// per preset (render scale, MSAA sample count, shadow distance/cascades, per-object additional
    /// lights). The project-wide URP asset itself (HDR off, Forward renderer, SRP batcher, shadow
    /// resolution, depth/opaque textures off, ...) is authored by
    /// IronFront &gt; Setup &gt; 6. Optimization Setup into Assets/_Project/Settings/URP_Mobile.asset.
    /// NOTE: not executed inside Unity in the authoring sandbox.
    /// </summary>
    public class SettingsService
    {
        public static readonly string[] QualityNames = { "Low", "Medium", "High", "Ultra" };

        private readonly SaveService _save;
        public PlayerSettingsData Settings => _save.Data.settings;

        // Runtime-only URP copy (never dirties the project asset) so each preset changes real URP knobs.
        private static UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset _urpTemplate;
        private static UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset _urpRuntime;

        public SettingsService(SaveService save) { _save = save; }

        public void ApplyAll()
        {
            ApplyGraphics();
            ApplyAudio();
            ApplyFrameRate();
        }

        // ReSharper disable once CyclomaticComplexity
        public void ApplyGraphics()
        {
            int q = Mathf.Clamp(Settings.qualityPreset, 0, 3);
            if (QualitySettings.names != null && QualitySettings.names.Length > 0)
                QualitySettings.SetQualityLevel(Mathf.Min(q, QualitySettings.names.Length - 1), true);
            ApplyPreset(q);
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
        }

        /// <summary>Per-preset rendering budget (index 0..3 = Low / Medium / High / Ultra).</summary>
        public static void ApplyPreset(int q)
        {
            q = Mathf.Clamp(q, 0, 3);
            switch (q)
            {
                case 0: // Low - entry-level phones, 60 fps target
                    QualitySettings.shadows = ShadowQuality.HardOnly;
                    QualitySettings.shadowResolution = ShadowResolution.Low;
                    QualitySettings.shadowDistance = 22f;
                    QualitySettings.shadowCascades = 1;
                    QualitySettings.shadowProjection = ShadowProjection.StableFit;
                    QualitySettings.pixelLightCount = 1;
                    QualitySettings.antiAliasing = 0;
                    QualitySettings.anisotropicFiltering = AnisotropicFiltering.Disable;
                    QualitySettings.lodBias = 0.7f;
                    QualitySettings.maximumLODLevel = 0;
                    QualitySettings.softParticles = false;
                    QualitySettings.realtimeReflectionProbes = false;
                    QualitySettings.vSyncCount = 0;
                    break;
                case 1: // Medium (default)
                    QualitySettings.shadows = ShadowQuality.All;
                    QualitySettings.shadowResolution = ShadowResolution.Medium;
                    QualitySettings.shadowDistance = 36f;
                    QualitySettings.shadowCascades = 2;
                    QualitySettings.shadowProjection = ShadowProjection.StableFit;
                    QualitySettings.pixelLightCount = 2;
                    QualitySettings.antiAliasing = 0;
                    QualitySettings.anisotropicFiltering = AnisotropicFiltering.PerTexture;
                    QualitySettings.lodBias = 1f;
                    QualitySettings.maximumLODLevel = 0;
                    QualitySettings.softParticles = false;
                    QualitySettings.realtimeReflectionProbes = false;
                    QualitySettings.vSyncCount = 0;
                    break;
                case 2: // High
                    QualitySettings.shadows = ShadowQuality.All;
                    QualitySettings.shadowResolution = ShadowResolution.High;
                    QualitySettings.shadowDistance = 52f;
                    QualitySettings.shadowCascades = 2;
                    QualitySettings.shadowProjection = ShadowProjection.StableFit;
                    QualitySettings.pixelLightCount = 3;
                    QualitySettings.antiAliasing = 2;
                    QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable;
                    QualitySettings.lodBias = 1.5f;
                    QualitySettings.maximumLODLevel = 0;
                    QualitySettings.softParticles = true;
                    QualitySettings.realtimeReflectionProbes = false;
                    QualitySettings.vSyncCount = 0;
                    break;
                default: // Ultra - flagship / desktop
                    QualitySettings.shadows = ShadowQuality.All;
                    QualitySettings.shadowResolution = ShadowResolution.VeryHigh;
                    QualitySettings.shadowDistance = 72f;
                    QualitySettings.shadowCascades = 4;
                    QualitySettings.shadowProjection = ShadowProjection.StableFit;
                    QualitySettings.pixelLightCount = 4;
                    QualitySettings.antiAliasing = 4;
                    QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable;
                    QualitySettings.lodBias = 2f;
                    QualitySettings.maximumLODLevel = 0;
                    QualitySettings.softParticles = true;
                    QualitySettings.realtimeReflectionProbes = true;
                    QualitySettings.vSyncCount = 0;
                    break;
            }
            ApplyUrpPreset(q);
        }

        /// <summary>
        /// Applies the URP-specific part of a preset to a runtime copy of the active URP asset
        /// (render scale, MSAA, shadow distance/cascades, per-object additional lights).
        /// Uses public URP 14 property setters only; skipped when no URP asset is active.
        /// </summary>
        private static void ApplyUrpPreset(int q)
        {
            if (_urpTemplate == null)
            {
                _urpTemplate = GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
                if (_urpTemplate == null) return;
            }
            if (_urpRuntime == null)
            {
                _urpRuntime = UnityEngine.Object.Instantiate(_urpTemplate);
                _urpRuntime.name = _urpTemplate.name + " (Runtime Preset)";
            }
            // Assign after QualitySettings.SetQualityLevel so the runtime copy stays the active pipeline.
            QualitySettings.renderPipeline = _urpRuntime;
            switch (q)
            {
                case 0: // Low
                    _urpRuntime.renderScale = 0.75f;
                    _urpRuntime.msaaSampleCount = 1;          // MsaaQuality.Disabled
                    _urpRuntime.shadowDistance = 22f;
                    _urpRuntime.shadowCascadeCount = 1;
                    _urpRuntime.maxAdditionalLightsCount = 1;
                    break;
                case 1: // Medium
                    _urpRuntime.renderScale = 0.9f;
                    _urpRuntime.msaaSampleCount = 1;
                    _urpRuntime.shadowDistance = 36f;
                    _urpRuntime.shadowCascadeCount = 2;
                    _urpRuntime.maxAdditionalLightsCount = 2;
                    break;
                case 2: // High
                    _urpRuntime.renderScale = 1.0f;
                    _urpRuntime.msaaSampleCount = 2;
                    _urpRuntime.shadowDistance = 52f;
                    _urpRuntime.shadowCascadeCount = 2;
                    _urpRuntime.maxAdditionalLightsCount = 3;
                    break;
                default: // Ultra
                    _urpRuntime.renderScale = 1.0f;
                    _urpRuntime.msaaSampleCount = 4;
                    _urpRuntime.shadowDistance = 72f;
                    _urpRuntime.shadowCascadeCount = 4;
                    _urpRuntime.maxAdditionalLightsCount = 4;
                    break;
            }
        }

        public void ApplyFrameRate()
        {
            // vsync off so Application.targetFrameRate is honoured on Android.
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = Settings.targetFps <= 0 ? 60 : Mathf.Clamp(Settings.targetFps, 30, 144);
        }

        public void ApplyAudio()
        {
            AudioListener.volume = Mathf.Clamp01(Settings.masterVolume);
            // Per-bus volumes (music/sfx/ambience/voice) are applied by AudioService.ApplyVolumes
            // using the user's mixer when one is assigned; otherwise master volume is the fallback.
        }

        public void SetQualityPreset(int preset)
        {
            Settings.qualityPreset = Mathf.Clamp(preset, 0, 3);
            ApplyGraphics();
            _save.Save();
        }

        public void SetFps(int fps)
        {
            Settings.targetFps = Mathf.Clamp(fps <= 0 ? 60 : fps, 30, 144);
            ApplyFrameRate();
            _save.Save();
        }
    }
}
