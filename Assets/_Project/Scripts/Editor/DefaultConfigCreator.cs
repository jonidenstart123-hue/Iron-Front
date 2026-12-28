#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using System.IO;
using IronFront.Core;
using IronFront.Data;

namespace IronFront.Editor
{
    public static class DefaultConfigCreator
    {
        [MenuItem("IronFront/Setup/Create Default Config Assets")]
        public static void CreateDefaults()
        {
            Ensure("Assets/_Project/Resources/Config/Weapons");
            Ensure("Assets/_Project/Resources/Config/Agents");
            Ensure("Assets/_Project/Resources/Config/Maps");
            Ensure("Assets/_Project/Resources/Config/Modes");

            CreateWeapons();
            CreateAgents();
            CreateMaps();
            CreateModes();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[IronFront] Default config assets created.");
        }

        private static void Ensure(string path) { if (!Directory.Exists(path)) Directory.CreateDirectory(path); }

        private static void CreateWeapons()
        {
            // ARs
            MakeWeapon(GameIds.Weapons.AKR, "AKR", WeaponClass.AssaultRifle, FireMode.Auto, 33, 600, 30, 90, 2.3f, 2.7f, 1.8f, 0.6f, 85f, 0.55f);
            MakeWeapon(GameIds.Weapons.M4, "M4", WeaponClass.AssaultRifle, FireMode.Auto, 28, 750, 30, 90, 2.1f, 2.5f, 1.2f, 0.35f, 90f, 0.5f);
            MakeWeapon(GameIds.Weapons.M4A1, "M4A1", WeaponClass.AssaultRifle, FireMode.Auto, 30, 700, 30, 90, 2.2f, 2.6f, 1.3f, 0.4f, 90f, 0.52f);
            MakeWeapon(GameIds.Weapons.FAMAS, "FAMAS", WeaponClass.AssaultRifle, FireMode.Burst, 26, 800, 25, 100, 2.4f, 2.8f, 1.1f, 0.3f, 85f, 0.48f);
            // Pistols
            MakeWeapon(GameIds.Weapons.DesertEagle, "Desert Eagle", WeaponClass.Pistol, FireMode.Semi, 54, 200, 7, 35, 1.8f, 2.1f, 3.5f, 0.8f, 70f, 0.75f);
            MakeWeapon(GameIds.Weapons.USP, "USP", WeaponClass.Pistol, FireMode.Semi, 22, 350, 12, 48, 1.5f, 1.8f, 0.9f, 0.25f, 60f, 0.35f);
            MakeWeapon(GameIds.Weapons.G22, "G22", WeaponClass.Pistol, FireMode.Semi, 20, 400, 15, 60, 1.4f, 1.7f, 0.8f, 0.22f, 60f, 0.32f);
            MakeWeapon(GameIds.Weapons.P350, "P350", WeaponClass.Pistol, FireMode.Semi, 24, 380, 13, 52, 1.5f, 1.8f, 1.0f, 0.28f, 60f, 0.38f);
            // SMGs
            MakeWeapon(GameIds.Weapons.UMP45, "UMP45", WeaponClass.SMG, FireMode.Auto, 28, 650, 25, 100, 2.0f, 2.3f, 1.0f, 0.35f, 75f, 0.42f);
            MakeWeapon(GameIds.Weapons.MP5, "MP5", WeaponClass.SMG, FireMode.Auto, 24, 800, 30, 120, 1.9f, 2.2f, 0.9f, 0.3f, 70f, 0.38f);
            MakeWeapon(GameIds.Weapons.MP7, "MP7", WeaponClass.SMG, FireMode.Auto, 23, 850, 30, 120, 1.8f, 2.1f, 0.85f, 0.28f, 70f, 0.4f);
            MakeWeapon(GameIds.Weapons.P90, "P90", WeaponClass.SMG, FireMode.Auto, 21, 900, 50, 150, 2.5f, 2.9f, 0.8f, 0.25f, 70f, 0.45f);
            // Snipers
            MakeWeapon(GameIds.Weapons.AWM, "AWM", WeaponClass.Sniper, FireMode.Bolt, 115, 45, 5, 20, 3.2f, 3.8f, 6.0f, 1.2f, 300f, 0.95f);
            MakeWeapon(GameIds.Weapons.M40, "M40", WeaponClass.Sniper, FireMode.Bolt, 95, 55, 5, 25, 2.8f, 3.3f, 5.0f, 1.0f, 280f, 0.9f);
            MakeWeapon(GameIds.Weapons.M110, "M110", WeaponClass.Sniper, FireMode.Semi, 70, 180, 10, 40, 2.7f, 3.2f, 3.2f, 0.8f, 260f, 0.8f);
            // Knives
            MakeWeapon(GameIds.Weapons.Karambit, "Karambit", WeaponClass.Knife, FireMode.Semi, 45, 80, 0, 0, 0f, 0f, 0f, 0f, 2.2f, 1f);
            MakeWeapon(GameIds.Weapons.Butterfly, "Butterfly", WeaponClass.Knife, FireMode.Semi, 40, 85, 0, 0, 0f, 0f, 0f, 0f, 2.2f, 1f);
            MakeWeapon(GameIds.Weapons.M9, "M9 Bayonet", WeaponClass.Knife, FireMode.Semi, 50, 75, 0, 0, 0f, 0f, 0f, 0f, 2.3f, 1f);
            MakeWeapon(GameIds.Weapons.Kunai, "Kunai", WeaponClass.Knife, FireMode.Semi, 42, 90, 0, 0, 0f, 0f, 0f, 0f, 2.1f, 1f);
        }

