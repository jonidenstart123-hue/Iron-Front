using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using IronFront.Player;

namespace IronFront.UI
{
    /// <summary>On-screen movement stick. Tracks a single pointer id and writes into PlayerInputMobile.SetMove.</summary>
    public class VirtualJoystick : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        public RectTransform background;
        public RectTransform handle;
        public float handleRange = 64f;
        public PlayerInputMobile input;
        public Image bgImage;
        public Image handleImage;

        private int _pointerId = -999;
        private Color _bgColor = Color.white;
        private Color _handleColor = Color.white;
        private bool _colorsCached;

        private void Start()
        {
            if (input == null) input = PlayerInputMobile.Instance;
            if (background == null) background = transform as RectTransform;
            CacheColors();
        }

        private void CacheColors()
        {
            if (_colorsCached) return;
            if (bgImage != null) _bgColor = bgImage.color;
            if (handleImage != null) _handleColor = handleImage.color;
            _colorsCached = true;
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            if (_pointerId != -999) return;
            _pointerId = eventData.pointerId;
            CacheColors();
            if (bgImage != null) bgImage.color = new Color(Mathf.Min(1f, _bgColor.r + 0.12f), Mathf.Min(1f, _bgColor.g + 0.12f), Mathf.Min(1f, _bgColor.b + 0.12f), Mathf.Min(1f, _bgColor.a + 0.12f));
            UpdateDrag(eventData);
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (eventData.pointerId != _pointerId) return;
            UpdateDrag(eventData);
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            if (eventData.pointerId != _pointerId) return;
            ResetStick();
        }

        private void OnDisable() => ResetStick();

        private void ResetStick()
        {
            _pointerId = -999;
            if (handle != null) handle.anchoredPosition = Vector2.zero;
            if (bgImage != null && _colorsCached) bgImage.color = _bgColor;
            if (input == null) input = PlayerInputMobile.Instance;
            if (input != null) input.ReleaseMove();
        }

        private void UpdateDrag(PointerEventData eventData)
        {
            if (background == null) return;
            RectTransformUtility.ScreenPointToLocalPointInRectangle(background, eventData.position, eventData.pressEventCamera, out Vector2 local);
            // The background pivot is centred so local coordinates are already relative to the stick centre.
            Vector2 delta = Vector2.ClampMagnitude(local - background.rect.center, handleRange);
            if (handle != null) handle.anchoredPosition = delta;
            if (input == null) input = PlayerInputMobile.Instance;
            if (input != null) input.SetMove(delta / Mathf.Max(1f, handleRange));
        }
    }
}
