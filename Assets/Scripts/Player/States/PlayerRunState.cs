using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerRunState : PlayerState
    {
        public PlayerRunState(PlayerController player, PlayerStateMachine stateMachine)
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

            float moveX = player.Input.MoveInput.x;
            player.UpdateFacingFromInput(moveX);
            player.ApplyHorizontalMovement(moveX, player.Data.groundAcceleration, player.Data.groundDeceleration);

            if (Mathf.Abs(moveX) <= player.Data.moveInputDeadzone && Mathf.Abs(player.Velocity.x) < 0.05f)
            {
                player.SetVelocityX(0f);
                stateMachine.ChangeState(player.IdleState);
            }
        }
    }
}
