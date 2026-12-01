using System;
using Sandbound.Combat;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class VaelCaptainMiniBoss : EnemyBase
    {
        private enum CaptainMode { Patrol, Chase, SlashWindup, SlashActive, DashWindup, DashActive, Recovery, Stagger }

        [Header("Mini-Boss")]
        [SerializeField] private Hitbox attackHitbox;
        [SerializeField, Min(1f)] private float dashTriggerDistance = 4.8f;
        [SerializeField, Min(2f)] private float dashSpeed = 12.5f;
        [SerializeField, Min(0.1f)] private float dashDuration = 0.32f;

        private CaptainMode mode = CaptainMode.Patrol;
        private float stateTimer;
        private float nextActionReadyTime;
        private bool swingInitialized;

        public event Action OnMiniBossDefeated;

        protected override void TickAI()
        {
            switch (mode)
            {
                case CaptainMode.Patrol:
                    if (TryDetectPlayer())
                    {
                        mode = CaptainMode.Chase;
                        return;
                    }

                    if (!HasGroundAhead() || IsHittingWall())
                    {
                        SetFacing(-FacingDirection);
                    }

                    SetVelocityX(FacingDirection * enemyData.patrolSpeed);
                    break;

                case CaptainMode.Chase:
                    if (!HasValidTarget())
                    {
                        mode = CaptainMode.Patrol;
                        return;
                    }

                    float dx = Target.position.x - transform.position.x;
                    float absDx = Mathf.Abs(dx);
                    SetFacing(dx >= 0f ? 1 : -1);

                    if (Time.time >= nextActionReadyTime)
                    {
                        if (absDx <= enemyData.attackRange)
                        {
                            BeginWindup(CaptainMode.SlashWindup, enemyData.attackWindupDuration);
                            return;
                        }

                        if (absDx <= dashTriggerDistance && HasGroundAhead())
                        {
                            BeginWindup(CaptainMode.DashWindup, enemyData.attackWindupDuration * 1.25f);
                            return;
                        }
                    }

                    if (!HasGroundAhead() || IsHittingWall())
                    {
                        SetVelocityX(0f);
                        return;
                    }

                    SetVelocityX(FacingDirection * enemyData.chaseSpeed);
                    break;

                case CaptainMode.SlashWindup:
                    SetVelocityX(0f);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        SetTelegraphVisual(false);
                        mode = CaptainMode.SlashActive;
                        stateTimer = enemyData.attackActiveDuration;
                        swingInitialized = false;
                    }
                    break;

                case CaptainMode.SlashActive:
                    SetVelocityX(FacingDirection * 2.5f);
                    if (!swingInitialized)
                    {
                        swingInitialized = true;
                        attackHitbox?.BeginSwing();
                    }

                    EvaluateWeaponHit(enemyData.attackDamage, enemyData.attackKnockback);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        EnterRecovery();
                    }
                    break;

                case CaptainMode.DashWindup:
                    SetVelocityX(0f);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        SetTelegraphVisual(false);
                        mode = CaptainMode.DashActive;
                        stateTimer = dashDuration;
                        swingInitialized = false;
                    }
                    break;

                case CaptainMode.DashActive:
                    if (!HasGroundAhead() || IsHittingWall())
                    {
                        EnterRecovery();
                        return;
                    }

                    SetVelocityX(FacingDirection * dashSpeed);
                    if (!swingInitialized)
                    {
                        swingInitialized = true;
                        attackHitbox?.BeginSwing();
                    }

                    EvaluateWeaponHit(Mathf.RoundToInt(enemyData.attackDamage * 1.25f), enemyData.attackKnockback * 1.4f);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        EnterRecovery();
                    }
                    break;

                case CaptainMode.Recovery:
                    SetVelocityX(0f);
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = HasValidTarget() ? CaptainMode.Chase : CaptainMode.Patrol;
                    }
                    break;

                case CaptainMode.Stagger:
                    SetVelocityX(Mathf.MoveTowards(Velocity.x, 0f, 18f * Time.fixedDeltaTime));
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = HasValidTarget() ? CaptainMode.Chase : CaptainMode.Patrol;
                    }
                    break;
            }
        }

        protected override void OnDamagedReceived(DamageInfo damageInfo, bool poiseBroken)
        {
            if (!poiseBroken)
            {
                return;
            }

            SetTelegraphVisual(false);
            SetVelocity(damageInfo.Knockback * 0.6f);
            mode = CaptainMode.Stagger;
            stateTimer = enemyData.staggerDuration;
        }

        protected override void OnDeathSequenceStarted()
        {
            OnMiniBossDefeated?.Invoke();
        }

        private void BeginWindup(CaptainMode windupMode, float duration)
        {
            mode = windupMode;
            stateTimer = duration;
            SetVelocityX(0f);
            SetTelegraphVisual(true);
        }

        private void EnterRecovery()
        {
            SetVelocityX(0f);
            nextActionReadyTime = Time.time + enemyData.attackCooldown;
            mode = CaptainMode.Recovery;
            stateTimer = enemyData.attackRecoveryDuration;
        }

        private void EvaluateWeaponHit(int damageAmount, Vector2 knockback)
        {
            if (attackHitbox == null)
            {
                return;
            }

            Vector2 center = (Vector2)transform.position + new Vector2(enemyData.attackHitboxOffset.x * FacingDirection, enemyData.attackHitboxOffset.y);
            DamageInfo dmg = new DamageInfo(
                damageAmount,
                knockback,
                center,
                gameObject,
                enemyData.hitStopOnPlayerHit,
                enemyData.screenShakeOnPlayerHit);
            attackHitbox.EvaluateHits(center, enemyData.attackHitboxSize, FacingDirection, dmg, playerHurtboxLayer);
        }
    }
}
