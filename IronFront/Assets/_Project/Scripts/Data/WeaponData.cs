using UnityEngine;
using IronFront.Core;

namespace IronFront.Data
{
    [CreateAssetMenu(menuName = "IronFront/Weapon Data", fileName = "Weapon_")]
    public class WeaponData : ScriptableObject, IConfigId
    {
        [Header("Identity")]
        public string id;
        public string displayName;
        public WeaponClass weaponClass;
        public FireMode fireMode = FireMode.Auto;

        [Header("Combat")]
        public float damage = 30f;
        public float headMultiplier = 2.0f;
        public float torsoMultiplier = 1.0f;
        public float armMultiplier = 0.75f;
        public float legMultiplier = 0.75f;
        public float armorPenetration = 0.5f; // 0-1
        public float fireRate = 600f; // rounds per minute
        public float range = 100f;

        [Header("Accuracy / Recoil")]
        public float hipSpread = 1.5f;
        public float adsSpread = 0.2f;
        public float moveSpreadMultiplier = 1.8f;
        public float recoilVertical = 1.2f;
        public float recoilHorizontal = 0.4f;
        public float recoilRecovery = 6f;
        public float adsFov = 55f;
        public float adsSpeed = 10f;

        [Header("Ammo")]
        public int magazineSize = 30;
        public int reserveAmmo = 90;
        public float reloadTime = 2.2f;
        public float emptyReloadTime = 2.6f;

        [Header("Handling")]
        public float equipTime = 0.6f;
        public float movementSpeedMultiplier = 1f;

        [Header("References (assign in Unity)")]
        public GameObject weaponPrefab;
        public GameObject viewModelPrefab;
        public AudioClip fireSfx;
        public AudioClip reloadSfx;
        public AudioClip emptySfx;
        public AudioClip equipSfx;
        public Sprite icon;

        public string Id => id;
        public string DisplayName => string.IsNullOrEmpty(displayName) ? id : displayName;
        public float SecondsBetweenShots => fireRate <= 0 ? 0.1f : 60f / fireRate;

        public float GetZoneMultiplier(HitZone zone)
        {
            return zone switch
            {
                HitZone.Head => headMultiplier,
                HitZone.Torso => torsoMultiplier,
                HitZone.LeftArm or HitZone.RightArm => armMultiplier,
                HitZone.LeftLeg or HitZone.RightLeg => legMultiplier,
                _ => 1f
            };
        }
    }
}
