using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace IronFront.UI
{
    /// <summary>
    /// Runtime UI factory helpers (legacy UnityEngine.UI). Everything is generated in code so the
    /// menu and HUD do not depend on TMP fonts or hand-bound Inspector references.
    /// </summary>
    public static class UiKit
    {
        public static readonly Color Gold = new Color(0.96f, 0.76f, 0.33f, 1f);
        public static readonly Color GoldBright = new Color(1.0f, 0.84f, 0.46f, 1f);
        public static readonly Color Dark = new Color(0.05f, 0.056f, 0.068f, 1f);
        public static readonly Color Panel = new Color(0.07f, 0.08f, 0.098f, 0.95f);
        public static readonly Color PanelSoft = new Color(0.08f, 0.09f, 0.11f, 0.74f);
        public static readonly Color TextMain = new Color(0.93f, 0.945f, 0.97f, 1f);
        public static readonly Color TextDim = new Color(0.62f, 0.66f, 0.72f, 1f);
        public static readonly Color Green = new Color(0.36f, 0.86f, 0.48f, 1f);
        public static readonly Color Red = new Color(0.92f, 0.33f, 0.30f, 1f);
        public static readonly Color Blue = new Color(0.35f, 0.66f, 0.95f, 1f);

        private static Font _font;
        private static readonly Dictionary<string, Sprite> Sprites = new Dictionary<string, Sprite>();

        public static Font GetFont()
        {
            if (_font == null)
            {
                _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                if (_font == null) _font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            }
            return _font;
        }

        // ------------------------------------------------------------------ sprites
        private static Sprite MakeSprite(int w, int h, Func<float, float, Color> fn, Vector4 border)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.wrapMode = TextureWrapMode.Clamp;
            tex.filterMode = FilterMode.Bilinear;
            tex.hideFlags = HideFlags.HideAndDontSave;
            var px = new Color[w * h];
            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                    px[y * w + x] = fn(x + 0.5f, y + 0.5f);
            }
            tex.SetPixels(px);
            tex.Apply(false, true);
            var sp = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, border);
            sp.hideFlags = HideFlags.HideAndDontSave;
            return sp;
        }

        private static Sprite Cached(string key, Func<Sprite> factory)
        {
            if (Sprites.TryGetValue(key, out var sp) && sp != null) return sp;
            sp = factory();
            Sprites[key] = sp;
            return sp;
        }

        public static Sprite White => Cached("white", () =>
            MakeSprite(4, 4, (x, y) => Color.white, Vector4.zero));

        public static Sprite GradH => Cached("gradH", () =>
            MakeSprite(64, 4, (x, y) => new Color(1f, 1f, 1f, Mathf.SmoothStep(0f, 1f, (x - 0.5f) / 63f)), Vector4.zero));

        public static Sprite GradV => Cached("gradV", () =>
            MakeSprite(4, 64, (x, y) => new Color(1f, 1f, 1f, Mathf.SmoothStep(0f, 1f, (y - 0.5f) / 63f)), Vector4.zero));

        public static Sprite Round(int radius = 10)
        {
            int r = Mathf.Clamp(radius, 2, 40);
            return Cached("round_" + r, () =>
            {
                int size = r * 3 + 6;
                float half = size * 0.5f;
                return MakeSprite(size, size, (x, y) =>
                {
                    float dx = Mathf.Abs(x - half) - (half - r);
                    float dy = Mathf.Abs(y - half) - (half - r);
                    float ox = Mathf.Max(dx, 0f);
                    float oy = Mathf.Max(dy, 0f);
                    float dist = Mathf.Sqrt(ox * ox + oy * oy) + Mathf.Min(Mathf.Max(dx, dy), 0f) - r;
                    return new Color(1f, 1f, 1f, Mathf.Clamp01(0.5f - dist));
                }, new Vector4(r + 2f, r + 2f, r + 2f, r + 2f));
            });
        }

        public static Sprite Circle => Cached("circle", () =>
            MakeSprite(64, 64, (x, y) =>
            {
                float d = Vector2.Distance(new Vector2(x, y), new Vector2(32f, 32f)) - 30.5f;
                return new Color(1f, 1f, 1f, Mathf.Clamp01(0.5f - d));
            }, Vector4.zero));

        public static Sprite Ring => Cached("ring", () =>
            MakeSprite(64, 64, (x, y) =>
            {
                float d = Vector2.Distance(new Vector2(x, y), new Vector2(32f, 32f));
                float a = Mathf.Clamp01(2.6f - Mathf.Abs(d - 28.5f));
                return new Color(1f, 1f, 1f, a);
            }, Vector4.zero));

        public static Sprite SoftCircle => Cached("softcircle", () =>
            MakeSprite(64, 64, (x, y) =>
            {
                float d = Vector2.Distance(new Vector2(x, y), new Vector2(32f, 32f)) / 32f;
                float a = Mathf.Clamp01(1f - d);
                return new Color(1f, 1f, 1f, a * a);
            }, Vector4.zero));

        public static Sprite SoftRing => Cached("softring", () =>
            MakeSprite(96, 96, (x, y) =>
            {
                float d = Vector2.Distance(new Vector2(x, y), new Vector2(48f, 48f)) / 48f;
                float a = Mathf.Clamp01(1f - Mathf.Abs(d - 0.82f) / 0.18f);
                return new Color(1f, 1f, 1f, a * a);
            }, Vector4.zero));

        /// <summary>Radial red-damage vignette: transparent centre, opaque edges.</summary>
        public static Sprite Vignette => Cached("vignette", () =>
            MakeSprite(128, 72, (x, y) =>
            {
                float u = (x - 64f) / 64f, v = (y - 36f) / 36f;
                float d = Mathf.Sqrt(u * u + v * v);
                float a = Mathf.SmoothStep(0.55f, 1.45f, d * 1.02f);
                return new Color(1f, 1f, 1f, a);
            }, Vector4.zero));

        /// <summary>Adds a soft drop shadow to legacy UI text (readability over the 3D scene).</summary>
        public static Text WithShadow(Text t, float distance = 1.6f, float alpha = 0.72f)
        {
            if (t != null)
            {
                var sh = t.gameObject.AddComponent<Shadow>();
                sh.effectColor = new Color(0f, 0f, 0f, alpha);
                sh.effectDistance = new Vector2(distance, -distance);
            }
            return t;
        }

        /// <summary>Adds an outline to legacy UI text.</summary>
        public static Text WithOutline(Text t, float alpha = 0.65f)
        {
            if (t != null)
            {
                var ol = t.gameObject.AddComponent<Outline>();
                ol.effectColor = new Color(0f, 0f, 0f, alpha);
                ol.effectDistance = new Vector2(1.4f, -1.4f);
            }
            return t;
        }

        // ------------------------------------------------------------------ basic elements
        public static RectTransform AddRect(Transform parent, string name)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            rt.localScale = Vector3.one;
            return rt;
        }

        public static Image AddImage(Transform parent, string name, Sprite sprite, Color color, bool raycast = false, bool sliced = false)
        {
            var rt = AddRect(parent, name);
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = sprite;
            img.color = color;
            img.raycastTarget = raycast;
            if (sliced && sprite != null && sprite.border.sqrMagnitude > 0.01f) img.type = Image.Type.Sliced;
            return img;
        }

        public static Image AddPanel(Transform parent, string name, Color color, int radius = 12, bool raycast = false)
        {
            return AddImage(parent, name, Round(radius), color, raycast, true);
        }

        public static RawImage AddRaw(Transform parent, string name, Texture texture, bool raycast = false)
        {
            var rt = AddRect(parent, name);
            var raw = rt.gameObject.AddComponent<RawImage>();
            raw.texture = texture;
            raw.color = Color.white;
            raw.raycastTarget = raycast;
            return raw;
        }

        public static Text AddText(Transform parent, string name, string content, int size, Color color, TextAnchor anchor, FontStyle style = FontStyle.Normal, bool wrap = false)
        {
            var rt = AddRect(parent, name);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = GetFont();
            t.text = content;
            t.fontSize = size;
            t.fontStyle = style;
            t.color = color;
            t.alignment = anchor;
            t.raycastTarget = false;
            t.supportRichText = true;
            t.horizontalOverflow = wrap ? HorizontalWrapMode.Wrap : HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }

        public static Button AddButton(Transform parent, string name, string label, int fontSize, Action onClick)
        {
            var rt = AddRect(parent, name);
            var bg = rt.gameObject.AddComponent<Image>();
            bg.sprite = Round(10);
            bg.type = Image.Type.Sliced;
            bg.color = new Color(1f, 1f, 1f, 0.10f);
            bg.raycastTarget = true;
            var btn = rt.gameObject.AddComponent<Button>();
            btn.targetGraphic = bg;
            btn.transition = Selectable.Transition.None;
            var nav = btn.navigation;
            nav.mode = Navigation.Mode.None;
            btn.navigation = nav;
            if (onClick != null) btn.onClick.AddListener(() => onClick());
            var txt = AddText(rt, "Label", label, fontSize, TextMain, TextAnchor.MiddleCenter, FontStyle.Bold);
            Stretch(txt.rectTransform, 6f, 2f, 6f, 2f);
            var fx = rt.gameObject.AddComponent<UiButtonFx>();
            fx.bg = bg;
            fx.label = txt;
            fx.normalColor = new Color(1f, 1f, 1f, 0.10f);
            fx.hoverColor = new Color(1f, 1f, 1f, 0.20f);
            fx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.55f);
            fx.selectedColor = Gold;
            fx.textNormal = new Color(0.90f, 0.92f, 0.95f, 1f);
            fx.textHover = Color.white;
            fx.textSelected = new Color(0.07f, 0.075f, 0.09f, 1f);
            return btn;
        }

        public static void StyleButton(Button btn, Color normal, Color hover, Color pressed, Color selected, Color textNormal, Color textHover, Color textSelected, float hoverScale = 1.035f)
        {
            if (btn == null) return;
            var fx = btn.GetComponent<UiButtonFx>();
            if (fx != null)
            {
                fx.normalColor = normal;
                fx.hoverColor = hover;
                fx.pressedColor = pressed;
                fx.selectedColor = selected;
                fx.textNormal = textNormal;
                fx.textHover = textHover;
                fx.textSelected = textSelected;
                fx.hoverScale = hoverScale;
            }
        }

        // ------------------------------------------------------------------ layout helpers
        public static RectTransform Place(RectTransform rt, float ax, float ay, float px, float py, float x, float y, float w, float h)
        {
            rt.anchorMin = new Vector2(ax, ay);
            rt.anchorMax = new Vector2(ax, ay);
            rt.pivot = new Vector2(px, py);
            rt.anchoredPosition = new Vector2(x, y);
            rt.sizeDelta = new Vector2(w, h);
            return rt;
        }

        /// <summary>Top-left anchored: x from left, y from top.</summary>
        public static RectTransform TL(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 0f, 1f, 0f, 1f, x, -y, w, h);
        /// <summary>Top-center anchored: x offset from center, y from top.</summary>
        public static RectTransform TC(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 0.5f, 1f, 0.5f, 1f, x, -y, w, h);
        /// <summary>Top-right anchored: x negative from right, y from top.</summary>
        public static RectTransform TR(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 1f, 1f, 1f, 1f, x, -y, w, h);
        public static RectTransform Center(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 0.5f, 0.5f, 0.5f, 0.5f, x, y, w, h);
        /// <summary>Bottom-left anchored: x from left, y from bottom.</summary>
        public static RectTransform BL(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 0f, 0f, 0f, 0f, x, y, w, h);
        public static RectTransform BC(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 0.5f, 0f, 0.5f, 0f, x, y, w, h);
        public static RectTransform BR(RectTransform rt, float x, float y, float w, float h)
            => Place(rt, 1f, 0f, 1f, 0f, x, y, w, h);

        public static RectTransform Stretch(RectTransform rt, float l = 0f, float b = 0f, float r = 0f, float t = 0f)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.offsetMin = new Vector2(l, b);
            rt.offsetMax = new Vector2(-r, -t);
            return rt;
        }

        public static RectTransform StretchTop(RectTransform rt, float height)
        {
            rt.anchorMin = new Vector2(0f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(0.5f, 1f);
            rt.anchoredPosition = Vector2.zero;
            rt.sizeDelta = new Vector2(0f, height);
            return rt;
        }

        public static void FitUV(RawImage raw, float aspect)
        {
            if (raw == null || raw.texture == null || aspect <= 0.001f) return;
            float ta = (float)raw.texture.width / Mathf.Max(1, raw.texture.height);
            if (ta > aspect)
            {
                float w = aspect / ta;
                raw.uvRect = new Rect(0.5f - w * 0.5f, 0f, w, 1f);
            }
            else
            {
                float h = ta / aspect;
                raw.uvRect = new Rect(0f, 0.5f - h * 0.5f, 1f, h);
            }
        }

        public static Texture2D LoadTexture(string resourcePath)
        {
            if (string.IsNullOrEmpty(resourcePath)) return null;
            return Resources.Load<Texture2D>(resourcePath);
        }
    }

    /// <summary>Hover/press/selected animation for UGUI buttons and cards.</summary>
    public class UiButtonFx : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        public Graphic bg;
        public Text label;
        public Color normalColor = new Color(1f, 1f, 1f, 0.10f);
        public Color hoverColor = new Color(1f, 1f, 1f, 0.20f);
        public Color pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.55f);
        public Color selectedColor = new Color(0.96f, 0.76f, 0.33f, 1f);
        public Color textNormal = new Color(0.90f, 0.92f, 0.95f, 1f);
        public Color textHover = Color.white;
        public Color textSelected = new Color(0.07f, 0.075f, 0.09f, 1f);
        public float hoverScale = 1.035f;
        public float speed = 16f;
        public bool selected;
        public bool interactable = true;

        private bool _hovered;
        private bool _pressed;

        public void SetSelected(bool value) { selected = value; }
        public void SetInteractable(bool value) { interactable = value; }

        public void OnPointerEnter(PointerEventData eventData) { _hovered = true; }
        public void OnPointerExit(PointerEventData eventData) { _hovered = false; _pressed = false; }
        public void OnPointerDown(PointerEventData eventData) { if (interactable) _pressed = true; }
        public void OnPointerUp(PointerEventData eventData) { _pressed = false; }

        private void OnDisable()
        {
            _hovered = false;
            _pressed = false;
            transform.localScale = Vector3.one;
            Apply(1f);
        }

        private void Update()
        {
            float t = 1f - Mathf.Exp(-Mathf.Max(1f, speed) * Time.unscaledDeltaTime);
            Apply(t);
            float targetScale = (interactable && (_hovered || _pressed)) ? hoverScale : 1f;
            float s = Mathf.Lerp(transform.localScale.x, targetScale, t);
            transform.localScale = new Vector3(s, s, 1f);
        }

        private void Apply(float t)
        {
            if (bg != null)
            {
                Color target = !interactable
                    ? new Color(normalColor.r, normalColor.g, normalColor.b, normalColor.a * 0.45f)
                    : selected ? selectedColor : _pressed ? pressedColor : _hovered ? hoverColor : normalColor;
                bg.color = Color.Lerp(bg.color, target, t);
            }
            if (label != null)
            {
                Color target = !interactable
                    ? new Color(textNormal.r, textNormal.g, textNormal.b, textNormal.a * 0.4f)
                    : selected ? textSelected : (_hovered || _pressed) ? textHover : textNormal;
                label.color = Color.Lerp(label.color, target, t);
            }
        }
    }

    /// <summary>Keeps a RectTransform inside Screen.safeArea (notches / rounded corners).</summary>
    public class UiSafeArea : MonoBehaviour
    {
        private RectTransform _rt;
        private Rect _last = new Rect(-1, -1, -1, -1);

        private void Awake()
        {
            _rt = transform as RectTransform;
            Apply();
        }

        private void Update()
        {
            Apply();
        }

        private void Apply()
        {
            if (_rt == null || Screen.width <= 0 || Screen.height <= 0) return;
            Rect sa = Screen.safeArea;
            if (sa == _last) return;
            _last = sa;
            _rt.anchorMin = new Vector2(sa.xMin / Screen.width, sa.yMin / Screen.height);
            _rt.anchorMax = new Vector2(sa.xMax / Screen.width, sa.yMax / Screen.height);
            _rt.offsetMin = Vector2.zero;
            _rt.offsetMax = Vector2.zero;
        }
    }

    /// <summary>Loops an agent showcase animation state after the Animator has initialized.</summary>
    public class MenuAgentShowcase : MonoBehaviour
    {
        public string stateName = "Aim";
        public float delay = 0.12f;
        private bool _started;

        private System.Collections.IEnumerator Start()
        {
            yield return new WaitForSecondsRealtime(delay);
            var animator = GetComponentInChildren<Animator>();
            if (animator != null && animator.runtimeAnimatorController != null)
            {
                int hash = Animator.StringToHash(stateName);
                if (animator.HasState(0, hash)) animator.Play(hash, 0, UnityEngine.Random.value);
            }
            _started = true;
        }

        public bool Started => _started;
    }

    /// <summary>Unscaled fade + slide-in for panels (tab switching, overlays).</summary>
    public class UiPanelAnimator : MonoBehaviour
    {
        public CanvasGroup group;
        public RectTransform body;
        public float duration = 0.18f;
        public float slide = 26f;
        private float _t = 1f;
        private Vector2 _targetPos;

        private void OnEnable()
        {
            if (group == null) group = GetComponent<CanvasGroup>();
            if (group == null) group = gameObject.AddComponent<CanvasGroup>();
            if (body == null) body = transform as RectTransform;
            if (body != null) _targetPos = body.anchoredPosition;
            _t = 0f;
            Apply(0f);
        }

        private void Update()
        {
            if (_t >= 1f) return;
            _t = Mathf.Min(1f, _t + Time.unscaledDeltaTime / Mathf.Max(0.02f, duration));
            Apply(Mathf.SmoothStep(0f, 1f, _t));
        }

        private void Apply(float k)
        {
            if (group != null) group.alpha = k;
            if (body != null) body.anchoredPosition = _targetPos + new Vector2(0f, -(1f - k) * slide);
        }
    }
}
