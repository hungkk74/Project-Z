using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerIdleState : PlayerState
    {
        public PlayerIdleState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public override void PhysicsUpdate()
        {
            if (player.TryExecuteBufferedJump())
            {
                return;
            }

            if (player.TryExecuteBufferedRoll())
            {
                return;
            }

            if (player.TryExecuteBufferedAttack())
            {
                return;
            }

            if (!player.IsGrounded)
            {
                stateMachine.ChangeState(player.FallState);
                return;
            }

            player.ApplyHorizontalMovement(0f, player.Data.groundAcceleration, player.Data.groundDeceleration);

            if (Mathf.Abs(player.Input.MoveInput.x) > player.Data.moveInputDeadzone)
            {
                stateMachine.ChangeState(player.RunState);
            }
        }
    }
}
