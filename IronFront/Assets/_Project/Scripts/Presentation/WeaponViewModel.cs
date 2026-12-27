using UnityEngine;
using IronFront.Core;
using IronFront.Player;

namespace IronFront.Presentation
{
    /// <summary>
    /// Procedural first-person weapon presentation: hip/ADS pose blending,
    /// look sway, movement bob, fire kick and reload dip. Purely transform based
    /// (no Animator needed), intended to sit on the weapon viewmodel instance
    /// spawned by WeaponController under the camera's WeaponMount.
    /// Default poses are starting points and should be tuned per weapon class
    /// in the Unity Editor (they were authored without Unity access).
    /// </summary>
    public class WeaponViewModel : MonoBehaviour
    {
        [Header("Poses (local to camera weapon mount)")]
        public Vector3 hipPosition = new Vector3(0.16f, -0.15f, 0.34f);
        public Vector3 hipEuler = new Vector3(0f, -1.5f, 0f);
        public Vector3 adsPosition = new Vector3(0f, -0.115f, 0.28f);
        public Vector3 adsEuler = Vector3.zero;

        [Header("Motion")]
        public float adsBlendSpeed = 12f;
        public float swayAmount = 0.0012f;
        public float swayMax = 0.035f;
        public float swaySmooth = 9f;
        public float bobAmount = 0.012f;
        public float bobSpeed = 8f;
        public float kickRecover = 14f;
        public float reloadDip = 0.10f;
        public float reloadTilt = -22f;

        [Header("Input (optional, for sway when not driven by WeaponController)")]
        public PlayerInputMobile input;
        public Transform speedSource;

        private bool _aiming;
        private bool _reloading;
        private float _adsBlend;
        private float _reloadBlend;
        private float _bobPhase;
        private Vector3 _sway;
        private Vector3 _kick;
        private float _kickRoll;
        private Vector3 _basePos;
        private Vector3 _baseEuler;
        private bool _hasBase;

        public float AdsBlend => _adsBlend;
        public bool IsAiming => _aiming;

        private void Start()
        {
            _basePos = hipPosition;
            _baseEuler = hipEuler;
            _hasBase = true;
        }

        /// <summary>Pick starting hip/ADS offsets for a weapon class.</summary>
        public void ConfigureForClass(WeaponClass weaponClass)
        {
            switch (weaponClass)
            {
                case WeaponClass.Pistol:
                    hipPosition = new Vector3(0.17f, -0.15f, 0.42f);
                    hipEuler = new Vector3(0f, -1f, 0f);
                    adsPosition = new Vector3(0f, -0.11f, 0.40f);
                    adsEuler = Vector3.zero;
                    break;
                case WeaponClass.SMG:
                    hipPosition = new Vector3(0.16f, -0.15f, 0.35f);
                    hipEuler = new Vector3(0f, -1.5f, 0f);
                    adsPosition = new Vector3(0f, -0.11f, 0.30f);
                    adsEuler = Vector3.zero;
                    break;
                case WeaponClass.Sniper:
                    hipPosition = new Vector3(0.18f, -0.16f, 0.45f);
                    hipEuler = new Vector3(0f, -1f, 0f);
                    adsPosition = new Vector3(0f, -0.10f, 0.33f);
                    adsEuler = Vector3.zero;
                    break;
                case WeaponClass.Knife:
                    hipPosition = new Vector3(0.22f, -0.19f, 0.38f);
                    hipEuler = new Vector3(-6f, -24f, -14f);
                    adsPosition = hipPosition;
                    adsEuler = hipEuler;
                    break;
                case WeaponClass.Grenade:
                    hipPosition = new Vector3(0.21f, -0.19f, 0.36f);
                    hipEuler = new Vector3(0f, -12f, 0f);
                    adsPosition = hipPosition;
                    adsEuler = hipEuler;
                    break;
                default: // AssaultRifle
                    hipPosition = new Vector3(0.16f, -0.15f, 0.34f);
                    hipEuler = new Vector3(0f, -1.5f, 0f);
                    adsPosition = new Vector3(0f, -0.115f, 0.28f);
                    adsEuler = Vector3.zero;
                    break;
            }
            _basePos = hipPosition;
            _baseEuler = hipEuler;
            _hasBase = true;
        }

