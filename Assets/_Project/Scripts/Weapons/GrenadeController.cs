using UnityEngine;
using IronFront.Player;
using IronFront.Health;
using IronFront.Core;

namespace IronFront.Weapons
{
    /// <summary>Basic grenade throw/bandage-safe interaction hook. Full grenade prefabs require imported assets.</summary>
    public class GrenadeController : MonoBehaviour
    {
        public Camera playerCamera;
        public GameObject fragPrefab;
        public GameObject smokePrefab;
        public GameObject flashPrefab;
        public float throwForce = 14f;
        public int fragCount = 1;
        public int smokeCount = 1;
        public int flashCount = 1;
        public enum GrenadeType { Frag, Smoke, Flash }
        public GrenadeType selected = GrenadeType.Frag;

        private PlayerInputMobile _input;
        private HealthComponent _health;

        private void Awake()
        {
            if (playerCamera == null) playerCamera = GetComponentInChildren<Camera>();
            _health = GetComponentInParent<HealthComponent>();
        }

        private void Update()
        {
            _input = PlayerInputMobile.Instance;
            if (_input == null || _health == null || _health.IsDead || _input.blocked) return;
            if (_input.ConsumeGrenade()) ThrowSelected();
        }

        public void SelectFrag() => selected = GrenadeType.Frag;
        public void SelectSmoke() => selected = GrenadeType.Smoke;
        public void SelectFlash() => selected = GrenadeType.Flash;

        public void ThrowSelected()
        {
            if (_health.isBandaging) return;
            GameObject prefab = selected switch { GrenadeType.Frag => fragPrefab, GrenadeType.Smoke => smokePrefab, GrenadeType.Flash => flashPrefab, _ => null };
            if (prefab == null)
            {
                GameEvents.RaiseMatchMessage($"{selected} grenade prefab not assigned (import/create prefab).");
                return;
            }
            if (!ConsumeCount(selected)) { GameEvents.RaiseMatchMessage("No grenades left"); return; }
            var pos = playerCamera.transform.position + playerCamera.transform.forward * 0.8f;
            var go = Instantiate(prefab, pos, Quaternion.identity);
            if (go.TryGetComponent<Rigidbody>(out var rb))
            {
                rb.AddForce(playerCamera.transform.forward * throwForce, ForceMode.VelocityChange);
            }
            if (ServiceLocator.TryGet<IronFront.Audio.AudioService>(out var audio) && audio != null)
                audio.PlayGrenadeThrow(pos);
            GameEvents.RaiseMatchMessage($"{selected} thrown");
        }

        private bool ConsumeCount(GrenadeType type)
        {
            switch (type)
            {
                case GrenadeType.Frag: if (fragCount <= 0) return false; fragCount--; return true;
                case GrenadeType.Smoke: if (smokeCount <= 0) return false; smokeCount--; return true;
                case GrenadeType.Flash: if (flashCount <= 0) return false; flashCount--; return true;
            }
            return false;
        }
    }
}
