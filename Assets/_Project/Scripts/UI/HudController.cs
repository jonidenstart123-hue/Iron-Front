using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using IronFront.Core;
using IronFront.GameModes;
using IronFront.Health;
using IronFront.Player;
using IronFront.Weapons;

namespace IronFront.UI
{
    /// <summary>
    /// In-match HUD, mobile touch controls, pause and result overlays.
    /// Everything is built at runtime with legacy UnityEngine.UI so no Inspector bindings are required.
    /// </summary>
    public class HudController : MonoBehaviour
    {
        [Header("Refs (auto-resolved from the Player when left empty)")]
        public HealthComponent playerHealth;
        public WeaponController weaponController;
        public PlayerController playerController;

        // runtime UI
        private RectTransform _safe;
        private RectTransform _controls;
        private RectTransform _crosshair;
        private RectTransform _pauseBody;
        private GameObject _pausePanel;
        private GameObject _resultPanel;
        private GameObject _bandagePanel;
        private CanvasGroup _hitGroup;
        private CanvasGroup _messageGroup;
        private CanvasGroup _deathGroup;
        private Text _hpText, _armorText, _ammoText, _weaponText, _timerText, _scoreCt, _scoreT, _modeText, _messageText, _hintText;
        private Text _deathTitle, _deathSub, _resultTitle, _resultBody, _pauseSubtitle;
        private Text _sensValue, _adsValue, _invertValue, _volValue, _fpsValue;
        private Image _hpFill, _armorFill, _bandageFill, _damageVignette;
        private GameObject _bleedIcon;
        private readonly System.Collections.Generic.List<UiButtonFx> _qualityFx = new System.Collections.Generic.List<UiButtonFx>();
        private readonly System.Collections.Generic.List<UiButtonFx> _fpsFx = new System.Collections.Generic.List<UiButtonFx>();

        private PlayerInputMobile _input;
        private Hitbox[] _playerHitboxes;
        private float _messageTimer, _hitTimer, _damageFlash, _hintTimer = 15f, _deathStart;
        private bool _paused, _ended, _dead, _uiBuilt;
        private bool _hitboxesSuppressed;

        private void Awake()
        {
            ResolveRefs();
        }

        private void ResolveRefs()
        {
            if (playerController == null) playerController = FindObjectOfType<PlayerController>();
            if (playerController != null)
            {
                if (playerHealth == null) playerHealth = playerController.GetComponent<HealthComponent>();
                if (weaponController == null) weaponController = playerController.GetComponent<WeaponController>();
                if (_playerHitboxes == null || _playerHitboxes.Length == 0)
                    _playerHitboxes = playerController.GetComponentsInChildren<Hitbox>(true);
            }
        }

        private void OnEnable()
        {
            GameEvents.HitMarker += OnHitMarker;
            GameEvents.MatchMessage += OnMessage;
            GameEvents.DamageTaken += OnDamage;
            GameEvents.MatchStateChanged += OnMatchState;
        }

        private void OnDisable()
        {
            GameEvents.HitMarker -= OnHitMarker;
            GameEvents.MatchMessage -= OnMessage;
            GameEvents.DamageTaken -= OnDamage;
            GameEvents.MatchStateChanged -= OnMatchState;
        }

        private void Start()
        {
            ResolveRefs();
            _input = PlayerInputMobile.Instance;
            BuildUi();
            RefreshSettingsUi();
        }

        private void OnDestroy()
        {
            if (_paused) { Time.timeScale = 1f; AudioListener.pause = false; }
        }

