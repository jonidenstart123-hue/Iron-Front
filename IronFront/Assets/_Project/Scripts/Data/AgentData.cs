using UnityEngine;
using IronFront.Core;

namespace IronFront.Data
{
    [CreateAssetMenu(menuName = "IronFront/Agent Data", fileName = "Agent_")]
    public class AgentData : ScriptableObject, IConfigId
    {
        public string id;
        public string displayName;
        public TeamId team;
        [TextArea] public string description;
        public GameObject characterPrefab;   // Full body (third-person / other players)
        public GameObject menuPreviewPrefab; // Optional menu pose prefab
        public Sprite portrait;
        public AudioClip[] voiceLines;

        public string Id => id;
        public string DisplayName => string.IsNullOrEmpty(displayName) ? id : displayName;
    }
}
