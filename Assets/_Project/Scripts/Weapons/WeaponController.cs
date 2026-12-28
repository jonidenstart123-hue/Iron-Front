using System.Collections.Generic;
using UnityEngine;
using IronFront.Audio;
using IronFront.Core;
using IronFront.Data;
using IronFront.Health;
using IronFront.Maps;
using IronFront.Player;
using IronFront.Presentation;

namespace IronFront.Weapons
{
    /// <summary>
    /// Handles weapon slots, firing, reload, ADS, recoil, weapon switching.
    /// Strict FPS: operates on viewmodel/weapon rig under camera only.
    /// </summary>
    public class WeaponController : MonoBehaviour
    {
        [Header("Refs")]
        public Camera playerCamera;
        public Transform weaponMount; // under FPS camera
        public HealthComponent health;
        public PlayerController playerController;
        public FirstPersonCamera fpsCamera;

        [Header("Slots")]
        public WeaponData primaryData;
        public WeaponData secondaryData;
        public WeaponData meleeData;
        public WeaponData grenadeData;

        [Header("Runtime")]
        public List<WeaponRuntime> slots = new();
        public int activeSlotIndex;

        [Header("State")]
        public bool isAiming;
        public float recoilAccum;
        public float switchCooldown;

        [Header("VFX/SFX hooks")]
        public ParticleSystem muzzleFlash;
        public GameObject impactPrefab;
        public AudioSource weaponAudio;
        [Tooltip("Reusable impact effect instances (ring buffer, no per-shot Instantiate/Destroy).")]
        public int impactPoolSize = 10;
        public float impactLifetime = 1.4f;
        public float emptyClickInterval = 0.28f;

        private class ImpactSlot
        {
            public GameObject go;
            public ParticleSystem[] particles;
            public float hideAt;
            public bool active;
        }

        private readonly List<ImpactSlot> _impactPool = new();
        private int _impactCursor;
        private float _nextEmptyClick;
        private AudioService _audio;
        private readonly RaycastHit[] _shotHits = new RaycastHit[16];

        [Header("ViewModel")]
        [Tooltip("Instantiate WeaponData.viewModelPrefab under weaponMount on equip.")]
        public bool spawnViewModel = true;
        public WeaponViewModel currentViewModel;

        private PlayerInputMobile _input;
        private WeaponRuntime Active => (slots.Count > 0 && activeSlotIndex >= 0 && activeSlotIndex < slots.Count) ? slots[activeSlotIndex] : null;

        private void Awake()
        {
            if (playerCamera == null) playerCamera = GetComponentInChildren<Camera>();
            if (health == null) health = GetComponentInParent<HealthComponent>();
            if (playerController == null) playerController = GetComponentInParent<PlayerController>();
            if (fpsCamera == null) fpsCamera = GetComponentInChildren<FirstPersonCamera>();
            if (weaponAudio == null) weaponAudio = gameObject.AddComponent<AudioSource>();
            weaponAudio.spatialBlend = 0f;
            weaponAudio.playOnAwake = false;
        }

        private void Start()
        {
            BuildDefaultLoadoutIfNeeded();
            EquipSlot(0);
        }

        public void BuildDefaultLoadoutIfNeeded()
        {
            if (slots.Count > 0) return;
            var cfg = ServiceLocator.TryGet<GameConfigService>(out var c) ? c : null;
            var save = ServiceLocator.TryGet<SaveService>(out var s) ? s.Data.settings : null;

            primaryData = primaryData ?? cfg?.GetWeapon(save?.primaryWeapon ?? GameIds.Weapons.AKR) ?? CreateFallbackWeapon(GameIds.Weapons.AKR, WeaponClass.AssaultRifle, 32, 600, 30, 90, 2.3f);
            secondaryData = secondaryData ?? cfg?.GetWeapon(save?.secondaryWeapon ?? GameIds.Weapons.USP) ?? CreateFallbackWeapon(GameIds.Weapons.USP, WeaponClass.Pistol, 20, 400, 12, 36, 1.6f);
            meleeData = meleeData ?? cfg?.GetWeapon(save?.meleeWeapon ?? GameIds.Weapons.Karambit) ?? CreateFallbackWeapon(GameIds.Weapons.Karambit, WeaponClass.Knife, 40, 60, 0, 0, 0f);

            slots.Clear();
            slots.Add(new WeaponRuntime(primaryData));
            slots.Add(new WeaponRuntime(secondaryData));
            slots.Add(new WeaponRuntime(meleeData));
        }

