using UnityEngine;

namespace IronFront.Player
{
    /// <summary>
    /// Mobile input state. UI joystick/buttons write here; PlayerController reads.
    /// Works also with mouse/keyboard in editor for testing.
    /// </summary>
    public class PlayerInputMobile : MonoBehaviour
    {
        public static PlayerInputMobile Instance { get; private set; }

        [Header("State (read-only at runtime)")]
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

        private Vector2 _lookAccum;

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
        }

        private void Update()
        {
#if UNITY_EDITOR || UNITY_STANDALONE
            ReadEditorInput();
#endif
            // consume one-frame presses after they were set by UI/editor
        }

        private void LateUpdate()
        {
            firePressed = false;
            reloadPressed = false;
            jumpPressed = false;
            crouchPressed = false;
            interactPressed = false;
            bandagePressed = false;
            weapon1Pressed = false;
            weapon2Pressed = false;
            weapon3Pressed = false;
            grenadePressed = false;
            look = Vector2.zero;
        }

        private void ReadEditorInput()
        {
            move = new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
            look += new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) * (lookSensitivity * 2f);
            if (Input.GetMouseButton(0)) fireHeld = true;
            if (Input.GetMouseButtonDown(0)) firePressed = true;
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

        // UI hooks
        public void SetMove(Vector2 v) => move = Vector2.ClampMagnitude(v, 1f);
        public void AddLook(Vector2 delta) => look += delta;
        public void SetFireHeld(bool v) { if (v && !fireHeld) firePressed = true; fireHeld = v; }
        public void SetAdsHeld(bool v) => adsHeld = v;
        public void PressReload() => reloadPressed = true;
        public void PressJump() => jumpPressed = true;
        public void PressCrouch() => crouchPressed = true;
        public void SetSprintHeld(bool v) => sprintHeld = v;
        public void PressInteract() => interactPressed = true;
        public void PressBandage() => bandagePressed = true;
        public void PressWeapon1() => weapon1Pressed = true;
        public void PressWeapon2() => weapon2Pressed = true;
        public void PressWeapon3() => weapon3Pressed = true;
        public void PressGrenade() => grenadePressed = true;
    }
}
