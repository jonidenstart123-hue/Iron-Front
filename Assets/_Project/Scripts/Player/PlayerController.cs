using UnityEngine;
using IronFront.Audio;
using IronFront.Health;
using IronFront.Core;
using IronFront.Maps;

namespace IronFront.Player
{
    [RequireComponent(typeof(CharacterController))]
    public class PlayerController : MonoBehaviour
    {
        [Header("References")]
        public Transform cameraRoot; // eye height pivot
        public Camera playerCamera;
        public HealthComponent health;

        [Header("Movement")]
        public float walkSpeed = 4.2f;
        public float sprintSpeed = 6.8f;
        public float crouchSpeed = 2.4f;
        public float jumpHeight = 1.2f;
        public float gravity = -18f;
        public float standHeight = 1.8f;
        public float crouchHeight = 1.2f;

        [Header("Look")]
        public float lookSensitivity = 1.0f;
        public float adsSensitivityMultiplier = 0.7f;
        public float minPitch = -80f;
        public float maxPitch = 80f;

        [Header("State")]
        public bool isCrouching;
        public bool isSprinting;
        public bool isGrounded;
        public Vector3 velocity;
        public float pitch;

        [Header("Footsteps")]
        public float walkStepDistance = 1.9f;
        public float sprintStepDistance = 2.35f;
        public float crouchStepDistance = 1.55f;
        [Range(0f, 1.5f)] public float footstepVolume = 1f;

        private CharacterController _cc;
        private PlayerInputMobile _input;
        private AudioService _audio;
        private float _stepAccum;
        private bool _wasGrounded = true;
        private float _airTime;
        private float _minAirVelocityY;
        private readonly RaycastHit[] _groundHits = new RaycastHit[8];

        private void Awake()
        {
            _cc = GetComponent<CharacterController>();
            if (health == null) health = GetComponent<HealthComponent>();
            if (playerCamera == null) playerCamera = GetComponentInChildren<Camera>();
            if (cameraRoot == null && playerCamera != null) cameraRoot = playerCamera.transform.parent;
        }

        private void Start()
        {
            _input = PlayerInputMobile.Instance;
            if (_input == null)
            {
                var go = new GameObject("PlayerInputMobile");
                _input = go.AddComponent<PlayerInputMobile>();
            }
            ApplySettings();
        }

        public void ApplySettings()
        {
            if (ServiceLocator.TryGet<SaveService>(out var save))
            {
                lookSensitivity = save.Data.settings.lookSensitivity;
                adsSensitivityMultiplier = save.Data.settings.adsSensitivity;
                _input.lookSensitivity = lookSensitivity;
                _input.adsSensitivityMultiplier = adsSensitivityMultiplier;
                _input.invertY = save.Data.settings.invertY;
            }
        }

        private void Update()
        {
            if (health != null && health.IsDead) return;
            _input = PlayerInputMobile.Instance ?? _input;
            if (_input == null || _input.blocked) return;

            isGrounded = _cc.isGrounded;
            if (isGrounded && velocity.y < 0) velocity.y = -2f;

            HandleLook();
            HandleCrouch();
            HandleMovement();
            HandleJump();
            ApplyGravity();
            UpdateFootsteps();
        }

        private void HandleLook()
        {
            float sens = lookSensitivity;
            // ADS sensitivity handled by weapon controller; base here.
            Vector2 look = _input.ConsumeLook();
            if (_input.invertY) look.y = -look.y;
            float yaw = look.x * sens;
            pitch -= look.y * sens;
            pitch = Mathf.Clamp(pitch, minPitch, maxPitch);

            transform.Rotate(Vector3.up * yaw);
            if (cameraRoot != null)
                cameraRoot.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }

        private void HandleMovement()
        {
            Vector2 move = _input.move;
            Vector3 dir = transform.right * move.x + transform.forward * move.y;
            dir = Vector3.ClampMagnitude(dir, 1f);

            float speed = walkSpeed;
            bool wantsSprint = _input.sprintHeld && move.y > 0.1f && !isCrouching;
            if (health != null && !health.CanSprint()) wantsSprint = false;
            if (health != null && health.isBandaging) wantsSprint = false;
            isSprinting = wantsSprint;
            if (isSprinting) speed = sprintSpeed;
            if (isCrouching) speed = crouchSpeed;
            if (health != null) speed *= health.GetMoveSpeedMultiplier();

            _cc.Move(dir * (speed * Time.deltaTime));
        }

