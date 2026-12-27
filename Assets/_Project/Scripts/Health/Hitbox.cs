using UnityEngine;
using IronFront.Core;

namespace IronFront.Health
{
    /// <summary>Attach to child colliders on agent bones. Routes damage to HealthComponent.</summary>
    [RequireComponent(typeof(Collider))]
    public class Hitbox : MonoBehaviour
    {
        public HitZone zone = HitZone.Torso;
        public HealthComponent owner;

        private void Reset()
        {
            owner = GetComponentInParent<HealthComponent>();
        }

        public void ApplyDamage(DamageInfo info)
        {
            if (owner == null) owner = GetComponentInParent<HealthComponent>();
            if (owner == null) return;
            info.zone = zone;
            owner.TakeDamage(info);
        }
    }
}
