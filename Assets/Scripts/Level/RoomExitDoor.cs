using UnityEngine;

namespace Sandbound.Level
{
    public sealed class RoomExitDoor : MonoBehaviour
    {
        [SerializeField] private Collider2D blockingCollider;
        [SerializeField] private SpriteRenderer doorVisual;
        [SerializeField] private Color lockedColor = new Color(0.85f, 0.25f, 0.2f, 1f);
        [SerializeField] private Color unlockedColor = new Color(0.2f, 0.9f, 0.65f, 1f);

        public bool IsUnlocked { get; private set; }

        public void SetLocked(bool locked)
        {
            IsUnlocked = !locked;
            if (blockingCollider != null)
            {
                blockingCollider.enabled = locked;
            }

            if (doorVisual != null)
            {
                doorVisual.color = locked ? lockedColor : unlockedColor;
            }
        }
    }
}
