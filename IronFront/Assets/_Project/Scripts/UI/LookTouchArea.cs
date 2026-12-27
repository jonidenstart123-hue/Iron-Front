using UnityEngine;
using UnityEngine.EventSystems;
using IronFront.Player;

namespace IronFront.UI
{
    /// <summary>Right-side touch area for camera look.</summary>
    public class LookTouchArea : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        public float sensitivity = 0.12f;
        public PlayerInputMobile input;
        private int _pointerId = -999;
        private Vector2 _lastPos;

        public void OnPointerDown(PointerEventData eventData)
        {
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
    }
}
