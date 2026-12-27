using UnityEngine;
using IronFront.Data;

namespace IronFront.Weapons
{
    public class WeaponRuntime
    {
        public WeaponData Data { get; }
        public int AmmoInMag;
        public int ReserveAmmo;
        public bool IsReloading;
        public float ReloadTimer;
        public float NextFireTime;
        public bool IsEquipped;

        public WeaponRuntime(WeaponData data)
        {
            Data = data;
            AmmoInMag = data != null ? data.magazineSize : 0;
            ReserveAmmo = data != null ? data.reserveAmmo : 0;
        }

        public bool CanFire(float time) => !IsReloading && IsEquipped && AmmoInMag > 0 && time >= NextFireTime;
        public bool NeedsReload => !IsReloading && AmmoInMag <= 0 && ReserveAmmo > 0;
        public bool IsEmpty => AmmoInMag <= 0 && ReserveAmmo <= 0;
    }
}
