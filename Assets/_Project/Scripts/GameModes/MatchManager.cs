using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using IronFront.Core;
using IronFront.Data;
using IronFront.Health;

namespace IronFront.GameModes
{
    /// <summary>
    /// Base match manager. Handles timer, score, win conditions for local/bot modes.
    /// Networking integration point: replace local state changes with authoritative server events.
    /// </summary>
    public class MatchManager : MonoBehaviour
    {
        public static MatchManager Instance { get; private set; }

        [Header("Config")]
        public GameModeData modeData;
        public string modeIdFallback = GameIds.Modes.TrainingBots;

        [Header("State")]
        public MatchState state = MatchState.Loading;
        public float matchTimer;
        public float roundTimer;
        public int ctScore;
        public int tScore;
        public int roundNumber = 1;
        public int localKills;
        public int localDeaths;

        [Header("Refs")]
        public Transform player;
        public List<SpawnPoint> spawnPoints = new();
        [Header("Audio")]
        public string mapIdOverride = "";

        private IronFront.Audio.AudioService _audio;
        private HealthComponent _playerHealth;

        private void Awake()
        {
            Instance = this;
        }

        private void Start()
        {
            if (modeData == null && ServiceLocator.TryGet<GameConfigService>(out var cfg))
            {
                var flowMode = ServiceLocator.TryGet<SceneFlowService>(out var flow) ? flow.PendingModeId : modeIdFallback;
                modeData = cfg.GetMode(flowMode);
            }
            SetupMode();
            SpawnPlayer();
            HookPlayerDeath();
            SetState(MatchState.Live);
            PlayMatchAudio();
        }

        private void HookPlayerDeath()
        {
            if (player == null) return;
            if (_playerHealth == null) _playerHealth = player.GetComponent<HealthComponent>();
            if (_playerHealth == null) return;
            _playerHealth.Died -= HandlePlayerDied;
            _playerHealth.Died += HandlePlayerDied;
        }

        private void OnDestroy()
        {
            if (_playerHealth != null) _playerHealth.Died -= HandlePlayerDied;
            if (Instance == this) Instance = null;
        }

        private void HandlePlayerDied()
        {
            if (state != MatchState.Live) return;
            OnPlayerKilled();
        }

        /// <summary>Starts match music and the ambience loop for the active Match_&lt;MapId&gt; scene.</summary>
        private void PlayMatchAudio()
        {
            if (!ServiceLocator.TryGet<IronFront.Audio.AudioService>(out _audio) || _audio == null) return;
            _audio.PlayMatchMusic();
            string mapId = mapIdOverride;
            if (string.IsNullOrEmpty(mapId))
            {
                string scene = SceneManager.GetActiveScene().name;
                if (!string.IsNullOrEmpty(scene) && scene.StartsWith("Match_")) mapId = scene.Substring("Match_".Length);
            }
            if (!string.IsNullOrEmpty(mapId)) _audio.PlayAmbienceForMap(mapId);
        }

        private void SetupMode()
        {
            if (spawnPoints.Count == 0) spawnPoints.AddRange(FindObjectsOfType<SpawnPoint>());
            if (modeData == null)
            {
                matchTimer = 600f;
                roundTimer = 115f;
                return;
            }
            matchTimer = modeData.matchTimeSeconds;
            roundTimer = modeData.roundTimeSeconds;
            GameEvents.RaiseMatchMessage($"{modeData.DisplayName} started");
        }

        private void Update()
        {
            if (state != MatchState.Live) return;
            matchTimer -= Time.deltaTime;
            roundTimer -= Time.deltaTime;

            if (modeData != null && modeData.respawnEnabled)
            {
                // TDM/FFA style timer
                if (matchTimer <= 0f) EndMatch();
            }
            else
            {
                // Round-based simple local handling
                if (roundTimer <= 0f) EndRound(TeamId.CT);
            }
        }

