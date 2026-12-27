using UnityEngine;
using UnityEngine.UI;
using TMPro;
using IronFront.Core;
using IronFront.Data;

namespace IronFront.UI
{
    /// <summary>Main menu screen logic. Bind buttons/panels in Unity Inspector.</summary>
    public class MainMenuController : MonoBehaviour
    {
        [Header("Panels")]
        public GameObject panelHome;
        public GameObject panelModes;
        public GameObject panelMaps;
        public GameObject panelAgents;
        public GameObject panelWeapons;
        public GameObject panelInventory;
        public GameObject panelProfile;
        public GameObject panelSettings;

        [Header("Labels")]
        public TMP_Text selectedModeText;
        public TMP_Text selectedMapText;
        public TMP_Text selectedAgentText;
        public TMP_Text statusText;

        [Header("Preview")]
        public Transform agentPreviewSpawn;
        public Camera previewCamera;
        private GameObject _previewInstance;

        private SaveService _save;
        private SceneFlowService _flow;
        private GameConfigService _config;
        private IronFront.Audio.AudioService _audio;
        private GameObject _activePanel;

        private void Start()
        {
            _save = ServiceLocator.Get<SaveService>();
            _flow = ServiceLocator.Get<SceneFlowService>();
            _config = ServiceLocator.Get<GameConfigService>();
            ServiceLocator.TryGet<IronFront.Audio.AudioService>(out _audio);
            if (_audio != null) _audio.PlayMenuMusic();
            SetActivePanel(panelHome);
            RefreshLabels();
            RefreshAgentPreview();
        }

        public void ShowHome() => ShowPanel(panelHome);
        public void ShowModes() => ShowPanel(panelModes);
        public void ShowMaps() => ShowPanel(panelMaps);
        public void ShowAgents() => ShowPanel(panelAgents);
        public void ShowWeapons() => ShowPanel(panelWeapons);
        public void ShowInventory() => ShowPanel(panelInventory);
        public void ShowProfile() => ShowPanel(panelProfile);
        public void ShowSettings() => ShowPanel(panelSettings);

        private void ShowPanel(GameObject panel)
        {
            if (panel == _activePanel) return;
            SetActivePanel(panel);
            _audio?.PlayUiOpen();
        }

        private void SetActivePanel(GameObject panel)
        {
            _activePanel = panel;
            foreach (var p in new[] { panelHome, panelModes, panelMaps, panelAgents, panelWeapons, panelInventory, panelProfile, panelSettings })
                if (p != null) p.SetActive(p == panel);
        }

        public void Play()
        {
            if (_save == null || _flow == null) return;
            _audio?.PlayUiClick(0.9f);
            _save.Data.settings.selectedMode = _flow.PendingModeId;
            _save.Data.settings.selectedMap = _flow.PendingMapId;
            _save.Data.settings.selectedAgent = _flow.PendingAgentId;
            _save.Save();
            _flow.LoadMatch(_flow.PendingMapId);
        }

        public void SelectMode(string modeId)
        {
            _flow.PendingModeId = modeId;
            _save.Data.settings.selectedMode = modeId;
            _save.Save();
            _audio?.PlayUiSelect();
            RefreshLabels();
            SetStatus($"Mode: {modeId}");
        }

        public void SelectMap(string mapId)
        {
            _flow.PendingMapId = mapId;
            _save.Data.settings.selectedMap = mapId;
            _save.Save();
            _audio?.PlayUiSelect();
            RefreshLabels();
            SetStatus($"Map: {mapId}");
        }

        public void SelectAgent(string agentId)
        {
            _flow.PendingAgentId = agentId;
            _save.Data.settings.selectedAgent = agentId;
            _save.Save();
            _audio?.PlayUiSelect();
            RefreshLabels();
            RefreshAgentPreview();
            SetStatus($"Agent: {agentId}");
        }

        public void SelectPrimary(string weaponId) { _save.Data.settings.primaryWeapon = weaponId; _save.Save(); _audio?.PlayUiSelect(); SetStatus($"Primary: {weaponId}"); }
        public void SelectSecondary(string weaponId) { _save.Data.settings.secondaryWeapon = weaponId; _save.Save(); _audio?.PlayUiSelect(); SetStatus($"Secondary: {weaponId}"); }
        public void SelectMelee(string weaponId) { _save.Data.settings.meleeWeapon = weaponId; _save.Save(); _audio?.PlayUiSelect(); SetStatus($"Melee: {weaponId}"); }

        public void SetQuality(int preset)
        {
            ServiceLocator.Get<SettingsService>()?.SetQualityPreset(preset);
            _audio?.PlayUiClick();
            int q = Mathf.Clamp(preset, 0, SettingsService.QualityNames.Length - 1);
            SetStatus($"Quality: {SettingsService.QualityNames[q]}");
        }

        public void SetFps(int fps)
        {
            ServiceLocator.Get<SettingsService>()?.SetFps(fps);
            _audio?.PlayUiClick();
            SetStatus($"FPS: {fps}");
        }

        public void Quit()
        {
            _audio?.PlayUiClick();
            Application.Quit();
        }

        private void RefreshLabels()
        {
            if (selectedModeText != null) selectedModeText.text = $"Mode: {_flow.PendingModeId}";
            if (selectedMapText != null) selectedMapText.text = $"Map: {_flow.PendingMapId}";
            if (selectedAgentText != null) selectedAgentText.text = $"Agent: {_flow.PendingAgentId}";
        }

        private void RefreshAgentPreview()
        {
            if (agentPreviewSpawn == null || _config == null) return;
            if (_previewInstance != null) Destroy(_previewInstance);
            var agent = _config.GetAgent(_flow.PendingAgentId);
            if (agent != null && agent.menuPreviewPrefab != null)
            {
                _previewInstance = Instantiate(agent.menuPreviewPrefab, agentPreviewSpawn.position, agentPreviewSpawn.rotation, agentPreviewSpawn);
            }
            else
            {
                // Placeholder capsule shown when real model not imported yet.
                _previewInstance = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                _previewInstance.transform.SetParent(agentPreviewSpawn, false);
                _previewInstance.transform.localPosition = Vector3.zero;
            }
        }

        private void SetStatus(string msg) { if (statusText != null) statusText.text = msg; }
    }
}
