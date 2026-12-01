using Sandbound.Core;
using Sandbound.Items;
using Sandbound.Player;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Sandbound.Level
{
    public enum HubInteractAction
    {
        OpenUpgradeBench,
        StartDesertRun
    }

    [RequireComponent(typeof(Collider2D))]
    public sealed class HubInteractable : MonoBehaviour, IInteractable
    {
        [SerializeField] private HubInteractAction action = HubInteractAction.StartDesertRun;
        [SerializeField] private string prompt = "[F] Tiến vào Sa Mạc Kharsa";
        [SerializeField] private string runSceneName = "DesertRun";
        [SerializeField] private GameObject upgradeBenchPanel;
        [SerializeField] private ProgressionManager progression;

        public string InteractionPrompt => prompt;

        private void Awake()
        {
            GetComponent<Collider2D>().isTrigger = true;
        }

        public bool CanInteract(PlayerController player) => player != null;

        public void Interact(PlayerController player)
        {
            if (action == HubInteractAction.OpenUpgradeBench)
            {
                if (upgradeBenchPanel != null)
                {
                    upgradeBenchPanel.SetActive(!upgradeBenchPanel.activeSelf);
                }
            }
            else
            {
                progression?.SaveProgress();
                if (!string.IsNullOrEmpty(runSceneName))
                {
                    SceneManager.LoadScene(runSceneName);
                }
            }
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.SetNearbyInteractable(this);
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.ClearNearbyInteractable(this);
            }
        }
    }
}