        // ================================================================== UPDATE
        private void Update()
        {
            if (!_uiBuilt || playerHealth == null) return;
            float udt = Time.unscaledDeltaTime;
            var mm = MatchManager.Instance;
            if (_input == null) _input = PlayerInputMobile.Instance;

            bool dead = playerHealth.IsDead;
            if (dead && !_dead) { _dead = true; _deathStart = Time.time; if (_input != null) _input.ClearAll(); }
            else if (!dead) _dead = false;

            bool respawnMode = mm == null || mm.modeData == null || mm.modeData.respawnEnabled;
            bool showDeath = dead && !_ended && (respawnMode || (Time.time - _deathStart) > 0.55f);
            if (_deathGroup != null && _deathGroup.gameObject.activeSelf != showDeath)
                _deathGroup.gameObject.SetActive(showDeath);
            if (showDeath && _deathSub != null)
            {
                float delay = mm != null && mm.modeData != null ? mm.modeData.respawnDelay : 3f;
                _deathSub.text = respawnMode
                    ? $"Respawning in {Mathf.Max(0f, delay - (Time.time - _deathStart)):0.0}s"
                    : "Round in progress";
            }

            bool blocked = _paused || _ended || dead;
            if (_input != null)
            {
                _input.blocked = blocked;
                if (blocked) _input.ConsumeLook(); // drops drag deltas that would otherwise snap the camera on respawn/resume
            }
            if (_controls != null && _controls.gameObject.activeSelf == blocked)
                _controls.gameObject.SetActive(!blocked);
            bool crossOn = !dead && !_paused && !_ended;
            if (_crosshair != null && _crosshair.gameObject.activeSelf != crossOn)
                _crosshair.gameObject.SetActive(crossOn);

            SuppressHitboxes(dead || _ended);

            // hit marker fade
            if (_hitTimer > 0f)
            {
                _hitTimer -= udt;
                if (_hitGroup != null) _hitGroup.alpha = Mathf.Clamp01(_hitTimer / 0.16f);
            }

            // damage vignette
            if (_damageFlash > 0f) _damageFlash = Mathf.Max(0f, _damageFlash - udt * 1.7f);
            float low = (!dead && playerHealth.currentHealth < 30f) ? 0.20f + 0.09f * Mathf.Sin(Time.unscaledTime * 5f) : 0f;
            if (_damageVignette != null)
                _damageVignette.color = new Color(0.82f, 0.07f, 0.05f, Mathf.Clamp01(Mathf.Max(_damageFlash, low)));

            // message fade
            if (_messageTimer > 0f)
            {
                _messageTimer -= udt;
                if (_messageGroup != null) _messageGroup.alpha = Mathf.Clamp01(_messageTimer / 0.45f);
                if (_messageTimer <= 0f && _messageText != null) _messageText.text = "";
            }

            // onboarding hint
            if (_hintTimer > 0f)
            {
                _hintTimer -= udt;
                if (_hintText != null)
                {
                    Color c = _hintText.color; c.a = Mathf.Clamp01(_hintTimer / 2.5f) * 0.86f; _hintText.color = c;
                    if (_hintTimer <= 0f) _hintText.gameObject.SetActive(false);
                }
            }

            // vitals
            float hp = Mathf.Clamp01(playerHealth.currentHealth / Mathf.Max(1f, playerHealth.maxHealth));
            float ar = playerHealth.maxArmor > 0f ? Mathf.Clamp01(playerHealth.currentArmor / playerHealth.maxArmor) : 0f;
            if (_hpText != null)
            {
                _hpText.text = Mathf.CeilToInt(playerHealth.currentHealth).ToString();
                _hpText.color = hp < 0.3f ? UiKit.Red : Color.white;
            }
            if (_armorText != null) _armorText.text = "AR " + Mathf.CeilToInt(playerHealth.currentArmor);
            if (_hpFill != null)
            {
                var rt = _hpFill.rectTransform;
                rt.sizeDelta = new Vector2(304f * hp, rt.sizeDelta.y);
                _hpFill.color = Color.Lerp(UiKit.Red, UiKit.Green, hp);
            }
            if (_armorFill != null)
            {
                var rt = _armorFill.rectTransform;
                rt.sizeDelta = new Vector2(304f * ar, rt.sizeDelta.y);
            }
            if (_bleedIcon != null && _bleedIcon.activeSelf != playerHealth.isBleeding)
                _bleedIcon.SetActive(playerHealth.isBleeding);

            bool band = playerHealth.isBandaging && !dead;
            if (_bandagePanel != null && _bandagePanel.activeSelf != band) _bandagePanel.SetActive(band);
            if (band && _bandageFill != null)
            {
                float k = Mathf.Clamp01(playerHealth.bandageProgress / Mathf.Max(0.1f, playerHealth.bandageDuration));
                var rt = _bandageFill.rectTransform;
                rt.sizeDelta = new Vector2(312f * k, rt.sizeDelta.y);
            }

            // weapon + ammo
            if (weaponController != null && _ammoText != null && _weaponText != null)
            {
                var slots = weaponController.slots;
                int idx = weaponController.activeSlotIndex;
                if (slots != null && idx >= 0 && idx < slots.Count)
                {
                    var wr = slots[idx];
                    if (wr != null && wr.Data != null)
                    {
                        string suffix = wr.IsReloading ? "  ·  RELOADING" : "";
                        _weaponText.text = wr.Data.DisplayName.ToUpperInvariant() + suffix;
                        if (wr.Data.weaponClass == WeaponClass.Knife)
                        {
                            _ammoText.text = "- -";
                            _ammoText.color = Color.white;
                        }
                        else
                        {
                            _ammoText.text = $"{wr.AmmoInMag} / {wr.ReserveAmmo}";
                            bool lowAmmo = wr.AmmoInMag <= Mathf.Max(1, wr.Data.magazineSize / 4);
                            _ammoText.color = lowAmmo ? UiKit.Gold : Color.white;
                        }
                    }
                }
            }

            // timer + score
            if (mm != null)
            {
                bool resp = mm.modeData == null || mm.modeData.respawnEnabled;
                float t = Mathf.Max(0f, resp ? mm.matchTimer : mm.roundTimer);
                if (_timerText != null) _timerText.text = $"{Mathf.FloorToInt(t / 60f):00}:{Mathf.FloorToInt(t % 60f):00}";
                if (_scoreCt != null) _scoreCt.text = mm.ctScore.ToString();
                if (_scoreT != null) _scoreT.text = mm.tScore.ToString();
            }
            if (_paused) RefreshSettingsUi();
        }

        private void SuppressHitboxes(bool suppress)
        {
            if (_hitboxesSuppressed == suppress) return;
            _hitboxesSuppressed = suppress;
            if (_playerHitboxes == null) return;
            for (int i = 0; i < _playerHitboxes.Length; i++)
                if (_playerHitboxes[i] != null) _playerHitboxes[i].enabled = !suppress;
        }

        // ================================================================== EVENTS
        private void OnHitMarker(string zone)
        {
            _hitTimer = 0.16f;
            if (_hitGroup != null) _hitGroup.alpha = 1f;
        }

        private void OnMessage(string msg)
        {
            if (_messageText == null) return;
            _messageText.text = msg ?? "";
            _messageTimer = 2.6f;
            if (_messageGroup != null) _messageGroup.alpha = 1f;
        }

        private void OnDamage(float amount)
        {
            _damageFlash = Mathf.Min(1f, _damageFlash + 0.32f + Mathf.Clamp01(amount / 60f) * 0.5f);
        }

        private void OnMatchState(MatchState state)
        {
            if (state == MatchState.MatchEnd) ShowResult();
        }

