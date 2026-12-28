using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using IronFront.Core;
using IronFront.Data;

namespace IronFront.UI
{
    /// <summary>
    /// CS2-style main menu built entirely at runtime with legacy UnityEngine.UI.
    /// Layout (1920x1080 reference, height-matched):
    ///   top bar   INVENTORY | LOADOUT | PLAY | STORE | NEWS (PLAY highlighted by default) + settings
    ///   left      ARMORY PASS + NEW &amp; POPULAR featured map cards + current loadout
    ///   centre    live 3D agent (aim pose) holding the selected primary weapon on the MenuDiorama stage
    ///   right     friends / local roster list with avatars and status dots
    ///   bottom    PLAY dock: mode / map / agent selectors + big PLAY button
    /// Tab panels (inventory, loadout, store, news) and the settings modal live in MainMenuPanels.cs.
    /// </summary>
    public partial class MainMenuController : MonoBehaviour
    {
        [Header("Stage (auto-resolved when empty)")]
        public Camera previewCamera;
        public Transform agentPreviewSpawn;

        private const float RefW = 1920f;
        private const float LeftX = 44f;
        private const float LeftW = 372f;
        private const float ContentLeft = 440f;
        private const float ContentRight = 372f;
        private const float ContentTop = 84f;
        private const float ContentBottom = 24f;

        // Same pose anchors the procedural Aim clip uses (Tools/ModelForge/animations.py w_aim).
        private static readonly Vector3 WeaponLocalPos = new Vector3(0.05f, 1.378f, 0.288f);
        private static readonly Vector3 WeaponLocalEuler = new Vector3(-0.5f, 0.7f, 0.5f);
        private static readonly Vector3 CamPos = new Vector3(-1.38f, 1.52f, 5.15f);
        private static readonly Vector3 CamTarget = new Vector3(-0.16f, 1.07f, 0f);

        private static readonly string[] TabLabels = { "INVENTORY", "LOADOUT", "PLAY", "STORE", "NEWS" };
        private static readonly string[] FeaturedMaps = { GameIds.Maps.Sandstone, GameIds.Maps.Mirage };

        private class NavTab
        {
            public Button button;
            public UiButtonFx fx;
            public Image underline;
            public RectTransform rt;
        }

        // services (fallbacks are created when the scene is opened without Bootstrapper)
        private SaveService _save;
        private SceneFlowService _flow;
        private GameConfigService _config;
        private SettingsService _settings;
        private IronFront.Audio.AudioService _audio;

        // stage
        private bool _stageConfigured;
        private GameObject _previewInstance;
        private Transform _weaponHolder;
        private GameObject _weaponInstance;
        private string _previewAgentId;
        private string _previewWeaponId;

        // ui
        private Canvas _canvas;
        private RectTransform _uiRoot;
        private RectTransform _topBar;
        private RectTransform _contentHost;
        private GameObject _settingsOverlay;
        private readonly NavTab[] _tabs = new NavTab[5];
        private readonly GameObject[] _tabPanels = new GameObject[5];
        private int _activeTab = 2;

        // play dock widgets
        private Text _playModeName, _playModeDesc, _playMapName, _playMapDesc, _playMapMeta, _playAgentName, _playAgentDesc, _playAgentTeam, _playButtonSub, _loadoutChips;
        private RawImage _playMapThumb, _playAgentThumb;
        private RectTransform _friendsRoot;
        private Text _profileText;

        // featured cards
        private readonly List<KeyValuePair<string, UiButtonFx>> _featuredFx = new List<KeyValuePair<string, UiButtonFx>>();

        // inventory / loadout / settings widgets (built in MainMenuPanels.cs)
        private readonly List<KeyValuePair<string, UiButtonFx>> _agentCardFx = new List<KeyValuePair<string, UiButtonFx>>();
        private readonly List<KeyValuePair<string, UiButtonFx>> _primaryCardFx = new List<KeyValuePair<string, UiButtonFx>>();
        private readonly List<KeyValuePair<string, UiButtonFx>> _secondaryCardFx = new List<KeyValuePair<string, UiButtonFx>>();
        private readonly List<KeyValuePair<string, UiButtonFx>> _meleeCardFx = new List<KeyValuePair<string, UiButtonFx>>();
        private readonly List<UiButtonFx> _menuQualityFx = new List<UiButtonFx>();
        private readonly List<UiButtonFx> _menuFpsFx = new List<UiButtonFx>();
        private Text _menuSensVal, _menuAdsVal, _menuInvertVal, _menuVolVal, _menuFpsVal, _menuQualityVal;
        private Text _inventoryStatsText;
        private Text _featuredTagText;

        // toast
        private CanvasGroup _toastGroup;
        private Text _toastText;
        private float _toastTimer;

        // ================================================================== LIFECYCLE
        private void Start()
        {
            EnsureServices();
            if (_audio != null) _audio.PlayMenuMusic();
            ConfigureStage();
            BuildUi();
            ShowTab(2, true);
            RefreshSelection();
            RefreshPreview(true);
        }

        private void EnsureServices()
        {
            if (!ServiceLocator.TryGet<SaveService>(out _save) || _save == null)
            {
                _save = new SaveService();
                _save.Load();
            }
            if (!ServiceLocator.TryGet<SceneFlowService>(out _flow) || _flow == null)
            {
                _flow = new SceneFlowService();
                _flow.PendingModeId = _save.Data.settings.selectedMode;
                _flow.PendingMapId = _save.Data.settings.selectedMap;
                _flow.PendingAgentId = _save.Data.settings.selectedAgent;
            }
            if (!ServiceLocator.TryGet<GameConfigService>(out _config) || _config == null)
            {
                _config = new GameConfigService();
                _config.LoadAll();
            }
            if (!ServiceLocator.TryGet<SettingsService>(out _settings) || _settings == null)
                _settings = new SettingsService(_save);
            if (!ServiceLocator.TryGet<IronFront.Audio.AudioService>(out _audio)) _audio = null;

            // Repair selections that point at content which no longer exists.
            if (_config.GetMode(_flow.PendingModeId) == null) _flow.PendingModeId = GameIds.Modes.TrainingBots;
            if (_config.GetMap(_flow.PendingMapId) == null) _flow.PendingMapId = GameIds.Maps.Sandstone;
            if (_config.GetAgent(_flow.PendingAgentId) == null) _flow.PendingAgentId = GameIds.Agents.Viper;
        }

