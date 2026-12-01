using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerFallState : PlayerState
    {
        public PlayerFallState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public override void Enter()
        {
            player.SetGravityScale(player.Data.baseGravityScale * player.Data.fallGravityMultiplier);
        }

        public override void Exit()
        {
            player.SetGravityScale(player.Data.baseGravityScale);
        }

        public override void PhysicsUpdate()
        {
            if (player.IsGrounded)
            {
                if (player.TryExecuteBufferedJump())
                {
                    return;
                }

                stateMachine.ChangeState(player.GetGroundedState());
                return;
            }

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

            if (player.CanWallSlide())
            {
                stateMachine.ChangeState(player.WallSlideState);
                return;
            }

            float moveX = player.Input.MoveInput.x;
            if (!player.IsWallJumpLocked)
            {
                player.UpdateFacingFromInput(moveX);
            }

            player.ApplyHorizontalMovement(moveX, player.Data.airAcceleration, player.Data.airDeceleration);
            player.ClampMaxFallSpeed();
        }
    }
}
