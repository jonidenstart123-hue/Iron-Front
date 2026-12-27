using UnityEngine;
using IronFront.Core;

namespace IronFront.Data
{
    [CreateAssetMenu(menuName = "IronFront/Game Mode Data", fileName = "Mode_")]
    public class GameModeData : ScriptableObject, IConfigId
    {
        public string id;
        public string displayName;
        [TextArea] public string description;
        public GameModeType modeType;
        public int teamSize = 5;
        public int roundsToWin = 8;
        public float roundTimeSeconds = 115f;
        public float buyTimeSeconds = 15f;
        public int scoreLimit = 50;
        public float matchTimeSeconds = 600f;
        public bool useBomb = false;
        public bool respawnEnabled = false;
        public float respawnDelay = 3f;
        public bool allowBots = true;
        public bool localOnly = true; // Honest: no fake online

        public string Id => id;
        public string DisplayName => string.IsNullOrEmpty(displayName) ? id : displayName;
    }
}
