using Sandbound.Combat;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class FireBeetle : EnemyBase
    {
        private enum BeetleMode { Patrol, Charge, IgniteTelegraph }

        [Header("Explosive Beetle")]
        [SerializeField] private Hitbox explosionHitbox;
        [SerializeField, Min(0.3f)] private float igniteRange = 1.45f;
        [SerializeField, Min(0.1f)] private float fuseDuration = 0.6f;
        [SerializeField] private Vector2 explosionSize = new Vector2(3.2f, 2.4f);

        private BeetleMode mode = BeetleMode.Patrol;
        private float fuseTimer;

        protected override void TickAI()
        {
            switch (mode)
            {
                case BeetleMode.Patrol:
                    if (TryDetectPlayer())
                    {
                        mode = BeetleMode.Charge;
                        return;
                    }

                    if (!HasGroundAhead() || IsHittingWall())
                    {
                        SetFacing(-FacingDirection);
                    }

                    SetVelocityX(FacingDirection * enemyData.patrolSpeed);
                    break;

                case BeetleMode.Charge:
                    if (!HasValidTarget())
                    {
                        mode = BeetleMode.Patrol;
                        return;
                    }

                    float dx = Target.position.x - transform.position.x;
                    SetFacing(dx >= 0f ? 1 : -1);

                    if (Vector2.Distance(transform.position, Target.position) <= igniteRange)
                    {
                        mode = BeetleMode.IgniteTelegraph;
                        fuseTimer = fuseDuration;
                        SetTelegraphVisual(true);
                        SetVelocityX(0f);
                        return;
                    }

                    if (!HasGroundAhead() || IsHittingWall())
                    {
                        SetVelocityX(0f);
                        return;
                    }

                    SetVelocityX(FacingDirection * enemyData.chaseSpeed);
                    break;

                case BeetleMode.IgniteTelegraph:
                    SetVelocityX(0f);
                    fuseTimer -= Time.fixedDeltaTime;
                    if (fuseTimer <= 0f)
                    {
                        Explode();
                    }
                    break;
            }
        }

        protected override void OnDamagedReceived(DamageInfo damageInfo, bool poiseBroken)
        {
            SetVelocity(damageInfo.Knockback);
        }

        private void Explode()
        {
            if (explosionHitbox != null)
            {
                explosionHitbox.BeginSwing();
                DamageInfo blast = new DamageInfo(
                    enemyData.attackDamage,
                    enemyData.attackKnockback,
                    transform.position,
                    gameObject,
                    enemyData.hitStopOnPlayerHit,
                    enemyData.screenShakeOnPlayerHit);
                explosionHitbox.EvaluateHits(transform.position, explosionSize, FacingDirection, blast, playerHurtboxLayer);
            }

            EnemyHealth?.ApplyPassiveDrainDamage(EnemyHealth.MaxHealth + 999);
        }
    }
}
