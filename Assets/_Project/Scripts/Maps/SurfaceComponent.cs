using UnityEngine;
using IronFront.Core;

namespace IronFront.Maps
{
    /// <summary>Marks a collider with the footstep/impact surface it represents.</summary>
    public class SurfaceComponent : MonoBehaviour
    {
        public SurfaceType surface = SurfaceType.Concrete;

        public static SurfaceType Resolve(Collider collider)
        {
            if (collider == null) return SurfaceType.Default;
            var s = collider.GetComponentInParent<SurfaceComponent>();
            return s != null ? s.surface : SurfaceType.Default;
        }
    }
}
