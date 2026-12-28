using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;
using IronFront.Core;
using IronFront.Data;
using IronFront.GameModes;
using IronFront.Health;
using IronFront.Presentation;
using IronFront.Weapons;

namespace IronFront.AI
{
    /// <summary>
    /// Spawns and maintains the enemy bot squad for the active local mode.
    /// Works with the runtime NavMesh baked by MapRuntimeBuilder and the rigged agent prefabs
    /// built by AgentRigSetup (falls back to a capsule dummy when a prefab is missing).
    ///  - respawn modes (TrainingBots / TDM / FFA / SniperDuel): dead bots return after respawnDelay
    ///  - round modes (Competitive5v5 / Duel2v2): wiping the squad wins the round; a new round respawns all
    /// </summary>
    public class BotSpawner : MonoBehaviour
    {
        [Header("Overrides (0 = derive from game mode)")]
        public int botsOverride = 0;
        public string[] botAgentIds = { "Shadow", "Rogue", "Nomad", "Hunter", "Reaper" };
        public string[] botPrimaryWeapons = { "AKR", "M4", "MP5", "FAMAS", "UMP45", "MP7" };
        public string[] botSniperWeapons = { "AWM", "M40", "M110" };

        // Same offset the procedural Aim clip uses (Tools/ModelForge/animations.py w_aim).
        private static readonly Vector3 WeaponLocalPos = new Vector3(0.05f, 1.378f, 0.288f);
        private static readonly Vector3 WeaponLocalEuler = new Vector3(-0.5f, 0.7f, 0.5f);

        private class BotRecord
        {
            public GameObject go;
            public HealthComponent health;
            public bool dead;
            public float respawnAt;
            public string agentId;
            public int slot;
        }

        private readonly List<BotRecord> _bots = new List<BotRecord>();
        private MatchManager _mm;
        private GameConfigService _config;
        private Transform _player;
        private readonly List<SpawnPoint> _tSpawns = new List<SpawnPoint>();
        private readonly List<Transform> _patrol = new List<Transform>();
        private int _lastRound = -1;
        private bool _initialized;
        private int _targetCount;
        private Color _ctBlue = new Color(0.30f, 0.55f, 0.85f);
        private Color _tOrange = new Color(0.82f, 0.45f, 0.25f);

        private IEnumerator Start()
        {
            yield return null; // let MatchManager.Start() run first
            _mm = MatchManager.Instance ?? FindObjectOfType<MatchManager>();
            if (_mm == null) yield break;
            ServiceLocator.TryGet<GameConfigService>(out _config);
            var pc = FindObjectOfType<Player.PlayerController>();
            _player = pc != null ? pc.transform : _mm.player;

            var mode = _mm.modeData;
            _targetCount = botsOverride > 0 ? botsOverride : ResolveBotCount(mode);
            BuildPatrolPoints();

            _initialized = true;
            _lastRound = _mm.roundNumber;
            SpawnFullSquad();
            Debug.Log($"[BotSpawner] Initialized: {_bots.Count} bots, mode={(mode != null ? mode.id : "none")}, patrolPoints={_patrol.Count}, tSpawns={_tSpawns.Count}");
        }

        private static int ResolveBotCount(GameModeData mode)
        {
            if (mode == null) return 4;
            switch (mode.modeType)
            {
                case GameModeType.Duel2v2: return 2;
                case GameModeType.SniperDuel: return 3;
                case GameModeType.TrainingBots: return 5;
                case GameModeType.TeamDeathmatch: return 5;
                case GameModeType.FreeForAll: return 5;
                case GameModeType.Competitive5v5: return 5;
                default: return 5;
            }
        }

        private void Update()
        {
            if (!_initialized || _mm == null) return;
            if (_mm.state != MatchState.Live) return;

            var mode = _mm.modeData;
            bool respawn = mode == null || mode.respawnEnabled;

            if (!respawn && _mm.roundNumber != _lastRound)
            {
                _lastRound = _mm.roundNumber;
                ResetRound();
                return;
            }

            if (!respawn) return;
            for (int i = 0; i < _bots.Count; i++)
            {
                var b = _bots[i];
                if (b.dead && Time.time >= b.respawnAt)
                {
                    RespawnRecord(b);
                }
            }
        }

        private void SpawnFullSquad()
        {
            for (int i = 0; i < _bots.Count; i++)
            {
                if (_bots[i].go != null) Destroy(_bots[i].go);
            }
            _bots.Clear();
            for (int i = 0; i < _targetCount; i++)
            {
                var rec = new BotRecord { slot = i, agentId = PickAgentId(i) };
                _bots.Add(rec);
                SpawnRecord(rec, true);
            }
        }

        private void ResetRound()
        {
            for (int i = 0; i < _bots.Count; i++)
            {
                var b = _bots[i];
                if (b.go != null) Destroy(b.go);
            }
            SpawnFullSquad();
            Debug.Log($"[BotSpawner] Round {_mm.roundNumber}: squad reset ({_bots.Count} bots).");
        }