        private WeaponData CreateFallbackWeapon(string id, WeaponClass cls, float dmg, float rpm, int mag, int reserve, float reload)
        {
            var w = ScriptableObject.CreateInstance<WeaponData>();
            w.id = id; w.displayName = id; w.weaponClass = cls; w.damage = dmg; w.fireRate = rpm;
            w.magazineSize = mag; w.reserveAmmo = reserve; w.reloadTime = reload; w.emptyReloadTime = reload + 0.3f;
            if (cls == WeaponClass.Knife) { w.range = 2f; w.hipSpread = 0; w.adsSpread = 0; }
            if (cls == WeaponClass.Pistol) { w.fireMode = FireMode.Semi; w.recoilVertical = 0.8f; w.range = 60f; }
            if (cls == WeaponClass.Sniper) { w.fireMode = FireMode.Bolt; w.recoilVertical = 4f; w.range = 300f; w.magazineSize = mag == 0 ? 5 : mag; }
            return w;
        }

        private void Update()
        {
            _input = PlayerInputMobile.Instance;
            if (_input == null || health == null || health.IsDead || _input.blocked) return;
            if (GameModes.MatchManager.Instance != null && GameModes.MatchManager.Instance.state != MatchState.Live) return;

            if (switchCooldown > 0f) switchCooldown -= Time.deltaTime;
            HandleWeaponSwitch();
            HandleAim();
            HandleReload();
            HandleFire();
            UpdateReload();
            UpdateRecoilRecovery();
            UpdateImpactPool();
        }

        private void HandleWeaponSwitch()
        {
            if (health.isBandaging) return;
            bool w1 = _input.ConsumeWeapon1();
            bool w2 = _input.ConsumeWeapon2();
            bool w3 = _input.ConsumeWeapon3();
            if (w1) EquipSlot(0);
            if (w2) EquipSlot(1);
            if (w3) EquipSlot(2);
        }

        public void EquipSlot(int index)
        {
            if (index < 0 || index >= slots.Count) return;
            if (Active != null && Active.IsReloading)
            {
                Active.IsReloading = false;
                Active.ReloadTimer = 0f;
                currentViewModel?.SetReloading(false);
            }
            activeSlotIndex = index;
            for (int i = 0; i < slots.Count; i++) slots[i].IsEquipped = (i == index);
            switchCooldown = 0.25f;
            var w = Active?.Data;
            if (w != null)
            {
                GameEvents.RaiseWeaponChanged(w.DisplayName);
                GameEvents.RaiseAmmoChanged(Active.AmmoInMag, Active.ReserveAmmo);
                if (w.equipSfx != null) weaponAudio.PlayOneShot(w.equipSfx);
            }
            SpawnViewModel(w);
        }

