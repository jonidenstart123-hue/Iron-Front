using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using IronFront.Player;

namespace IronFront.UI
{
    /// <summary>
    /// Touch action button. Hold actions (Fire/Aim/Sprint) send press/release to PlayerInputMobile;
    /// tap actions (Jump/Crouch/Reload/...) send one-shot presses. Supports toggle mode (Sprint).
    /// </summary>
    public class MobileButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
    {
        public enum ActionType { Fire, Aim, Sprint, Jump, Crouch, Reload, Interact, Bandage, Weapon1, Weapon2, Weapon3, Grenade }
        public ActionType action;
        public PlayerInputMobile input;
        public bool toggle;
        public bool isActive;

        [Header("Visuals (optional)")]
        public Image bg;
        public Image ring;
        public Text label;
        public Color idleColor = new Color(0.07f, 0.085f, 0.11f, 0.62f);
        public Color pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.85f);
        public Color activeColor = new Color(0.96f, 0.76f, 0.33f, 0.70f);
        public Color labelIdle = new Color(0.95f, 0.96f, 0.98f, 0.92f);
        public Color labelActive = new Color(0.06f, 0.07f, 0.09f, 1f);

        private bool _pressed;

        private void Start()
        {
            if (input == null) input = PlayerInputMobile.Instance;
            ApplyVisual();
        }

        private void OnDisable()
        {
            _pressed = false;
            if (toggle)
            {
                if (isActive)
                {
                    isActive = false;
                    if (input == null) input = PlayerInputMobile.Instance;
                    if (action == ActionType.Sprint && input != null) input.SetSprintHeld(false);
                }
            }
            else
            {
                ReleaseHold();
            }
            ApplyVisual();
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            if (!isActiveAndEnabled) return;
            if (input == null) input = PlayerInputMobile.Instance;
            _pressed = true;
            if (toggle)
            {
                isActive = !isActive;
                if (input != null)
                {
                    if (action == ActionType.Sprint) input.SetSprintHeld(isActive);
                    else if (action == ActionType.Fire) input.SetFireHeld(isActive);
                    else if (action == ActionType.Aim) input.SetAdsHeld(isActive);
                }
            }
            else if (input != null)
            {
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
            ApplyVisual();
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            _pressed = false;
            if (!toggle) ReleaseHold();
            ApplyVisual();
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            // keep hold actions pressed while the finger is down (finger drift is common on phones)
        }

        private void ReleaseHold()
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

        private void ApplyVisual()
        {
            bool lit = toggle ? isActive : _pressed;
            if (bg != null)
            {
                Color target = lit ? (toggle ? activeColor : pressedColor) : idleColor;
                bg.color = Color.Lerp(bg.color, target, 0.65f);
            }
            if (ring != null)
            {
                Color rc = ring.color;
                rc.a = lit ? 1f : 0.45f;
                ring.color = rc;
            }
            if (label != null)
            {
                Color target = lit ? labelActive : labelIdle;
                label.color = Color.Lerp(label.color, target, 0.65f);
            }
        }
    }
}
