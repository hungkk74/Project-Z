using Sandbound.Audio;
using Sandbound.Core;
using Sandbound.Data;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace Sandbound.UI
{
    public sealed class MenuController : MonoBehaviour
    {
        [Header("Panels")]
        [SerializeField] private GameObject pausePanel;
        [SerializeField] private GameObject deathPanel;
        [SerializeField] private TMP_Text deathCrystalsText;

        [Header("Scene Navigation")]
        [SerializeField] private string introCutsceneSceneName = "Chapter1Intro";
        [SerializeField] private string hubSceneName = "HubCamp";
        [SerializeField] private string mainMenuSceneName = "MainMenu";
        [SerializeField] private bool allowPauseToggle = true;

        [Header("Optional Progression")]
        [SerializeField] private ProgressionManager progression;

        private void Awake()
        {
            if (pausePanel != null) pausePanel.SetActive(false);
            if (deathPanel != null) deathPanel.SetActive(false);
        }

        private void Update()
        {
            if (!allowPauseToggle || (deathPanel != null && deathPanel.activeSelf))
            {
                return;
            }

            if (Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame)
            {
                TogglePause();
            }
        }

        public void StartNewGame()
        {
            AudioManager.Instance?.PlaySfx(SfxKind.UiClick);
            SaveSystem.DeleteSave();
            GameManager.Instance?.SetPaused(false);
            if (!string.IsNullOrEmpty(introCutsceneSceneName))
            {
                SceneManager.LoadScene(introCutsceneSceneName);
            }
        }

        public void ContinueGame()
        {
            AudioManager.Instance?.PlaySfx(SfxKind.UiClick);
            GameManager.Instance?.SetPaused(false);
            if (!string.IsNullOrEmpty(hubSceneName))
            {
                SceneManager.LoadScene(hubSceneName);
            }
        }

        public void TogglePause()
        {
            bool nextPaused = GameManager.Instance == null || GameManager.Instance.CurrentState != GameState.Paused;
            GameManager.Instance?.SetPaused(nextPaused);
            if (pausePanel != null)
            {
                pausePanel.SetActive(nextPaused);
            }
        }

        public void ShowDeathScreen(int keptCrystals)
        {
            if (deathPanel != null)
            {
                deathPanel.SetActive(true);
            }

            if (deathCrystalsText != null)
            {
                deathCrystalsText.SetText("Giữ lại {0} Lệ Thủy Tinh", keptCrystals);
            }
        }

        public void ReturnToHub()
        {
            AudioManager.Instance?.PlaySfx(SfxKind.UiClick);
            GameManager.Instance?.SetPaused(false);
            if (!string.IsNullOrEmpty(hubSceneName))
            {
                SceneManager.LoadScene(hubSceneName);
            }
        }

        public void ReturnToMainMenu()
        {
            AudioManager.Instance?.PlaySfx(SfxKind.UiClick);
            GameManager.Instance?.SetPaused(false);
            if (!string.IsNullOrEmpty(mainMenuSceneName))
            {
                SceneManager.LoadScene(mainMenuSceneName);
            }
        }

        public void SetVolumeSettings(float master, float bgm, float sfx)
        {
            AudioManager.Instance?.SetVolumes(master, bgm, sfx);
            if (progression != null && progression.Data != null)
            {
                progression.Data.masterVolume = master;
                progression.Data.bgmVolume = bgm;
                progression.Data.sfxVolume = sfx;
                progression.SaveProgress();
            }
        }

        public void QuitGame()
        {
            AudioManager.Instance?.PlaySfx(SfxKind.UiClick);
            Application.Quit();
        }
    }
}