        private void Update()
        {
            // subtle live-camera drift so the stage never feels like a static image
            if (_stageConfigured && previewCamera != null)
            {
                float t = Time.unscaledTime;
                Vector3 p = CamPos + new Vector3(Mathf.Sin(t * 0.23f) * 0.055f, Mathf.Sin(t * 0.17f + 1.2f) * 0.028f, 0f);
                float k = 1f - Mathf.Exp(-Time.unscaledDeltaTime * 3f);
                previewCamera.transform.position = Vector3.Lerp(previewCamera.transform.position, p, k);
                Quaternion target = Quaternion.LookRotation(CamTarget - previewCamera.transform.position, Vector3.up);
                previewCamera.transform.rotation = Quaternion.Slerp(previewCamera.transform.rotation, target, k);
            }
            // gentle breathing sway on the preview weapon / agent root
            if (_previewInstance != null)
            {
                float t = Time.unscaledTime;
                _previewInstance.transform.localRotation = Quaternion.Euler(0f, Mathf.Sin(t * 0.5f) * 1.2f, 0f);
            }

            if (_toastTimer > 0f)
            {
                _toastTimer -= Time.unscaledDeltaTime;
                if (_toastGroup != null) _toastGroup.alpha = Mathf.Clamp01(_toastTimer / 0.5f);
            }
        }

        // ================================================================== STAGE (3D background + agent preview)
        private void ConfigureStage()
        {
            if (previewCamera == null) previewCamera = Camera.main;
            if (previewCamera == null)
            {
                var camGo = new GameObject("MenuCamera");
                camGo.tag = "MainCamera";
                previewCamera = camGo.AddComponent<Camera>();
                camGo.AddComponent<AudioListener>();
            }
            // Only one active camera should render the stage.
            foreach (var cam in FindObjectsOfType<Camera>())
            {
                if (cam != null && cam != previewCamera) cam.gameObject.SetActive(false);
            }
            previewCamera.gameObject.SetActive(true);
            previewCamera.fieldOfView = 31f;
            previewCamera.nearClipPlane = 0.08f;
            previewCamera.farClipPlane = 90f;
            previewCamera.clearFlags = CameraClearFlags.SolidColor;
            previewCamera.backgroundColor = new Color(0.80f, 0.65f, 0.46f, 1f);
            previewCamera.transform.position = CamPos;
            previewCamera.transform.rotation = Quaternion.LookRotation(CamTarget - CamPos, Vector3.up);

            if (agentPreviewSpawn == null)
            {
                var existing = GameObject.Find("AgentPreviewSpawn");
                agentPreviewSpawn = existing != null ? existing.transform : new GameObject("AgentPreviewSpawn").transform;
            }
            agentPreviewSpawn.position = new Vector3(0f, 0.03f, 0f);
            agentPreviewSpawn.rotation = Quaternion.identity;
            _stageConfigured = true;
        }

