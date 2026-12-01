using System;
using Sandbound.Audio;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Combat
{
    [RequireComponent(typeof(Rigidbody2D), typeof(Collider2D))]
    public sealed class Projectile : MonoBehaviour
    {
        [SerializeField] private CombatFeedbackChannel feedbackChannel;
        [SerializeField] private VFXChannel vfxChannel;

        private Rigidbody2D rb;
        private Collider2D projectileCollider;
        private DamageInfo baseDamage;
        private LayerMask targetLayers;
        private LayerMask obstacleLayers;
        private Action<Projectile> returnToPool;
        private float remainingLifetime;
        private bool hasFinished;
        private int moveDirection = 1;

        private Vector2 Velocity
        {
            get
            {
#if UNITY_6000_0_OR_NEWER
                return rb.linearVelocity;
#else
                return rb.velocity;
#endif
            }
            set
            {
#if UNITY_6000_0_OR_NEWER
                rb.linearVelocity = value;
#else
                rb.velocity = value;
#endif
            }
        }

        private void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            projectileCollider = GetComponent<Collider2D>();

            rb.gravityScale = 0f;
            rb.freezeRotation = true;
            projectileCollider.isTrigger = true;
        }

        public void Launch(
            Vector2 position,
            int direction,
            float speed,
            float lifetime,
            in DamageInfo damage,
            LayerMask hitTargetLayers,
            LayerMask hitObstacleLayers,
            Action<Projectile> onReturnToPool)
        {
            moveDirection = direction >= 0 ? 1 : -1;
            transform.position = position;

            Vector3 scale = transform.localScale;
            scale.x = Mathf.Abs(scale.x) * moveDirection;
            transform.localScale = scale;

            baseDamage = damage;
            targetLayers = hitTargetLayers;
            obstacleLayers = hitObstacleLayers;
            returnToPool = onReturnToPool;
            remainingLifetime = lifetime;
            hasFinished = false;

            Velocity = new Vector2(moveDirection * speed, 0f);
        }

        private void Update()
        {
            if (hasFinished)
            {
                return;
            }

            remainingLifetime -= Time.deltaTime;
            if (remainingLifetime <= 0f)
            {
                Finish();
            }
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (hasFinished)
            {
                return;
            }

            int otherMask = 1 << other.gameObject.layer;

            if ((targetLayers.value & otherMask) != 0)
            {
                IDamageable target = other.TryGetComponent<Hurtbox>(out Hurtbox hurtbox)
                    ? hurtbox.Owner
                    : other.GetComponentInParent<IDamageable>();

                if (target != null && target.IsAlive)
                {
                    Vector2 directionalKnockback = new Vector2(baseDamage.Knockback.x * moveDirection, baseDamage.Knockback.y);
                    DamageInfo hitInfo = new DamageInfo(
                        baseDamage.Amount,
                        directionalKnockback,
                        other.ClosestPoint(transform.position),
                        baseDamage.Attacker,
                        baseDamage.HitStopDuration,
                        baseDamage.ScreenShakeIntensity);

                    if (target.TakeDamage(hitInfo))
                    {
                        vfxChannel?.Raise(VFXKind.HitSpark, hitInfo.HitPoint);
                        AudioManager.Instance?.PlaySfx(SfxKind.HitImpact);
                        if (hitInfo.HitStopDuration > 0f || hitInfo.ScreenShakeIntensity > 0f)
                        {
                            feedbackChannel?.Raise(hitInfo.HitStopDuration, hitInfo.ScreenShakeIntensity);
                        }

                        Finish();
                        return;
                    }
                }
            }

            if ((obstacleLayers.value & otherMask) != 0)
            {
                Finish();
            }
        }

        private void Finish()
        {
            if (hasFinished)
            {
                return;
            }

            hasFinished = true;
            Velocity = Vector2.zero;

            if (returnToPool != null)
            {
                Action<Projectile> callback = returnToPool;
                returnToPool = null;
                callback.Invoke(this);
            }
            else
            {
                Destroy(gameObject);
            }
        }
    }
}
