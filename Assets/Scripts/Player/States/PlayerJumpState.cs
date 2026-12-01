namespace Sandbound.Player.States
{
    public sealed class PlayerJumpState : PlayerState
    {
        private bool jumpCutApplied;

        public PlayerJumpState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public override void Enter()
        {
            jumpCutApplied = false;
            player.SetGravityScale(player.Data.baseGravityScale);
        }

        public override void PhysicsUpdate()
        {
            if (player.TryExecuteBufferedRoll())
            {
                return;
            }

            if (player.TryExecuteBufferedAttack())
            {
                return;
            }

            if (player.CanAirJump && player.Input.HasBufferedJump(player.Data.jumpBufferTime))
            {
                player.Input.ConsumeJumpBuffer();
                player.PerformAirJump();
                jumpCutApplied = false;
                return;
            }

            if (!jumpCutApplied && !player.Input.JumpHeld && player.Velocity.y > 0f)
            {
                player.SetVelocityY(player.Velocity.y * player.Data.jumpCutMultiplier);
                jumpCutApplied = true;
            }

            float moveX = player.Input.MoveInput.x;
            if (!player.IsWallJumpLocked)
            {
                player.UpdateFacingFromInput(moveX);
            }

            player.ApplyHorizontalMovement(moveX, player.Data.airAcceleration, player.Data.airDeceleration);

            if (player.Velocity.y <= 0f)
            {
                stateMachine.ChangeState(player.FallState);
            }
        }
    }
}
