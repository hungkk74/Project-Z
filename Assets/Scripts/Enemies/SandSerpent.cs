using Sandbound.Combat;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class SandSerpent : EnemyBase
    {
        private enum SerpentMode { Burrowed, TelegraphEmerge, Attack, Exposed, Reburrow }

        [Header("Ambush Serpent")]
        [SerializeField] private Hitbox biteHitbox;
        [SerializeField, Min(0.5f)] private float ambushTriggerRange = 2.6f;
        [SerializeField, Min(0.5f)] private float exposedDuration = 1.9f;

        private SerpentMode mode = SerpentMode.Burrowed;
        private float stateTimer;
        private bool biteExecuted;

        protected override void Awake()
        {
            base.Awake();
            SetBurrowedVisualState(true);
        }

        protected override void TickAI()
        {
            SetVelocityX(0f);

            switch (mode)
            {
                case SerpentMode.Burrowed:
                    if (TryDetectPlayer() && Mathf.Abs(Target.position.x - transform.position.x) <= ambushTriggerRange)
                    {
                        SetFacing(Target.position.x >= transform.position.x ? 1 : -1);
                        mode = SerpentMode.TelegraphEmerge;
                        stateTimer = enemyData.attackWindupDuration;
                        SetTelegraphVisual(true);
                    }
                    break;

                case SerpentMode.TelegraphEmerge:
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        SetTelegraphVisual(false);
                        SetBurrowedVisualState(false);
                        mode = SerpentMode.Attack;
                        stateTimer = enemyData.attackActiveDuration;
                        biteExecuted = false;
                    }
                    break;

                case SerpentMode.Attack:
                    if (!biteExecuted)
                    {
                        biteExecuted = true;
                        biteHitbox?.BeginSwing();
                    }

                    if (biteHitbox != null)
                    {
                        Vector2 center = (Vector2)transform.position + new Vector2(enemyData.attackHitboxOffset.x * FacingDirection, enemyData.attackHitboxOffset.y);
                        DamageInfo dmg = new DamageInfo(
                            enemyData.attackDamage,
                            enemyData.attackKnockback,
                            center,
                            gameObject,
                            enemyData.hitStopOnPlayerHit,
                            enemyData.screenShakeOnPlayerHit);
                        biteHitbox.EvaluateHits(center, enemyData.attackHitboxSize, FacingDirection, dmg, playerHurtboxLayer);
                    }

                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = SerpentMode.Exposed;
                        stateTimer = exposedDuration;
                    }
                    break;

                case SerpentMode.Exposed:
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        mode = SerpentMode.Reburrow;
                        stateTimer = 0.25f;
                    }
                    break;

                case SerpentMode.Reburrow:
                    stateTimer -= Time.fixedDeltaTime;
                    if (stateTimer <= 0f)
                    {
                        SetBurrowedVisualState(true);
                        mode = SerpentMode.Burrowed;
                    }
                    break;
            }
        }

        protected override void OnDamagedReceived(DamageInfo damageInfo, bool poiseBroken)
        {
            if (poiseBroken && mode == SerpentMode.Exposed)
            {
                stateTimer = Mathf.Max(stateTimer, enemyData.staggerDuration);
            }
        }

        private void SetBurrowedVisualState(bool burrowed)
        {
            EnemyHealth?.SetExternalInvulnerability(burrowed);
            if (hurtbox != null)
            {
                hurtbox.gameObject.SetActive(!burrowed);
            }

            if (bodyRenderer != null)
            {
                Color c = defaultBodyColor;
                c.a = burrowed ? 0.25f : 1f;
                bodyRenderer.color = c;
            }
        }
    }
}
