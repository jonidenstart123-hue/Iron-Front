using System.Collections.Generic;
using UnityEngine;
using IronFront.Data;

namespace IronFront.Core
{
    /// <summary>Loads ScriptableObject configs from Resources folders.</summary>
    public class GameConfigService
    {
        public readonly Dictionary<string, WeaponData> Weapons = new();
        public readonly Dictionary<string, AgentData> Agents = new();
        public readonly Dictionary<string, MapData> Maps = new();
        public readonly Dictionary<string, GameModeData> Modes = new();

        public void LoadAll()
        {
            LoadInto(Weapons, "Config/Weapons");
            LoadInto(Agents, "Config/Agents");
            LoadInto(Maps, "Config/Maps");
            LoadInto(Modes, "Config/Modes");
            Debug.Log($"[GameConfig] Weapons={Weapons.Count} Agents={Agents.Count} Maps={Maps.Count} Modes={Modes.Count}");
        }

        private void LoadInto<T>(Dictionary<string, T> dict, string path) where T : ScriptableObject, IConfigId
        {
            dict.Clear();
            var items = Resources.LoadAll<T>(path);
            foreach (var item in items)
            {
                if (item == null || string.IsNullOrWhiteSpace(item.Id)) continue;
                dict[item.Id] = item;
            }
        }

        public WeaponData GetWeapon(string id) => Weapons.TryGetValue(id, out var v) ? v : null;
        public AgentData GetAgent(string id) => Agents.TryGetValue(id, out var v) ? v : null;
        public MapData GetMap(string id) => Maps.TryGetValue(id, out var v) ? v : null;
        public GameModeData GetMode(string id) => Modes.TryGetValue(id, out var v) ? v : null;
    }
}
