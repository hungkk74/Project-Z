using Sandbound.Data;
using Sandbound.Player;
using Sandbound.UI;
using UnityEngine;

namespace Sandbound.Items
{
    [RequireComponent(typeof(Collider2D))]
    public sealed class NPCInteractable : MonoBehaviour, IInteractable
    {
        [SerializeField] private string npcName = "Sera";
        [SerializeField] private DialogueData primaryDialogue;
        [SerializeField] private DialogueController dialogueController;

        public string InteractionPrompt => $"[F] Nói chuyện với {npcName}";

        private void Awake()
        {
            Collider2D col = GetComponent<Collider2D>();
            col.isTrigger = true;
        }

        public bool CanInteract(PlayerController player)
        {
            return player != null && primaryDialogue != null && dialogueController != null;
        }

        public void Interact(PlayerController player)
        {
            if (CanInteract(player))
            {
                dialogueController.StartDialogue(primaryDialogue);
            }
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player) && CanInteract(player))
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
