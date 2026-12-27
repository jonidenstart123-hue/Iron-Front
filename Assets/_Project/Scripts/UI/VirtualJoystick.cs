using UnityEngine;
using UnityEngine.EventSystems;
using IronFront.Player;

namespace IronFront.UI
{
    public class VirtualJoystick : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        public RectTransform background;
        public RectTransform handle;
        public float handleRange = 80f;
        public PlayerInputMobile input;

        private Vector2 _startPos;

        private void Start()
        {
            if (input == null) input = PlayerInputMobile.Instance;
            if (background == null) background = transform as RectTransform;
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            _startPos = eventData.position;
            OnDrag(eventData);
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (background == null) return;
            Vector2 delta = eventData.position - _startPos;
            delta = Vector2.ClampMagnitude(delta, handleRange);
            if (handle != null) handle.anchoredPosition = delta;
            if (input == null) input = PlayerInputMobile.Instance;
            if (input != null) input.SetMove(delta / handleRange);
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            if (handle != null) handle.anchoredPosition = Vector2.zero;
            if (input == null) input = PlayerInputMobile.Instance;
            if (input != null) input.SetMove(Vector2.zero);
        }
    }
}
