#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using System.IO;
using IronFront.Core;

namespace IronFront.Editor
{
    public static class ProjectSetupMenu
    {
        [MenuItem("IronFront/Setup/Create Base Scenes")]
        public static void CreateBaseScenes()
        {
            CreateBootScene();
            CreateMainMenuScene();
            foreach (var map in GameIds.Maps.All)
                CreateMatchScene(map);
            RegisterBuildScenes();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[IronFront] Base scenes created (Boot, MainMenu + " + GameIds.Maps.All.Length + " match scenes registered in Build Settings).");
        }

        /// <summary>Registers Boot -> MainMenu -> Match_* in EditorBuildSettings so local and CI APK builds include them.</summary>
        private static void RegisterBuildScenes()
        {
            const string bootPath = "Assets/_Project/Scenes/Boot/Boot.unity";
            const string menuPath = "Assets/_Project/Scenes/MainMenu/MainMenu.unity";
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene>
            {
                new EditorBuildSettingsScene(bootPath, true),
                new EditorBuildSettingsScene(menuPath, true)
            };
            foreach (var map in GameIds.Maps.All)
            {
                var path = $"Assets/_Project/Scenes/Maps/Match_{map}.unity";
                if (File.Exists(path)) scenes.Add(new EditorBuildSettingsScene(path, true));
            }
            EditorBuildSettings.scenes = scenes.ToArray();
        }

        private static void EnsureFolder(string path)
        {
            if (Directory.Exists(path)) return;
            Directory.CreateDirectory(path);
        }

        private static void CreateBootScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var boot = new GameObject("Bootstrapper");
            boot.AddComponent<IronFront.Core.Bootstrapper>();
            var cam = new GameObject("Camera");
            var camera = cam.AddComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            cam.AddComponent<AudioListener>();
            EnsureFolder("Assets/_Project/Scenes/Boot");
            EditorSceneManager.SaveScene(scene, "Assets/_Project/Scenes/Boot/Boot.unity");
        }

        private static void CreateMainMenuScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(UnityEngine.UI.CanvasScaler), typeof(UnityEngine.UI.GraphicRaycaster));
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGo.GetComponent<UnityEngine.UI.CanvasScaler>();
            scaler.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);

            var controller = new GameObject("MainMenuController");
            controller.AddComponent<IronFront.UI.MainMenuController>();

            var previewSpawn = new GameObject("AgentPreviewSpawn").transform;
            previewSpawn.position = new Vector3(0, 0, 0);

            EnsureFolder("Assets/_Project/Scenes/MainMenu");
            EditorSceneManager.SaveScene(scene, "Assets/_Project/Scenes/MainMenu/MainMenu.unity");
        }

        private static void CreateMatchScene(string mapId)
        {
            // Empty scene: MapRuntimeBuilder creates lighting, geometry, colliders and spawns from
            // Assets/_Project/Resources/Maps/<mapId>.json, so no placeholder ground/spawns are saved.
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            var player = new GameObject("Player");
            player.tag = "Player";
            var cc = player.AddComponent<CharacterController>();
            cc.height = 1.8f;
            cc.center = new Vector3(0, 0.9f, 0);
            var health = player.AddComponent<IronFront.Health.HealthComponent>();
            var pc = player.AddComponent<IronFront.Player.PlayerController>();
            pc.health = health;
            var interact = player.AddComponent<IronFront.Player.PlayerInteraction>();
            interact.health = health;

            var camRoot = new GameObject("CameraRoot").transform;
            camRoot.SetParent(player.transform);
            camRoot.localPosition = new Vector3(0, 1.6f, 0);
            var camGo = new GameObject("FPSCamera");
            camGo.tag = "MainCamera";
            camGo.transform.SetParent(camRoot);
            camGo.transform.localPosition = Vector3.zero;
            var cam = camGo.AddComponent<Camera>();
            cam.fieldOfView = 70f;
            cam.nearClipPlane = 0.05f;
            camGo.AddComponent<AudioListener>();
            var fpsCam = camGo.AddComponent<IronFront.Player.FirstPersonCamera>();
            fpsCam.cam = cam;
            pc.cameraRoot = camRoot;
            pc.playerCamera = cam;
            interact.playerCamera = cam;

            var mount = new GameObject("WeaponMount").transform;
            mount.SetParent(camGo.transform);
            // Camera-space anchor at origin: the spawned WeaponViewModel drives the hip/ADS pose.
            mount.localPosition = Vector3.zero;
            mount.localRotation = Quaternion.identity;

            var weaponCtrl = player.AddComponent<IronFront.Weapons.WeaponController>();
            weaponCtrl.playerCamera = cam;
            weaponCtrl.weaponMount = mount;
            weaponCtrl.health = health;
            weaponCtrl.playerController = pc;
            weaponCtrl.fpsCamera = fpsCam;

            var grenadeCtrl = player.AddComponent<IronFront.Weapons.GrenadeController>();
            grenadeCtrl.playerCamera = cam;

            // Runtime arena (Resources/Maps/<mapId>.json): geometry chunks, colliders, spawns, bomb sites,
            // lighting/atmosphere, NavMesh and audio hooks. Built in Awake before MatchManager.Start.
            var mapGo = new GameObject("MapRuntime");
            var builder = mapGo.AddComponent<IronFront.Maps.MapRuntimeBuilder>();
            builder.mapId = mapId;
            builder.autoBuildOnAwake = true;
            builder.bakeNavMesh = true;

            // Match manager
            var mmGo = new GameObject("MatchManager");
            var mm = mmGo.AddComponent<IronFront.GameModes.MatchManager>();
            mm.player = player.transform;
            mm.mapIdOverride = mapId;

            // HUD canvas (basic) + EventSystem so UI buttons/joysticks can receive touches.
            var hud = CreateBasicHud();
            hud.playerHealth = health;
            hud.weaponController = weaponCtrl;
            hud.playerController = pc;
            if (UnityEngine.Object.FindObjectOfType<UnityEngine.EventSystems.EventSystem>() == null)
            {
                new GameObject("EventSystem", typeof(UnityEngine.EventSystems.EventSystem),
                    typeof(UnityEngine.EventSystems.StandaloneInputModule));
            }

            EnsureFolder("Assets/_Project/Scenes/Maps");
            EditorSceneManager.SaveScene(scene, $"Assets/_Project/Scenes/Maps/Match_{mapId}.unity");
        }

        private static IronFront.UI.HudController CreateBasicHud()
        {
            var canvasGo = new GameObject("HUDCanvas", typeof(Canvas), typeof(UnityEngine.UI.CanvasScaler), typeof(UnityEngine.UI.GraphicRaycaster));
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGo.GetComponent<UnityEngine.UI.CanvasScaler>();
            scaler.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            return canvasGo.AddComponent<IronFront.UI.HudController>();
        }
    }
}
#endif
