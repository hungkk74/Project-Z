using Sandbound.Combat;
using Sandbound.Core;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class VaelDrone : EnemyBase
    {
        private enum DroneMode { HoverPatrol, Chase, Windup, Recovery, Stagger }

        [Header("Flying Drone")]
        [SerializeField] private Projectile boltPrefab;
        [SerializeField, Min(1f)] private float boltSpeed = 13f;
        [SerializeField, Min(0.2f)] private float boltLifetime = 2f;
        [SerializeField, Min(0.5f)] private float hoverHeightAbovePlayer = 2.2f;
        [SerializeField, Min(0.5f)] private float patrolRadius = 3f;

        private PrefabPool<Projectile> boltPool;
        private DroneMode mode = DroneMode.HoverPatrol;
        private Vector3 anchorPosition;
        private float stateTimer;
        private float nextFireTime;
        private int patrolDir = 1;

        protected override void Awake()
        {
            base.Awake();
            rb.gravityScale = 0f;
            anchorPosition = transform.position;
            if (boltPrefab != null)
            {
                boltPool = new PrefabPool<Projectile>(boltPrefab, null, 4, 16);
            }
        }

        private void OnDestroy()
        {
            boltPool?.Dispose();
        }

        protected override void TickAI()
        {
            switch (mode)
            {
                case DroneMode.HoverPatrol:
                    if (TryDetectPlayer())
                    {
                        mode = DroneMode.Chase;
                        return;
                    }

                    if (Mathf.Abs(transform.position.x - anchorPosition.x) >= patrolRadius || IsHittingWall())
                    {
                        patrolDir = -patrolDir;
                    }

                    SetFacing(patrolDir);
                    SetVelocity(new Vector2(patrolDir * enemyData.patrolSpeed, Mathf.Sin(Time.time * 3f) * 0.6f));
                    break;

                case DroneMode.Chase:
                    if (!HasValidTarget())
                    {
                        mode = DroneMode.HoverPatrol;
                        return;
                    }

                    Vector2 desiredPos = new Vector2(Target.position.x, Target.position.y + hoverHeightAbovePlayer);
                    Vector2 delta = desiredPos - (Vector2)transform.position;
                    SetFacing(Target.position.x >= transform.position.x ? 1 : -1);

                    float distToTarget = Vector2.Distance(transform.position, Target.position);
                    if (distToTarget <= enemyData.attackRange && Time.time >= nextFireTime)
                    {
                        mode = DroneMode.Windup;
                        stateTimer = enemyData.attackWindupDuration;
                        SetTelegraphVisual(true);
                        SetVelocity(Vector2.zero);
                        return;
                    }

                    Vector2 moveVel = delta.sqrMagnitude > 0.1f ? delta.normalized * enemyData.chaseSpeed : Vector2.zero;
                    SetVelocity(moveVel);
                    break;

                case DroneMode.Windup:
                    SetVelocity(Vector2.zero);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        FireBolt();
                        SetTelegraphVisual(false);
                        nextFireTime = Time.time + enemyData.attackCooldown;
                        mode = DroneMode.Recovery;
                        stateTimer = enemyData.attackRecoveryDuration;
                    }
                    break;

                case DroneMode.Recovery:
                    SetVelocity(Vector2.zero);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = DroneMode.Chase;
                    }
                    break;

                case DroneMode.Stagger:
                    SetVelocity(Vector2.MoveTowards(Velocity, Vector2.zero, 16f * Time.fixedDeltaTime));
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = HasValidTarget() ? DroneMode.Chase : DroneMode.HoverPatrol;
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
            mode = DroneMode.Stagger;
            stateTimer = enemyData.staggerDuration;
        }

        private void FireBolt()
        {
            if (boltPool == null)
            {
                return;
            }

            Vector2 spawnPos = transform.position;
            Projectile bolt = boltPool.Get(spawnPos, Quaternion.identity);
            DamageInfo dmg = new DamageInfo(
                enemyData.attackDamage,
                enemyData.attackKnockback,
                spawnPos,
                gameObject,
                enemyData.hitStopOnPlayerHit,
                enemyData.screenShakeOnPlayerHit);

            bolt.Launch(spawnPos, FacingDirection, boltSpeed, boltLifetime, dmg, playerHurtboxLayer, groundLayer, item => boltPool.Release(item));
        }
    }
}
