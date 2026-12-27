using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Audio;
using IronFront.Core;
using IronFront.Data;

namespace IronFront.Audio
{
    /// <summary>
    /// Central audio playback and volume control.
    /// Pooled 3D one-shots (no per-shot GameObject allocation), surface-aware
    /// footsteps/impacts, weapon/UI/stinger helpers, music and per-map ambience.
    /// Clip data lives in Resources/Config/AudioLibrary.asset (built by
    /// IronFront &gt; Setup &gt; Audio Setup from the generated WAV library).
    /// </summary>
    public class AudioService : MonoBehaviour
    {
        [Header("Mixer (optional)")]
        public AudioMixer mixer;
        public string masterParam = "MasterVol";
        public string musicParam = "MusicVol";
        public string sfxParam = "SfxVol";
        public string ambienceParam = "AmbienceVol";
        public string voiceParam = "VoiceVol";

        [Header("Sources")]
        public AudioSource musicSource;
        public AudioSource uiSource;
        public AudioSource ambienceSource;

        [Header("Library")]
        public AudioLibrary library;

        [Header("Pooling")]
        [Tooltip("Number of reusable 3D one-shot sources. Extra simultaneous requests steal the oldest slot.")]
        public int sfxPoolSize = 24;

        private readonly List<AudioSource> _pool = new();
        private int _poolCursor;
        private AudioClip _currentMusic;
        private AudioClip _currentAmbience;

        public AudioLibrary Library => library;

        private void Awake()
        {
            EnsureInit();
        }

        private void EnsureInit()
        {
            if (musicSource == null) musicSource = CreateSource("MusicSource", loop: true, spatial: 0f);
            if (uiSource == null) uiSource = CreateSource("UISource", loop: false, spatial: 0f);
            if (ambienceSource == null) ambienceSource = CreateSource("AmbienceSource", loop: true, spatial: 0f);
            if (library == null) library = Resources.Load<AudioLibrary>("Config/AudioLibrary");
            if (_pool.Count == 0) BuildPool();
        }

        private AudioSource CreateSource(string name, bool loop, float spatial)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var src = go.AddComponent<AudioSource>();
            src.loop = loop;
            src.spatialBlend = spatial;
            src.playOnAwake = false;
            return src;
        }

        private void BuildPool()
        {
            int count = Mathf.Clamp(sfxPoolSize, 4, 64);
            for (int i = 0; i < count; i++)
            {
                var go = new GameObject("SfxPool_" + i);
                go.transform.SetParent(transform, false);
                var src = go.AddComponent<AudioSource>();
                src.playOnAwake = false;
                src.loop = false;
                src.spatialBlend = 1f;
                src.dopplerLevel = 0f;
                src.rolloffMode = AudioRolloffMode.Linear;
                src.minDistance = 2.5f;
                src.maxDistance = 38f;
                _pool.Add(src);
            }
        }

        public void ApplyVolumes(PlayerSettingsData s)
        {
            AudioListener.volume = Mathf.Clamp01(s.masterVolume);
            SetMixer(masterParam, s.masterVolume);
            SetMixer(musicParam, s.musicVolume);
            SetMixer(sfxParam, s.sfxVolume);
            SetMixer(ambienceParam, s.ambienceVolume);
            SetMixer(voiceParam, s.voiceVolume);
        }

        private void SetMixer(string param, float linear)
        {
            if (mixer == null || string.IsNullOrEmpty(param)) return;
            float db = linear <= 0.0001f ? -80f : Mathf.Log10(Mathf.Clamp(linear, 0.0001f, 1f)) * 20f;
            mixer.SetFloat(param, db);
        }

        // ------------------------------------------------------------------ UI / 2D
        public void PlayUi(AudioClip clip)
        {
            EnsureInit();
            var c = clip != null ? clip : (library != null ? library.uiClick : null);
            if (c != null && uiSource != null) uiSource.PlayOneShot(c);
        }

        public void PlayUiClick(float volume = 0.8f)
        {
            EnsureInit();
            if (library?.uiClick != null) uiSource.PlayOneShot(library.uiClick, volume);
        }

        public void PlayUiOpen(float volume = 0.8f)
        {
            EnsureInit();
            if (library?.uiOpen != null) uiSource.PlayOneShot(library.uiOpen, volume);
        }

