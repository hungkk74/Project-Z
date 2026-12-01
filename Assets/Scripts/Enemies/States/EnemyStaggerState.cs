using UnityEngine;

namespace Sandbound.Enemies.States
{
    public sealed class EnemyStaggerState : EnemyState
    {
        private float staggerTimer;

        public EnemyStaggerState(VaelMeleeSoldier enemy, EnemyStateMachine stateMachine)
            : base(enemy, stateMachine) { }

        public override void Enter()
        {
            ResetTimer();
        }

        public void ResetTimer()
        {
            staggerTimer = enemy.Data.staggerDuration;
        }

        public override void PhysicsUpdate()
        {
            staggerTimer -= Time.fixedDeltaTime;

            float dampedX = Mathf.MoveTowards(enemy.Velocity.x, 0f, 18f * Time.fixedDeltaTime);
            enemy.SetVelocityX(dampedX);

            if (staggerTimer <= 0f)
            {
                stateMachine.ChangeState(enemy.HasValidTarget() ? enemy.ChaseState : enemy.PatrolState);
            }
        }
    }
}
