namespace IronFront.Core
{
    public enum TeamId { CT, T, None }
    public enum HitZone { Head, Torso, LeftArm, RightArm, LeftLeg, RightLeg }
    public enum WeaponClass { AssaultRifle, Pistol, SMG, Sniper, Knife, Grenade }
    public enum FireMode { Semi, Auto, Bolt, Burst }
    public enum GameModeType { Competitive5v5, TeamDeathmatch, FreeForAll, SniperDuel, TrainingBots, Duel2v2 }
    public enum MatchState { Loading, Warmup, Buy, Live, RoundEnd, MatchEnd, Paused }
    public enum SurfaceType { Concrete, Metal, Wood, Sand, Snow, Dirt, Water, Glass, Default }
    public enum LimbState { Healthy, Injured, Critical }
    public enum ArmorType { None, Light, Heavy }
}