        private void HandleJump()
        {
            if (!_input.ConsumeJump()) return;
            if (!isGrounded) return;
            if (health != null && (!health.CanJump() || health.isBandaging)) return;
            if (isCrouching) { isCrouching = false; SetCrouch(false); }
            velocity.y = Mathf.Sqrt(jumpHeight * -2f * gravity);
            _stepAccum = 0f;
            _airTime = 0f;
            _minAirVelocityY = 0f;
            _wasGrounded = false;
            if (_audio == null) ServiceLocator.TryGet<AudioService>(out _audio);
            if (_audio != null) _audio.PlayJump(DetectGroundSurface(), transform.position, footstepVolume);
        }

        private void HandleCrouch()
        {
            if (_input.ConsumeCrouch())
            {
                isCrouching = !isCrouching;
                SetCrouch(isCrouching);
            }
        }

        private void SetCrouch(bool crouch)
        {
            _cc.height = crouch ? crouchHeight : standHeight;
            _cc.center = new Vector3(0, _cc.height * 0.5f, 0);
            if (cameraRoot != null)
            {
                var lp = cameraRoot.localPosition;
                lp.y = crouch ? 1.0f : 1.6f;
                cameraRoot.localPosition = lp;
            }
        }

        private void ApplyGravity()
        {
            velocity.y += gravity * Time.deltaTime;
            _cc.Move(velocity * Time.deltaTime);
        }

        public float CurrentMoveSpeedNormalized()
        {
            Vector3 v = _cc.velocity; v.y = 0;
            return Mathf.Clamp01(v.magnitude / sprintSpeed);
        }

        // ------------------------------------------------------------------ footsteps (pooled audio)
        private void UpdateFootsteps()
        {
            bool grounded = _cc.isGrounded;
            if (grounded)
            {
                if (!_wasGrounded)
                {
                    if (_airTime > 0.1f)
                    {
                        if (_audio == null) ServiceLocator.TryGet<AudioService>(out _audio);
                        if (_audio != null)
                        {
                            float strength = Mathf.InverseLerp(2.5f, 11f, -_minAirVelocityY);
                            _audio.PlayLand(DetectGroundSurface(), transform.position, strength);
                        }
                    }
                    _airTime = 0f;
                    _minAirVelocityY = 0f;
                }
                _wasGrounded = true;

                Vector3 planar = _cc.velocity;
                planar.y = 0f;
                float speed = planar.magnitude;
                bool bandaging = health != null && health.isBandaging;
                if (speed > 0.6f && !bandaging)
                {
                    float stride = isCrouching ? crouchStepDistance : (isSprinting ? sprintStepDistance : walkStepDistance);
                    stride = Mathf.Max(0.5f, stride);
                    _stepAccum += speed * Time.deltaTime;
                    if (_stepAccum >= stride)
                    {
                        _stepAccum -= stride;
                        if (_stepAccum > stride) _stepAccum = 0f; // long frame hitch: do not burst steps
                        if (_audio == null) ServiceLocator.TryGet<AudioService>(out _audio);
                        if (_audio != null)
                        {
                            float vol = footstepVolume * (isCrouching ? 0.55f : (isSprinting ? 1.0f : 0.8f));
                            _audio.PlayFootstep(DetectGroundSurface(), isSprinting, transform.position, vol);
                        }
                    }
                }
                else
                {
                    _stepAccum = Mathf.Min(_stepAccum, 0.4f);
                }
            }
            else
            {
                _wasGrounded = false;
                _airTime += Time.deltaTime;
                _minAirVelocityY = Mathf.Min(_minAirVelocityY, velocity.y);
            }
        }

        /// <summary>Surface under the player's feet (allocation-free, ignores own colliders).</summary>
        private SurfaceType DetectGroundSurface()
        {
            Vector3 origin = transform.position + Vector3.up * 0.35f;
            int count = Physics.RaycastNonAlloc(origin, Vector3.down, _groundHits, 1.6f, ~0, QueryTriggerInteraction.Ignore);
            Collider best = null;
            float bestDist = float.MaxValue;
            for (int i = 0; i < count; i++)
            {
                var c = _groundHits[i].collider;
                if (c == null) continue;
                if (c.transform.IsChildOf(transform)) continue; // own CharacterController / hitboxes
                if (_groundHits[i].distance < bestDist)
                {
                    bestDist = _groundHits[i].distance;
                    best = c;
                }
            }
            return best != null ? SurfaceComponent.Resolve(best) : SurfaceType.Default;
        }
    }
}