        public void SpawnPlayer()
        {
            if (player == null)
            {
                var pc = FindObjectOfType<Player.PlayerController>();
                if (pc != null) player = pc.transform;
            }
            if (player == null) return;
            var sp = GetSpawnPoint(TeamId.CT);
            if (sp != null)
            {
                player.position = sp.transform.position;
                player.rotation = sp.transform.rotation;
            }
            var hp = player.GetComponent<HealthComponent>();
            if (hp != null) hp.ResetState();
            HookPlayerDeath();
            GameEvents.RaisePlayerSpawned();
        }

        public SpawnPoint GetSpawnPoint(TeamId team)
        {
            List<SpawnPoint> candidates = new();
            foreach (var sp in spawnPoints)
                if (sp != null && (sp.team == team || sp.team == TeamId.None) && sp.IsFree()) candidates.Add(sp);
            if (candidates.Count == 0)
                foreach (var sp in spawnPoints) if (sp != null && (sp.team == team || sp.team == TeamId.None)) candidates.Add(sp);
            if (candidates.Count == 0) return null;
            return candidates[Random.Range(0, candidates.Count)];
        }

        public void OnBotKilledByPlayer()
        {
            localKills++;
            ctScore += (modeData != null && !modeData.respawnEnabled) ? 0 : 1;
            GameEvents.RaiseScoreChanged(TeamId.CT, ctScore);
            CheckWin();
        }

        public void OnPlayerKilled()
        {
            localDeaths++;
            tScore += (modeData != null && !modeData.respawnEnabled) ? 0 : 1;
            GameEvents.RaiseScoreChanged(TeamId.T, tScore);
            if (modeData != null && modeData.respawnEnabled)
            {
                float delay = Mathf.Max(0.5f, modeData.respawnDelay);
                GameEvents.RaiseMatchMessage("Eliminated - respawning...");
                CancelInvoke(nameof(SpawnPlayer));
                Invoke(nameof(SpawnPlayer), delay);
            }
            else
            {
                EndRound(TeamId.T);
            }
        }

        public void EndRound(TeamId winner)
        {
            if (state != MatchState.Live) return;
            if (winner == TeamId.CT) ctScore++; else if (winner == TeamId.T) tScore++;
            GameEvents.RaiseScoreChanged(TeamId.CT, ctScore);
            GameEvents.RaiseScoreChanged(TeamId.T, tScore);
            GameEvents.RaiseMatchMessage(winner == TeamId.CT ? "Round won" : "Round lost");
            roundNumber++;
            if (modeData != null && (ctScore >= modeData.roundsToWin || tScore >= modeData.roundsToWin || matchTimer <= 0f))
            {
                EndMatch();
                return;
            }
            roundTimer = modeData != null ? modeData.roundTimeSeconds : 115f;
            SpawnPlayer();
        }

        public void EndMatch()
        {
            CancelInvoke(nameof(SpawnPlayer));
            SetState(MatchState.MatchEnd);
            bool win = ctScore >= tScore;
            if (_audio == null) ServiceLocator.TryGet<IronFront.Audio.AudioService>(out _audio);
            if (_audio != null) { if (win) _audio.PlayVictory(); else _audio.PlayDefeat(); }
            GameEvents.RaiseMatchMessage(win ? "Victory" : "Defeat");
            if (ServiceLocator.TryGet<SaveService>(out var save))
            {
                save.Data.localKills += localKills;
                save.Data.localDeaths += localDeaths;
                save.Data.matchesPlayed++;
                save.Save();
            }
        }

        public void SetState(MatchState newState)
        {
            state = newState;
            GameEvents.RaiseMatchStateChanged(newState);
        }

        private void CheckWin()
        {
            if (modeData == null) return;
            if (modeData.respawnEnabled && (ctScore >= modeData.scoreLimit || tScore >= modeData.scoreLimit))
                EndMatch();
        }
    }
}
