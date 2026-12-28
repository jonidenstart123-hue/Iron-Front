using UnityEngine;
using IronFront.Health;
using IronFront.Core;

namespace IronFront.Player
{
    public class PlayerInteraction : MonoBehaviour
    {
        public Camera playerCamera;
        public float interactDistance = 2.5f;
        public LayerMask interactMask = ~0;
        public HealthComponent health;

        private PlayerInputMobile _input;

        private void Awake()
        {
            if (playerCamera == null) playerCamera = GetComponentInChildren<Camera>();
            if (health == null) health = GetComponent<HealthComponent>();
        }

        private void Update()
        {
            _input = PlayerInputMobile.Instance;
            if (_input == null || health == null || health.IsDead || _input.blocked) return;

            if (_input.ConsumeBandage())
            {
                if (health.isBandaging) health.CancelBandage();
                else health.StartBandage();
            }

            if (_input.ConsumeInteract())
            {
                TryInteract();
            }
        }

        private void TryInteract()
        {
            if (playerCamera == null) return;
            var ray = new Ray(playerCamera.transform.position, playerCamera.transform.forward);
            if (Physics.Raycast(ray, out var hit, interactDistance, interactMask, QueryTriggerInteraction.Collide))
            {
                var interactable = hit.collider.GetComponentInParent<IInteractable>();
                interactable?.Interact(gameObject);
            }
        }
    }

    public interface IInteractable
    {
        void Interact(GameObject interactor);
        string Prompt { get; }
    }
}
