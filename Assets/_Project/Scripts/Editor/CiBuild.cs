#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;
using IronFront.Core;

namespace IronFront.Editor
{
    /// <summary>
    /// Batchmode CI entry point (game-ci/unity-builder buildMethod: IronFront.Editor.CiBuild.BuildAndroid).
    /// The repository does not commit the editor-generated content, so CI first runs the same
    /// setup chain as the IronFront menu items and then builds the Android APK:
    ///   configs -> base scenes -> audio -> rigged agent prefabs -> weapon prefabs/materials -> URP + Android settings -> APK.
    /// Written against Unity 2022.3 LTS APIs; it has NOT been executed inside Unity in the authoring sandbox.
    /// </summary>
    public static class CiBuild
    {
        public const string ApplicationIdentifier = "com.ironfront.mobile";
        public const string CompanyName = "IronFront";
        public const string ProductName = "IronFront";
        public const string BundleVersion = "0.1.0";

        [MenuItem("IronFront/Setup/CI: Run Full Setup + Build Android APK")]
        public static void BuildAndroid()
        {
            try
            {
                RunSetup();
                ConfigureApplicationIdentity();

                string outputPath = ResolveOutputPath();
                string[] scenes = CollectScenes();

                SwitchToAndroidIfNeeded();

                Debug.Log("[IronFront][CI] Building " + scenes.Length + " scenes -> " + outputPath);
                var options = new BuildPlayerOptions
                {
                    scenes = scenes,
                    locationPathName = outputPath,
                    target = BuildTarget.Android,
                    options = BuildOptions.None
                };

                BuildReport report = BuildPipeline.BuildPlayer(options);
                BuildSummary summary = report != null ? report.summary : default(BuildSummary);

                Debug.Log("[IronFront][CI] Build result: " + summary.result +
                          ", errors: " + summary.totalErrors +
                          ", warnings: " + summary.totalWarnings +
                          ", size: " + summary.totalSize + " bytes" +
                          ", time: " + summary.totalTime);

                if (report == null || summary.result != BuildResult.Succeeded)
                {
                    Debug.LogError("[IronFront][CI] Android build FAILED: " + summary.result);
                    EditorApplication.Exit(1);
                    return;
                }

                Debug.Log("[IronFront][CI] APK OK: " + outputPath);
            }
            catch (Exception e)
            {
                Debug.LogError("[IronFront][CI] FAILED: " + e);
                EditorApplication.Exit(1);
            }
        }

        public static void RunSetup()
        {
            Debug.Log("[IronFront][CI] 1/6 Default config assets");
            DefaultConfigCreator.CreateDefaults();

            Debug.Log("[IronFront][CI] 2/6 Base scenes (Boot, MainMenu, " + GameIds.Maps.All.Length + " match scenes: " + string.Join(", ", GameIds.Maps.All) + ")");
            ProjectSetupMenu.CreateBaseScenes();

            Debug.Log("[IronFront][CI] 3/6 Audio setup");
            AudioSetup.SetupAll();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            Debug.Log("[IronFront][CI] 4/6 Rigged agent prefabs + animator controllers");
            AgentRigSetup.BuildAll();

            Debug.Log("[IronFront][CI] 5/6 Weapon prefabs + URP materials + LODGroups");
            WeaponPrefabSetup.BuildAll();

            Debug.Log("[IronFront][CI] 6/6 URP mobile asset + Android player settings");
            OptimizationSetup.Apply();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
        }

        private static void ConfigureApplicationIdentity()
        {
            PlayerSettings.companyName = CompanyName;
            PlayerSettings.productName = ProductName;
            PlayerSettings.bundleVersion = BundleVersion;
            PlayerSettings.Android.bundleVersionCode = 1;
            PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android, ApplicationIdentifier);
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            Debug.Log("[IronFront][CI] Application identity: " + ApplicationIdentifier + " (" + ProductName + " " + BundleVersion + ")");
        }

        private static void SwitchToAndroidIfNeeded()
        {
            if (EditorUserBuildSettings.activeBuildTarget == BuildTarget.Android) return;
            Debug.Log("[IronFront][CI] Switching active build target to Android...");
            if (!EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Android, BuildTarget.Android))
                throw new Exception("Could not switch active build target to Android. Is Android Build Support installed in the Unity image?");
        }

        private static string ResolveOutputPath()
        {
            // The Unity project lives at the repository root: Application.dataPath = <repo>/Assets.
            // The workflow uploads <repo>/build/Android/**/*.apk.
            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
            string env = Environment.GetEnvironmentVariable("IRONFRONT_APK_PATH");
            string path = string.IsNullOrEmpty(env)
                ? Path.Combine(projectRoot, "build", "Android", ProductName + ".apk")
                : Path.GetFullPath(env);
            string dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            return path;
        }

        private static string[] CollectScenes()
        {
            var scenes = new List<string>();
            foreach (var s in EditorBuildSettings.scenes)
            {
                if (s != null && s.enabled && File.Exists(s.path)) scenes.Add(s.path);
            }
            if (scenes.Count == 0)
                throw new Exception("No enabled scenes found in EditorBuildSettings after scene setup.");
            return scenes.ToArray();
        }
    }
}
#endif
