using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerWallSlideState : PlayerState
    {
        public PlayerWallSlideState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public override void Enter()
        {
            player.SetGravityScale(player.Data.baseGravityScale);
        }

        public override void PhysicsUpdate()
        {
            if (player.Input.HasBufferedJump(player.Data.jumpBufferTime))
            {
                player.Input.ConsumeJumpBuffer();
                player.PerformWallJump(player.FacingDirection);
                stateMachine.ChangeState(player.JumpState);
                return;
            }

            if (player.TryExecuteBufferedRoll(-player.FacingDirection))
            {
                return;
            }

            if (player.IsGrounded)
            {
                stateMachine.ChangeState(player.GetGroundedState());
                return;
            }

            if (!player.CanWallSlide())
            {
                stateMachine.ChangeState(player.FallState);
                return;
            }

            float clampedY = Mathf.Max(player.Velocity.y, -player.Data.wallSlideSpeed);
            player.SetVelocity(new Vector2(0f, clampedY));
        }
    }
}
