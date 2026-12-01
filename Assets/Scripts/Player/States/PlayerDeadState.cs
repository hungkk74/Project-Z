using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerDeadState : PlayerState
    {
        public PlayerDeadState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public override void Enter()
        {
            player.Input.SetInputEnabled(false);
            player.SetInvulnerable(true);
            player.SetGravityScale(player.Data.baseGravityScale);
            player.SetVelocityX(0f);
            player.TriggerAnimator("Dead");
        }

        public override void PhysicsUpdate()
        {
            player.ApplyHorizontalMovement(0f, player.Data.groundAcceleration, player.Data.groundDeceleration);
            player.ClampMaxFallSpeed();
        }
    }
}
