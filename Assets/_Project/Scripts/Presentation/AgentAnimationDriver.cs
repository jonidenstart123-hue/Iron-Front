using UnityEngine;

namespace IronFront.Presentation
{
    /// <summary>
    /// Presentation bridge for the rigged IronFront agents.
    /// Drives a generic Animator whose states are named after the 18 clips baked
    /// into every generated GLB (Idle, Walk, Run, Sprint, Jump, Fall, CrouchIdle,
    /// CrouchWalk, Aim, Fire, Reload, WeaponSwitch, Inspect, HitReaction, Death,
    /// Victory, Defeat, Bandage). No Animator parameters are required: states
    /// are selected by name, which keeps the bridge compatible with controllers
    /// built by "IronFront > Setup > Build Rigged Agent Prefabs & Animators".
    /// A legacy Animation component with clips of the same names also works.
    /// NOTE: authored without access to the Unity Editor in the authoring sandbox;
    /// compile/playback in Unity 2022.3 must be verified by the project owner.
    /// </summary>
    [DisallowMultipleComponent]
    public class AgentAnimationDriver : MonoBehaviour
    {
        public const string StateIdle = "Idle";
        public const string StateWalk = "Walk";
        public const string StateRun = "Run";
        public const string StateSprint = "Sprint";
        public const string StateJump = "Jump";
        public const string StateFall = "Fall";
        public const string StateCrouchIdle = "CrouchIdle";
        public const string StateCrouchWalk = "CrouchWalk";
        public const string StateAim = "Aim";
        public const string StateFire = "Fire";
        public const string StateReload = "Reload";
        public const string StateWeaponSwitch = "WeaponSwitch";
        public const string StateInspect = "Inspect";
        public const string StateHitReaction = "HitReaction";
        public const string StateDeath = "Death";
        public const string StateVictory = "Victory";
        public const string StateDefeat = "Defeat";
        public const string StateBandage = "Bandage";

        [Header("Targets")]
        public Animator animator;
        public Animation legacyAnimation;

        [Header("Tuning")]
        [Tooltip("Cross-fade time between locomotion states (seconds).")]
        public float locomotionFadeSeconds = 0.14f;
        [Tooltip("Speed above which Walk / CrouchWalk is shown.")]
        public float walkMinSpeed = 0.25f;
        [Tooltip("Speed above which Run is shown.")]
        public float runMinSpeed = 2.5f;
        [Tooltip("Speed above which Sprint is shown.")]
        public float sprintMinSpeed = 5.2f;
        public float fireDuration = 0.30f;
        public float reloadDuration = 2.0f;
        public float switchDuration = 0.8f;
        public float inspectDuration = 1.6f;
        public float hitDuration = 0.5f;
        public float bandageDuration = 2.0f;

        [Header("Runtime (read-only)")]
        [SerializeField] private string currentState = "";
        [SerializeField] private bool locked;

        private float _oneShotUntil;
        private bool _hasLocomotion;
        private float _speed;
        private bool _crouched;
        private bool _sprinting;
        private bool _aiming;
        private bool _grounded = true;
        private bool _warnedMissing;

        public string CurrentState => currentState;
        public bool IsLocked => locked;

        private void Awake()
        {
            if (animator == null) animator = GetComponentInChildren<Animator>();
            if (legacyAnimation == null) legacyAnimation = GetComponentInChildren<Animation>();
        }

        private void Update()
        {
            if (locked || !_hasLocomotion) return;
            if (_oneShotUntil > 0f && Time.time >= _oneShotUntil)
            {
                _oneShotUntil = 0f;
                ApplyLocomotion();
            }
        }

        /// <summary>
        /// Feed movement/combat intent every frame (or on change). One-shot clips
        /// (fire, reload, hit...) temporarily override locomotion, then resume the
        /// most recent intent automatically.
        /// </summary>
        public void SetLocomotion(float planarSpeed, bool crouched, bool sprinting, bool aiming, bool grounded = true)
        {
            _speed = Mathf.Max(0f, planarSpeed);
            _crouched = crouched;
            _sprinting = sprinting;
            _aiming = aiming;
            _grounded = grounded;
            _hasLocomotion = true;
            if (locked) return;
            if (_oneShotUntil > 0f && Time.time < _oneShotUntil) return;
            _oneShotUntil = 0f;
            ApplyLocomotion();
        }