        // ================================================================== OVERLAYS
        public void TogglePause()
        {
            if (_ended) return;
            SetPaused(!_paused);
        }

        public void SetPaused(bool pause)
        {
            if (_ended && pause) return;
            _paused = pause;
            Time.timeScale = pause ? 0f : 1f;
            AudioListener.pause = pause;
            if (_pausePanel != null) _pausePanel.SetActive(pause);
            if (_input != null) _input.ClearAll();
            var mm = MatchManager.Instance;
            if (mm != null && !_ended)
            {
                if (pause) mm.SetState(MatchState.Paused);
                else if (mm.state == MatchState.Paused) mm.SetState(MatchState.Live);
            }
            if (pause) RefreshSettingsUi();
        }

        private void ShowResult()
        {
            if (_ended) return;
            _ended = true;
            _paused = false;
            Time.timeScale = 1f;
            AudioListener.pause = false;
            if (_pausePanel != null) _pausePanel.SetActive(false);
            var mm = MatchManager.Instance;
            bool win = mm == null || mm.ctScore >= mm.tScore;
            if (_resultTitle != null)
            {
                _resultTitle.text = win ? "VICTORY" : "DEFEAT";
                _resultTitle.color = win ? UiKit.Gold : UiKit.Red;
            }
            if (_resultBody != null && mm != null)
            {
                _resultBody.text = $"CT {mm.ctScore}   :   {mm.tScore} T\n\nKills {mm.localKills}    ·    Deaths {mm.localDeaths}";
            }
            if (_resultPanel != null) _resultPanel.SetActive(true);
            if (_input != null) _input.ClearAll();
        }

        private void ReloadScene()
        {
            Time.timeScale = 1f;
            AudioListener.pause = false;
            if (ServiceLocator.TryGet<SceneFlowService>(out var flow)) flow.ReloadCurrent();
            else SceneManager.LoadScene(SceneManager.GetActiveScene().name);
        }

        private void GoMainMenu()
        {
            Time.timeScale = 1f;
            AudioListener.pause = false;
            if (ServiceLocator.TryGet<SceneFlowService>(out var flow)) flow.LoadMainMenu();
            else SceneManager.LoadScene(GameIds.Scenes.MainMenu);
        }

        // ================================================================== SETTINGS ACTIONS
        private void ChangeQuality(int preset)
        {
            if (ServiceLocator.TryGet<SettingsService>(out var set)) set.SetQualityPreset(preset);
            RefreshSettingsUi();
        }

        private void ChangeFps(int fps)
        {
            if (ServiceLocator.TryGet<SettingsService>(out var set)) set.SetFps(fps);
            RefreshSettingsUi();
        }

        private void AdjustSetting(string key, float delta)
        {
            if (!ServiceLocator.TryGet<SaveService>(out var save)) return;
            var s = save.Data.settings;
            switch (key)
            {
                case "look": s.lookSensitivity = Mathf.Clamp(Mathf.Round((s.lookSensitivity + delta) * 100f) / 100f, 0.3f, 3f); break;
                case "ads": s.adsSensitivity = Mathf.Clamp(Mathf.Round((s.adsSensitivity + delta) * 100f) / 100f, 0.2f, 1.5f); break;
                case "volume": s.masterVolume = Mathf.Clamp(Mathf.Round((s.masterVolume + delta) * 100f) / 100f, 0f, 1f); break;
                case "invert": s.invertY = !s.invertY; break;
            }
            if (playerController != null) playerController.ApplySettings();
            if (ServiceLocator.TryGet<SettingsService>(out var set)) set.ApplyAudio();
            if (ServiceLocator.TryGet<IronFront.Audio.AudioService>(out var audio)) audio.ApplyVolumes(s);
            save.Save();
            RefreshSettingsUi();
        }

        private void RefreshSettingsUi()
        {
            if (!ServiceLocator.TryGet<SaveService>(out var save)) return;
            var s = save.Data.settings;
            for (int i = 0; i < _qualityFx.Count; i++) _qualityFx[i].SetSelected(i == s.qualityPreset);
            int[] fpsOptions = { 30, 60, 90, 120 };
            for (int i = 0; i < _fpsFx.Count && i < fpsOptions.Length; i++) _fpsFx[i].SetSelected(fpsOptions[i] == s.targetFps);
            if (_fpsValue != null) _fpsValue.text = s.targetFps + " FPS";
            if (_sensValue != null) _sensValue.text = s.lookSensitivity.ToString("0.00");
            if (_adsValue != null) _adsValue.text = s.adsSensitivity.ToString("0.00");
            if (_invertValue != null) _invertValue.text = s.invertY ? "ON" : "OFF";
            if (_volValue != null) _volValue.text = Mathf.RoundToInt(s.masterVolume * 100f) + "%";
        }

