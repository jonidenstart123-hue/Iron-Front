namespace IronFront.Core
{
    public static class GameIds
    {
        public static class Teams
        {
            public const string CT = "CT";
            public const string T = "T";
        }

        public static class Agents
        {
            public const string Viper = "Viper";
            public const string Ghost = "Ghost";
            public const string Ranger = "Ranger";
            public const string Falcon = "Falcon";
            public const string Titan = "Titan";
            public const string Shadow = "Shadow";
            public const string Rogue = "Rogue";
            public const string Nomad = "Nomad";
            public const string Hunter = "Hunter";
            public const string Reaper = "Reaper";

            public static readonly string[] CT = { Viper, Ghost, Ranger, Falcon, Titan };
            public static readonly string[] T = { Shadow, Rogue, Nomad, Hunter, Reaper };
            public static readonly string[] All = { Viper, Ghost, Ranger, Falcon, Titan, Shadow, Rogue, Nomad, Hunter, Reaper };
        }

        public static class Weapons
        {
            public const string AKR = "AKR";
            public const string M4 = "M4";
            public const string M4A1 = "M4A1";
            public const string FAMAS = "FAMAS";
            public const string DesertEagle = "DesertEagle";
            public const string USP = "USP";
            public const string G22 = "G22";
            public const string P350 = "P350";
            public const string UMP45 = "UMP45";
            public const string MP5 = "MP5";
            public const string MP7 = "MP7";
            public const string P90 = "P90";
            public const string AWM = "AWM";
            public const string M40 = "M40";
            public const string M110 = "M110";
            public const string Karambit = "Karambit";
            public const string Butterfly = "Butterfly";
            public const string M9 = "M9";
            public const string Kunai = "Kunai";
            public const string FragGrenade = "FragGrenade";
            public const string SmokeGrenade = "SmokeGrenade";
            public const string FlashGrenade = "FlashGrenade";

            public static readonly string[] All =
            {
                AKR, M4, M4A1, FAMAS,
                DesertEagle, USP, G22, P350,
                UMP45, MP5, MP7, P90,
                AWM, M40, M110,
                Karambit, Butterfly, M9, Kunai,
                FragGrenade, SmokeGrenade, FlashGrenade
            };
        }

        public static class Maps
        {
            public const string Sandstone = "Sandstone";
            public const string Mirage = "Mirage";
            public const string DustTown = "DustTown";
            public const string Terminal = "Terminal";
            public const string Factory = "Factory";
            public const string Downtown = "Downtown";
            public const string Snowbase = "Snowbase";
            public const string Port = "Port";
            public const string Mansion = "Mansion";
            public const string Metro = "Metro";

            public static readonly string[] All = { Sandstone, Mirage, DustTown, Terminal, Factory, Downtown, Snowbase, Port, Mansion, Metro };
        }

        public static class Modes
        {
            public const string Competitive5v5 = "Competitive5v5";
            public const string TeamDeathmatch = "TeamDeathmatch";
            public const string FreeForAll = "FreeForAll";
            public const string SniperDuel = "SniperDuel";
            public const string TrainingBots = "TrainingBots";
            public const string Duel2v2 = "Duel2v2";

            public static readonly string[] All = { Competitive5v5, TeamDeathmatch, FreeForAll, SniperDuel, TrainingBots, Duel2v2 };
        }

        public static class Scenes
        {
            public const string Boot = "Boot";
            public const string MainMenu = "MainMenu";
            public static string Match(string mapId) => $"Match_{mapId}";
        }
    }
}
