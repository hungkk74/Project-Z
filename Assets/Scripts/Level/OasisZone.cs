using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Level
{
    [RequireComponent(typeof(Collider2D))]
    public sealed class OasisZone : MonoBehaviour
    {
        [SerializeField, Min(1f)] private float hydrationRegenPerSecond = 30f;

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerHydration hydration))
            {
                hydration.EnterOasis(hydrationRegenPerSecond);
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerHydration hydration))
            {
                hydration.ExitOasis();
            }
        }
    }
}
