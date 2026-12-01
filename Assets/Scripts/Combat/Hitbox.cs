using System.Collections.Generic;
using Sandbound.Audio;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Combat
{
    public sealed class Hitbox : MonoBehaviour
    {
        [SerializeField] private CombatFeedbackChannel feedbackChannel;
        [SerializeField] private VFXChannel vfxChannel;

        private readonly List<Collider2D> overlapResults = new List<Collider2D>(16);
        private readonly HashSet<IDamageable> hitTargets = new HashSet<IDamageable>();
        private IDamageable ownerDamageable;
        private ContactFilter2D contactFilter;

        private void Awake()
        {
            ownerDamageable = GetComponentInParent<IDamageable>();
            contactFilter = new ContactFilter2D
            {
                useLayerMask = true,
                useTriggers = true
            };
        }

        public void BeginSwing()
        {
            hitTargets.Clear();
        }

        public bool EvaluateHits(
            Vector2 worldCenter,
            Vector2 size,
            int facingDirection,
            in DamageInfo baseDamage,
            LayerMask targetLayers)
        {
            contactFilter.layerMask = targetLayers;
            int hitCount = Physics2D.OverlapBox(worldCenter, size, 0f, contactFilter, overlapResults);

            bool anyHitSucceeded = false;
            int dir = facingDirection >= 0 ? 1 : -1;

            for (int i = 0; i < hitCount; i++)
            {
                Collider2D col = overlapResults[i];
                if (col == null)
                {
                    continue;
                }

                IDamageable target = col.TryGetComponent<Hurtbox>(out Hurtbox hurtbox)
                    ? hurtbox.Owner
                    : col.GetComponentInParent<IDamageable>();

                if (target == null || !target.IsAlive || ReferenceEquals(target, ownerDamageable))
                {
                    continue;
                }

                if (!hitTargets.Add(target))
                {
                    continue;
                }

                Vector2 directionalKnockback = new Vector2(baseDamage.Knockback.x * dir, baseDamage.Knockback.y);
                DamageInfo resolvedDamage = new DamageInfo(
                    baseDamage.Amount,
                    directionalKnockback,
                    col.ClosestPoint(worldCenter),
                    baseDamage.Attacker,
                    baseDamage.HitStopDuration,
                    baseDamage.ScreenShakeIntensity);

                if (target.TakeDamage(resolvedDamage))
                {
                    anyHitSucceeded = true;
                    vfxChannel?.Raise(VFXKind.HitSpark, resolvedDamage.HitPoint);
                }
            }

            if (anyHitSucceeded)
            {
                AudioManager.Instance?.PlaySfx(SfxKind.HitImpact);
                if (baseDamage.HitStopDuration > 0f || baseDamage.ScreenShakeIntensity > 0f)
                {
                    feedbackChannel?.Raise(baseDamage.HitStopDuration, baseDamage.ScreenShakeIntensity);
                }
            }

            return anyHitSucceeded;
        }
    }
}