        // ================================================================== UI BUILD
        private void BuildUi()
        {
            if (_uiBuilt) return;
            _uiBuilt = true;
            var canvas = GetComponent<Canvas>();
            if (canvas != null)
            {
                var scaler = GetComponent<CanvasScaler>();
                if (scaler != null)
                {
                    scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
                    scaler.referenceResolution = new Vector2(1920f, 1080f);
                    scaler.matchWidthOrHeight = 1f;
                }
            }

            _safe = UiKit.AddRect(transform, "SafeArea");
            UiKit.Stretch(_safe);
            _safe.gameObject.AddComponent<UiSafeArea>();

            // 1) look drag surface (behind every control)
            var lookRt = UiKit.AddRect(_safe, "LookArea");
            UiKit.Stretch(lookRt);
            var lookImg = lookRt.gameObject.AddComponent<Image>();
            lookImg.color = new Color(0f, 0f, 0f, 0.004f);
            lookImg.raycastTarget = true;
            var look = lookRt.gameObject.AddComponent<LookTouchArea>();
            look.sensitivity = 0.115f;

            // 2) damage vignette (non interactive)
            _damageVignette = UiKit.AddImage(_safe, "DamageVignette", UiKit.Vignette, new Color(0.82f, 0.07f, 0.05f, 0f));
            UiKit.Stretch(_damageVignette.rectTransform);

            BuildVitals();
            BuildScoreboard();
            BuildPauseButton();
            BuildWeaponPanel();
            BuildCrosshair();
            BuildHitMarker();
            BuildMessageAndHint();
            BuildBandageBar();

            // 3) touch controls
            _controls = UiKit.AddRect(_safe, "Controls");
            UiKit.Stretch(_controls);
            BuildJoystickAndButtons();

            BuildDeathOverlay();
            BuildPausePanel();
            BuildResultPanel();
        }

