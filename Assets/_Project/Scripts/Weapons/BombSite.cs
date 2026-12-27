using UnityEngine;
using IronFront.Core;
using IronFront.Player;

namespace IronFront.Weapons
{
    public class BombSite : MonoBehaviour
    {
        public string siteName = "A";
        public bool isPlanted;
        public float plantTime = 3.5f;
        public float defuseTime = 5f;
        public float bombTimer = 40f;
        public float progress;
        public bool bombExploded;

        private void OnDrawGizmos()
        {
            Gizmos.color = Color.yellow;
            Gizmos.DrawWireCube(transform.position, transform.localScale);
        }
    }
}
