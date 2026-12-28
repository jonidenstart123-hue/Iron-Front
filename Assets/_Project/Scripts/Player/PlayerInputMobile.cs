using UnityEngine;

namespace IronFront.Player
{
    /// <summary>
    /// Input state shared by the on-screen touch controls (written from UI pointer events) and
    /// PlayerController / WeaponController / PlayerInteraction / GrenadeController (consumed in Update).
    /// One-shot flags are consumed explicitly instead of cleared in LateUpdate, so touches that are
    /// processed after a gameplay Update (EventSystem order) are never dropped.
    /// Editor/standalone builds additionally read mouse + keyboard for desktop testing.
    /// </summary>
    public class PlayerInputMobile : MonoBehaviour
    {
        public static PlayerInputMobile Instance { get; private set; }

        [Header("State (read by gameplay scripts)")]
        public Vector2 move;
        public Vector2 look;
        public bool fireHeld;
        public bool firePressed;
        public bool adsHeld;
        public bool reloadPressed;
        public bool jumpPressed;
        public bool crouchPressed;
        public bool sprintHeld;
        public bool interactPressed;
        public bool bandagePressed;
        public bool weapon1Pressed;
        public bool weapon2Pressed;
        public bool weapon3Pressed;
        public bool grenadePressed;

        [Header("Settings")]
        public float lookSensitivity = 1.0f;
        public float adsSensitivityMultiplier = 0.7f;
        public bool invertY;

        /// <summary>True while a modal/pause overlay owns the screen: gameplay and editor keys are ignored.</summary>
        public bool blocked;

        private bool _uiMoveActive;

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        private void Update()
        {
#if UNITY_EDITOR || UNITY_STANDALONE
            if (!blocked) ReadEditorInput();
#endif
        }

        private void ReadEditorInput()
        {
            Vector2 m = new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
            if (m.sqrMagnitude > 0.01f) move = Vector2.ClampMagnitude(m, 1f);
            else if (!_uiMoveActive) move = Vector2.zero;

            look += new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) * (lookSensitivity * 2f);
            if (Input.GetMouseButtonDown(0)) { firePressed = true; fireHeld = true; }
            if (Input.GetMouseButtonUp(0)) fireHeld = false;
            adsHeld = Input.GetMouseButton(1);
            if (Input.GetKeyDown(KeyCode.R)) reloadPressed = true;
            if (Input.GetKeyDown(KeyCode.Space)) jumpPressed = true;
            if (Input.GetKeyDown(KeyCode.C)) crouchPressed = true;
            sprintHeld = Input.GetKey(KeyCode.LeftShift);
            if (Input.GetKeyDown(KeyCode.F)) interactPressed = true;
            if (Input.GetKeyDown(KeyCode.V)) bandagePressed = true;
            if (Input.GetKeyDown(KeyCode.Alpha1)) weapon1Pressed = true;
            if (Input.GetKeyDown(KeyCode.Alpha2)) weapon2Pressed = true;
            if (Input.GetKeyDown(KeyCode.Alpha3)) weapon3Pressed = true;
            if (Input.GetKeyDown(KeyCode.G)) grenadePressed = true;
        }

        // ------------------------------------------------------------------ UI hooks
        public void SetMove(Vector2 v)
        {
            _uiMoveActive = v.sqrMagnitude > 0.0004f;
            move = Vector2.ClampMagnitude(v, 1f);
        }

        public void ReleaseMove()
        {
            _uiMoveActive = false;
            move = Vector2.zero;
        }

        public void AddLook(Vector2 delta) => look += delta;

        public Vector2 ConsumeLook()
        {
            Vector2 l = look;
            look = Vector2.zero;
            return l;
        }

        public void SetFireHeld(bool v)
        {
            if (v && !fireHeld) firePressed = true;
            fireHeld = v;
        }

        public void SetAdsHeld(bool v) => adsHeld = v;
        public void SetSprintHeld(bool v) => sprintHeld = v;
        public void PressReload() => reloadPressed = true;
        public void PressJump() => jumpPressed = true;
        public void PressCrouch() => crouchPressed = true;
        public void PressInteract() => interactPressed = true;
        public void PressBandage() => bandagePressed = true;
        public void PressWeapon1() => weapon1Pressed = true;
        public void PressWeapon2() => weapon2Pressed = true;
        public void PressWeapon3() => weapon3Pressed = true;
        public void PressGrenade() => grenadePressed = true;

        // ------------------------------------------------------------------ consumable one-shot flags
        public bool ConsumeFirePressed() { bool v = firePressed; firePressed = false; return v; }
        public bool ConsumeReload() { bool v = reloadPressed; reloadPressed = false; return v; }
        public bool ConsumeJump() { bool v = jumpPressed; jumpPressed = false; return v; }
        public bool ConsumeCrouch() { bool v = crouchPressed; crouchPressed = false; return v; }
        public bool ConsumeInteract() { bool v = interactPressed; interactPressed = false; return v; }
        public bool ConsumeBandage() { bool v = bandagePressed; bandagePressed = false; return v; }
        public bool ConsumeWeapon1() { bool v = weapon1Pressed; weapon1Pressed = false; return v; }
        public bool ConsumeWeapon2() { bool v = weapon2Pressed; weapon2Pressed = false; return v; }
        public bool ConsumeWeapon3() { bool v = weapon3Pressed; weapon3Pressed = false; return v; }
        public bool ConsumeGrenade() { bool v = grenadePressed; grenadePressed = false; return v; }

        /// <summary>Drops all queued input (used when pausing, resuming or toggling overlays).</summary>
        public void ClearAll()
        {
            _uiMoveActive = false;
            move = Vector2.zero;
            look = Vector2.zero;
            fireHeld = false;
            firePressed = false;
            adsHeld = false;
            reloadPressed = false;
            jumpPressed = false;
            crouchPressed = false;
            sprintHeld = false;
            interactPressed = false;
            bandagePressed = false;
            weapon1Pressed = false;
            weapon2Pressed = false;
            weapon3Pressed = false;
            grenadePressed = false;
        }
    }
}
