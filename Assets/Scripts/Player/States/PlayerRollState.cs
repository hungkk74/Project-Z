using Sandbound.Audio;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerRollState : PlayerState
    {
        private float rollTimer;
        private float elapsedRollTime;
        private int? directionOverride;

        public PlayerRollState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public void SetDirectionOverride(int? direction)
        {
            directionOverride = direction;
        }

        public override void Enter()
        {
            if (directionOverride.HasValue)
            {
                player.SetFacing(directionOverride.Value);
                directionOverride = null;
            }
            else
            {
                float moveX = player.Input.MoveInput.x;
                if (Mathf.Abs(moveX) > player.Data.moveInputDeadzone)
                {
                    player.SetFacing(moveX > 0f ? 1 : -1);
                }
            }

            if (!player.IsGrounded)
            {
                player.ConsumeAirRoll();
            }

            rollTimer = player.Data.rollDuration;
            elapsedRollTime = 0f;

            player.Hydration?.NotifyRollUsed();
            AudioManager.Instance?.PlaySfx(SfxKind.Roll);
            player.SetGravityScale(player.Data.rollGravityScale);
            player.SetInvulnerable(player.Data.rollIFrameDuration > 0f);
            player.SetVelocityX(player.FacingDirection * player.Data.rollSpeed * player.SpeedMultiplier);
            player.ClampMaxFallSpeed();
        }

        public override void Exit()
        {
            player.SetInvulnerable(false);
            player.SetGravityScale(player.Data.baseGravityScale);
            player.MarkRollEnded();
        }

        public override void PhysicsUpdate()
        {
            elapsedRollTime += Time.fixedDeltaTime;
            rollTimer -= Time.fixedDeltaTime;

            if (player.IsInvulnerable && elapsedRollTime >= player.Data.rollIFrameDuration)
            {
                player.SetInvulnerable(false);
            }

            if (player.Data.canJumpCancelRoll && player.IsGrounded && player.Input.HasBufferedJump(player.Data.jumpBufferTime))
            {
                player.Input.ConsumeJumpBuffer();
                player.PerformGroundJump();
                stateMachine.ChangeState(player.JumpState);
                return;
            }

            player.SetVelocityX(player.FacingDirection * player.Data.rollSpeed * player.SpeedMultiplier);
            player.ClampMaxFallSpeed();

            if (rollTimer <= 0f)
            {
                player.SetVelocityX(player.FacingDirection * player.Data.runMaxSpeed * 0.5f);
                stateMachine.ChangeState(player.IsGrounded ? player.GetGroundedState() : player.FallState);
            }
        }
    }
}
