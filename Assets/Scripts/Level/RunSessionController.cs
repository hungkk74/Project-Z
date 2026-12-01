using Sandbound.Audio;
using Sandbound.Combat;
using Sandbound.Core;
using Sandbound.Data;
using Sandbound.Items;
using Sandbound.Player;
using Sandbound.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Sandbound.Level
{
    public sealed class RunSessionController : MonoBehaviour
    {
        [Header("Core References")]
        [SerializeField] private PlayerController player;
        [SerializeField] private ProgressionManager progression;
        [SerializeField] private BossArenaController bossArena;

        [Header("UI & Audio")]
        [SerializeField] private MenuController menuController;
        [SerializeField] private AudioClip runBgm;
        [SerializeField] private string hubSceneName = "HubCamp";
        [SerializeField] private string endingCutsceneSceneName = "Chapter1Ending";

        private Health playerHealth;
        private CrystalWallet playerWallet;

        private void Awake()
        {
            if (player != null)
            {
                playerHealth = player.GetComponent<Health>();
                playerWallet = player.GetComponent<CrystalWallet>();
            }
        }

        private void OnEnable()
        {
            if (playerHealth != null) playerHealth.OnDied += HandlePlayerDied;
            if (bossArena != null) bossArena.OnChapter1BossVictory += HandleBossVictory;
        }

        private void Start()
        {
            if (progression != null && player != null)
            {
                progression.ApplyToPlayer(player);
                AudioManager.Instance?.SetVolumes(
                    progression.Data.masterVolume,
                    progression.Data.bgmVolume,
                    progression.Data.sfxVolume);
            }

            if (runBgm != null)
            {
                AudioManager.Instance?.PlayBgm(runBgm);
            }
        }

        private void OnDisable()
        {
            if (playerHealth != null) playerHealth.OnDied -= HandlePlayerDied;
            if (bossArena != null) bossArena.OnChapter1BossVictory -= HandleBossVictory;
        }

        public void ReturnToHub()
        {
            GameManager.Instance?.SetPaused(false);
            if (!string.IsNullOrEmpty(hubSceneName))
            {
                SceneManager.LoadScene(hubSceneName);
            }
        }

        private void HandlePlayerDied()
        {
            int keptCrystals = playerWallet != null ? playerWallet.ExtractAllRunCrystals() : 0;
            progression?.DepositRunCrystals(keptCrystals);
            menuController?.ShowDeathScreen(keptCrystals);
        }

        private void HandleBossVictory()
        {
            int keptCrystals = playerWallet != null ? playerWallet.ExtractAllRunCrystals() : 0;
            if (progression != null)
            {
                if (keptCrystals > 0)
                {
                    progression.Data.bankCrystals += keptCrystals;
                }

                progression.Data.chapter1Completed = true;
                progression.Data.seraRescued = true;
                progression.SaveProgress();
            }

            if (!string.IsNullOrEmpty(endingCutsceneSceneName))
            {
                SceneManager.LoadScene(endingCutsceneSceneName);
            }
        }
    }
}
