using UnityEngine;
using UnityEngine.AI;
using IronFront.Health;
using IronFront.Core;
using IronFront.Presentation;

namespace IronFront.AI
{
    /// <summary>Basic bot AI for local modes/training. Uses NavMeshAgent when available.</summary>
    [RequireComponent(typeof(HealthComponent))]
    public class BotController : MonoBehaviour
    {
        public enum BotState { Idle, Patrol, Chase, Attack, Reload, Dead }

        [Header("Refs")]
        public NavMeshAgent agent;
        public Transform eyes;
        public Transform target;
        public HealthComponent health;
        [Tooltip("Optional rigged-agent animation bridge (18-state controller built from the generated GLB).")]
        public AgentAnimationDriver animationDriver;

        [Header("Combat")]
        public float viewDistance = 35f;
        public float viewAngle = 90f;
        public float attackRange = 20f;
        public float fireInterval = 0.35f;
        public float damage = 12f;
        public float turnSpeed = 8f;
        public LayerMask sightMask = ~0;

        [Header("Patrol")]
        public Transform[] patrolPoints;
        public float patrolWait = 2f;

        [Header("Runtime")]
        public BotState state = BotState.Idle;
        public int magazine = 20;
        public int magSize = 20;

        private float _nextFire;
        private int _patrolIndex;
        private float _waitTimer;
        private BotState _lastAnimState;

        private void Awake()
        {
            if (agent == null) agent = GetComponent<NavMeshAgent>();
            if (health == null) health = GetComponent<HealthComponent>();
            if (eyes == null) eyes = transform;
            health.Died += OnDied;
        }

        private void Start()
        {
            if (target == null)
            {
                var pc = FindObjectOfType<Player.PlayerController>();
                if (pc != null) target = pc.transform;
            }
            state = BotState.Patrol;
            GoToNextPatrol();
        }

        private void Update()
        {
            if (health.IsDead) { state = BotState.Dead; return; }
            if (target == null)
            {
                var pc = FindObjectOfType<Player.PlayerController>();
                if (pc != null) target = pc.transform;
            }

            switch (state)
            {
                case BotState.Patrol: TickPatrol(); break;
                case BotState.Chase: TickChase(); break;
                case BotState.Attack: TickAttack(); break;
                case BotState.Reload: TickReload(); break;
            }

            if (CanSeeTarget())
            {
                float dist = Vector3.Distance(transform.position, target.position);
                state = dist <= attackRange ? BotState.Attack : BotState.Chase;
            }
            else if (state == BotState.Attack || state == BotState.Chase)
            {
                state = BotState.Patrol;
                GoToNextPatrol();
            }
            UpdateAnimation();
        }

        /// <summary>Feeds bot intent into AgentAnimationDriver (no-op when no driver/prefab is wired).</summary>
        private void UpdateAnimation()
        {
            if (animationDriver == null) return;
            if (state == BotState.Dead)
            {
                if (_lastAnimState != BotState.Dead) animationDriver.PlayDeath();
                _lastAnimState = state;
                return;
            }
            if (state == BotState.Reload)
            {
                if (_lastAnimState != BotState.Reload) animationDriver.PlayReload();
                _lastAnimState = state;
                return;
            }
            float speed = (agent != null && agent.enabled) ? agent.velocity.magnitude : 0f;
            bool attacking = state == BotState.Attack;
            float shownSpeed = attacking ? 0f : (speed > 0.15f ? Mathf.Max(speed, 0.8f) : 0f);
            animationDriver.SetLocomotion(shownSpeed, false, false, attacking);
            _lastAnimState = state;
        }

        private void TickPatrol()
        {
            if (agent == null) return;
            if (!agent.pathPending && agent.remainingDistance <= agent.stoppingDistance + 0.2f)
            {
                _waitTimer += Time.deltaTime;
                if (_waitTimer >= patrolWait) { _waitTimer = 0f; GoToNextPatrol(); }
            }
        }

        private void TickChase()
        {
            if (agent == null || target == null) return;
            agent.isStopped = false;
            agent.SetDestination(target.position);
        }

        private void TickAttack()
        {
            if (target == null) return;
            if (agent != null) agent.isStopped = true;
            FaceTarget();
            if (magazine <= 0) { state = BotState.Reload; _waitTimer = 0f; return; }
            if (Time.time < _nextFire) return;
            _nextFire = Time.time + fireInterval;
            magazine--;
            FireAtTarget();
            if (animationDriver != null) animationDriver.PlayFire();
        }

        private void TickReload()
        {
            _waitTimer += Time.deltaTime;
            if (_waitTimer >= 1.8f)
            {
                magazine = magSize;
                state = BotState.Patrol;
            }
        }

        private void FireAtTarget()
        {
            Vector3 origin = eyes.position;
            Vector3 dir = (target.position + Vector3.up * 1.4f - origin).normalized;
            if (Physics.Raycast(origin, dir, out var hit, viewDistance, sightMask, QueryTriggerInteraction.Ignore))
            {
                var hb = hit.collider.GetComponentInParent<Hitbox>();
                if (hb != null && hb.owner != null && hb.owner.GetComponent<Player.PlayerController>() != null)
                {
                    hb.ApplyDamage(new DamageInfo
                    {
                        baseDamage = damage,
                        zone = hb.zone,
                        armorPenetration = 0.35f,
                        point = hit.point,
                        direction = dir,
                        instigator = gameObject,
                        weaponId = "BotRifle"
                    });
                }
            }
        }

        private bool CanSeeTarget()
        {
            if (target == null) return false;
            Vector3 toTarget = target.position - eyes.position;
            float dist = toTarget.magnitude;
            if (dist > viewDistance) return false;
            float angle = Vector3.Angle(eyes.forward, toTarget.normalized);
            if (angle > viewAngle * 0.5f) return false;
            if (Physics.Raycast(eyes.position, toTarget.normalized, out var hit, dist, sightMask, QueryTriggerInteraction.Ignore))
            {
                return hit.transform == target || hit.transform.IsChildOf(target);
            }
            return false;
        }

        private void FaceTarget()
        {
            Vector3 dir = target.position - transform.position;
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.001f) return;
            var rot = Quaternion.LookRotation(dir);
            transform.rotation = Quaternion.Slerp(transform.rotation, rot, Time.deltaTime * turnSpeed);
        }

        private void GoToNextPatrol()
        {
            if (agent == null || patrolPoints == null || patrolPoints.Length == 0) return;
            agent.isStopped = false;
            agent.SetDestination(patrolPoints[_patrolIndex].position);
            _patrolIndex = (_patrolIndex + 1) % patrolPoints.Length;
        }

        private void OnDied()
        {
            state = BotState.Dead;
            _lastAnimState = BotState.Dead;
            if (animationDriver != null) animationDriver.PlayDeath();
            if (agent != null) agent.enabled = false;
            var cols = GetComponentsInChildren<Collider>();
            foreach (var c in cols) c.enabled = false;
            GameEvents.RaiseMatchMessage("Bot eliminated");
            var mm = GameModes.MatchManager.Instance;
            if (mm != null) mm.OnBotKilledByPlayer();
            Destroy(gameObject, 5f);
        }
    }
}
