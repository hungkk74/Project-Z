using UnityEngine;

namespace Sandbound.Combat
{
    public sealed class HitFlashFeedback : MonoBehaviour
    {
        [SerializeField] private Health targetHealth;
        [SerializeField] private SpriteRenderer spriteRenderer;
        [SerializeField] private Color flashColor = Color.white;
        [SerializeField, Min(0.02f)] private float flashDuration = 0.08f;

        private Color originalColor = Color.white;
        private float flashTimer;

        private void Awake()
        {
            if (targetHealth == null)
            {
                targetHealth = GetComponentInParent<Health>();
            }

            if (spriteRenderer == null)
            {
                spriteRenderer = GetComponentInChildren<SpriteRenderer>();
            }

            if (spriteRenderer != null)
            {
                originalColor = spriteRenderer.color;
            }
        }

        private void OnEnable()
        {
            if (targetHealth != null)
            {
                targetHealth.OnDamaged += HandleDamaged;
            }
        }

        private void OnDisable()
        {
            if (targetHealth != null)
            {
                targetHealth.OnDamaged -= HandleDamaged;
            }

            if (spriteRenderer != null)
            {
                spriteRenderer.color = originalColor;
            }

            flashTimer = 0f;
        }

        private void Update()
        {
            if (flashTimer <= 0f || spriteRenderer == null)
            {
                return;
            }

            flashTimer -= Time.deltaTime;
            if (flashTimer <= 0f)
            {
                spriteRenderer.color = originalColor;
            }
        }

        private void HandleDamaged(DamageInfo _)
        {
            if (spriteRenderer == null)
            {
                return;
            }

            spriteRenderer.color = flashColor;
            flashTimer = flashDuration;
        }
    }
}