        private static void MakeWeapon(string id, string name, WeaponClass cls, FireMode mode, float dmg, float rpm, int mag, int reserve, float reload, float emptyReload, float recoilV, float recoilH, float range, float pen)
        {
            var path = $"Assets/_Project/Resources/Config/Weapons/Weapon_{id}.asset";
            var asset = AssetDatabase.LoadAssetAtPath<WeaponData>(path);
            if (asset == null) { asset = ScriptableObject.CreateInstance<WeaponData>(); AssetDatabase.CreateAsset(asset, path); }
            asset.id = id; asset.displayName = name; asset.weaponClass = cls; asset.fireMode = mode;
            asset.damage = dmg; asset.fireRate = rpm; asset.magazineSize = mag; asset.reserveAmmo = reserve;
            asset.reloadTime = reload; asset.emptyReloadTime = emptyReload; asset.recoilVertical = recoilV; asset.recoilHorizontal = recoilH;
            asset.range = range; asset.armorPenetration = pen;
            // sensible defaults per class
            if (cls == WeaponClass.Sniper) { asset.hipSpread = 6f; asset.adsSpread = 0.05f; asset.adsFov = 30f; asset.moveSpreadMultiplier = 3f; }
            else if (cls == WeaponClass.Pistol) { asset.hipSpread = 1.2f; asset.adsSpread = 0.25f; asset.adsFov = 55f; }
            else if (cls == WeaponClass.SMG) { asset.hipSpread = 1.6f; asset.adsSpread = 0.35f; asset.adsFov = 55f; }
            else if (cls == WeaponClass.AssaultRifle) { asset.hipSpread = 1.8f; asset.adsSpread = 0.28f; asset.adsFov = 50f; }
            else if (cls == WeaponClass.Knife) { asset.hipSpread = 0f; asset.adsSpread = 0f; asset.adsFov = 70f; }
            EditorUtility.SetDirty(asset);
        }

        private static void CreateAgents()
        {
            MakeAgent(GameIds.Agents.Viper, "Viper", TeamId.CT, "CT assault specialist.");
            MakeAgent(GameIds.Agents.Ghost, "Ghost", TeamId.CT, "Stealth recon operator.");
            MakeAgent(GameIds.Agents.Ranger, "Ranger", TeamId.CT, "Field marksman.");
            MakeAgent(GameIds.Agents.Falcon, "Falcon", TeamId.CT, "Fast entry operator.");
            MakeAgent(GameIds.Agents.Titan, "Titan", TeamId.CT, "Heavy defense specialist.");
            MakeAgent(GameIds.Agents.Shadow, "Shadow", TeamId.T, "Silent infiltrator.");
            MakeAgent(GameIds.Agents.Rogue, "Rogue", TeamId.T, "Aggressive fragger.");
            MakeAgent(GameIds.Agents.Nomad, "Nomad", TeamId.T, "Mobile scout.");
            MakeAgent(GameIds.Agents.Hunter, "Hunter", TeamId.T, "Tracker and ambusher.");
            MakeAgent(GameIds.Agents.Reaper, "Reaper", TeamId.T, "Close-quarters specialist.");
        }

        private static void MakeAgent(string id, string name, TeamId team, string desc)
        {
            var path = $"Assets/_Project/Resources/Config/Agents/Agent_{id}.asset";
            var asset = AssetDatabase.LoadAssetAtPath<AgentData>(path);
            if (asset == null) { asset = ScriptableObject.CreateInstance<AgentData>(); AssetDatabase.CreateAsset(asset, path); }
            asset.id = id; asset.displayName = name; asset.team = team; asset.description = desc;
            EditorUtility.SetDirty(asset);
        }