        /// <summary>
        /// Shows the equipped weapon in first person using WeaponData.viewModelPrefab.
        /// The view model is parented to the camera's weaponMount and its colliders are
        /// disabled so it can never block the player's own hitscan shots.
        /// </summary>
        private void SpawnViewModel(WeaponData w)
        {
            if (currentViewModel != null)
            {
                Destroy(currentViewModel.gameObject);
                currentViewModel = null;
            }
            if (!spawnViewModel || w == null || w.viewModelPrefab == null || weaponMount == null) return;

            // weaponMount is the camera-space anchor; the view model drives its own
            // hip/ADS local pose relative to it.
            weaponMount.localPosition = Vector3.zero;
            weaponMount.localRotation = Quaternion.identity;

            var go = Instantiate(w.viewModelPrefab, weaponMount);
            go.name = "ViewModel_" + w.id;
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;

            foreach (var col in go.GetComponentsInChildren<Collider>(true)) col.enabled = false;
            foreach (var rb in go.GetComponentsInChildren<Rigidbody>(true)) rb.isKinematic = true;

            var vm = go.GetComponent<WeaponViewModel>();
            if (vm == null)
            {
                // No authored view-model component on the prefab: use class defaults.
                // If the prefab carries WeaponViewModel, its tuned values are kept as-is.
                vm = go.AddComponent<WeaponViewModel>();
                vm.ConfigureForClass(w.weaponClass);
            }
            vm.SetAiming(false);
            vm.SetReloading(false);
            currentViewModel = vm;
        }

        private void HandleAim()
        {
            var w = Active?.Data;
            if (w == null || w.weaponClass == WeaponClass.Knife || w.weaponClass == WeaponClass.Grenade)
            {
                isAiming = false;
                currentViewModel?.SetAiming(false);
                fpsCamera?.SetAds(false, 60f);
                return;
            }
            isAiming = _input.adsHeld && !health.isBandaging && !Active.IsReloading;
            currentViewModel?.SetAiming(isAiming);
            fpsCamera?.SetAds(isAiming, w.adsFov);
        }

        private void HandleReload()
        {
            var active = Active;
            if (active == null || active.Data == null) return;
            if (active.Data.weaponClass == WeaponClass.Knife) return;
            bool reloadPressed = _input.ConsumeReload();
            if (!reloadPressed && !active.NeedsReload) return;
            if (active.IsReloading) return;
            if (active.AmmoInMag >= active.Data.magazineSize) return;
            if (active.ReserveAmmo <= 0) return;
            if (health.isBandaging) return;

            active.IsReloading = true;
            currentViewModel?.SetReloading(true);
            active.ReloadTimer = active.AmmoInMag <= 0 ? active.Data.emptyReloadTime : active.Data.reloadTime;
            active.ReloadTimer *= health.GetReloadTimeMultiplier();
            if (active.Data.reloadSfx != null) weaponAudio.PlayOneShot(active.Data.reloadSfx);
            GameEvents.RaiseMatchMessage("Reloading...");
        }

        private void UpdateReload()
        {
            var active = Active;
            if (active == null || !active.IsReloading) return;
            active.ReloadTimer -= Time.deltaTime;
            if (active.ReloadTimer > 0f) return;
            int need = active.Data.magazineSize - active.AmmoInMag;
            int take = Mathf.Min(need, active.ReserveAmmo);
            active.AmmoInMag += take;
            active.ReserveAmmo -= take;
            active.IsReloading = false;
            currentViewModel?.SetReloading(false);
            GameEvents.RaiseAmmoChanged(active.AmmoInMag, active.ReserveAmmo);
        }

        private void HandleFire()
        {
            var active = Active;
            if (active == null || active.Data == null) return;
            if (health.isBandaging) return;
            if (switchCooldown > 0f) return;

            bool singlePress = _input.ConsumeFirePressed();
            bool wantsFire = active.Data.fireMode == FireMode.Auto ? _input.fireHeld : singlePress;
            if (!wantsFire) return;

            if (active.Data.weaponClass == WeaponClass.Knife)
            {
                TryMelee(active);
                return;
            }

            if (active.NeedsReload) { HandleReload(); return; }
            if (active.AmmoInMag <= 0)
            {
                if (active.ReserveAmmo <= 0) TryEmptyClick(active.Data);
                return;
            }
            if (!active.CanFire(Time.time)) return;

            FireShot(active);
        }

