using UnityEngine;
using UnityEngine.UI;
using TMPro;
using IronFront.Core;
using IronFront.Health;
using IronFront.Weapons;
using IronFront.Player;

namespace IronFront.UI
{
    /// <summary>In-match HUD. Bind UI references in inspector.</summary>
    public class HudController : MonoBehaviour
    {
        [Header("Refs")]
        public HealthComponent playerHealth;
        public WeaponController weaponController;
        public PlayerController playerController;

        [Header("Text/UI")]
        public TMP_Text healthText;
        public TMP_Text armorText;
        public TMP_Text ammoText;
        public TMP_Text weaponText;
        public TMP_Text timerText;
        public TMP_Text scoreText;
        public TMP_Text messageText;
        public GameObject bleedingIcon;
        public GameObject hitMarker;
        public Slider bandageProgress;

        [Header("Mobile controls roots")]
        public GameObject mobileControlsRoot;

        private float _messageTimer;

        private void OnEnable()
        {
            GameEvents.HealthChanged += OnHealth;
            GameEvents.ArmorChanged += OnArmor;
            GameEvents.AmmoChanged += OnAmmo;
            GameEvents.WeaponChanged += OnWeapon;
            GameEvents.HitMarker += OnHit;
            GameEvents.MatchMessage += OnMessage;
            GameEvents.BleedingChanged += OnBleeding;
            GameEvents.ScoreChanged += OnScore;
        }

        private void OnDisable()
        {
            GameEvents.HealthChanged -= OnHealth;
            GameEvents.ArmorChanged -= OnArmor;
            GameEvents.AmmoChanged -= OnAmmo;
            GameEvents.WeaponChanged -= OnWeapon;
            GameEvents.HitMarker -= OnHit;
            GameEvents.MatchMessage -= OnMessage;
            GameEvents.BleedingChanged -= OnBleeding;
            GameEvents.ScoreChanged -= OnScore;
        }

        private void Start()
        {
            if (playerHealth == null)
            {
                var pc = FindObjectOfType<PlayerController>();
                if (pc != null) playerHealth = pc.GetComponent<HealthComponent>();
            }
            if (weaponController == null) weaponController = FindObjectOfType<WeaponController>();
            if (hitMarker != null) hitMarker.SetActive(false);
            if (bleedingIcon != null) bleedingIcon.SetActive(false);
            if (bandageProgress != null) bandageProgress.gameObject.SetActive(false);
            RefreshAll();
        }

        private void Update()
        {
            UpdateTimer();
            UpdateBandage();
            if (_messageTimer > 0f)
            {
                _messageTimer -= Time.deltaTime;
                if (_messageTimer <= 0f && messageText != null) messageText.text = "";
            }
        }

        private void RefreshAll()
        {
            if (playerHealth != null)
            {
                OnHealth(playerHealth.currentHealth, playerHealth.maxHealth);
                OnArmor(playerHealth.currentArmor, playerHealth.maxArmor);
                OnBleeding(playerHealth.isBleeding);
            }
        }

        private void UpdateTimer()
        {
            if (timerText == null) return;
            var mm = GameModes.MatchManager.Instance;
            if (mm == null) { timerText.text = "--:--"; return; }
            float t = Mathf.Max(0f, mm.matchTimer);
            int m = Mathf.FloorToInt(t / 60f);
            int s = Mathf.FloorToInt(t % 60f);
            timerText.text = $"{m:00}:{s:00}";
        }

        private void UpdateBandage()
        {
            if (bandageProgress == null || playerHealth == null) return;
            bandageProgress.gameObject.SetActive(playerHealth.isBandaging);
            if (playerHealth.isBandaging)
                bandageProgress.value = Mathf.Clamp01(playerHealth.bandageProgress / playerHealth.bandageDuration);
        }

        private void OnHealth(float c, float m) { if (healthText != null) healthText.text = $"HP {Mathf.CeilToInt(c)}"; }
        private void OnArmor(float c, float m) { if (armorText != null) armorText.text = $"AR {Mathf.CeilToInt(c)}"; }
        private void OnAmmo(int mag, int reserve) { if (ammoText != null) ammoText.text = $"{mag} / {reserve}"; }
        private void OnWeapon(string name) { if (weaponText != null) weaponText.text = name; }
        private void OnBleeding(bool b) { if (bleedingIcon != null) bleedingIcon.SetActive(b); }
        private void OnScore(TeamId team, int score)
        {
            if (scoreText == null) return;
            var mm = GameModes.MatchManager.Instance;
            if (mm != null) scoreText.text = $"CT {mm.ctScore} : {mm.tScore} T";
        }

        private void OnMessage(string msg)
        {
            if (messageText == null) return;
            messageText.text = msg;
            _messageTimer = 2.5f;
        }

        private void OnHit(string zone)
        {
            if (hitMarker != null)
            {
                hitMarker.SetActive(true);
                CancelInvoke(nameof(HideHitMarker));
                Invoke(nameof(HideHitMarker), 0.12f);
            }
            if (ServiceLocator.TryGet<IronFront.Audio.AudioService>(out var audio) && audio != null)
            {
                if (System.Enum.TryParse<HitZone>(zone, true, out var hz)) audio.PlayHitZone(hz);
                else audio.PlayHitMarker();
            }
        }

        private void HideHitMarker() { if (hitMarker != null) hitMarker.SetActive(false); }
    }
}
