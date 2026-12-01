using System;
using Sandbound.Audio;
using Sandbound.Combat;
using Sandbound.Core;
using Sandbound.Data;
using Sandbound.Level;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class ZaruBoss : EnemyBase
    {
        public enum BossPhase { Phase1 = 1, Phase2 = 2, Phase3 = 3 }
        private enum BossAction
        {
            IdleWait,
            ChargeTelegraph,
            ChargeRush,
            SpitTelegraph,
            SpitVolley,
            StormTelegraph,
            Recovery
        }

        [Header("Boss Zaru")]
        [SerializeField] private Hitbox bodyHitbox;
        [SerializeField] private Projectile sandSpitPrefab;
        [SerializeField] private SandstormController sandstormController;
        [SerializeField] private GameObject burrowWarningVisual;

        [Header("Phase & Attack Tuning")]
        [SerializeField, Range(0.35f, 0.9f)] private float phase2HealthRatio = 0.65f;
        [SerializeField, Range(0.1f, 0.5f)] private float phase3HealthRatio = 0.30f;
        [SerializeField, Min(4f)] private float chargeSpeed = 14f;
        [SerializeField, Min(0.2f)] private float chargeDuration = 0.7f;
        [SerializeField, Min(1f)] private float spitSpeed = 13f;
        [SerializeField, Min(1)] private int spitProjectileCount = 3;
        [SerializeField] private float spitSpreadStep = 0.45f;
        [SerializeField, Min(2f)] private float stormCallDuration = 8f;

        private PrefabPool<Projectile> spitPool;
        private BossPhase currentPhase = BossPhase.Phase1;
        private BossAction currentAction = BossAction.IdleWait;
        private bool encounterActive;
        private float actionTimer;
        private int actionStepCounter;
        private bool swingStarted;

        public BossPhase CurrentPhase => currentPhase;
        public event Action<BossPhase> OnPhaseChanged;
        public event Action OnBossDefeated;

        protected override void Awake()
        {
            base.Awake();
            if (sandSpitPrefab != null)
            {
                spitPool = new PrefabPool<Projectile>(sandSpitPrefab, null, 8, 24);
            }

            if (burrowWarningVisual != null)
            {
                burrowWarningVisual.SetActive(false);
            }
        }

        private void OnDestroy()
        {
            spitPool?.Dispose();
        }

        public void BeginEncounter(Transform playerTransform)
        {
            if (encounterActive || isDead)
            {
                return;
            }

            Target = playerTransform;
            if (playerTransform != null)
            {
                playerTransform.TryGetComponent(out targetHealth);
            }

            encounterActive = true;
            currentPhase = BossPhase.Phase1;
            actionStepCounter = 0;
            EnterIdleWait(0.75f);
        }

        protected override void TickAI()
        {
            if (!encounterActive)
            {
                SetVelocityX(0f);
                return;
            }

            UpdatePhase();
            actionTimer -= Time.fixedDeltaTime;

            switch (currentAction)
            {
                case BossAction.IdleWait:
                    SetVelocityX(0f);
                    FaceTarget();
                    if (actionTimer <= 0f)
                    {
                        ChooseNextAttack();
                    }
                    break;

                case BossAction.ChargeTelegraph:
                    SetVelocityX(0f);
                    if (actionTimer <= 0f)
                    {
                        SetTelegraphVisual(false);
                        SetSubmerged(false);
                        currentAction = BossAction.ChargeRush;
                        actionTimer = chargeDuration;
                        swingStarted = false;
                    }
                    break;

                case BossAction.ChargeRush:
                    if (IsHittingWall())
                    {
                        EnterRecovery(0.85f);
                        return;
                    }

                    float speedMult = currentPhase == BossPhase.Phase3 ? 1.25f : 1f;
                    SetVelocityX(FacingDirection * chargeSpeed * speedMult);

                    if (!swingStarted)
                    {
                        swingStarted = true;
                        bodyHitbox?.BeginSwing();
                    }

                    if (bodyHitbox != null)
                    {
                        Vector2 center = (Vector2)transform.position + new Vector2(enemyData.attackHitboxOffset.x * FacingDirection, enemyData.attackHitboxOffset.y);
                        DamageInfo dmg = new DamageInfo(
                            enemyData.attackDamage,
                            enemyData.attackKnockback,
                            center,
                            gameObject,
                            enemyData.hitStopOnPlayerHit,
                            enemyData.screenShakeOnPlayerHit);
                        bodyHitbox.EvaluateHits(center, enemyData.attackHitboxSize, FacingDirection, dmg, playerHurtboxLayer);
                    }

                    if (actionTimer <= 0f)
                    {
                        EnterRecovery(0.85f);
                    }
                    break;

                case BossAction.SpitTelegraph:
                    SetVelocityX(0f);
                    FaceTarget();
                    if (actionTimer <= 0f)
                    {
                        SetTelegraphVisual(false);
                        currentAction = BossAction.SpitVolley;
                        FireSandVolley();
                        EnterRecovery(0.8f);
                    }
                    break;

                case BossAction.StormTelegraph:
                    SetVelocityX(0f);
                    if (actionTimer <= 0f)
                    {
                        SetTelegraphVisual(false);
                        AudioManager.Instance?.PlaySfx(SfxKind.BossRoar);
                        sandstormController?.TriggerImmediateStorm(stormCallDuration, -FacingDirection);
                        EnterRecovery(0.6f);
                    }
                    break;

                case BossAction.Recovery:
                    SetVelocityX(0f);
                    if (actionTimer <= 0f)
                    {
                        float pause = currentPhase == BossPhase.Phase3 ? 0.35f : 0.6f;
                        EnterIdleWait(pause);
                    }
                    break;
            }
        }

        protected override void OnDeathSequenceStarted()
        {
            encounterActive = false;
            SetSubmerged(false);
            sandstormController?.SetStormCycleEnabled(false);
            OnBossDefeated?.Invoke();
        }

        private void UpdatePhase()
        {
            if (EnemyHealth == null || EnemyHealth.MaxHealth <= 0)
            {
                return;
            }

            float ratio = (float)EnemyHealth.CurrentHealth / EnemyHealth.MaxHealth;
            BossPhase nextPhase = ratio <= phase3HealthRatio
                ? BossPhase.Phase3
                : (ratio <= phase2HealthRatio ? BossPhase.Phase2 : BossPhase.Phase1);

            if (nextPhase != currentPhase)
            {
                currentPhase = nextPhase;
                AudioManager.Instance?.PlaySfx(SfxKind.BossRoar);
                OnPhaseChanged?.Invoke(currentPhase);
            }
        }

        private void ChooseNextAttack()
        {
            FaceTarget();
            actionStepCounter++;

            if (currentPhase == BossPhase.Phase3 && actionStepCounter % 3 == 0)
            {
                currentAction = BossAction.StormTelegraph;
                actionTimer = 0.65f;
                SetTelegraphVisual(true);
                return;
            }

            if (currentPhase >= BossPhase.Phase2 && actionStepCounter % 2 == 0)
            {
                currentAction = BossAction.SpitTelegraph;
                actionTimer = 0.55f;
                SetTelegraphVisual(true);
                return;
            }

            currentAction = BossAction.ChargeTelegraph;
            actionTimer = 0.65f;
            SetTelegraphVisual(true);
            SetSubmerged(true);
        }

        private void EnterIdleWait(float duration)
        {
            currentAction = BossAction.IdleWait;
            actionTimer = duration;
        }

        private void EnterRecovery(float duration)
        {
            SetVelocityX(0f);
            SetSubmerged(false);
            currentAction = BossAction.Recovery;
            actionTimer = duration;
        }

        private void FaceTarget()
        {
            if (Target != null)
            {
                SetFacing(Target.position.x >= transform.position.x ? 1 : -1);
            }
        }

        private void SetSubmerged(bool submerged)
        {
            EnemyHealth?.SetExternalInvulnerability(submerged);
            if (hurtbox != null)
            {
                hurtbox.gameObject.SetActive(!submerged);
            }

            if (burrowWarningVisual != null)
            {
                burrowWarningVisual.SetActive(submerged);
            }
        }

        private void FireSandVolley()
        {
            if (spitPool == null)
            {
                return;
            }

            int count = currentPhase == BossPhase.Phase3 ? spitProjectileCount + 2 : spitProjectileCount;
            float startY = -0.5f * (count - 1) * spitSpreadStep;

            for (int i = 0; i < count; i++)
            {
                Vector2 spawnPos = (Vector2)transform.position + new Vector2(FacingDirection * 1.4f, 0.35f + startY + i * spitSpreadStep);
                Projectile proj = spitPool.Get(spawnPos, Quaternion.identity);
                DamageInfo dmg = new DamageInfo(
                    Mathf.Max(1, Mathf.RoundToInt(enemyData.attackDamage * 0.85f)),
                    enemyData.attackKnockback,
                    spawnPos,
                    gameObject,
                    enemyData.hitStopOnPlayerHit,
                    enemyData.screenShakeOnPlayerHit);

                proj.Launch(spawnPos, FacingDirection, spitSpeed, 2.2f, dmg, playerHurtboxLayer, groundLayer, item => spitPool.Release(item));
            }
        }
    }
}