        private void RefreshPreview(bool agentChanged)
        {
            if (agentPreviewSpawn == null || _config == null) return;
            if (agentChanged || _previewInstance == null || _previewAgentId != _flow.PendingAgentId)
            {
                if (_previewInstance != null) Destroy(_previewInstance);
                if (_weaponInstance != null) Destroy(_weaponInstance);
                _previewInstance = null;
                _weaponInstance = null;
                _weaponHolder = null;
                _previewAgentId = _flow.PendingAgentId;

                var agent = _config.GetAgent(_flow.PendingAgentId);
                GameObject prefab = agent != null ? (agent.menuPreviewPrefab != null ? agent.menuPreviewPrefab : agent.characterPrefab) : null;
                if (prefab != null)
                {
                    _previewInstance = Instantiate(prefab, agentPreviewSpawn.position, agentPreviewSpawn.rotation);
                    _previewInstance.name = "Preview_" + _flow.PendingAgentId;
                    _previewInstance.transform.localScale = Vector3.one;
                    foreach (var col in _previewInstance.GetComponentsInChildren<Collider>(true)) Destroy(col);
                    var showcase = _previewInstance.GetComponent<MenuAgentShowcase>();
                    if (showcase == null) showcase = _previewInstance.AddComponent<MenuAgentShowcase>();
                    showcase.stateName = "Aim";
                    showcase.delay = 0.15f;
                }
                else
                {
                    // fallback dummy when agent prefabs are missing (GLB import failure)
                    _previewInstance = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                    _previewInstance.name = "Preview_Fallback";
                    Destroy(_previewInstance.GetComponent<Collider>());
                    _previewInstance.transform.position = agentPreviewSpawn.position + new Vector3(0f, 0.95f, 0f);
                    _previewInstance.transform.localScale = new Vector3(0.62f, 0.95f, 0.62f);
                    var rend = _previewInstance.GetComponent<Renderer>();
                    if (rend != null)
                    {
                        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));
                        mat.color = new Color(0.36f, 0.46f, 0.58f);
                        rend.material = mat;
                    }
                }
                _weaponHolder = new GameObject("MenuWeapon").transform;
                _weaponHolder.SetParent(_previewInstance.transform, false);
                _weaponHolder.localPosition = WeaponLocalPos;
                _weaponHolder.localRotation = Quaternion.Euler(WeaponLocalEuler);
                _weaponHolder.localScale = Vector3.one;
            }
            RefreshWeaponPreview();
        }

        private void RefreshWeaponPreview()
        {
            if (_weaponHolder == null || _config == null) return;
            string wanted = _save != null ? _save.Data.settings.primaryWeapon : GameIds.Weapons.AKR;
            if (_weaponInstance != null && _previewWeaponId == wanted) return;
            if (_weaponInstance != null) Destroy(_weaponInstance);
            _weaponInstance = null;
            _previewWeaponId = wanted;
            var wd = _config.GetWeapon(wanted);
            if (wd != null && wd.weaponPrefab != null)
            {
                _weaponInstance = Instantiate(wd.weaponPrefab, _weaponHolder);
                _weaponInstance.name = "PreviewWeapon_" + wanted;
                _weaponInstance.transform.localPosition = Vector3.zero;
                _weaponInstance.transform.localRotation = Quaternion.identity;
                _weaponInstance.transform.localScale = Vector3.one;
                foreach (var col in _weaponInstance.GetComponentsInChildren<Collider>(true)) Destroy(col);
            }
        }

        // ================================================================== UI ROOT
        private void BuildUi()
        {
            _canvas = GetComponent<Canvas>();
            if (_canvas == null) _canvas = FindObjectOfType<Canvas>();
            if (_canvas == null)
            {
                var go = new GameObject("MenuCanvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
                _canvas = go.GetComponent<Canvas>();
                _canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            }
            var scaler = _canvas.GetComponent<CanvasScaler>();
            if (scaler == null) scaler = _canvas.gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(RefW, 1080f);
            scaler.matchWidthOrHeight = 1f;
            if (_canvas.GetComponent<GraphicRaycaster>() == null) _canvas.gameObject.AddComponent<GraphicRaycaster>();

            if (FindObjectOfType<EventSystem>() == null)
            {
                var es = new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
                es.transform.SetParent(null);
            }

            // remove any placeholder children authored earlier (empty Canvas)
            for (int i = _canvas.transform.childCount - 1; i >= 0; i--)
            {
                var child = _canvas.transform.GetChild(i);
                if (child.name == "MenuUI") Destroy(child.gameObject);
            }

            _uiRoot = UiKit.AddRect(_canvas.transform, "MenuUI");
            UiKit.Stretch(_uiRoot);
            _uiRoot.gameObject.AddComponent<UiSafeArea>();

            BuildBackdrop();
            BuildTopBar();
            BuildLeftColumn();
            BuildFriendsColumn();
            BuildContentHost();
            BuildPlayDock();
            BuildOtherPanels();
            BuildToast();
            BuildSettingsOverlay();
        }

        private void BuildBackdrop()
        {
            // left dark fade so the cards read clearly against the sunlit diorama
            var left = UiKit.AddImage(_uiRoot, "FadeLeft", UiKit.GradH, new Color(0.03f, 0.035f, 0.05f, 0.86f));
            UiKit.Place(left.rectTransform, 0f, 0.5f, 0f, 0.5f, -220f, 0f, 700f, 1300f);
            left.rectTransform.localEulerAngles = new Vector3(0f, 0f, 180f);

            // right dark fade behind the friends column
            var right = UiKit.AddImage(_uiRoot, "FadeRight", UiKit.GradH, new Color(0.03f, 0.035f, 0.05f, 0.80f));
            UiKit.Place(right.rectTransform, 1f, 0.5f, 1f, 0.5f, 140f, 0f, 560f, 1300f);

            // top / bottom vignette
            var top = UiKit.AddImage(_uiRoot, "FadeTop", UiKit.GradV, new Color(0.02f, 0.025f, 0.035f, 0.88f));
            UiKit.Place(top.rectTransform, 0.5f, 1f, 0.5f, 1f, 0f, 90f, 2600f, 280f);
            var bottom = UiKit.AddImage(_uiRoot, "FadeBottom", UiKit.GradV, new Color(0.02f, 0.025f, 0.035f, 0.90f));
            UiKit.Place(bottom.rectTransform, 0.5f, 0f, 0.5f, 0f, 0f, -90f, 2600f, 420f);
            bottom.rectTransform.localEulerAngles = new Vector3(0f, 0f, 180f);
        }

        private void BuildTopBar()
        {
            var bg = UiKit.AddImage(_uiRoot, "TopBar", UiKit.White, new Color(0.025f, 0.03f, 0.04f, 0.72f));
            UiKit.StretchTop(bg.rectTransform, 70f);
            _topBar = bg.rectTransform;
            var line = UiKit.AddImage(_topBar, "TopLine", UiKit.White, new Color(0.96f, 0.76f, 0.33f, 0.28f));
            UiKit.Place(line.rectTransform, 0.5f, 0f, 0.5f, 0f, 0f, 0f, 4000f, 2f);

            // logo
            var logo = UiKit.AddText(_topBar, "Logo", "<color=#F2F4F8>IRON</color><color=#F5C254>FRONT</color>", 27, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(logo.rectTransform, 42f, 12f, 240f, 44f);
            var logoSub = UiKit.AddText(_topBar, "LogoSub", "TACTICAL  FPS", 11, new Color(0.65f, 0.69f, 0.76f, 0.9f), TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(logoSub.rectTransform, 244f, 26f, 140f, 20f);

            // nav tabs
            for (int i = 0; i < TabLabels.Length; i++)
            {
                int idx = i;
                var rt = UiKit.AddRect(_topBar, "Tab_" + TabLabels[i]);
                UiKit.TC(rt, (i - 2) * 162f, 4f, 154f, 58f);
                var bgImg = rt.gameObject.AddComponent<Image>();
                bgImg.color = new Color(1f, 1f, 1f, 0f);
                bgImg.raycastTarget = true;
                var btn = rt.gameObject.AddComponent<Button>();
                btn.targetGraphic = bgImg;
                btn.transition = Selectable.Transition.None;
                var nav = btn.navigation; nav.mode = Navigation.Mode.None; btn.navigation = nav;
                btn.onClick.AddListener(() => OnTabClicked(idx));
                var fx = rt.gameObject.AddComponent<UiButtonFx>();
                fx.bg = bgImg;
                fx.normalColor = new Color(1f, 1f, 1f, 0f);
                fx.hoverColor = new Color(1f, 1f, 1f, 0.09f);
                fx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.30f);
                fx.selectedColor = new Color(0.96f, 0.76f, 0.33f, 0.20f);
                fx.textNormal = new Color(0.78f, 0.82f, 0.88f, 1f);
                fx.textHover = Color.white;
                fx.textSelected = UiKit.GoldBright;
                fx.hoverScale = 1.05f;
                var txt = UiKit.AddText(rt, "Label", TabLabels[i], 21, fx.textNormal, TextAnchor.MiddleCenter, FontStyle.Bold);
                UiKit.Stretch(txt.rectTransform, 4f, 2f, 4f, 4f);
                fx.label = txt;
                var ul = UiKit.AddImage(rt, "Underline", UiKit.White, UiKit.Gold);
                UiKit.Place(ul.rectTransform, 0.5f, 0f, 0.5f, 0f, 0f, 0f, 92f, 4f);
                ul.color = new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0f);
                _tabs[i] = new NavTab { button = btn, fx = fx, underline = ul, rt = rt };
            }

            // right cluster: settings button + profile chip
            var setBtn = UiKit.AddButton(_topBar, "SettingsButton", "SETTINGS", 14, OpenSettings);
            UiKit.TR(setBtn.GetComponent<RectTransform>(), -26f, 14f, 112f, 40f);
            UiKit.StyleButton(setBtn,
                new Color(1f, 1f, 1f, 0.08f), new Color(1f, 1f, 1f, 0.20f), new Color(0.96f, 0.76f, 0.33f, 0.45f), UiKit.Gold,
                new Color(0.86f, 0.9f, 0.94f, 1f), Color.white, new Color(0.06f, 0.07f, 0.09f, 1f), 1.04f);

            _profileText = UiKit.AddText(_topBar, "Profile", "", 16, Color.white, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TR(_profileText.rectTransform, -152f, 16f, 280f, 38f);
        }

        private void BuildLeftColumn()
        {
            // ---------------- ARMORY PASS card ----------------
            var pass = UiKit.AddPanel(_uiRoot, "ArmoryPass", new Color(0.045f, 0.055f, 0.072f, 0.88f), 12);
            UiKit.TL(pass.rectTransform, LeftX, 96f, LeftW, 190f);
            var accent = UiKit.AddImage(pass.transform, "Accent", UiKit.Round(3), UiKit.Gold);
            UiKit.TL(accent.rectTransform, 0f, 14f, 4f, 162f);

            var p1 = UiKit.AddText(pass.transform, "Tag", "ARMORY PASS", 13, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(p1.rectTransform, 22f, 12f, 220f, 18f);
            var p2 = UiKit.AddText(pass.transform, "Season", "SEASON 01", 30, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(p2.rectTransform, 22f, 28f, 300f, 40f);
            var p3 = UiKit.AddText(pass.transform, "Theme", "DUST &amp; MIRAGE", 17, UiKit.GoldBright, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(p3.rectTransform, 22f, 68f, 320f, 24f);
            var xp = UiKit.AddText(pass.transform, "Xp", "2,450 / 5,000 XP", 13, UiKit.TextDim, TextAnchor.MiddleLeft);
            UiKit.TL(xp.rectTransform, 22f, 96f, 200f, 18f);
            var lvl = UiKit.AddText(pass.transform, "Lvl", "LVL 12", 15, Color.white, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.Place(lvl.rectTransform, 1f, 1f, 1f, 1f, -22f, -96f, 100f, 20f);
            var barBg = UiKit.AddImage(pass.transform, "XpBg", UiKit.Round(4), new Color(1f, 1f, 1f, 0.13f), false, true);
            UiKit.TL(barBg.rectTransform, 22f, 118f, 328f, 8f);
            var barFill = UiKit.AddImage(barBg.transform, "XpFill", UiKit.Round(4), UiKit.Gold, false, true);
            UiKit.Place(barFill.rectTransform, 0f, 0.5f, 0f, 0.5f, 0f, 0f, 161f, 8f);
            var view = UiKit.AddButton(pass.transform, "ViewRewards", "VIEW REWARDS", 13, () => { OnTabClicked(3); SetStatus("Armory Pass rewards are part of the offline unlock set."); });
            UiKit.TL(view.GetComponent<RectTransform>(), 22f, 140f, 150f, 34f);
            var free = UiKit.AddText(pass.transform, "FreeTrack", "FREE TRACK", 11, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.Place(free.rectTransform, 1f, 0f, 1f, 0f, -22f, 144f, 140f, 24f);

            // ---------------- NEW & POPULAR featured maps ----------------
            float top = 96f + 190f + 14f;
            var feat = UiKit.AddPanel(_uiRoot, "NewPopular", new Color(0.045f, 0.055f, 0.072f, 0.88f), 12);
            UiKit.TL(feat.rectTransform, LeftX, top, LeftW, 334f);
            var fh = UiKit.AddText(feat.transform, "Title", "NEW &amp; POPULAR", 18, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(fh.rectTransform, 20f, 12f, 260f, 26f);
            var fs = UiKit.AddText(feat.transform, "Sub", "FEATURED MAPS", 11, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.Place(fs.rectTransform, 1f, 1f, 1f, 1f, -20f, -16f, 160f, 18f);

            for (int i = 0; i < FeaturedMaps.Length; i++)
            {
                string mapId = FeaturedMaps[i];
                var map = _config.GetMap(mapId);
                string display = map != null ? map.DisplayName : mapId;
                string desc = map != null ? map.Description : "";
                var row = UiKit.AddRect(feat.transform, "Feature_" + mapId);
                UiKit.TL(row, 12f, 46f + i * 138f, LeftW - 24f, 132f);
                var rbg = row.gameObject.AddComponent<Image>();
                rbg.sprite = UiKit.Round(10);
                rbg.type = Image.Type.Sliced;
                rbg.color = new Color(1f, 1f, 1f, 0.05f);
                rbg.raycastTarget = true;
                var rbtn = row.gameObject.AddComponent<Button>();
                rbtn.targetGraphic = rbg; rbtn.transition = Selectable.Transition.None;
                var rnav = rbtn.navigation; rnav.mode = Navigation.Mode.None; rbtn.navigation = rnav;
                string captured = mapId;
                rbtn.onClick.AddListener(() => { SelectMap(captured); OnTabClicked(2); });
                var rfx = row.gameObject.AddComponent<UiButtonFx>();
                rfx.bg = rbg;
                rfx.normalColor = new Color(1f, 1f, 1f, 0.05f);
                rfx.hoverColor = new Color(1f, 1f, 1f, 0.14f);
                rfx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.42f);
                rfx.selectedColor = new Color(0.96f, 0.76f, 0.33f, 0.24f);
                rfx.hoverScale = 1.02f;
                _featuredFx.Add(new KeyValuePair<string, UiButtonFx>(mapId, rfx));

                var tex = UiKit.LoadTexture("UI/Previews/Maps/" + mapId);
                var thumb = UiKit.AddRaw(row, "Thumb", tex);
                UiKit.TL(thumb.rectTransform, 8f, 8f, 146f, 116f);
                thumb.color = tex != null ? Color.white : new Color(0.15f, 0.17f, 0.2f, 1f);

                var name = UiKit.AddText(row, "Name", display.ToUpperInvariant(), 19, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
                UiKit.TL(name.rectTransform, 162f, 12f, 180f, 26f);
                var tag = UiKit.AddText(row, "Tag", i == 0 ? "NEW MAP" : "FEATURED · 5v5", 11, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
                UiKit.TL(tag.rectTransform, 162f, 38f, 180f, 16f);
                var d = UiKit.AddText(row, "Desc", desc, 12, UiKit.TextDim, TextAnchor.UpperLeft, FontStyle.Normal, true);
                UiKit.TL(d.rectTransform, 162f, 58f, 184f, 66f);
            }

            // ---------------- CURRENT LOADOUT ----------------
            float top2 = top + 334f + 14f;
            var lo = UiKit.AddPanel(_uiRoot, "LoadoutCard", new Color(0.045f, 0.055f, 0.072f, 0.88f), 12);
            UiKit.TL(lo.rectTransform, LeftX, top2, LeftW, 142f);
            var lh = UiKit.AddText(lo.transform, "Title", "CURRENT LOADOUT", 13, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(lh.rectTransform, 20f, 12f, 220f, 18f);
            _loadoutChips = UiKit.AddText(lo.transform, "Chips", "", 15, new Color(0.9f, 0.92f, 0.96f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, false);
            _loadoutChips.lineSpacing = 1.35f;
            _loadoutChips.supportRichText = true;
            UiKit.TL(_loadoutChips.rectTransform, 20f, 42f, 260f, 90f);
            var edit = UiKit.AddButton(lo.transform, "Edit", "EDIT", 13, () => OnTabClicked(1));
            UiKit.TR(edit.GetComponent<RectTransform>(), -18f, 12f, 74f, 30f);

            var foot = UiKit.AddText(_uiRoot, "LeftFooter", "OFFLINE BUILD  ·  LOCAL BOTS ONLY\nAll agents and weapons are unlocked for testing.", 12, new Color(0.62f, 0.67f, 0.74f, 0.85f), TextAnchor.UpperLeft, FontStyle.Normal, true);
            UiKit.TL(foot.rectTransform, LeftX + 4f, top2 + 142f + 14f, LeftW, 44f);
        }

        private void BuildFriendsColumn()
        {
            _friendsRoot = UiKit.AddRect(_uiRoot, "Friends");
            UiKit.TR(_friendsRoot, -34f, 96f, 304f, 690f);

            var title = UiKit.AddText(_friendsRoot, "Title", "FRIENDS", 16, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(title.rectTransform, 0f, 0f, 120f, 24f);
            var cnt = UiKit.AddText(_friendsRoot, "Count", "", 12, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.Place(cnt.rectTransform, 1f, 1f, 1f, 1f, -48f, -2f, 130f, 22f);
            var add = UiKit.AddButton(_friendsRoot, "AddFriend", "+", 22, () => SetStatus("Offline build: online friends list is not available yet."));
            UiKit.TR(add.GetComponent<RectTransform>(), 0f, 0f, 36f, 30f);

            var sep = UiKit.AddImage(_friendsRoot, "Sep", UiKit.White, new Color(1f, 1f, 1f, 0.12f));
            UiKit.TL(sep.rectTransform, 0f, 34f, 304f, 1f);

            // "you" row
            string agentId = _flow.PendingAgentId;
            var me = BuildFriendRow(_friendsRoot, 44f, agentId, agentDisplayName(agentId) + "  <color=#F5C254>(YOU)</color>", "Online  ·  Main Menu", new Color(0.36f, 0.86f, 0.48f), true, out Text meSub);
            if (me != null) me.name = "FriendYou";

            // local roster rows (synthetic offline roster; clearly labelled)
            string[][] roster =
            {
                new[] { "Viper", "In Match  ·  Sandstone", "green" },
                new[] { "Ghost", "In Lobby  ·  Mirage", "green" },
                new[] { "Ranger", "Online", "green" },
                new[] { "Falcon", "In Match  ·  Competitive", "green" },
                new[] { "Titan", "Away", "amber" },
                new[] { "Shadow", "In Match  ·  Mirage", "green" },
                new[] { "Rogue", "Online", "green" },
                new[] { "Nomad", "Offline", "gray" },
                new[] { "Hunter", "Offline", "gray" },
            };
            int online = 0;
            for (int i = 0; i < roster.Length; i++)
            {
                string n = roster[i][0];
                string st = roster[i][1];
                bool isOnline = roster[i][2] != "gray";
                if (isOnline) online++;
                Color dot = roster[i][2] == "green" ? new Color(0.36f, 0.86f, 0.48f) : roster[i][2] == "amber" ? new Color(0.96f, 0.72f, 0.30f) : new Color(0.45f, 0.48f, 0.54f);
                var rowRt = BuildFriendRow(_friendsRoot, 100f + i * 54f, n, n, st, dot, false, out Text sub);
                if (rowRt != null)
                {
                    var b = rowRt.GetComponent<Button>();
                    string msg = $"{n} — {st}  (offline roster)";
                    if (b != null) b.onClick.AddListener(() => SetStatus(msg));
                }
            }
            cnt.text = $"{online + 1} / 40";

            var note = UiKit.AddText(_friendsRoot, "Note", "LOCAL ROSTER  ·  NO ONLINE PLAY IN THIS BUILD", 10, new Color(0.55f, 0.6f, 0.68f, 0.8f), TextAnchor.LowerLeft, FontStyle.Bold);
            UiKit.Place(note.rectTransform, 0f, 0f, 0f, 0f, 0f, -4f, 304f, 18f);
        }

        private RectTransform BuildFriendRow(RectTransform parent, float y, string id, string richName, string status, Color dotColor, bool highlight, out Text subText)
        {
            subText = null;
            var row = UiKit.AddRect(parent, "Friend_" + id);
            UiKit.TL(row, 0f, y, 304f, 50f);
            var bg = row.gameObject.AddComponent<Image>();
            bg.sprite = UiKit.Round(9);
            bg.type = Image.Type.Sliced;
            bg.color = highlight ? new Color(0.96f, 0.76f, 0.33f, 0.10f) : new Color(1f, 1f, 1f, 0.03f);
            bg.raycastTarget = true;
            var btn = row.gameObject.AddComponent<Button>();
            btn.targetGraphic = bg; btn.transition = Selectable.Transition.None;
            var nav = btn.navigation; nav.mode = Navigation.Mode.None; btn.navigation = nav;
            var fx = row.gameObject.AddComponent<UiButtonFx>();
            fx.bg = bg; fx.label = null;
            fx.normalColor = bg.color;
            fx.hoverColor = new Color(1f, 1f, 1f, 0.13f);
            fx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.36f);
            fx.hoverScale = 1.02f;

            // avatar: deterministic color from the id hash
            Color avatarCol = AvatarColor(id);
            var av = UiKit.AddImage(row, "Avatar", UiKit.Circle, avatarCol);
            UiKit.TL(av.rectTransform, 6f, 5f, 40f, 40f);
            var initial = UiKit.AddText(av.transform, "Initial", string.IsNullOrEmpty(id) ? "?" : id.Substring(0, 1).ToUpperInvariant(), 18, new Color(0.06f, 0.07f, 0.09f, 1f), TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.Stretch(initial.rectTransform);
            var dot = UiKit.AddImage(row, "Dot", UiKit.Circle, dotColor);
            UiKit.TL(dot.rectTransform, 36f, 34f, 14f, 14f);
            var dotRing = UiKit.AddImage(row, "DotRing", UiKit.Circle, new Color(0.05f, 0.06f, 0.08f, 1f));
            UiKit.TL(dotRing.rectTransform, 33.5f, 31.5f, 19f, 19f);
            dotRing.transform.SetSiblingIndex(dot.transform.GetSiblingIndex());
            dot.transform.SetAsLastSibling();

            var name = UiKit.AddText(row, "Name", richName, 16, dotColor == new Color(0.45f, 0.48f, 0.54f) ? UiKit.TextDim : Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(name.rectTransform, 56f, 5f, 240f, 22f);
            subText = UiKit.AddText(row, "Status", status, 12, new Color(0.64f, 0.69f, 0.76f, 1f), TextAnchor.MiddleLeft);
            UiKit.TL(subText.rectTransform, 56f, 25f, 240f, 18f);
            return row;
        }

        private static Color AvatarColor(string id)
        {
            int hash = 17;
            if (!string.IsNullOrEmpty(id)) for (int i = 0; i < id.Length; i++) hash = hash * 31 + id[i];
            float h = Mathf.Abs(hash % 360) / 360f;
            return Color.HSVToRGB(h, 0.42f, 0.88f);
        }

        private string agentDisplayName(string id)
        {
            var a = _config != null ? _config.GetAgent(id) : null;
            return a != null ? a.DisplayName : id;
        }

        // ================================================================== CONTENT HOST + PLAY DOCK
        private void BuildContentHost()
        {
            _contentHost = UiKit.AddRect(_uiRoot, "ContentHost");
            UiKit.Stretch(_contentHost, ContentLeft, ContentBottom, ContentRight, ContentTop);
        }

        private void BuildPlayDock()
        {
            var dock = UiKit.AddPanel(_contentHost, "PlayPanel", new Color(0.04f, 0.048f, 0.062f, 0.84f), 14);
            var drt = dock.rectTransform;
            drt.anchorMin = new Vector2(0f, 0f);
            drt.anchorMax = new Vector2(1f, 0f);
            drt.pivot = new Vector2(0.5f, 0f);
            drt.anchoredPosition = Vector2.zero;
            drt.sizeDelta = new Vector2(0f, 244f);
            _tabPanels[2] = dock.gameObject;
            var anim = dock.gameObject.AddComponent<UiPanelAnimator>();
            anim.body = drt;
            anim.slide = 16f;

            // ---- MODE card
            var mode = DockCard(dock.transform, 14f, 14f, 250f, 216f);
            DockLabel(mode, "MODE", 14f, 10f, 100f);
            var modeCount = UiKit.AddText(mode, "Count", "", 11, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TR(modeCount.rectTransform, -14f, 10f, 90f, 18f);
            modeCount.text = "6 MODES";
            DockArrow(mode, "<", 12f, 76f, 38f, 44f, () => CycleMode(-1));
            DockArrow(mode, ">", 200f, 76f, 38f, 44f, () => CycleMode(1));
            _playModeName = UiKit.AddText(mode, "Name", "", 20, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TL(_playModeName.rectTransform, 54f, 78f, 142f, 40f);
            _playModeName.horizontalOverflow = HorizontalWrapMode.Wrap;
            _playModeDesc = UiKit.AddText(mode, "Desc", "", 12, UiKit.TextDim, TextAnchor.UpperLeft, FontStyle.Normal, true);
            UiKit.TL(_playModeDesc.rectTransform, 16f, 128f, 218f, 76f);

            // ---- MAP card
            var map = DockCard(dock.transform, 272f, 14f, 360f, 216f);
            DockLabel(map, "MAP", 14f, 10f, 100f);
            _playMapThumb = UiKit.AddRaw(map, "Thumb", null);
            UiKit.TL(_playMapThumb.rectTransform, 14f, 38f, 134f, 98f);
            _playMapThumb.color = new Color(0.15f, 0.17f, 0.2f, 1f);
            DockArrow(map, "<", 14f, 150f, 62f, 40f, () => CycleMap(-1));
            DockArrow(map, ">", 84f, 150f, 62f, 40f, () => CycleMap(1));
            _playMapName = UiKit.AddText(map, "Name", "", 21, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_playMapName.rectTransform, 160f, 36f, 190f, 30f);
            _playMapMeta = UiKit.AddText(map, "Meta", "", 11, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_playMapMeta.rectTransform, 160f, 68f, 190f, 18f);
            _playMapDesc = UiKit.AddText(map, "Desc", "", 12, UiKit.TextDim, TextAnchor.UpperLeft, FontStyle.Normal, true);
            UiKit.TL(_playMapDesc.rectTransform, 160f, 92f, 190f, 82f);

            // ---- AGENT card
            var agent = DockCard(dock.transform, 640f, 14f, 282f, 216f);
            DockLabel(agent, "AGENT", 14f, 10f, 100f);
            _playAgentTeam = UiKit.AddText(agent, "Team", "", 11, UiKit.Blue, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TR(_playAgentTeam.rectTransform, -14f, 10f, 150f, 18f);
            _playAgentThumb = UiKit.AddRaw(agent, "Thumb", null);
            UiKit.TL(_playAgentThumb.rectTransform, 14f, 38f, 98f, 118f);
            _playAgentThumb.color = new Color(0.15f, 0.17f, 0.2f, 1f);
            DockArrow(agent, "<", 14f, 164f, 62f, 38f, () => CycleAgent(-1));
            DockArrow(agent, ">", 84f, 164f, 62f, 38f, () => CycleAgent(1));
            _playAgentName = UiKit.AddText(agent, "Name", "", 20, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_playAgentName.rectTransform, 120f, 42f, 154f, 30f);
            _playAgentDesc = UiKit.AddText(agent, "Desc", "", 12, UiKit.TextDim, TextAnchor.UpperLeft, FontStyle.Normal, true);
            UiKit.TL(_playAgentDesc.rectTransform, 120f, 76f, 152f, 122f);

            // ---- PLAY button column
            var playCol = UiKit.AddRect(dock.transform, "PlayColumn");
            playCol.anchorMin = new Vector2(0f, 0f);
            playCol.anchorMax = new Vector2(1f, 1f);
            playCol.offsetMin = new Vector2(930f, 14f);
            playCol.offsetMax = new Vector2(-14f, -14f);

            var play = UiKit.AddButton(playCol, "PlayButton", "PLAY", 44, Play);
            var prt = play.GetComponent<RectTransform>();
            prt.anchorMin = new Vector2(0f, 1f); prt.anchorMax = new Vector2(1f, 1f); prt.pivot = new Vector2(0.5f, 1f);
            prt.anchoredPosition = new Vector2(0f, 0f); prt.sizeDelta = new Vector2(0f, 146f);
            UiKit.StyleButton(play,
                new Color(0.96f, 0.76f, 0.33f, 0.97f), new Color(1f, 0.87f, 0.52f, 1f), new Color(0.86f, 0.66f, 0.27f, 1f), UiKit.Gold,
                new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.035f);
            var playLabel = play.GetComponentInChildren<Text>();
            playLabel.fontSize = 44;
            playLabel.alignment = TextAnchor.MiddleCenter;
            playLabel.rectTransform.offsetMin = new Vector2(6f, 26f);
            playLabel.rectTransform.offsetMax = new Vector2(-6f, 4f);
            _playButtonSub = UiKit.AddText(play.transform, "Sub", "", 12, new Color(0.06f, 0.07f, 0.09f, 0.82f), TextAnchor.MiddleCenter, FontStyle.Bold);
            _playButtonSub.rectTransform.anchorMin = new Vector2(0f, 0f); _playButtonSub.rectTransform.anchorMax = new Vector2(1f, 0f);
            _playButtonSub.rectTransform.pivot = new Vector2(0.5f, 0f);
            _playButtonSub.rectTransform.anchoredPosition = new Vector2(0f, 22f);
            _playButtonSub.rectTransform.sizeDelta = new Vector2(0f, 22f);

            var sel = UiKit.AddText(playCol, "SelectedLoadout", "", 11, new Color(0.78f, 0.82f, 0.88f, 0.9f), TextAnchor.UpperCenter, FontStyle.Bold, true);
            sel.rectTransform.anchorMin = new Vector2(0f, 0f); sel.rectTransform.anchorMax = new Vector2(1f, 0f); sel.rectTransform.pivot = new Vector2(0.5f, 0f);
            sel.rectTransform.anchoredPosition = new Vector2(0f, 2f); sel.rectTransform.sizeDelta = new Vector2(0f, 38f);
            _playButtonSub.name = "PlaySub";
            var loadoutSummary = sel;
            _playDockSummary = loadoutSummary;
        }

        private Text _playDockSummary;

        private RectTransform DockCard(Transform parent, float x, float y, float w, float h)
        {
            var card = UiKit.AddPanel(parent, "DockCard", new Color(1f, 1f, 1f, 0.045f), 10);
            UiKit.TL(card.rectTransform, x, y, w, h);
            return card.rectTransform;
        }

        private void DockLabel(RectTransform card, string label, float x, float y, float w)
        {
            var t = UiKit.AddText(card, "Label", label, 12, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(t.rectTransform, x, y, w, 18f);
        }

        private Button DockArrow(RectTransform card, string glyph, float x, float y, float w, float h, Action onClick)
        {
            var b = UiKit.AddButton(card, "Arrow_" + glyph, glyph, 22, onClick);
            UiKit.TL(b.GetComponent<RectTransform>(), x, y, w, h);
            UiKit.StyleButton(b,
                new Color(1f, 1f, 1f, 0.09f), new Color(0.96f, 0.76f, 0.33f, 0.85f), new Color(0.85f, 0.66f, 0.28f, 0.9f), UiKit.Gold,
                new Color(0.92f, 0.94f, 0.97f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.06f);
            return b;
        }

        // ================================================================== TABS
        private void OnTabClicked(int index)
        {
            if (index == _activeTab) return;
            ShowTab(index, false);
        }

        private void ShowTab(int index, bool instant)
        {
            index = Mathf.Clamp(index, 0, TabLabels.Length - 1);
            _activeTab = index;
            for (int i = 0; i < _tabs.Length; i++)
            {
                if (_tabs[i] == null) continue;
                bool on = i == index;
                _tabs[i].fx.SetSelected(on);
                if (_tabs[i].underline != null) _tabs[i].underline.color = new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, on ? 1f : 0f);
                if (_tabPanels[i] != null)
                {
                    bool was = _tabPanels[i].activeSelf;
                    _tabPanels[i].SetActive(on);
                    if (on && !was && !instant)
                    {
                        var an = _tabPanels[i].GetComponent<UiPanelAnimator>();
                        if (an != null) an.enabled = true;
                    }
                }
            }
            if (!instant && _audio != null) _audio.PlayUiOpen(0.6f);
            RefreshSelection();
        }

        // ================================================================== SELECTION
        private void CycleMode(int dir)
        {
            var modes = ModeIds();
            int cur = Array.IndexOf(modes, _flow.PendingModeId);
            SelectMode(modes[(cur + dir + modes.Length) % modes.Length]);
        }

        private void CycleMap(int dir)
        {
            var maps = MapIds();
            int cur = Array.IndexOf(maps, _flow.PendingMapId);
            SelectMap(maps[(cur + dir + maps.Length) % maps.Length]);
        }

        private void CycleAgent(int dir)
        {
            var agents = AgentIds();
            int cur = Array.IndexOf(agents, _flow.PendingAgentId);
            SelectAgent(agents[(cur + dir + agents.Length) % agents.Length]);
        }

        private string[] ModeIds()
        {
            var list = new List<string>();
            foreach (var id in GameIds.Modes.All) if (_config.GetMode(id) != null) list.Add(id);
            if (list.Count == 0) list.Add(GameIds.Modes.TrainingBots);
            return list.ToArray();
        }

        private string[] MapIds()
        {
            var list = new List<string>();
            foreach (var id in GameIds.Maps.All) if (_config.GetMap(id) != null) list.Add(id);
            if (list.Count == 0) list.Add(GameIds.Maps.Sandstone);
            return list.ToArray();
        }

        private string[] AgentIds()
        {
            var list = new List<string>();
            foreach (var id in GameIds.Agents.All) if (_config.GetAgent(id) != null) list.Add(id);
            if (list.Count == 0) list.Add(GameIds.Agents.Viper);
            return list.ToArray();
        }

        public void SelectMode(string modeId)
        {
            if (_config.GetMode(modeId) == null) return;
            _flow.PendingModeId = modeId;
            _save.Data.settings.selectedMode = modeId;
            _save.Save();
            if (_audio != null) _audio.PlayUiSelect(0.7f);
            RefreshSelection();
            SetStatus("Mode: " + _config.GetMode(modeId).DisplayName);
        }

        public void SelectMap(string mapId)
        {
            if (_config.GetMap(mapId) == null) return;
            _flow.PendingMapId = mapId;
            _save.Data.settings.selectedMap = mapId;
            _save.Save();
            if (_audio != null) _audio.PlayUiSelect(0.7f);
            RefreshSelection();
            SetStatus("Map: " + _config.GetMap(mapId).DisplayName);
        }

        public void SelectAgent(string agentId)
        {
            if (_config.GetAgent(agentId) == null) return;
            _flow.PendingAgentId = agentId;
            _save.Data.settings.selectedAgent = agentId;
            _save.Save();
            if (_audio != null) _audio.PlayUiSelect(0.7f);
            RefreshSelection();
            RefreshPreview(true);
            SetStatus("Agent: " + _config.GetAgent(agentId).DisplayName);
        }

        public void SelectPrimary(string weaponId)
        {
            var w = _config.GetWeapon(weaponId);
            if (w == null) return;
            _save.Data.settings.primaryWeapon = weaponId;
            _save.Save();
            if (_audio != null) _audio.PlayUiSelect(0.7f);
            RefreshSelection();
            RefreshWeaponPreview();
            SetStatus("Primary: " + w.DisplayName);
        }

        public void SelectSecondary(string weaponId)
        {
            var w = _config.GetWeapon(weaponId);
            if (w == null) return;
            _save.Data.settings.secondaryWeapon = weaponId;
            _save.Save();
            if (_audio != null) _audio.PlayUiSelect(0.7f);
            RefreshSelection();
            SetStatus("Secondary: " + w.DisplayName);
        }

        public void SelectMelee(string weaponId)
        {
            var w = _config.GetWeapon(weaponId);
            if (w == null) return;
            _save.Data.settings.meleeWeapon = weaponId;
            _save.Save();
            if (_audio != null) _audio.PlayUiSelect(0.7f);
            RefreshSelection();
            SetStatus("Melee: " + w.DisplayName);
        }

        private void RefreshSelection()
        {
            var mode = _config.GetMode(_flow.PendingModeId);
            var map = _config.GetMap(_flow.PendingMapId);
            var agent = _config.GetAgent(_flow.PendingAgentId);
            var s = _save.Data.settings;

            if (_playModeName != null)
            {
                _playModeName.text = mode != null ? mode.DisplayName.ToUpperInvariant() : _flow.PendingModeId;
                _playModeDesc.text = mode != null ? mode.Description : "";
            }
            if (_playMapName != null)
            {
                _playMapName.text = map != null ? map.DisplayName.ToUpperInvariant() : _flow.PendingMapId;
                _playMapDesc.text = map != null ? map.Description : "";
                string meta = "BOMB 5v5";
                if (map != null) meta = (map.supportsBombMode ? "BOMB / DEFUSAL" : "ARENA") + $"  ·  {Mathf.RoundToInt(map.mapSizeMeters.x)}×{Mathf.RoundToInt(map.mapSizeMeters.y)} M";
                _playMapMeta.text = meta;
                var tex = UiKit.LoadTexture("UI/Previews/Maps/" + _flow.PendingMapId);
                _playMapThumb.texture = tex;
                _playMapThumb.color = tex != null ? Color.white : new Color(0.15f, 0.17f, 0.2f, 1f);
            }
            if (_playAgentName != null)
            {
                _playAgentName.text = agent != null ? agent.DisplayName.ToUpperInvariant() : _flow.PendingAgentId;
                _playAgentDesc.text = agent != null ? agent.Description : "";
                bool ct = agent == null || agent.team == TeamId.CT;
                _playAgentTeam.text = ct ? "COUNTER-TERRORIST" : "TERRORIST";
                _playAgentTeam.color = ct ? UiKit.Blue : new Color(0.96f, 0.64f, 0.36f, 1f);
                var tex = UiKit.LoadTexture("UI/Previews/Agents/" + _flow.PendingAgentId);
                _playAgentThumb.texture = tex;
                _playAgentThumb.color = tex != null ? Color.white : new Color(0.15f, 0.17f, 0.2f, 1f);
            }
            if (_playButtonSub != null && mode != null)
                _playButtonSub.text = mode.DisplayName.ToUpperInvariant();
            if (_playDockSummary != null)
                _playDockSummary.text = $"{s.primaryWeapon.ToUpperInvariant()}  ·  {s.secondaryWeapon.ToUpperInvariant()}  ·  {s.meleeWeapon.ToUpperInvariant()}";
            if (_loadoutChips != null)
            {
                _loadoutChips.text =
                    $"<color=#98A2B3>PRIMARY</color>    <b>{s.primaryWeapon.ToUpperInvariant()}</b>\n" +
                    $"<color=#98A2B3>SECONDARY</color>    <b>{s.secondaryWeapon.ToUpperInvariant()}</b>\n" +
                    $"<color=#98A2B3>MELEE</color>    <b>{s.meleeWeapon.ToUpperInvariant()}</b>";
            }
            if (_profileText != null)
            {
                string team = agent != null && agent.team == TeamId.T ? "T" : "CT";
                string col = team == "CT" ? "#7FB8FF" : "#F5A05E";
                _profileText.text = $"<color={col}>{team}</color>  {agentDisplayName(_flow.PendingAgentId).ToUpperInvariant()}";
            }
            // card highlights
            Highlight(_featuredFx, _flow.PendingMapId);
            Highlight(_agentCardFx, _flow.PendingAgentId);
            Highlight(_primaryCardFx, s.primaryWeapon);
            Highlight(_secondaryCardFx, s.secondaryWeapon);
            Highlight(_meleeCardFx, s.meleeWeapon);
            if (_newsSelectionText != null)
            {
                _newsSelectionText.text =
                    $"<color=#98A2B3>MODE</color>    <b>{(mode != null ? mode.DisplayName : _flow.PendingModeId)}</b>\n" +
                    $"<color=#98A2B3>MAP</color>    <b>{(map != null ? map.DisplayName : _flow.PendingMapId)}</b>\n" +
                    $"<color=#98A2B3>AGENT</color>    <b>{agentDisplayName(_flow.PendingAgentId)}</b>";
            }
            RefreshInventoryStats();
            RefreshMenuSettingsUi();
        }

        private static void Highlight(List<KeyValuePair<string, UiButtonFx>> list, string current)
        {
            for (int i = 0; i < list.Count; i++)
                if (list[i].Value != null) list[i].Value.SetSelected(list[i].Key == current);
        }

        public void Play()
        {
            if (_flow == null || _save == null) return;
            if (_audio != null) _audio.PlayUiClick(0.9f);
            _save.Data.settings.selectedMode = _flow.PendingModeId;
            _save.Data.settings.selectedMap = _flow.PendingMapId;
            _save.Data.settings.selectedAgent = _flow.PendingAgentId;
            _save.Save();
            Time.timeScale = 1f;
            AudioListener.pause = false;
            Debug.Log($"[MainMenu] Starting match: map={_flow.PendingMapId} mode={_flow.PendingModeId} agent={_flow.PendingAgentId}");
            _flow.PendingMapId = _save.Data.settings.selectedMap;
            _flow.PendingModeId = _save.Data.settings.selectedMode;
            _flow.PendingAgentId = _save.Data.settings.selectedAgent;
            _flow.LoadMatch(_flow.PendingMapId);
        }

        // ================================================================== TOAST
        private void BuildToast()
        {
            var rt = UiKit.AddRect(_uiRoot, "Toast");
            UiKit.BC(rt, 0f, 296f, 1000f, 32f);
            _toastGroup = rt.gameObject.AddComponent<CanvasGroup>();
            _toastGroup.alpha = 0f;
            _toastGroup.blocksRaycasts = false;
            _toastText = UiKit.WithShadow(UiKit.AddText(rt, "Text", "", 16, UiKit.GoldBright, TextAnchor.MiddleCenter, FontStyle.Bold));
            UiKit.Stretch(_toastText.rectTransform);
        }

        private void SetStatus(string msg)
        {
            if (_toastText == null) return;
            _toastText.text = msg ?? "";
            _toastTimer = 2.8f;
            if (_toastGroup != null) _toastGroup.alpha = 1f;
        }
    }
}
