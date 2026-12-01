using Sandbound.Combat;
using Sandbound.Enemies.States;
using UnityEngine;

namespace Sandbound.Enemies
{
    public sealed class VaelMeleeSoldier : EnemyBase
    {
        private static readonly int IsStaggeredHash = Animator.StringToHash("IsStaggered");
        private static readonly int AttackWindupHash = Animator.StringToHash("AttackWindup");
        private static readonly int AttackTriggerHash = Animator.StringToHash("Attack");

        [Header("Melee Soldier")]
        [SerializeField] private Hitbox attackHitbox;

        private float nextAttackReadyTime;

        public EnemyStateMachine StateMachine { get; private set; }
        public EnemyPatrolState PatrolState { get; private set; }
        public EnemyChaseState ChaseState { get; private set; }
        public EnemyAttackState AttackState { get; private set; }
        public EnemyStaggerState StaggerState { get; private set; }

        protected override void Awake()
        {
            base.Awake();
            if (!enabled)
            {
                return;
            }

            StateMachine = new EnemyStateMachine();
            PatrolState = new EnemyPatrolState(this, StateMachine);
            ChaseState = new EnemyChaseState(this, StateMachine);
            AttackState = new EnemyAttackState(this, StateMachine);
            StaggerState = new EnemyStaggerState(this, StateMachine);
        }

        private void Start()
        {
            StateMachine?.Initialize(PatrolState);
        }

        protected override void TickAI()
        {
            StateMachine.CurrentState?.PhysicsUpdate();
        }

        protected override void UpdateBaseAnimator()
        {
            base.UpdateBaseAnimator();
            if (hasValidAnimator && animator.isActiveAndEnabled)
            {
                animator.SetBool(IsStaggeredHash, StateMachine.CurrentState == StaggerState);
            }
        }

        public bool CanAttack() => Time.time >= nextAttackReadyTime;

        public void MarkAttackCooldown() => nextAttackReadyTime = Time.time + enemyData.attackCooldown;

        public void BeginAttackSwing() => attackHitbox?.BeginSwing();

        public void EvaluateAttackHit()
        {
            if (attackHitbox == null)
            {
                return;
            }

            Vector2 center = (Vector2)transform.position + new Vector2(enemyData.attackHitboxOffset.x * FacingDirection, enemyData.attackHitboxOffset.y);
            DamageInfo damage = new DamageInfo(
                enemyData.attackDamage,
                enemyData.attackKnockback,
                center,
                gameObject,
                enemyData.hitStopOnPlayerHit,
                enemyData.screenShakeOnPlayerHit);

            attackHitbox.EvaluateHits(center, enemyData.attackHitboxSize, FacingDirection, damage, playerHurtboxLayer);
        }

        public override void SetTelegraphVisual(bool active)
        {
            base.SetTelegraphVisual(active);
            if (hasValidAnimator && animator.isActiveAndEnabled)
            {
                animator.SetBool(AttackWindupHash, active);
            }
        }

        public void TriggerAttackAnimation()
        {
            if (hasValidAnimator && animator.isActiveAndEnabled)
            {
                animator.SetTrigger(AttackTriggerHash);
            }
        }

        protected override void OnDamagedReceived(DamageInfo damageInfo, bool poiseBroken)
        {
            SetVelocity(damageInfo.Knockback);
            if (damageInfo.Knockback.x != 0f)
            {
                SetFacing(damageInfo.Knockback.x > 0f ? -1 : 1);
            }

            if (!poiseBroken)
            {
                return;
            }

            if (StateMachine.CurrentState == StaggerState)
            {
                StaggerState.ResetTimer();
            }
            else
            {
                StateMachine.ChangeState(StaggerState);
            }
        }

        private void OnDrawGizmosSelected()
        {
            if (enemyData == null)
            {
                return;
            }

            int dir = FacingDirection == 0 ? 1 : FacingDirection;
            Vector3 pos = transform.position;

            Gizmos.color = Color.yellow;
            Gizmos.DrawWireSphere(pos, enemyData.detectionRange);

            Gizmos.color = Color.red;
            Vector2 hitCenter = (Vector2)pos + new Vector2(enemyData.attackHitboxOffset.x * dir, enemyData.attackHitboxOffset.y);
            Gizmos.DrawWireCube(hitCenter, enemyData.attackHitboxSize);

            Gizmos.color = Color.green;
            Vector3 ledgeOrigin = pos + Vector3.right * (dir * enemyData.groundCheckAheadDistance);
            Gizmos.DrawLine(ledgeOrigin, ledgeOrigin + Vector3.down * enemyData.groundCheckDownDistance);
        }
    }
}
