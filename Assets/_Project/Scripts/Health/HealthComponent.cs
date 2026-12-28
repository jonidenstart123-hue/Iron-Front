using System;
using UnityEngine;
using IronFront.Core;

namespace IronFront.Health
{
    public class HealthComponent : MonoBehaviour
    {
        [Header("Health")]
        public float maxHealth = 100f;
        public float currentHealth = 100f;

        [Header("Armor")]
        public ArmorType armorType = ArmorType.Light;
        public float maxArmor = 50f;
        public float currentArmor = 50f;
        [Range(0f, 1f)] public float armorDamageReduction = 0.5f; // base reduction, modified by penetration

        [Header("Bleeding / limbs")]
        public bool isBleeding;
        public float bleedDamagePerSecond = 2f;
        public LimbState leftArm = LimbState.Healthy;
        public LimbState rightArm = LimbState.Healthy;
        public LimbState leftLeg = LimbState.Healthy;
        public LimbState rightLeg = LimbState.Healthy;

        [Header("Bandage")]
        public int bandages = 2;
        public float bandageDuration = 5f; // required by spec
        public bool isBandaging;
        public float bandageProgress;
        public float bandageMoveSpeedMultiplier = 0.45f;

        public bool IsDead => currentHealth <= 0f;
        public event Action<DamageInfo, float> Damaged; // info, finalDamage
        public event Action Died;
        public event Action BandageStarted;
        public event Action BandageCompleted;
        public event Action BandageCancelled;

        private float _lastDamageTime;
        [NonSerialized] public bool isPlayer;

        private void Awake()
        {
            // Global HUD/vitals events are only meaningful for the local player; bots use their own HealthComponent silently.
            if (!isPlayer) isPlayer = GetComponent<Player.PlayerController>() != null;
        }

        public void ResetState()
        {
            currentHealth = maxHealth;
            currentArmor = maxArmor;
            isBleeding = false;
            leftArm = rightArm = leftLeg = rightLeg = LimbState.Healthy;
            isBandaging = false;
            bandageProgress = 0f;
            if (isPlayer)
            {
                GameEvents.RaiseHealthChanged(currentHealth, maxHealth);
                GameEvents.RaiseArmorChanged(currentArmor, maxArmor);
                GameEvents.RaiseBleedingChanged(false);
            }
        }

        private void Update()
        {
            if (IsDead) return;
            TickBleed();
            TickBandage();
        }

        public void TakeDamage(DamageInfo info)
        {
            if (IsDead) return;
            if (isBandaging) CancelBandage();

            float damage = Mathf.Max(0f, info.baseDamage);
            damage = ApplyArmor(damage, info);
            currentHealth = Mathf.Max(0f, currentHealth - damage);
            _lastDamageTime = Time.time;

            ApplyLimbEffects(info.zone, damage);
            MaybeStartBleed(info.zone, damage);

            Damaged?.Invoke(info, damage);
            if (isPlayer)
            {
                GameEvents.RaiseDamageTaken(damage);
                GameEvents.RaiseHealthChanged(currentHealth, maxHealth);
                GameEvents.RaiseArmorChanged(currentArmor, maxArmor);
            }

            if (currentHealth <= 0f) Die();
        }

        private float ApplyArmor(float damage, DamageInfo info)
        {
            if (currentArmor <= 0f || armorType == ArmorType.None) return damage;
            if (info.zone == HitZone.Head && armorType == ArmorType.Light) return damage; // light helmet simplification

            float pen = Mathf.Clamp01(info.armorPenetration);
            float reduction = Mathf.Clamp01(armorDamageReduction * (1f - pen * 0.6f));
            float absorbed = damage * reduction;
            float armorDamage = absorbed * Mathf.Lerp(1.2f, 0.8f, pen);
            currentArmor = Mathf.Max(0f, currentArmor - armorDamage);
            return damage - absorbed;
        }

        private void ApplyLimbEffects(HitZone zone, float damage)
        {
            if (damage < 12f) return;
            LimbState next = damage >= 35f ? LimbState.Critical : LimbState.Injured;
            switch (zone)
            {
                case HitZone.LeftArm: leftArm = MaxLimb(leftArm, next); GameEvents.RaiseLimbChanged(zone, leftArm); break;
                case HitZone.RightArm: rightArm = MaxLimb(rightArm, next); GameEvents.RaiseLimbChanged(zone, rightArm); break;
                case HitZone.LeftLeg: leftLeg = MaxLimb(leftLeg, next); GameEvents.RaiseLimbChanged(zone, leftLeg); break;
                case HitZone.RightLeg: rightLeg = MaxLimb(rightLeg, next); GameEvents.RaiseLimbChanged(zone, rightLeg); break;
            }
        }

        private static LimbState MaxLimb(LimbState a, LimbState b) => (LimbState)Mathf.Max((int)a, (int)b);