        public void PlayUiSelect(float volume = 0.85f)
        {
            EnsureInit();
            if (library?.uiSelect != null) uiSource.PlayOneShot(library.uiSelect, volume);
        }

        public void PlayVictory(float volume = 0.9f)
        {
            EnsureInit();
            if (library?.victory != null) uiSource.PlayOneShot(library.victory, volume);
        }

        public void PlayDefeat(float volume = 0.9f)
        {
            EnsureInit();
            if (library?.defeat != null) uiSource.PlayOneShot(library.defeat, volume);
        }

        public void PlayHitMarker()
        {
            EnsureInit();
            if (library?.hitMarker != null) uiSource.PlayOneShot(library.hitMarker, 0.7f);
        }

        /// <summary>Hit feedback stinger: headshot / armored hit / body hit.</summary>
        public void PlayHitZone(HitZone zone, bool armored = false)
        {
            EnsureInit();
            if (library == null || uiSource == null) return;
            AudioClip clip = zone == HitZone.Head ? library.headshot : (armored ? library.armorHit : library.bodyHit);
            if (clip == null) clip = library.hitMarker;
            if (clip != null) uiSource.PlayOneShot(clip, 0.85f);
        }

        // ------------------------------------------------------------------ pooled one-shots
        public void PlaySfxAt(AudioClip clip, Vector3 pos, float volume = 1f, float spatial = 1f)
        {
            PlaySfxAt(clip, pos, volume, spatial, 1f, 2.5f, 38f);
        }

        public void PlaySfxAt(AudioClip clip, Vector3 pos, float volume, float spatial, float pitch, float minDistance, float maxDistance)
        {
            if (clip == null) return;
            EnsureInit();
            if (_pool.Count == 0) return;
            AudioSource src = null;
            for (int i = 0; i < _pool.Count; i++)
            {
                int idx = (_poolCursor + i) % _pool.Count;
                if (!_pool[idx].isPlaying) { src = _pool[idx]; _poolCursor = (idx + 1) % _pool.Count; break; }
            }
            if (src == null)
            {
                src = _pool[_poolCursor];
                _poolCursor = (_poolCursor + 1) % _pool.Count;
            }
            src.Stop();
            src.transform.position = pos;
            src.clip = clip;
            src.volume = Mathf.Clamp01(volume);
            src.spatialBlend = Mathf.Clamp01(spatial);
            src.pitch = Mathf.Max(0.1f, pitch);
            src.minDistance = Mathf.Max(0.1f, minDistance);
            src.maxDistance = Mathf.Max(src.minDistance + 0.1f, maxDistance);
            src.loop = false;
            src.Play();
        }

        public void PlayWeapon(AudioClip clip, Vector3 pos, float volume = 0.9f, float spatial = 0.25f)
        {
            PlaySfxAt(clip, pos, volume, spatial, 1f, 2f, 45f);
        }

        // ------------------------------------------------------------------ surfaces
        public void PlayFootstep(SurfaceType surface, bool running, Vector3 pos, float volume = 1f)
        {
            EnsureInit();
            var set = library != null ? library.GetSurface(surface) : null;
            if (set == null) return;
            var clips = running ? set.run : set.walk;
            if (clips == null || clips.Length == 0) clips = set.walk;
            if (clips == null || clips.Length == 0) return;
            var clip = clips[Random.Range(0, clips.Length)];
            // Local player footsteps: mostly 2D with a touch of spatial colour.
            PlaySfxAt(clip, pos, volume * (running ? 0.62f : 0.5f), 0.3f, Random.Range(0.94f, 1.07f), 2f, 24f);
        }

        public void PlayJump(SurfaceType surface, Vector3 pos, float volume = 1f)
        {
            PlaySurfaceClip(surface, 2, pos, volume * 0.7f, 1f);
        }

        public void PlayLand(SurfaceType surface, Vector3 pos, float strength = 1f)
        {
            PlaySurfaceClip(surface, 3, pos, Mathf.Lerp(0.55f, 0.95f, Mathf.Clamp01(strength)), 1f);
        }

        /// <summary>Bullet impact tick: reuses the surface land sample, pitched up, low volume 3D.</summary>
        public void PlaySurfaceImpact(SurfaceType surface, Vector3 pos, float volume = 0.55f)
        {
            PlaySurfaceClip(surface, 3, pos, volume, Random.Range(1.18f, 1.38f), 1f, 3.5f, 26f);
        }

