using UnityEngine;

namespace IronFront.Presentation
{
    /// <summary>
    /// Minimal weapon attachment helper for rigged agents. The generated GLB rig
    /// exposes a right-hand bone named "Hand.R" (plus LeftHand / Head / Back
    /// sockets in the GLB extras). Runtime code can attach a weapon model with
    /// offsets tuned per weapon class. Unity-side behavior is not yet verified
    /// in-editor in the authoring sandbox.
    /// </summary>
    [DisallowMultipleComponent]
    public class WeaponSocket : MonoBehaviour
    {
        [Header("Rig binding")]
        [Tooltip("Bone transform that receives the weapon (resolved to Hand.R by the setup tool).")]
        public Transform attachBone;
        public string boneName = "Hand.R";

        [Header("Default local transform (tune per weapon class)")]
        public Vector3 localPosition = Vector3.zero;
        public Vector3 localEulerAngles = Vector3.zero;

        [SerializeField] private Transform currentWeapon;
        public Transform CurrentWeapon => currentWeapon;

        private void Awake()
        {
            if (attachBone == null) attachBone = FindBone(transform, boneName);
        }

        public void Attach(Transform weapon)
        {
            Attach(weapon, localPosition, localEulerAngles);
        }

        public void Attach(Transform weapon, Vector3 positionOffset, Vector3 eulerOffset)
        {
            if (weapon == null)
            {
                Detach();
                return;
            }
            if (attachBone == null) attachBone = FindBone(transform, boneName);
            if (attachBone == null) return;
            weapon.SetParent(attachBone, false);
            weapon.localPosition = positionOffset;
            weapon.localRotation = Quaternion.Euler(eulerOffset);
            weapon.localScale = Vector3.one;
            currentWeapon = weapon;
        }

        public void Detach()
        {
            if (currentWeapon == null) return;
            currentWeapon.SetParent(null, true);
            currentWeapon = null;
        }

        /// <summary>Depth-first search for a rig bone by its GLB node name.</summary>
        public static Transform FindBone(Transform root, string wantedName)
        {
            if (root == null || string.IsNullOrEmpty(wantedName)) return null;
            if (root.name == wantedName) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                var found = FindBone(root.GetChild(i), wantedName);
                if (found != null) return found;
            }
            return null;
        }
    }
}