        private static void CreateMaps()
        {
            // Playable footprint comes from Resources/Maps/<Id>.json (15 x 13 tiles, 4 m per tile = 60 x 52 m).
            var size = new Vector2(60, 52);
            MakeMap(GameIds.Maps.Sandstone, "Sandstone", "Sun-baked sandstone town: twin attack lanes around a market courtyard, arched adobe passages, balcony sightlines and two walled bomb sites.", size);
            MakeMap(GameIds.Maps.Mirage, "Mirage", "Dense Middle-Eastern city blocks around a central fountain plaza: arched alleys, courtyard bomb sites, stacked balconies and flanking lanes on multiple levels.", size);
            MakeMap(GameIds.Maps.DustTown, "Dust Town", "Sun-baked desert town: narrow adobe lanes, a central market well and two walled bomb courtyards.", size);
            MakeMap(GameIds.Maps.Terminal, "Terminal", "Airport cargo terminal: check-in concourse, glass service corridors, luggage crates and a control tower.", size);
            MakeMap(GameIds.Maps.Factory, "Factory", "Industrial plant: boiler rooms, machine halls, pipes and a central loading bay between twin smokestacks.", size);
            MakeMap(GameIds.Maps.Downtown, "Downtown", "Modern city block at dusk: asphalt lanes and crosswalks, shopfronts, plaza planters and rooftop skylines.", size);
            MakeMap(GameIds.Maps.Snowbase, "Snowbase", "Snowbound military outpost: snow-packed lanes, steel-clad barracks, snow barriers and four corner watchtowers.", size);
            MakeMap(GameIds.Maps.Port, "Port", "Sea port container yard: stacked shipping containers, gantry cranes, cargo lanes and two blast-walled quays.", size);
            MakeMap(GameIds.Maps.Mansion, "Mansion", "Walled garden estate: clipped hedge maze, stone colonnades, fountains and two gravel bomb courts.", size);
            MakeMap(GameIds.Maps.Metro, "Metro", "Underground metro station: tiled platform spine, steel pillars, overhead lamp beams and two service alcoves.", size);
        }

        private static void MakeMap(string id, string name, string desc, Vector2 size)
        {
            var path = $"Assets/_Project/Resources/Config/Maps/Map_{id}.asset";
            var asset = AssetDatabase.LoadAssetAtPath<MapData>(path);
            if (asset == null) { asset = ScriptableObject.CreateInstance<MapData>(); AssetDatabase.CreateAsset(asset, path); }
            asset.id = id; asset.displayName = name; asset.description = desc; asset.sceneName = GameIds.Scenes.Match(id); asset.mapSizeMeters = size;
            EditorUtility.SetDirty(asset);
        }

        private static void CreateModes()
        {
            MakeMode(GameIds.Modes.Competitive5v5, "Competitive 5v5", GameModeType.Competitive5v5, 5, 8, 115f, 15f, 50, 1500f, true, false, 0f, "Bomb defusal, round-based competitive mode (local/bots until real netcode is integrated).");
            MakeMode(GameIds.Modes.TeamDeathmatch, "Team Deathmatch", GameModeType.TeamDeathmatch, 5, 0, 0f, 0f, 50, 600f, false, true, 3f, "Two teams, respawns, score limit.");
            MakeMode(GameIds.Modes.FreeForAll, "Free For All", GameModeType.FreeForAll, 1, 0, 0f, 0f, 30, 600f, false, true, 3f, "Everyone vs everyone.");
            MakeMode(GameIds.Modes.SniperDuel, "Sniper Duel", GameModeType.SniperDuel, 5, 0, 0f, 0f, 40, 600f, false, true, 3f, "Sniper-focused mode.");
            MakeMode(GameIds.Modes.TrainingBots, "Training with Bots", GameModeType.TrainingBots, 5, 0, 0f, 0f, 30, 900f, false, true, 2f, "Practice against bots.");
            MakeMode(GameIds.Modes.Duel2v2, "Duel 2v2", GameModeType.Duel2v2, 2, 8, 90f, 10f, 20, 900f, true, false, 0f, "2v2 round mode.");
        }

        private static void MakeMode(string id, string name, GameModeType type, int teamSize, int roundsToWin, float roundTime, float buyTime, int scoreLimit, float matchTime, bool bomb, bool respawn, float respawnDelay, string desc)
        {
            var path = $"Assets/_Project/Resources/Config/Modes/Mode_{id}.asset";
            var asset = AssetDatabase.LoadAssetAtPath<GameModeData>(path);
            if (asset == null) { asset = ScriptableObject.CreateInstance<GameModeData>(); AssetDatabase.CreateAsset(asset, path); }
            asset.id = id; asset.displayName = name; asset.modeType = type; asset.teamSize = teamSize;
            asset.roundsToWin = roundsToWin; asset.roundTimeSeconds = roundTime; asset.buyTimeSeconds = buyTime;
            asset.scoreLimit = scoreLimit; asset.matchTimeSeconds = matchTime; asset.useBomb = bomb;
            asset.respawnEnabled = respawn; asset.respawnDelay = respawnDelay; asset.description = desc;
            asset.allowBots = true; asset.localOnly = true;
            EditorUtility.SetDirty(asset);
        }
    }
}
#endif
