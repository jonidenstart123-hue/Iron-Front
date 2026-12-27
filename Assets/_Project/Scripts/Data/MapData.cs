using UnityEngine;

namespace IronFront.Data
{
    [CreateAssetMenu(menuName = "IronFront/Map Data", fileName = "Map_")]
    public class MapData : ScriptableObject, IConfigId
    {
        public string id;
        public string displayName;
        [TextArea] public string description;
        public string sceneName; // Match_<Id>
        public Sprite previewImage;
        public Vector2 mapSizeMeters = new Vector2(150, 150);
        public bool supportsBombMode = true;
        public bool supportsTeamModes = true;
        public bool supportsFFA = true;

        public string Id => id;
        public string DisplayName => string.IsNullOrEmpty(displayName) ? id : displayName;
    }
}
