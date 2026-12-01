using Sandbound.Combat;
using Sandbound.Core;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class VaelArcher : EnemyBase
    {
        private enum ArcherMode { Patrol, Aiming, Recovery, Stagger }

        [Header("Archer Ranged")]
        [SerializeField] private Projectile arrowPrefab;
        [SerializeField, Min(1f)] private float arrowSpeed = 16f;
        [SerializeField, Min(0.2f)] private float arrowLifetime = 2f;
        [SerializeField, Min(0.5f)] private float preferredMinDistance = 3.5f;
        [SerializeField] private Vector2 arrowSpawnOffset = new Vector2(0.55f, 0.1f);

        private PrefabPool<Projectile> arrowPool;
        private ArcherMode mode = ArcherMode.Patrol;
        private float stateTimer;
        private float nextShotReadyTime;

        protected override void Awake()
        {
            base.Awake();
            if (arrowPrefab != null)
            {
                arrowPool = new PrefabPool<Projectile>(arrowPrefab, null, 4, 16);
            }
        }

        private void OnDestroy()
        {
            arrowPool?.Dispose();
        }

        protected override void TickAI()
        {
            switch (mode)
            {
                case ArcherMode.Patrol:
                    TickPatrolOrRetreat();
                    break;

                case ArcherMode.Aiming:
                    SetVelocityX(0f);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        FireArrow();
                        SetTelegraphVisual(false);
                        nextShotReadyTime = Time.time + enemyData.attackCooldown;
                        mode = ArcherMode.Recovery;
                        stateTimer = enemyData.attackRecoveryDuration;
                    }
                    break;

                case ArcherMode.Recovery:
                    SetVelocityX(0f);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = ArcherMode.Patrol;
                    }
                    break;

                case ArcherMode.Stagger:
                    SetVelocityX(Mathf.MoveTowards(Velocity.x, 0f, 18f * Time.fixedDeltaTime));
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = ArcherMode.Patrol;
                    }
                    break;
            }
        }

        protected override void OnDamagedReceived(DamageInfo damageInfo, bool poiseBroken)
        {
            SetVelocity(damageInfo.Knockback);
            if (!poiseBroken)
            {
                return;
            }

            SetTelegraphVisual(false);
            mode = ArcherMode.Stagger;
            stateTimer = enemyData.staggerDuration;
        }

        private void TickPatrolOrRetreat()
        {
            if (TryDetectPlayer())
            {
                float dx = Target.position.x - transform.position.x;
                float absDx = Mathf.Abs(dx);
                SetFacing(dx >= 0f ? 1 : -1);

                if (absDx < preferredMinDistance)
                {
                    int retreatDir = -FacingDirection;
                    SetFacing(retreatDir);
                    if (HasGroundAhead() && !IsHittingWall())
                    {
                        SetVelocityX(retreatDir * enemyData.patrolSpeed);
                        return;
                    }

                    SetFacing(-retreatDir);
                }

                if (absDx <= enemyData.attackRange && Time.time >= nextShotReadyTime)
                {
                    mode = ArcherMode.Aiming;
                    stateTimer = enemyData.attackWindupDuration;
                    SetTelegraphVisual(true);
                    SetVelocityX(0f);
                    return;
                }

                SetVelocityX(0f);
                return;
            }

            if (!HasGroundAhead() || IsHittingWall())
            {
                SetFacing(-FacingDirection);
            }

            SetVelocityX(FacingDirection * enemyData.patrolSpeed);
        }

        private void FireArrow()
        {
            if (arrowPool == null)
            {
                return;
            }

            Vector2 spawnPos = (Vector2)transform.position + new Vector2(arrowSpawnOffset.x * FacingDirection, arrowSpawnOffset.y);
            Projectile arrow = arrowPool.Get(spawnPos, Quaternion.identity);
            DamageInfo dmg = new DamageInfo(
                enemyData.attackDamage,
                enemyData.attackKnockback,
                spawnPos,
                gameObject,
                enemyData.hitStopOnPlayerHit,
                enemyData.screenShakeOnPlayerHit);

            arrow.Launch(spawnPos, FacingDirection, arrowSpeed, arrowLifetime, dmg, playerHurtboxLayer, groundLayer, item => arrowPool.Release(item));
        }
    }
}
