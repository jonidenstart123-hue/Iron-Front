using UnityEngine;
using UnityEngine.EventSystems;
using IronFront.Player;

namespace IronFront.UI
{
    /// <summary>Simple hold/release button for mobile UI.</summary>
    public class MobileButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler
    {
        public enum ActionType { Fire, Aim, Sprint, Jump, Crouch, Reload, Interact, Bandage, Weapon1, Weapon2, Weapon3, Grenade }
        public ActionType action;
        public PlayerInputMobile input;

        private void Start() { if (input == null) input = PlayerInputMobile.Instance; }

        public void OnPointerDown(PointerEventData eventData)
        {
            if (input == null) input = PlayerInputMobile.Instance;
            if (input == null) return;
            switch (action)
            {
                case ActionType.Fire: input.SetFireHeld(true); break;
                case ActionType.Aim: input.SetAdsHeld(true); break;
                case ActionType.Sprint: input.SetSprintHeld(true); break;
                case ActionType.Jump: input.PressJump(); break;
                case ActionType.Crouch: input.PressCrouch(); break;
                case ActionType.Reload: input.PressReload(); break;
                case ActionType.Interact: input.PressInteract(); break;
                case ActionType.Bandage: input.PressBandage(); break;
                case ActionType.Weapon1: input.PressWeapon1(); break;
                case ActionType.Weapon2: input.PressWeapon2(); break;
                case ActionType.Weapon3: input.PressWeapon3(); break;
                case ActionType.Grenade: input.PressGrenade(); break;
            }
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            if (input == null) input = PlayerInputMobile.Instance;
            if (input == null) return;
            switch (action)
            {
                case ActionType.Fire: input.SetFireHeld(false); break;
                case ActionType.Aim: input.SetAdsHeld(false); break;
                case ActionType.Sprint: input.SetSprintHeld(false); break;
            }
        }
    }
}