        public void PlayFire() => PlayOneShot(StateFire, fireDuration, 0.04f);
        public void PlayReload() => PlayOneShot(StateReload, reloadDuration, 0.08f);
        public void PlayWeaponSwitch() => PlayOneShot(StateWeaponSwitch, switchDuration, 0.08f);
        public void PlayInspect() => PlayOneShot(StateInspect, inspectDuration, 0.10f);
        public void PlayHitReaction() => PlayOneShot(StateHitReaction, hitDuration, 0.04f);
        public void PlayBandage() => PlayOneShot(StateBandage, bandageDuration, 0.12f);
        public void PlayJump() => PlayOneShot(StateJump, 0.8f, 0.06f);

        /// <summary>Play any one-shot state by name and temporarily suppress locomotion.</summary>
        public void PlayOneShot(string stateName, float durationSeconds, float fadeSeconds = 0.06f)
        {
            if (locked || string.IsNullOrEmpty(stateName)) return;
            if (!EnterState(stateName, fadeSeconds, true)) return;
            _oneShotUntil = Time.time + Mathf.Max(0.02f, durationSeconds);
        }

        public void PlayDeath()
        {
            if (locked) return;
            _oneShotUntil = 0f;
            locked = true;
            EnterState(StateDeath, 0.10f, true);
        }

        public void PlayVictory()
        {
            if (locked) return;
            _oneShotUntil = 0f;
            locked = true;
            EnterState(StateVictory, 0.18f, false);
        }

        public void PlayDefeat()
        {
            if (locked) return;
            _oneShotUntil = 0f;
            locked = true;
            EnterState(StateDefeat, 0.18f, true);
        }

        /// <summary>Release the death/victory/defeat lock (e.g. on respawn) and resume locomotion.</summary>
        public void ClearLock()
        {
            locked = false;
            _oneShotUntil = 0f;
            if (_hasLocomotion) ApplyLocomotion();
        }

        private void ApplyLocomotion()
        {
            string next;
            if (!_grounded) next = StateFall;
            else if (_crouched) next = _speed >= walkMinSpeed ? StateCrouchWalk : StateCrouchIdle;
            else if (_aiming) next = StateAim;
            else if (_sprinting && _speed >= walkMinSpeed) next = StateSprint;
            else if (_speed >= runMinSpeed) next = StateRun;
            else if (_speed >= walkMinSpeed) next = StateWalk;
            else next = StateIdle;
            EnterState(next, locomotionFadeSeconds, false);
        }

        private bool EnterState(string stateName, float fadeSeconds, bool restartIfCurrent)
        {
            if (animator != null && animator.isActiveAndEnabled)
            {
                int hash = Animator.StringToHash(stateName);
                if (!animator.HasState(0, hash))
                {
                    WarnMissing(stateName, "Animator");
                    return false;
                }
                fadeSeconds = Mathf.Max(0f, fadeSeconds);
                if (currentState == stateName)
                {
                    if (restartIfCurrent) animator.Play(hash, 0, 0f);
                }
                else
                {
                    animator.CrossFadeInFixedTime(hash, fadeSeconds, 0, 0f);
                    currentState = stateName;
                }
                return true;
            }
            if (legacyAnimation != null)
            {
                if (legacyAnimation.GetClip(stateName) == null)
                {
                    WarnMissing(stateName, "Animation");
                    return false;
                }
                if (currentState != stateName || restartIfCurrent)
                {
                    legacyAnimation.CrossFade(stateName, Mathf.Clamp(fadeSeconds, 0.01f, 1f));
                }
                currentState = stateName;
                return true;
            }
            return false;
        }

        private void WarnMissing(string stateName, string component)
        {
            if (_warnedMissing) return;
            _warnedMissing = true;
            Debug.LogWarning($"[AgentAnimationDriver] {component} on '{name}' has no state '{stateName}'. " +
                             "Import the GLB with glTFast and run IronFront > Setup > Build Rigged Agent Prefabs & Animators.", this);
        }
    }
}