        private void BuildVitals()
        {
            var panel = UiKit.AddPanel(_safe, "Vitals", new Color(0.04f, 0.05f, 0.065f, 0.62f), 12);
            UiKit.TL(panel.rectTransform, 28f, 24f, 344f, 118f);

            _hpText = UiKit.WithShadow(UiKit.AddText(panel.transform, "Hp", "100", 44, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold));
            UiKit.TL(_hpText.rectTransform, 18f, 4f, 120f, 50f);
            var hpLabel = UiKit.AddText(panel.transform, "HpLabel", "HP", 14, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(hpLabel.rectTransform, 124f, 28f, 40f, 20f);

            _armorText = UiKit.WithShadow(UiKit.AddText(panel.transform, "Armor", "AR 50", 22, UiKit.Blue, TextAnchor.MiddleRight, FontStyle.Bold));
            UiKit.Place(_armorText.rectTransform, 1f, 1f, 1f, 1f, -18f, -16f, 150f, 32f);

            var hpBg = UiKit.AddImage(panel.transform, "HpBarBg", UiKit.Round(5), new Color(1f, 1f, 1f, 0.14f), false, true);
            UiKit.TL(hpBg.rectTransform, 18f, 62f, 304f, 10f);
            _hpFill = UiKit.AddImage(hpBg.transform, "HpFill", UiKit.Round(5), UiKit.Green, false, true);
            UiKit.Place(_hpFill.rectTransform, 0f, 0.5f, 0f, 0.5f, 0f, 0f, 304f, 10f);

            var arBg = UiKit.AddImage(panel.transform, "ArmorBarBg", UiKit.Round(4), new Color(1f, 1f, 1f, 0.12f), false, true);
            UiKit.TL(arBg.rectTransform, 18f, 82f, 304f, 6f);
            _armorFill = UiKit.AddImage(arBg.transform, "ArmorFill", UiKit.Round(4), UiKit.Blue, false, true);
            UiKit.Place(_armorFill.rectTransform, 0f, 0.5f, 0f, 0.5f, 0f, 0f, 304f, 6f);

            var bleedGo = UiKit.AddRect(panel.transform, "Bleeding");
            UiKit.TL(bleedGo, 18f, 94f, 180f, 20f);
            var bleedDot = UiKit.AddImage(bleedGo, "Dot", UiKit.Circle, UiKit.Red);
            UiKit.TL(bleedDot.rectTransform, 0f, 4f, 11f, 11f);
            var bleedText = UiKit.AddText(bleedGo, "Text", "BLEEDING", 13, UiKit.Red, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(bleedText.rectTransform, 17f, 0f, 150f, 20f);
            _bleedIcon = bleedGo.gameObject;
            _bleedIcon.SetActive(false);
        }

        private void BuildScoreboard()
        {
            var panel = UiKit.AddPanel(_safe, "Scoreboard", new Color(0.04f, 0.05f, 0.065f, 0.68f), 12);
            UiKit.TC(panel.rectTransform, 0f, 16f, 372f, 86f);

            _scoreCt = UiKit.WithShadow(UiKit.AddText(panel.transform, "ScoreCT", "0", 40, UiKit.Blue, TextAnchor.MiddleLeft, FontStyle.Bold));
            UiKit.TL(_scoreCt.rectTransform, 28f, 10f, 90f, 50f);
            var ctLabel = UiKit.AddText(panel.transform, "CTLabel", "CT", 12, UiKit.TextDim, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(ctLabel.rectTransform, 28f, 58f, 60f, 18f);

            _scoreT = UiKit.WithShadow(UiKit.AddText(panel.transform, "ScoreT", "0", 40, UiKit.Red, TextAnchor.MiddleRight, FontStyle.Bold));
            UiKit.Place(_scoreT.rectTransform, 1f, 1f, 1f, 1f, -28f, -10f, 90f, 50f);
            var tLabel = UiKit.AddText(panel.transform, "TLabel", "T", 12, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.Place(tLabel.rectTransform, 1f, 1f, 1f, 1f, -28f, -58f, 60f, 18f);

            _timerText = UiKit.WithShadow(UiKit.AddText(panel.transform, "Timer", "10:00", 30, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold));
            UiKit.TC(_timerText.rectTransform, 0f, 10f, 140f, 40f);
            _modeText = UiKit.AddText(panel.transform, "Mode", "", 12, UiKit.TextDim, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TC(_modeText.rectTransform, 0f, 52f, 360f, 24f);

            string modeName = "TRAINING WITH BOTS";
            var flow = ServiceLocator.TryGet<SceneFlowService>(out var f) ? f : null;
            if (flow != null && ServiceLocator.TryGet<GameConfigService>(out var cfg))
            {
                var md = cfg.GetMode(flow.PendingModeId);
                if (md != null) modeName = md.DisplayName.ToUpperInvariant();
            }
            _modeText.text = modeName + "  ·  " + (flow != null ? flow.PendingMapId.ToUpperInvariant() : "");
        }

        private void BuildPauseButton()
        {
            var btn = UiKit.AddButton(_safe, "PauseButton", "II", 24, TogglePause);
            UiKit.TR(btn.GetComponent<RectTransform>(), -24f, 24f, 82f, 52f);
            UiKit.StyleButton(btn,
                new Color(0.05f, 0.06f, 0.08f, 0.72f), new Color(0.96f, 0.76f, 0.33f, 0.92f),
                new Color(0.85f, 0.66f, 0.28f, 0.95f), UiKit.Gold,
                new Color(0.95f, 0.96f, 0.98f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.05f);
        }

        private void BuildWeaponPanel()
        {
            var panel = UiKit.AddPanel(_safe, "WeaponPanel", new Color(0.04f, 0.05f, 0.065f, 0.62f), 12);
            UiKit.BL(panel.rectTransform, 284f, 44f, 340f, 98f);
            _weaponText = UiKit.AddText(panel.transform, "WeaponName", "AKR", 15, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_weaponText.rectTransform, 18f, 10f, 304f, 24f);
            _ammoText = UiKit.WithShadow(UiKit.AddText(panel.transform, "Ammo", "30 / 90", 38, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold));
            UiKit.TL(_ammoText.rectTransform, 18f, 34f, 304f, 52f);
        }

        private void BuildCrosshair()
        {
            _crosshair = UiKit.AddRect(_safe, "Crosshair");
            UiKit.Center(_crosshair, 0f, 0f, 64f, 64f);
            AddCrossBar(_crosshair, 0f, 12f, 3f, 11f);
            AddCrossBar(_crosshair, 0f, -12f, 3f, 11f);
            AddCrossBar(_crosshair, 12f, 0f, 11f, 3f);
            AddCrossBar(_crosshair, -12f, 0f, 11f, 3f);
            AddCrossBar(_crosshair, 0f, 0f, 3.5f, 3.5f);
        }

        private void AddCrossBar(RectTransform parent, float x, float y, float w, float h)
        {
            var back = UiKit.AddImage(parent, "BarBack", UiKit.White, new Color(0f, 0f, 0f, 0.55f));
            UiKit.Center(back.rectTransform, x, y, w + 2f, h + 2f);
            var bar = UiKit.AddImage(parent, "Bar", UiKit.White, new Color(1f, 1f, 1f, 0.92f));
            UiKit.Center(bar.rectTransform, x, y, w, h);
        }

        private void BuildHitMarker()
        {
            var rt = UiKit.AddRect(_safe, "HitMarker");
            UiKit.Center(rt, 0f, 0f, 72f, 72f);
            _hitGroup = rt.gameObject.AddComponent<CanvasGroup>();
            _hitGroup.alpha = 0f;
            _hitGroup.blocksRaycasts = false;
            for (int i = 0; i < 4; i++)
            {
                float sx = (i == 0 || i == 3) ? -1f : 1f;
                float sy = (i < 2) ? 1f : -1f;
                var bar = UiKit.AddImage(rt, "HitBar" + i, UiKit.White, Color.white);
                UiKit.Center(bar.rectTransform, sx * 15f, sy * 15f, 16f, 3f);
                bar.rectTransform.localEulerAngles = new Vector3(0f, 0f, sx * sy > 0f ? -45f : 45f);
            }
        }

        private void BuildMessageAndHint()
        {
            var msgRt = UiKit.AddRect(_safe, "Message");
            UiKit.TC(msgRt, 0f, 112f, 1000f, 38f);
            _messageGroup = msgRt.gameObject.AddComponent<CanvasGroup>();
            _messageGroup.alpha = 0f;
            _messageGroup.blocksRaycasts = false;
            _messageText = UiKit.WithShadow(UiKit.AddText(msgRt, "MessageText", "", 23, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold));
            UiKit.Stretch(_messageText.rectTransform);

            _hintText = UiKit.WithShadow(UiKit.AddText(_safe, "Hint", "Left stick to move  ·  drag on the right side to look  ·  FIRE to shoot  ·  AIM for accuracy  ·  SPRINT toggles run", 15, new Color(0.88f, 0.91f, 0.95f, 0.86f), TextAnchor.MiddleCenter));
            UiKit.BC(_hintText.rectTransform, 0f, 16f, 1250f, 26f);
        }

        private void BuildBandageBar()
        {
            var panel = UiKit.AddPanel(_safe, "BandagePanel", new Color(0.05f, 0.06f, 0.08f, 0.80f), 10, false);
            UiKit.BC(panel.rectTransform, 0f, 122f, 340f, 56f);
            var label = UiKit.AddText(panel.transform, "Label", "BANDAGING", 14, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(label.rectTransform, 14f, 8f, 200f, 20f);
            var bg = UiKit.AddImage(panel.transform, "BarBg", UiKit.Round(4), new Color(1f, 1f, 1f, 0.14f), false, true);
            UiKit.TL(bg.rectTransform, 14f, 36f, 312f, 8f);
            _bandageFill = UiKit.AddImage(bg.transform, "Fill", UiKit.Round(4), UiKit.Gold, false, true);
            UiKit.Place(_bandageFill.rectTransform, 0f, 0.5f, 0f, 0.5f, 0f, 0f, 0f, 8f);
            _bandagePanel = panel.gameObject;
            _bandagePanel.SetActive(false);
        }

        // ------------------------------------------------------------------ touch controls
        private void BuildJoystickAndButtons()
        {
            var jb = UiKit.AddImage(_controls, "JoystickBg", UiKit.Circle, new Color(0.06f, 0.075f, 0.10f, 0.42f), true);
            UiKit.BL(jb.rectTransform, 46f, 56f, 210f, 210f);
            var ring = UiKit.AddImage(jb.transform, "Ring", UiKit.SoftRing, new Color(0.95f, 0.96f, 0.98f, 0.34f));
            UiKit.Stretch(ring.rectTransform, -8f, -8f, -8f, -8f);
            var handle = UiKit.AddImage(jb.transform, "Handle", UiKit.Circle, new Color(0.96f, 0.76f, 0.33f, 0.80f));
            UiKit.Center(handle.rectTransform, 0f, 0f, 86f, 86f);
            var dot = UiKit.AddImage(handle.transform, "HandleDot", UiKit.Circle, new Color(1f, 1f, 1f, 0.30f));
            UiKit.Center(dot.rectTransform, 0f, 0f, 46f, 46f);
            var joy = jb.gameObject.AddComponent<VirtualJoystick>();
            joy.background = jb.rectTransform;
            joy.handle = handle.rectTransform;
            joy.handleRange = 62f;
            joy.bgImage = jb;
            joy.handleImage = handle;

            // right-hand cluster (anchored bottom-right)
            AddTouchButton("BtnFire", MobileButton.ActionType.Fire, "FIRE", -58f, 56f, 152f, 152f, new Color(0.60f, 0.15f, 0.13f, 0.62f), new Color(1f, 0.93f, 0.90f, 0.96f), true, 26);
            AddTouchButton("BtnAim", MobileButton.ActionType.Aim, "AIM", -220f, 76f, 110f, 110f, new Color(0.06f, 0.075f, 0.10f, 0.58f), UiKit.Gold, true, 19);
            AddTouchButton("BtnJump", MobileButton.ActionType.Jump, "JUMP", -66f, 218f, 102f, 102f, new Color(0.06f, 0.075f, 0.10f, 0.58f), Color.white, true, 17);
            AddTouchButton("BtnCrouch", MobileButton.ActionType.Crouch, "CROUCH", -180f, 208f, 96f, 96f, new Color(0.06f, 0.075f, 0.10f, 0.58f), Color.white, true, 14);
            AddTouchButton("BtnReload", MobileButton.ActionType.Reload, "RELOAD", -294f, 304f, 96f, 96f, new Color(0.06f, 0.075f, 0.10f, 0.58f), Color.white, true, 14);
            AddTouchButton("BtnGrenade", MobileButton.ActionType.Grenade, "NADE", -344f, 168f, 86f, 86f, new Color(0.06f, 0.075f, 0.10f, 0.58f), UiKit.Gold, true, 15);
            AddTouchButton("BtnBandage", MobileButton.ActionType.Bandage, "BANDAGE", -338f, 88f, 108f, 58f, new Color(0.06f, 0.075f, 0.10f, 0.58f), new Color(0.72f, 0.92f, 0.76f, 1f), false, 14);

            var sprint = AddTouchButton("BtnSprint", MobileButton.ActionType.Sprint, "SPRINT", 0f, 0f, 124f, 46f, new Color(0.06f, 0.075f, 0.10f, 0.55f), Color.white, false, 15);
            sprint.toggle = true;
            UiKit.BL(sprint.GetComponent<RectTransform>(), 90f, 276f, 124f, 46f);

            // weapon select chips
            AddTouchButton("BtnWeapon1", MobileButton.ActionType.Weapon1, "1 · PRIMARY", -170f, 12f, 104f, 40f, new Color(0.06f, 0.075f, 0.10f, 0.55f), Color.white, false, 13);
            AddTouchButton("BtnWeapon2", MobileButton.ActionType.Weapon2, "2 · PISTOL", -280f, 12f, 104f, 40f, new Color(0.06f, 0.075f, 0.10f, 0.55f), Color.white, false, 13);
            AddTouchButton("BtnWeapon3", MobileButton.ActionType.Weapon3, "3 · KNIFE", -390f, 12f, 104f, 40f, new Color(0.06f, 0.075f, 0.10f, 0.55f), Color.white, false, 13);
        }

        private MobileButton AddTouchButton(string name, MobileButton.ActionType action, string label, float bx, float by, float w, float h, Color bgColor, Color labelColor, bool circle, int fontSize)
        {
            var img = UiKit.AddImage(_controls, name, circle ? UiKit.Circle : UiKit.Round(12), bgColor, true, !circle);
            UiKit.BR(img.rectTransform, bx, by, w, h);
            var mb = img.gameObject.AddComponent<MobileButton>();
            mb.action = action;
            mb.bg = img;
            mb.idleColor = bgColor;
            mb.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.84f);
            mb.activeColor = new Color(0.96f, 0.76f, 0.33f, 0.66f);
            var ring = UiKit.AddImage(img.transform, "Ring", UiKit.SoftRing, new Color(1f, 1f, 1f, 0f));
            UiKit.Stretch(ring.rectTransform, -4f, -4f, -4f, -4f);
            mb.ring = ring;
            var txt = UiKit.AddText(img.transform, "Label", label, fontSize, labelColor, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.Stretch(txt.rectTransform, 4f, 2f, 4f, 2f);
            UiKit.WithShadow(txt, 1.2f, 0.5f);
            mb.label = txt;
            mb.labelIdle = labelColor;
            mb.labelActive = new Color(0.06f, 0.07f, 0.09f, 1f);
            return mb;
        }

        // ------------------------------------------------------------------ death overlay
        private void BuildDeathOverlay()
        {
            var rt = UiKit.AddRect(_safe, "DeathOverlay");
            UiKit.Stretch(rt);
            _deathGroup = rt.gameObject.AddComponent<CanvasGroup>();
            _deathGroup.blocksRaycasts = false;
            _deathGroup.interactable = false;
            var dim = UiKit.AddImage(rt, "Dim", UiKit.White, new Color(0.09f, 0.01f, 0.01f, 0.55f), false);
            UiKit.Stretch(dim.rectTransform);
            _deathTitle = UiKit.WithShadow(UiKit.AddText(rt, "Title", "ELIMINATED", 66, new Color(1f, 0.34f, 0.30f, 1f), TextAnchor.MiddleCenter, FontStyle.Bold));
            UiKit.Center(_deathTitle.rectTransform, 0f, 36f, 900f, 90f);
            _deathSub = UiKit.WithShadow(UiKit.AddText(rt, "Sub", "Respawning in 3.0s", 26, Color.white, TextAnchor.MiddleCenter, FontStyle.Normal));
            UiKit.Center(_deathSub.rectTransform, 0f, -36f, 900f, 40f);
            rt.gameObject.SetActive(false);
        }

        // ------------------------------------------------------------------ pause panel
        private void BuildPausePanel()
        {
            var panelRt = UiKit.AddRect(_safe, "PausePanel");
            UiKit.Stretch(panelRt);
            _pausePanel = panelRt.gameObject;
            var dim = UiKit.AddImage(panelRt, "Dim", UiKit.White, new Color(0.02f, 0.025f, 0.035f, 0.80f), true);
            UiKit.Stretch(dim.rectTransform);

            var body = UiKit.AddPanel(panelRt, "Body", new Color(0.065f, 0.075f, 0.095f, 0.98f), 18, true);
            UiKit.Center(body.rectTransform, 0f, 0f, 880f, 900f);
            _pauseBody = body.rectTransform;
            var anim = panelRt.gameObject.AddComponent<UiPanelAnimator>();
            anim.body = _pauseBody;
            anim.slide = 18f;

            var title = UiKit.AddText(body.transform, "Title", "PAUSED", 40, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TC(title.rectTransform, 0f, 22f, 520f, 50f);
            _pauseSubtitle = UiKit.AddText(body.transform, "Subtitle", "", 15, UiKit.TextDim, TextAnchor.MiddleCenter);
            UiKit.TC(_pauseSubtitle.rectTransform, 0f, 74f, 760f, 24f);
            var flow = ServiceLocator.TryGet<SceneFlowService>(out var f) ? f : null;
            if (flow != null) _pauseSubtitle.text = $"{flow.PendingMapId.ToUpperInvariant()}  ·  {flow.PendingModeId}  ·  OFFLINE LOCAL MATCH";

            var resume = UiKit.AddButton(body.transform, "Resume", "RESUME", 22, () => SetPaused(false));
            UiKit.TC(resume.GetComponent<RectTransform>(), 0f, 112f, 520f, 58f);
            UiKit.StyleButton(resume,
                new Color(0.96f, 0.76f, 0.33f, 0.96f), new Color(1f, 0.86f, 0.50f, 1f), new Color(0.85f, 0.66f, 0.28f, 1f), UiKit.Gold,
                new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.03f);

            var restart = UiKit.AddButton(body.transform, "Restart", "RESTART MATCH", 20, ReloadScene);
            UiKit.TC(restart.GetComponent<RectTransform>(), 0f, 178f, 520f, 54f);
            var mainMenu = UiKit.AddButton(body.transform, "MainMenu", "MAIN MENU", 20, GoMainMenu);
            UiKit.TC(mainMenu.GetComponent<RectTransform>(), 0f, 240f, 520f, 54f);
            var quit = UiKit.AddButton(body.transform, "Quit", "QUIT GAME", 20, () => Application.Quit());
            UiKit.TC(quit.GetComponent<RectTransform>(), 0f, 302f, 520f, 54f);

            var sep = UiKit.AddText(body.transform, "SettingsTitle", "QUICK SETTINGS", 13, UiKit.Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TC(sep.rectTransform, 0f, 372f, 400f, 22f);

            // rows
            var rQuality = MakeSettingRow(body.transform, "QUALITY", 402f);
            string[] qNames = { "LOW", "MED", "HIGH", "ULTRA" };
            _qualityFx.Clear();
            for (int i = 0; i < qNames.Length; i++)
            {
                int idx = i;
                var b = MakeSmallButton(rQuality, qNames[i], 250f + i * 96f, () => ChangeQuality(idx));
                _qualityFx.Add(b.GetComponent<UiButtonFx>());
            }

            var rFps = MakeSettingRow(body.transform, "FRAME RATE", 452f);
            int[] fpsOptions = { 30, 60, 90, 120 };
            _fpsFx.Clear();
            for (int i = 0; i < fpsOptions.Length; i++)
            {
                int fps = fpsOptions[i];
                var b = MakeSmallButton(rFps, fps.ToString(), 250f + i * 96f, () => ChangeFps(fps));
                _fpsFx.Add(b.GetComponent<UiButtonFx>());
            }
            _fpsValue = UiKit.AddText(rFps, "Value", "60 FPS", 15, UiKit.TextDim, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_fpsValue.rectTransform, 640f, 0f, 110f, 40f);

            var rSens = MakeSettingRow(body.transform, "LOOK SENSITIVITY", 502f);
            _sensValue = MakeStepper(rSens, 250f, "look", 0.05f);
            var rAds = MakeSettingRow(body.transform, "ADS SENSITIVITY", 552f);
            _adsValue = MakeStepper(rAds, 250f, "ads", 0.05f);

            var rInvert = MakeSettingRow(body.transform, "INVERT Y AXIS", 602f);
            var invertBtn = MakeSmallButton(rInvert, "TOGGLE", 250f, () => AdjustSetting("invert", 0f));
            UiKit.TL(invertBtn.GetComponent<RectTransform>(), 250f, 0f, 130f, 40f);
            invertBtn.GetComponentInChildren<Text>().text = "INVERT Y";
            _invertValue = UiKit.AddText(rInvert, "Value", "OFF", 17, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_invertValue.rectTransform, 396f, 0f, 110f, 40f);

            var rVol = MakeSettingRow(body.transform, "MASTER VOLUME", 652f);
            _volValue = MakeStepper(rVol, 250f, "volume", 0.1f);

            var foot = UiKit.AddText(body.transform, "Foot", "Offline local match  ·  Progress is saved on this device", 13, UiKit.TextDim, TextAnchor.MiddleCenter);
            UiKit.TC(foot.rectTransform, 0f, 852f, 760f, 22f);

            _pausePanel.SetActive(false);
        }

        private RectTransform MakeSettingRow(Transform parent, string label, float y)
        {
            var row = UiKit.AddRect(parent, "Row_" + label);
            UiKit.TC(row, 0f, y, 800f, 44f);
            var lbl = UiKit.AddText(row, "Label", label, 16, new Color(0.86f, 0.89f, 0.93f, 1f), TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(lbl.rectTransform, 0f, 0f, 230f, 42f);
            return row;
        }

        private Button MakeSmallButton(RectTransform row, string label, float x, UnityEngine.Events.UnityAction onClick)
        {
            var b = UiKit.AddButton(row, "Btn_" + label, label, 15, () => onClick());
            UiKit.TL(b.GetComponent<RectTransform>(), x, 2f, 86f, 38f);
            UiKit.StyleButton(b,
                new Color(1f, 1f, 1f, 0.10f), new Color(1f, 1f, 1f, 0.22f), new Color(0.96f, 0.76f, 0.33f, 0.6f), UiKit.Gold,
                new Color(0.86f, 0.89f, 0.93f, 1f), Color.white, new Color(0.06f, 0.07f, 0.09f, 1f), 1.05f);
            return b;
        }

        private Text MakeStepper(RectTransform row, float x, string key, float step)
        {
            var minus = MakeSmallButton(row, "-", x, () => AdjustSetting(key, -step));
            minus.GetComponentInChildren<Text>().fontSize = 22;
            var plus = MakeSmallButton(row, "+", x + 166f, () => AdjustSetting(key, step));
            plus.GetComponentInChildren<Text>().fontSize = 22;
            var val = UiKit.AddText(row, "Value", "1.00", 16, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TL(val.rectTransform, x + 90f, 0f, 72f, 42f);
            return val;
        }

        // ------------------------------------------------------------------ result panel
        private void BuildResultPanel()
        {
            var rt = UiKit.AddRect(_safe, "ResultPanel");
            UiKit.Stretch(rt);
            _resultPanel = rt.gameObject;
            var dim = UiKit.AddImage(rt, "Dim", UiKit.White, new Color(0.02f, 0.025f, 0.035f, 0.78f), true);
            UiKit.Stretch(dim.rectTransform);

            var body = UiKit.AddPanel(rt, "Body", new Color(0.065f, 0.075f, 0.095f, 0.98f), 18, true);
            UiKit.Center(body.rectTransform, 0f, 0f, 840f, 540f);
            var anim = rt.gameObject.AddComponent<UiPanelAnimator>();
            anim.body = body.rectTransform;
            anim.slide = 22f;

            _resultTitle = UiKit.WithShadow(UiKit.AddText(body.transform, "Title", "VICTORY", 58, UiKit.Gold, TextAnchor.MiddleCenter, FontStyle.Bold));
            UiKit.TC(_resultTitle.rectTransform, 0f, 34f, 700f, 72f);
            var sub = UiKit.AddText(body.transform, "Sub", "MATCH COMPLETE", 14, UiKit.TextDim, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TC(sub.rectTransform, 0f, 112f, 400f, 22f);
            _resultBody = UiKit.AddText(body.transform, "Body", "", 26, Color.white, TextAnchor.MiddleCenter, FontStyle.Normal);
            UiKit.TC(_resultBody.rectTransform, 0f, 150f, 720f, 200f);

            var rematch = UiKit.AddButton(body.transform, "Rematch", "REMATCH", 22, ReloadScene);
            UiKit.TC(rematch.GetComponent<RectTransform>(), -170f, 420f, 300f, 62f);
            UiKit.StyleButton(rematch,
                new Color(0.96f, 0.76f, 0.33f, 0.96f), new Color(1f, 0.86f, 0.50f, 1f), new Color(0.85f, 0.66f, 0.28f, 1f), UiKit.Gold,
                new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.03f);
            var menu = UiKit.AddButton(body.transform, "Menu", "MAIN MENU", 22, GoMainMenu);
            UiKit.TC(menu.GetComponent<RectTransform>(), 170f, 420f, 300f, 62f);

            _resultPanel.SetActive(false);
        }
    }
}
