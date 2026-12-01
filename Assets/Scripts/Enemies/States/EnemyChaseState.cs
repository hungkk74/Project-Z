using UnityEngine;

namespace Sandbound.Enemies.States
{
    public sealed class EnemyChaseState : EnemyState
    {
        private const float VerticalAttackTolerance = 1.6f;

        public EnemyChaseState(VaelMeleeSoldier enemy, EnemyStateMachine stateMachine)
            : base(enemy, stateMachine) { }

        public override void PhysicsUpdate()
        {
            if (!enemy.HasValidTarget())
            {
                stateMachine.ChangeState(enemy.PatrolState);
                return;
            }

            Vector3 delta = enemy.Target.position - enemy.transform.position;
            float absDx = Mathf.Abs(delta.x);
            float absDy = Mathf.Abs(delta.y);

            if (absDx > 0.1f)
            {
                enemy.SetFacing(delta.x > 0f ? 1 : -1);
            }

            if (absDx <= enemy.Data.attackRange && absDy <= VerticalAttackTolerance && enemy.CanAttack())
            {
                stateMachine.ChangeState(enemy.AttackState);
                return;
            }

            if (!enemy.HasGroundAhead() || enemy.IsHittingWall() || absDx <= enemy.Data.attackRange * 0.7f)
            {
                enemy.SetVelocityX(0f);
                return;
            }

            enemy.SetVelocityX(enemy.FacingDirection * enemy.Data.chaseSpeed);
        }
    }
}
