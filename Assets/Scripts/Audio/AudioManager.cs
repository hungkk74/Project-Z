using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Audio
{
    public sealed class AudioManager : MonoBehaviour
    {
        public static AudioManager Instance { get; private set; }

        [Header("Configuration")]
        [SerializeField] private SoundBankData soundBank;
        [SerializeField, Min(2)] private int sfxChannelCount = 8;

        private AudioSource bgmSource;
        private AudioSource[] sfxSources;
        private int nextSfxIndex;

        public float MasterVolume { get; private set; } = 1f;
        public float BgmVolume { get; private set; } = 0.7f;
        public float SfxVolume { get; private set; } = 0.85f;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            DontDestroyOnLoad(gameObject);

            bgmSource = gameObject.AddComponent<AudioSource>();
            bgmSource.loop = true;
            bgmSource.playOnAwake = false;

            sfxSources = new AudioSource[sfxChannelCount];
            for (int i = 0; i < sfxChannelCount; i++)
            {
                AudioSource src = gameObject.AddComponent<AudioSource>();
                src.playOnAwake = false;
                sfxSources[i] = src;
            }

            ApplyVolumes();
        }

        private void OnDestroy()
        {
            if (Instance == this)
            {
                Instance = null;
            }
        }

        public void SetVolumes(float master, float bgm, float sfx)
        {
            MasterVolume = Mathf.Clamp01(master);
            BgmVolume = Mathf.Clamp01(bgm);
            SfxVolume = Mathf.Clamp01(sfx);
            ApplyVolumes();
        }

        public void PlayBgm(AudioClip clip)
        {
            if (clip == null || bgmSource == null || bgmSource.clip == clip)
            {
                return;
            }

            bgmSource.clip = clip;
            bgmSource.Play();
        }

        public void PlaySfx(SfxKind kind, float pitchJitter = 0.06f)
        {
            if (soundBank == null || sfxSources == null || sfxSources.Length == 0)
            {
                return;
            }

            AudioClip clip = soundBank.GetSfxClip(kind);
            if (clip == null)
            {
                return;
            }

            AudioSource src = sfxSources[nextSfxIndex];
            nextSfxIndex = (nextSfxIndex + 1) % sfxSources.Length;

            src.pitch = 1f + Random.Range(-pitchJitter, pitchJitter);
            src.PlayOneShot(clip, SfxVolume * MasterVolume);
        }

        private void ApplyVolumes()
        {
            if (bgmSource != null)
            {
                bgmSource.volume = BgmVolume * MasterVolume;
            }
        }
    }
}