        private void PlaySurfaceClip(SurfaceType surface, int which, Vector3 pos, float volume, float pitch,
            float spatial = 0.75f, float minDistance = 2f, float maxDistance = 30f)
        {
            EnsureInit();
            var set = library != null ? library.GetSurface(surface) : null;
            if (set == null) return;
            AudioClip[] clips = null;
            if (which == 2) clips = set.jump;
            else if (which == 3) clips = set.land;
            if (clips == null || clips.Length == 0) return;
            PlaySfxAt(clips[Random.Range(0, clips.Length)], pos, volume, spatial, pitch, minDistance, maxDistance);
        }

        // ------------------------------------------------------------------ bomb / grenades
        public void PlayBombPlant(Vector3 pos, float volume = 1f)
        {
            PlayLibrary3D(library?.bombPlant, pos, volume);
        }

        public void PlayBombDefuse(Vector3 pos, float volume = 1f)
        {
            PlayLibrary3D(library?.bombDefuse, pos, volume);
        }

        public void PlayBombTick(Vector3 pos, float volume = 0.85f)
        {
            PlayLibrary3D(library?.bombTick, pos, volume);
        }

        public void PlayBombExplosion(Vector3 pos, float volume = 1f)
        {
            PlayLibrary3D(library?.bombExplosion, pos, volume);
        }

        public void PlayGrenadeThrow(Vector3 pos, float volume = 0.85f)
        {
            PlayLibrary3D(library?.grenadeThrow, pos, volume);
        }

        public void PlayGrenadeExplode(Vector3 pos, float volume = 1f)
        {
            PlayLibrary3D(library?.grenadeExplode, pos, volume);
        }

        public void PlaySmokeStart(Vector3 pos, float volume = 0.9f)
        {
            PlayLibrary3D(library?.smokeStart, pos, volume);
        }

        public void PlayFlashBang(Vector3 pos, float volume = 1f)
        {
            PlayLibrary3D(library?.flashBang, pos, volume);
        }

        private void PlayLibrary3D(AudioClip clip, Vector3 pos, float volume)
        {
            if (clip == null) return;
            PlaySfxAt(clip, pos, volume, 1f, 1f, 3f, 55f);
        }

        // ------------------------------------------------------------------ music / ambience
        public void PlayMusic(AudioClip clip)
        {
            EnsureInit();
            if (musicSource == null) return;
            if (clip == _currentMusic && clip != null && musicSource.isPlaying) return;
            _currentMusic = clip;
            musicSource.loop = true;
            musicSource.clip = clip;
            if (clip != null) { musicSource.volume = 0.75f; musicSource.Play(); }
            else musicSource.Stop();
        }

        public void PlayMusicByKey(string key)
        {
            EnsureInit();
            if (library == null) return;
            if (string.Equals(key, "menuMusic", System.StringComparison.OrdinalIgnoreCase)) PlayMusic(library.menuMusic);
            else if (string.Equals(key, "matchMusic", System.StringComparison.OrdinalIgnoreCase)) PlayMusic(library.matchMusic);
            else PlayMusic(null);
        }

        public void PlayMenuMusic() => PlayMusicByKey("menuMusic");
        public void PlayMatchMusic() => PlayMusicByKey("matchMusic");

        public void StopMusic()
        {
            EnsureInit();
            _currentMusic = null;
            if (musicSource != null) musicSource.Stop();
        }

        public void PlayAmbience(AudioClip clip)
        {
            EnsureInit();
            if (ambienceSource == null) return;
            if (clip == _currentAmbience && clip != null && ambienceSource.isPlaying) return;
            _currentAmbience = clip;
            ambienceSource.loop = true;
            ambienceSource.clip = clip;
            if (clip != null) { ambienceSource.volume = 0.65f; ambienceSource.Play(); }
            else ambienceSource.Stop();
        }

        public void PlayAmbienceForMap(string mapId)
        {
            EnsureInit();
            AudioClip clip = library != null ? library.GetAmbience(mapId) : null;
            if (clip == null) { StopAmbience(); return; }
            PlayAmbience(clip);
        }

        public void StopAmbience()
        {
            EnsureInit();
            _currentAmbience = null;
            if (ambienceSource != null) ambienceSource.Stop();
        }
    }
}