        private string PickAgentId(int slot)
        {
            if (botAgentIds != null && botAgentIds.Length > 0)
                return botAgentIds[Mathf.Abs(_mm.roundNumber + slot) % botAgentIds.Length];
            return GameIds.Agents.T[Mathf.Abs(slot) % GameIds.Agents.T.Length];
        }

        private void SpawnRecord(BotRecord rec, bool initial)
        {
            Vector3 pos = Vector3.zero;
            Quaternion rot = Quaternion.identity;
            var sp = PickTSpawn(rec.slot);
            if (sp != null) { pos = sp.transform.position; rot = sp.transform.rotation; }

            if (NavMesh.SamplePosition(pos, out var hit, 3f, NavMesh.AllAreas))
            {
                pos = hit.position;
            }
            // small scatter so squad mates never stack on a single spawn tile
            Vector2 jitter = Random.insideUnitCircle * 1.1f;
            if (NavMesh.SamplePosition(pos + new Vector3(jitter.x, 0f, jitter.y), out var hit2, 1.5f, NavMesh.AllAreas))
                pos = hit2.position;

            rec.go = CreateBot(rec, pos, rot, initial);
            rec.dead = false;
        }

        private SpawnPoint PickTSpawn(int slot)
        {
            if (_tSpawns.Count == 0) return null;
            return _tSpawns[Mathf.Abs(slot + _mm.roundNumber) % _tSpawns.Count];
        }

        private void RespawnRecord(BotRecord rec)
        {
            if (rec.go != null) Destroy(rec.go);
            bool sameAgent = Random.value > 0.35f;
            if (!sameAgent) rec.agentId = PickAgentId(Random.Range(0, 97));
            SpawnRecord(rec, false);
        }

        private GameObject CreateBot(BotRecord rec, Vector3 pos, Quaternion rot, bool initial)
        {
            var mode = _mm.modeData;
            bool sniperMode = mode != null && mode.modeType == GameModeType.SniperDuel;
            bool respawnMode = mode == null || mode.respawnEnabled;

            var root = new GameObject("Bot_" + rec.agentId + "_" + rec.slot);
            root.transform.position = pos;
            root.transform.rotation = rot;

            var health = root.AddComponent<HealthComponent>();
            health.maxHealth = 100f; health.currentHealth = 100f;
            health.armorType = ArmorType.None; health.maxArmor = 0f; health.currentArmor = 0f;
            health.bandages = 0;

            // Torso capsule stops below the neck so the protruding head sphere can be hit for headshots.
            var body = root.AddComponent<CapsuleCollider>();
            body.center = new Vector3(0f, 0.72f, 0f);
            body.height = 1.44f;
            body.radius = 0.33f;
            var bodyHb = root.AddComponent<Hitbox>();
            bodyHb.zone = HitZone.Torso;
            bodyHb.owner = health;

            var headGo = new GameObject("Head");
            headGo.transform.SetParent(root.transform, false);
            headGo.transform.localPosition = new Vector3(0f, 1.63f, 0f);
            var headCol = headGo.AddComponent<SphereCollider>();
            headCol.radius = 0.20f;
            var headHb = headGo.AddComponent<Hitbox>();
            headHb.zone = HitZone.Head;
            headHb.owner = health;

            var eyes = new GameObject("Eyes").transform;
            eyes.SetParent(root.transform, false);
            eyes.localPosition = new Vector3(0f, 1.62f, 0.28f);

            // ---- visual: rigged agent prefab (or capsule fallback) + weapon model ----
            AgentData agentData = _config != null ? _config.GetAgent(rec.agentId) : null;
            GameObject visual = null;
            AgentAnimationDriver driver = null;
            Transform weaponParent = root.transform;
            if (agentData != null && agentData.characterPrefab != null)
            {
                visual = Instantiate(agentData.characterPrefab, root.transform);
                visual.name = "Visual_" + rec.agentId;
                visual.transform.localPosition = Vector3.zero;
                visual.transform.localRotation = Quaternion.identity;
                visual.transform.localScale = Vector3.one;
                driver = visual.GetComponent<AgentAnimationDriver>();
                foreach (var c in visual.GetComponentsInChildren<Collider>(true)) Destroy(c);
                weaponParent = visual.transform;
            }
            else
            {
                visual = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                visual.name = "Visual_Capsule";
                var vc = visual.GetComponent<Collider>(); if (vc != null) Destroy(vc);
                visual.transform.SetParent(root.transform, false);
                visual.transform.localPosition = new Vector3(0f, 0.9f, 0f);
                visual.transform.localScale = new Vector3(0.62f, 0.9f, 0.62f);
                var rend = visual.GetComponent<Renderer>();
                if (rend != null)
                {
                    var mat = new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));
                    mat.color = _tOrange;
                    rend.material = mat;
                }
            }

