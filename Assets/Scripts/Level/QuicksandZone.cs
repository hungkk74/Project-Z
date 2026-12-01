using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Level
{
    [RequireComponent(typeof(Collider2D))]
    public sealed class QuicksandZone : MonoBehaviour
    {
        [SerializeField, Range(0.15f, 1f)] private float speedMultiplier = 0.42f;
        [SerializeField, Min(0f)] private float sinkSpeed = 1.6f;

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.EnterQuicksand(speedMultiplier, sinkSpeed);
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.ExitQuicksand();
            }
        }
    }
}