        private void MaybeStartBleed(HitZone zone, float damage)
        {
            if (isBleeding) return;
            bool noArmorProtection = currentArmor <= 0f;
            bool heavyHit = damage >= 20f;
            bool limbHit = zone != HitZone.Head && zone != HitZone.Torso;
            if ((noArmorProtection && heavyHit) || (limbHit && heavyHit))
            {
                isBleeding = true;
                if (isPlayer) GameEvents.RaiseBleedingChanged(true);
            }
        }

        private void TickBleed()
        {
            if (!isBleeding || IsDead) return;
            currentHealth = Mathf.Max(0f, currentHealth - bleedDamagePerSecond * Time.deltaTime);
            if (isPlayer) GameEvents.RaiseHealthChanged(currentHealth, maxHealth);
            if (currentHealth <= 0f) Die();
        }

        public bool CanStartBandage()
        {
            return !IsDead && !isBandaging && bandages > 0 && (isBleeding || leftArm != LimbState.Healthy || rightArm != LimbState.Healthy || leftLeg != LimbState.Healthy || rightLeg != LimbState.Healthy);
        }

        public void StartBandage()
        {
            if (!CanStartBandage()) return;
            isBandaging = true;
            bandageProgress = 0f;
            BandageStarted?.Invoke();
            if (IronFront.Core.ServiceLocator.TryGet<IronFront.Audio.AudioService>(out var audio) && audio != null)
                audio.PlayUiSelect(0.6f);
            GameEvents.RaiseMatchMessage("Bandaging...");
        }

        public void CancelBandage()
        {
            if (!isBandaging) return;
            isBandaging = false;
            bandageProgress = 0f;
            BandageCancelled?.Invoke();
            GameEvents.RaiseMatchMessage("Bandage cancelled");
        }

        private void TickBandage()
        {
            if (!isBandaging || IsDead) return;
            bandageProgress += Time.deltaTime;
            if (bandageProgress >= bandageDuration)
            {
                CompleteBandage();
            }
        }

        private void CompleteBandage()
        {
            isBandaging = false;
            bandageProgress = 0f;
            bandages = Mathf.Max(0, bandages - 1);
            isBleeding = false;
            // Per spec: partial restore. Legs ~75%, arms ~80%. No full auto-heal.
            leftLeg = RecoverLimb(leftLeg, 0.75f);
            rightLeg = RecoverLimb(rightLeg, 0.75f);
            leftArm = RecoverLimb(leftArm, 0.80f);
            rightArm = RecoverLimb(rightArm, 0.80f);
            GameEvents.RaiseBleedingChanged(false);
            GameEvents.RaiseLimbChanged(HitZone.LeftLeg, leftLeg);
            GameEvents.RaiseLimbChanged(HitZone.RightLeg, rightLeg);
            GameEvents.RaiseLimbChanged(HitZone.LeftArm, leftArm);
            GameEvents.RaiseLimbChanged(HitZone.RightArm, rightArm);
            BandageCompleted?.Invoke();
            if (IronFront.Core.ServiceLocator.TryGet<IronFront.Audio.AudioService>(out var audio) && audio != null)
                audio.PlayUiOpen(0.55f);
            GameEvents.RaiseMatchMessage("Bandage applied");
        }

        private LimbState RecoverLimb(LimbState state, float recoveryFactor)
        {
            // Partial recovery: Critical -> Injured (75-80% functional), Injured -> Healthy.
            // We represent "75%" as moving one step better from critical; injured becomes healthy.
            if (state == LimbState.Critical) return LimbState.Injured;
            if (state == LimbState.Injured) return LimbState.Healthy;
            return LimbState.Healthy;
        }

        public float GetMoveSpeedMultiplier()
        {
            float m = 1f;
            if (HasLeg(LimbState.Injured)) m *= 0.82f;
            if (HasLeg(LimbState.Critical)) m *= 0.55f;
            if (isBandaging) m *= bandageMoveSpeedMultiplier;
            return m;
        }

        public bool CanSprint() => !isBandaging && leftLeg != LimbState.Critical && rightLeg != LimbState.Critical;
        public bool CanJump() => !isBandaging && leftLeg != LimbState.Critical && rightLeg != LimbState.Critical;

        public float GetAimSpreadMultiplier()
        {
            float m = 1f;
            if (HasArm(LimbState.Injured)) m *= 1.35f;
            if (HasArm(LimbState.Critical)) m *= 1.9f;
            return m;
        }

        public float GetReloadTimeMultiplier()
        {
            float m = 1f;
            if (HasArm(LimbState.Injured)) m *= 1.2f;
            if (HasArm(LimbState.Critical)) m *= 1.5f;
            return m;
        }

        private bool HasLeg(LimbState state) => leftLeg == state || rightLeg == state;
        private bool HasArm(LimbState state) => leftArm == state || rightArm == state;

        private void Die()
        {
            if (IsDead && currentHealth < 0f) currentHealth = 0f;
            isBandaging = false;
            isBleeding = false;
            Died?.Invoke();
            if (isPlayer) GameEvents.RaisePlayerDied();
        }
    }
}