        public void SetAiming(bool aiming) => _aiming = aiming;
        public void SetReloading(bool reloading) => _reloading = reloading;

        /// <summary>Adds a fire kick impulse. vertical/horizontal are roughly the WeaponData recoil values.</summary>
        public void AddKick(float vertical, float horizontal)
        {
            float k = Mathf.Clamp(vertical, 0f, 6f) * 0.012f;
            _kick.z -= Mathf.Clamp(k, 0.006f, 0.045f);
            _kick.y += Mathf.Clamp(k * 0.35f, 0.002f, 0.02f);
            _kickRoll += Mathf.Clamp(horizontal * 0.8f, -3f, 3f);
        }

        private void Update()
        {
            if (!_hasBase)
            {
                _basePos = hipPosition;
                _baseEuler = hipEuler;
                _hasBase = true;
            }
            float dt = Time.deltaTime;
            if (dt <= 0f) return;

            _adsBlend = Mathf.MoveTowards(_adsBlend, _aiming ? 1f : 0f, dt * Mathf.Max(0.01f, adsBlendSpeed));
            _reloadBlend = Mathf.MoveTowards(_reloadBlend, _reloading ? 1f : 0f, dt * 6f);
            float ads = Mathf.SmoothStep(0f, 1f, _adsBlend);

            // Look sway (damped), scaled down while aiming.
            Vector2 look = Vector2.zero;
            var inp = input != null ? input : PlayerInputMobile.Instance;
            if (inp != null) look = inp.look;
            Vector3 swayTarget = new Vector3(
                Mathf.Clamp(-look.y * swayAmount, -swayMax, swayMax),
                Mathf.Clamp(look.x * swayAmount, -swayMax, swayMax),
                Mathf.Clamp(-look.x * swayAmount * 0.4f, -swayMax, swayMax));
            swayTarget *= Mathf.Lerp(1f, 0.28f, ads);
            _sway = Vector3.Lerp(_sway, swayTarget, 1f - Mathf.Exp(-swaySmooth * dt));

            // Movement bob from planar speed.
            float speedNorm = 0f;
            if (speedSource != null)
            {
                var v = speedSource.GetComponent<Rigidbody>();
                if (v != null) speedNorm = Mathf.Clamp01(new Vector2(v.velocity.x, v.velocity.z).magnitude / 5f);
            }
            else if (inp != null)
            {
                speedNorm = Mathf.Clamp01(inp.move.magnitude) * (inp.sprintHeld ? 1f : 0.65f);
            }
            _bobPhase += dt * bobSpeed * (0.35f + speedNorm);
            float bobScale = bobAmount * speedNorm * Mathf.Lerp(1f, 0.25f, ads);
            Vector3 bob = new Vector3(Mathf.Sin(_bobPhase) * bobScale, -Mathf.Abs(Mathf.Cos(_bobPhase)) * bobScale * 0.8f, 0f);

            // Recover kick.
            float rec = 1f - Mathf.Exp(-Mathf.Max(0.01f, kickRecover) * dt);
            _kick = Vector3.Lerp(_kick, Vector3.zero, rec);
            _kickRoll = Mathf.Lerp(_kickRoll, 0f, rec);

            // Compose pose.
            Vector3 basePos = Vector3.Lerp(_basePos, adsPosition, ads);
            Vector3 baseEuler = Vector3.Lerp(_baseEuler, adsEuler, ads);
            Vector3 pos = basePos + _sway + bob + _kick + new Vector3(0f, -reloadDip, -reloadDip * 0.6f) * _reloadBlend;
            Vector3 euler = baseEuler
                            + new Vector3(_sway.y * 140f + _kick.z * 180f + reloadTilt * 0.5f * _reloadBlend,
                                          _sway.x * 110f,
                                          -_sway.x * 90f + _kickRoll + reloadTilt * 0.4f * _reloadBlend);

            transform.localPosition = pos;
            transform.localRotation = Quaternion.Euler(euler);
        }
    }
}