        /// <summary>Dry-fire click when the magazine and reserve are both empty (rate limited).</summary>
        private void TryEmptyClick(WeaponData w)
        {
            if (w == null || Time.time < _nextEmptyClick) return;
            _nextEmptyClick = Time.time + Mathf.Max(0.12f, emptyClickInterval);
            if (w.emptySfx != null)
            {
                weaponAudio.PlayOneShot(w.emptySfx, 0.85f);
            }
            else if (GetAudio() != null)
            {
                GetAudio().PlayUiClick(0.35f);
            }
        }

        private AudioService GetAudio()
        {
            if (_audio == null) ServiceLocator.TryGet<AudioService>(out _audio);
            return _audio;
        }

        private void FireShot(WeaponRuntime active)
        {
            var w = active.Data;
            active.AmmoInMag--;
            active.NextFireTime = Time.time + w.SecondsBetweenShots;
            GameEvents.RaiseAmmoChanged(active.AmmoInMag, active.ReserveAmmo);

            if (w.fireSfx != null) weaponAudio.PlayOneShot(w.fireSfx);
            if (muzzleFlash != null) muzzleFlash.Play();

            float spread = isAiming ? w.adsSpread : w.hipSpread;
            if (playerController != null) spread *= Mathf.Lerp(1f, w.moveSpreadMultiplier, playerController.CurrentMoveSpeedNormalized());
            spread *= health.GetAimSpreadMultiplier();

            Vector2 spreadOffset = Random.insideUnitCircle * spread * 0.01f;
            Vector3 dir = playerCamera.transform.forward + playerCamera.transform.right * spreadOffset.x + playerCamera.transform.up * spreadOffset.y;
            dir.Normalize();

            var ray = new Ray(playerCamera.transform.position, dir);
            if (RaycastShot(ray.origin, ray.direction, w.range, out var hit))
            {
                var hitbox = hit.collider.GetComponentInParent<Hitbox>();
                if (hitbox != null)
                {
                    var info = new DamageInfo
                    {
                        baseDamage = w.damage * w.GetZoneMultiplier(hitbox.zone),
                        zone = hitbox.zone,
                        armorPenetration = w.armorPenetration,
                        point = hit.point,
                        direction = dir,
                        instigator = gameObject,
                        weaponId = w.id
                    };
                    hitbox.ApplyDamage(info);
                    GameEvents.RaiseHitMarker(hitbox.zone.ToString());
                }
                else
                {
                    SpawnImpact(hit.point, hit.normal, SurfaceComponent.Resolve(hit.collider));
                }
            }

            if (currentViewModel != null)
                currentViewModel.AddKick(w.recoilVertical, Random.Range(-w.recoilHorizontal, w.recoilHorizontal));

            ApplyRecoil(w);
        }

        /// <summary>
        /// Nearest hit along a shot ray, ignoring the shooter's own hitboxes (the camera sits inside
        /// the local player's head sphere / CharacterController). The player's head hitbox is a trigger,
        /// so triggers are included in the query.
        /// </summary>
        private bool RaycastShot(Vector3 origin, Vector3 dir, float range, out RaycastHit best)
        {
            best = default;
            float bestDist = float.MaxValue;
            int count = Physics.RaycastNonAlloc(origin, dir, _shotHits, range, ~0, QueryTriggerInteraction.Collide);
            for (int i = 0; i < count; i++)
            {
                var h = _shotHits[i];
                if (h.collider == null) continue;
                var hb = h.collider.GetComponentInParent<Hitbox>();
                if (hb != null && health != null && hb.owner == health) continue;
                if (h.distance < bestDist) { bestDist = h.distance; best = h; }
            }
            return bestDist < float.MaxValue;
        }

