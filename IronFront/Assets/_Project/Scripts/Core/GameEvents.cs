using System;

namespace IronFront.Core
{
    /// <summary>Simple global event bus for decoupled UI/gameplay notifications.</summary>
    public static class GameEvents
    {
        public static event Action<float, float> HealthChanged; // current, max
        public static event Action<float, float> ArmorChanged;  // current, max
        public static event Action<int, int> AmmoChanged;       // mag, reserve
        public static event Action<string> WeaponChanged;        // weapon id
        public static event Action<string> HitMarker;           // zone
        public static event Action<float> DamageTaken;           // amount
        public static event Action<bool> BleedingChanged;
        public static event Action<HitZone, LimbState> LimbChanged;
        public static event Action<string> MatchMessage;
        public static event Action<TeamId, int> ScoreChanged;
        public static event Action<MatchState> MatchStateChanged;
        public static event Action PlayerDied;
        public static event Action PlayerSpawned;

        public static void RaiseHealthChanged(float c, float m) => HealthChanged?.Invoke(c, m);
        public static void RaiseArmorChanged(float c, float m) => ArmorChanged?.Invoke(c, m);
        public static void RaiseAmmoChanged(int mag, int reserve) => AmmoChanged?.Invoke(mag, reserve);
        public static void RaiseWeaponChanged(string id) => WeaponChanged?.Invoke(id);
        public static void RaiseHitMarker(string zone) => HitMarker?.Invoke(zone);
        public static void RaiseDamageTaken(float amount) => DamageTaken?.Invoke(amount);
        public static void RaiseBleedingChanged(bool bleeding) => BleedingChanged?.Invoke(bleeding);
        public static void RaiseLimbChanged(HitZone zone, LimbState state) => LimbChanged?.Invoke(zone, state);
        public static void RaiseMatchMessage(string msg) => MatchMessage?.Invoke(msg);
        public static void RaiseScoreChanged(TeamId team, int score) => ScoreChanged?.Invoke(team, score);
        public static void RaiseMatchStateChanged(MatchState state) => MatchStateChanged?.Invoke(state);
        public static void RaisePlayerDied() => PlayerDied?.Invoke();
        public static void RaisePlayerSpawned() => PlayerSpawned?.Invoke();

        public static void ClearAll()
        {
            HealthChanged = null; ArmorChanged = null; AmmoChanged = null; WeaponChanged = null;
            HitMarker = null; DamageTaken = null; BleedingChanged = null; LimbChanged = null;
            MatchMessage = null; ScoreChanged = null; MatchStateChanged = null; PlayerDied = null; PlayerSpawned = null;
        }
    }
}
