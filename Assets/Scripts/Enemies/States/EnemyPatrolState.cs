using UnityEngine;

namespace Sandbound.Enemies.States
{
    public sealed class EnemyPatrolState : EnemyState
    {
        public EnemyPatrolState(VaelMeleeSoldier enemy, EnemyStateMachine stateMachine)
            : base(enemy, stateMachine) { }

        public override void PhysicsUpdate()
        {
            if (enemy.TryDetectPlayer())
            {
                stateMachine.ChangeState(enemy.ChaseState);
                return;
            }

            if (!enemy.HasGroundAhead() || enemy.IsHittingWall())
            {
                enemy.SetFacing(-enemy.FacingDirection);
            }

            enemy.SetVelocityX(enemy.FacingDirection * enemy.Data.patrolSpeed);
        }
    }
}
