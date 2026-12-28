using System;
using System.IO;
using UnityEngine;

namespace IronFront.Core
{
    [Serializable]
    public class PlayerSettingsData
    {
        public float lookSensitivity = 1.0f;
        public float adsSensitivity = 0.7f;
        public bool invertY;
        public bool autoFire;
        public float hudScale = 1.0f;
        public float buttonOpacity = 0.8f;
        public int qualityPreset = 1; // 0 low,1 med,2 high,3 ultra
        public int targetFps = 60;
        public float masterVolume = 1f;
        public float musicVolume = 0.7f;
        public float sfxVolume = 1f;
        public float ambienceVolume = 0.8f;
        public float voiceVolume = 1f;
        public string selectedAgent = GameIds.Agents.Viper;
        public string selectedMode = GameIds.Modes.TrainingBots;
        public string selectedMap = GameIds.Maps.Sandstone;
        public string primaryWeapon = GameIds.Weapons.AKR;
        public string secondaryWeapon = GameIds.Weapons.USP;
        public string meleeWeapon = GameIds.Weapons.Karambit;
        public string language = "ru";
    }

    [Serializable]
    public class SaveData
    {
        public int version = 1;
        public PlayerSettingsData settings = new();
        public int localKills;
        public int localDeaths;
        public int matchesPlayed;
    }

    public class SaveService
    {
        private const string FileName = "ironfront_save.json";
        public SaveData Data { get; private set; } = new();
        public string Path => System.IO.Path.Combine(Application.persistentDataPath, FileName);

        public void Load()
        {
            try
            {
                if (!File.Exists(Path))
                {
                    Data = new SaveData();
                    Save();
                    return;
                }
                var json = File.ReadAllText(Path);
                Data = JsonUtility.FromJson<SaveData>(json) ?? new SaveData();
            }
            catch (Exception e)
            {
                Debug.LogError($"[SaveService] Load failed: {e.Message}");
                Data = new SaveData();
            }
        }

        public void Save()
        {
            try
            {
                var json = JsonUtility.ToJson(Data, true);
                File.WriteAllText(Path, json);
            }
            catch (Exception e)
            {
                Debug.LogError($"[SaveService] Save failed: {e.Message}");
            }
        }
    }
}
