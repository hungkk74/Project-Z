using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Level
{
    [RequireComponent(typeof(Collider2D))]
    public sealed class ShelterZone : MonoBehaviour
    {
        private void OnTriggerEnter2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.EnterShelter();
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.ExitShelter();
            }
        }
    }
}
