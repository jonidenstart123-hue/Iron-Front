using UnityEngine;
using IronFront.Core;

namespace IronFront.GameModes
{
    public class SpawnPoint : MonoBehaviour
    {
        public TeamId team = TeamId.None;
        public bool isBombSiteA;
        public bool isBombSiteB;
        public bool occupied;
        public float occupiedRadius = 1.5f;

        public bool IsFree()
        {
            var cols = Physics.OverlapSphere(transform.position, occupiedRadius);
            foreach (var c in cols)
            {
                if (c.GetComponentInParent<Player.PlayerController>() != null) return false;
            }
            return true;
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = team == TeamId.CT ? Color.cyan : team == TeamId.T ? Color.red : Color.yellow;
            Gizmos.DrawWireSphere(transform.position, 0.4f);
            Gizmos.DrawLine(transform.position, transform.position + transform.forward * 1.2f);
        }
    }
}
