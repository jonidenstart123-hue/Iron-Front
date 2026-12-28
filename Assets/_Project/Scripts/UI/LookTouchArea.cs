using UnityEngine;
using UnityEngine.EventSystems;
using IronFront.Player;

namespace IronFront.UI
{
    /// <summary>
    /// Transparent drag surface behind the touch buttons: converts finger movement into
    /// PlayerInputMobile.AddLook (yaw/pitch). Only the pointer that started the drag is tracked,
    /// so it works simultaneously with the movement joystick and fire button.
    /// </summary>
    public class LookTouchArea : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        public float sensitivity = 0.12f;
        public PlayerInputMobile input;
        private int _pointerId = -999;
        private Vector2 _lastPos;

        public void OnPointerDown(PointerEventData eventData)
        {
            if (_pointerId != -999) return;
            _pointerId = eventData.pointerId;
            _lastPos = eventData.position;
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (eventData.pointerId != _pointerId) return;
            if (input == null) input = PlayerInputMobile.Instance;
            Vector2 delta = eventData.position - _lastPos;
            _lastPos = eventData.position;
            if (input != null) input.AddLook(delta * sensitivity);
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            if (eventData.pointerId != _pointerId) return;
            _pointerId = -999;
        }

        private void OnDisable() { _pointerId = -999; }
    }
}
