using UnityEngine;
using IronFront.Audio;

namespace IronFront.Core
{
    /// <summary>
    /// Entry point placed in Boot scene. Initializes services and loads main menu.
    /// </summary>
    public class Bootstrapper : MonoBehaviour
    {
        [SerializeField] private AudioService audioServicePrefab;

        private static bool _initialized;

        private void Awake()
        {
            if (_initialized)
            {
                Destroy(gameObject);
                return;
            }
            _initialized = true;
            DontDestroyOnLoad(gameObject);
            // Fresh event bus on every cold start (subscribers in the menu/match register themselves in OnEnable/Start).
            GameEvents.ClearAll();

            var save = new SaveService();
            save.Load();
            ServiceLocator.Register(save);

            var settings = new SettingsService(save);
            ServiceLocator.Register(settings);
            settings.ApplyAll();

            var flow = new SceneFlowService();
            flow.PendingAgentId = save.Data.settings.selectedAgent;
            flow.PendingMapId = save.Data.settings.selectedMap;
            flow.PendingModeId = save.Data.settings.selectedMode;
            ServiceLocator.Register(flow);

            var config = new GameConfigService();
            config.LoadAll();
            ServiceLocator.Register(config);

            SetupAudio(audioServicePrefab);

            Debug.Log("[Bootstrapper] Initialized. Loading Main Menu.");
            flow.LoadMainMenu();
        }

        private void SetupAudio(AudioService prefab)
        {
            AudioService audio;
            if (prefab != null)
            {
                audio = Instantiate(prefab);
            }
            else
            {
                var go = new GameObject("AudioService");
                audio = go.AddComponent<AudioService>();
            }
            DontDestroyOnLoad(audio.gameObject);
            ServiceLocator.Register(audio);
            var save = ServiceLocator.Get<SaveService>();
            audio.ApplyVolumes(save.Data.settings);
        }
    }
}