            string weaponId = sniperMode
                ? botSniperWeapons[Random.Range(0, botSniperWeapons.Length)]
                : botPrimaryWeapons[Random.Range(0, botPrimaryWeapons.Length)];
            WeaponData wd = _config != null ? _config.GetWeapon(weaponId) : null;
            if (wd != null && wd.weaponPrefab != null)
            {
                var wgo = Instantiate(wd.weaponPrefab, weaponParent);
                wgo.name = "Weapon_" + weaponId;
                wgo.transform.localPosition = WeaponLocalPos;
                wgo.transform.localRotation = Quaternion.Euler(WeaponLocalEuler);
                wgo.transform.localScale = Vector3.one;
                foreach (var c in wgo.GetComponentsInChildren<Collider>(true)) Destroy(c);
            }

            // ---- AI ----
            var agent = root.AddComponent<NavMeshAgent>();
            agent.radius = 0.36f;
            agent.height = 1.8f;
            agent.baseOffset = 0f;
            agent.speed = sniperMode ? 2.2f : Random.Range(2.4f, 3.15f);
            agent.angularSpeed = 540f;
            agent.acceleration = 14f;
            agent.stoppingDistance = 1.1f;
            agent.autoBraking = true;
            agent.obstacleAvoidanceType = ObstacleAvoidanceType.LowQualityObstacleAvoidance;
            agent.avoidancePriority = 40 + rec.slot * 3;
            agent.Warp(pos);

            var bot = root.AddComponent<BotController>();
            bot.agent = agent;
            bot.eyes = eyes;
            bot.health = health;
            bot.animationDriver = driver;
            bot.target = _player;
            bot.patrolPoints = _patrol.ToArray();
            bot.patrolWait = Random.Range(0.8f, 2.4f);
            bot.viewDistance = sniperMode ? 42f : 30f;
            bot.attackRange = sniperMode ? 34f : 17f;
            bot.fireInterval = sniperMode ? 1.45f : Random.Range(0.5f, 0.72f);
            bot.damage = sniperMode ? 26f : 7f;
            bot.aimSpreadDegrees = sniperMode ? 1.6f : 2.9f;
            bot.magSize = 20;
            bot.magazine = 20;

            rec.health = health;
            rec.health.Died += () => OnBotDied(rec, respawnMode, mode);

            if (initial) root.transform.SetPositionAndRotation(pos, rot);
            return root;
        }

        private void OnBotDied(BotRecord rec, bool respawnMode, GameModeData mode)
        {
            if (rec.dead) return;
            rec.dead = true;
            if (respawnMode)
            {
                float delay = mode != null ? Mathf.Max(1.2f, mode.respawnDelay) : 2f;
                rec.respawnAt = Time.time + delay;
                return;
            }
            // round mode: wipe the squad to win the round
            bool anyAlive = false;
            for (int i = 0; i < _bots.Count; i++)
            {
                if (!_bots[i].dead) { anyAlive = true; break; }
            }
            if (!anyAlive && _mm != null && _mm.state == MatchState.Live)
                StartCoroutine(EndRoundSoon());
        }

        private IEnumerator EndRoundSoon()
        {
            yield return new WaitForSeconds(1.1f);
            if (_mm != null && _mm.state == MatchState.Live) _mm.EndRound(TeamId.CT);
        }

        // ------------------------------------------------------------------ map queries
        private void BuildPatrolPoints()
        {
            _tSpawns.Clear();
            _patrol.Clear();
            var all = FindObjectsOfType<SpawnPoint>();
            var others = new List<Transform>();
            foreach (var sp in all)
            {
                if (sp == null) continue;
                if (sp.team == TeamId.T) _tSpawns.Add(sp);
                else others.Add(sp.transform);
            }
            if (_tSpawns.Count == 0)
            {
                foreach (var sp in all) if (sp != null) _tSpawns.Add(sp);
            }

            // bomb sites / centre / open spawn cells make a looping patrol route across the whole map
            var sites = FindObjectsOfType<BombSite>();
            foreach (var s in sites) if (s != null) _patrol.Add(s.transform);
            if (_patrol.Count == 0)
            {
                var centerGo = new GameObject("Patrol_Center");
                centerGo.transform.position = Vector3.zero;
                _patrol.Add(centerGo.transform);
            }
            // two points on each side of the map from FFA/CT spawns
            others.Sort((a, b) => (a.position - Vector3.zero).sqrMagnitude.CompareTo((b.position - Vector3.zero).sqrMagnitude));
            for (int i = 0; i < others.Count && _patrol.Count < 6; i += Mathf.Max(1, others.Count / 4))
                _patrol.Add(others[i]);
            for (int i = 0; i < _tSpawns.Count && _patrol.Count < 8; i += Mathf.Max(1, _tSpawns.Count / 2))
                _patrol.Add(_tSpawns[i].transform);
        }
    }
}
