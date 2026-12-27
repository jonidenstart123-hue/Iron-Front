using UnityEngine;
using IronFront.Core;

namespace IronFront.Health
{
    public struct DamageInfo
    {
        public float baseDamage;
        public HitZone zone;
        public float armorPenetration;
        public Vector3 point;
        public Vector3 direction;
        public GameObject instigator;
        public string weaponId;
    }
}
