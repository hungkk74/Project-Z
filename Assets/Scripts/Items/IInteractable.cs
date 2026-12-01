using Sandbound.Player;

namespace Sandbound.Items
{
    public interface IInteractable
    {
        string InteractionPrompt { get; }
        bool CanInteract(PlayerController player);
        void Interact(PlayerController player);
    }
}
