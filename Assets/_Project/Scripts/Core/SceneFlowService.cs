using UnityEngine;
using UnityEngine.SceneManagement;

namespace IronFront.Core
{
    public class SceneFlowService
    {
        public string PendingMapId { get; set; } = GameIds.Maps.Sandstone;
        public string PendingModeId { get; set; } = GameIds.Modes.TrainingBots;
        public string PendingAgentId { get; set; } = GameIds.Agents.Viper;

        public void LoadBoot() => SceneManager.LoadScene(GameIds.Scenes.Boot);
        public void LoadMainMenu() => SceneManager.LoadScene(GameIds.Scenes.MainMenu);

        public void LoadMatch(string mapId)
        {
            PendingMapId = mapId;
            var scene = GameIds.Scenes.Match(mapId);
            Debug.Log($"[SceneFlow] Loading {scene}");
            SceneManager.LoadScene(scene);
        }

        public void ReloadCurrent() => SceneManager.LoadScene(SceneManager.GetActiveScene().name);
    }
}
