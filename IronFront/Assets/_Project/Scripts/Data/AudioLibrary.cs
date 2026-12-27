using System;
using System.Collections.Generic;
using UnityEngine;
using IronFront.Core;

namespace IronFront.Data
{
    [Serializable]
    public class SurfaceAudioSet
    {
        public SurfaceType surface;
        public AudioClip[] walk;
        public AudioClip[] run;
        public AudioClip[] jump;
        public AudioClip[] land;
    }

    [Serializable]
    public class AmbienceAudioSet
    {
        public string mapId;
        public AudioClip clip;
    }

    [CreateAssetMenu(menuName = "IronFront/Audio Library", fileName = "AudioLibrary")]
    public class AudioLibrary : ScriptableObject
    {
        [Header("UI")]
        public AudioClip uiClick;
        public AudioClip uiOpen;
        public AudioClip uiSelect;

        [Header("Stingers / feedback")]
        public AudioClip victory;
        public AudioClip defeat;
        public AudioClip hitMarker;
        public AudioClip headshot;
        public AudioClip bodyHit;
        public AudioClip armorHit;

        [Header("Bomb / grenades")]
        public AudioClip bombPlant;
        public AudioClip bombDefuse;
        public AudioClip bombTick;
        public AudioClip bombExplosion;
        public AudioClip grenadeThrow;
        public AudioClip grenadeExplode;
        public AudioClip smokeStart;
        public AudioClip flashBang;

        [Header("Music")]
        public AudioClip menuMusic;
        public AudioClip matchMusic;

        [Header("Ambience per map")]
        public List<AmbienceAudioSet> ambience = new();

        [Header("Footsteps per surface")]
        public List<SurfaceAudioSet> surfaces = new();

        public SurfaceAudioSet GetSurface(SurfaceType type)
        {
            for (int i = 0; i < surfaces.Count; i++)
                if (surfaces[i] != null && surfaces[i].surface == type) return surfaces[i];
            for (int i = 0; i < surfaces.Count; i++)
                if (surfaces[i] != null && surfaces[i].surface == SurfaceType.Default) return surfaces[i];
            return null;
        }

        public AudioClip GetAmbience(string mapId)
        {
            if (string.IsNullOrEmpty(mapId)) return null;
            for (int i = 0; i < ambience.Count; i++)
            {
                var a = ambience[i];
                if (a != null && string.Equals(a.mapId, mapId, StringComparison.OrdinalIgnoreCase)) return a.clip;
            }
            return null;
        }
    }
}