        private void TryMelee(WeaponRuntime active)
        {
            if (!active.CanFire(Time.time) && active.Data.fireRate > 0) return;
            active.NextFireTime = Time.time + active.Data.SecondsBetweenShots;
            if (active.Data.fireSfx != null) weaponAudio.PlayOneShot(active.Data.fireSfx);
            var ray = new Ray(playerCamera.transform.position, playerCamera.transform.forward);
            if (RaycastShot(ray.origin, ray.direction, active.Data.range, out var hit))
            {
                var hb = hit.collider.GetComponentInParent<Hitbox>();
                if (hb != null)
                {
                    hb.ApplyDamage(new DamageInfo
                    {
                        baseDamage = active.Data.damage,
                        zone = hb.zone,
                        armorPenetration = 1f,
                        point = hit.point,
                        direction = playerCamera.transform.forward,
                        instigator = gameObject,
                        weaponId = active.Data.id
                    });
                    GameEvents.RaiseHitMarker(hb.zone.ToString());
                }
                else if (GetAudio() != null)
                {
                    GetAudio().PlaySurfaceImpact(SurfaceComponent.Resolve(hit.collider), hit.point, 0.45f);
                }
            }
        }

        // ------------------------------------------------------------------ pooled impact VFX + surface SFX
        private void SpawnImpact(Vector3 point, Vector3 normal, SurfaceType surface)
        {
            if (impactPrefab != null)
            {
                int cap = Mathf.Clamp(impactPoolSize, 1, 32);
                ImpactSlot slot = null;
                if (_impactPool.Count < cap)
                {
                    slot = new ImpactSlot();
                    _impactPool.Add(slot);
                }
                else
                {
                    for (int i = 0; i < _impactPool.Count; i++)
                    {
                        int idx = (_impactCursor + i) % _impactPool.Count;
                        if (!_impactPool[idx].active) { slot = _impactPool[idx]; _impactCursor = idx; break; }
                    }
                    if (slot == null)
                    {
                        slot = _impactPool[_impactCursor];
                        _impactCursor = (_impactCursor + 1) % _impactPool.Count;
                    }
                    if (slot.active && slot.go != null) slot.go.SetActive(false);
                }

                if (slot.go == null)
                {
                    slot.go = Instantiate(impactPrefab);
                    slot.go.name = "PooledImpact_" + _impactPool.IndexOf(slot);
                    slot.particles = slot.go.GetComponentsInChildren<ParticleSystem>(true);
                }
                slot.go.transform.SetPositionAndRotation(point, Quaternion.LookRotation(normal));
                slot.go.SetActive(true);
                if (slot.particles != null)
                {
                    for (int i = 0; i < slot.particles.Length; i++)
                    {
                        var ps = slot.particles[i];
                        if (ps == null) continue;
                        ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                        ps.Play(true);
                    }
                }
                slot.active = true;
                slot.hideAt = Time.time + Mathf.Max(0.1f, impactLifetime);
            }
            if (GetAudio() != null) GetAudio().PlaySurfaceImpact(surface, point, 0.5f);
        }

        private void UpdateImpactPool()
        {
            for (int i = 0; i < _impactPool.Count; i++)
            {
                var slot = _impactPool[i];
                if (slot.active && Time.time >= slot.hideAt)
                {
                    slot.active = false;
                    if (slot.go != null) slot.go.SetActive(false);
                }
            }
        }

        private void OnDestroy()
        {
            for (int i = 0; i < _impactPool.Count; i++)
                if (_impactPool[i].go != null) Destroy(_impactPool[i].go);
            _impactPool.Clear();
        }

        private void ApplyRecoil(WeaponData w)
        {
            float vert = w.recoilVertical * (isAiming ? 0.6f : 1f) * health.GetAimSpreadMultiplier();
            float horiz = Random.Range(-w.recoilHorizontal, w.recoilHorizontal) * (isAiming ? 0.6f : 1f);
            recoilAccum += vert;
            fpsCamera?.ApplyRecoil(vert, horiz);

            // Also kick player pitch slightly for gameplay feel.
            if (playerController != null)
            {
                playerController.pitch -= vert * 0.15f;
            }
        }

        private void UpdateRecoilRecovery()
        {
            recoilAccum = Mathf.Max(0f, recoilAccum - Time.deltaTime * 5f);
        }
    }
}
