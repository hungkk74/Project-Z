using UnityEngine;

namespace Sandbound.Enemies.States
{
    public sealed class EnemyAttackState : EnemyState
    {
        private float elapsed;
        private bool swingStarted;

        public EnemyAttackState(VaelMeleeSoldier enemy, EnemyStateMachine stateMachine)
            : base(enemy, stateMachine) { }

        public override void Enter()
        {
            elapsed = 0f;
            swingStarted = false;

            if (enemy.HasValidTarget())
            {
                float dx = enemy.Target.position.x - enemy.transform.position.x;
                if (Mathf.Abs(dx) > 0.05f)
                {
                    enemy.SetFacing(dx > 0f ? 1 : -1);
                }
            }

            enemy.SetVelocityX(0f);
            enemy.SetTelegraphVisual(true);
        }

        public override void Exit()
        {
            enemy.SetTelegraphVisual(false);
            enemy.MarkAttackCooldown();
        }

        public override void PhysicsUpdate()
        {
            elapsed += Time.fixedDeltaTime;
            enemy.SetVelocityX(0f);

            float windupEnd = enemy.Data.attackWindupDuration;
            float activeEnd = windupEnd + enemy.Data.attackActiveDuration;
            float totalDuration = activeEnd + enemy.Data.attackRecoveryDuration;

            if (elapsed >= windupEnd && elapsed < activeEnd)
            {
                if (!swingStarted)
                {
                    swingStarted = true;
                    enemy.SetTelegraphVisual(false);
                    enemy.TriggerAttackAnimation();
                    enemy.BeginAttackSwing();
                }

                enemy.EvaluateAttackHit();
            }

            if (elapsed >= totalDuration)
            {
                stateMachine.ChangeState(enemy.HasValidTarget() ? enemy.ChaseState : enemy.PatrolState);
            }
        }
    }
}
