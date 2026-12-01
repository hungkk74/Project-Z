using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerHurtState : PlayerState
    {
        private const float StunDuration = 0.18f;

        private Vector2 pendingKnockback;
        private float stunTimer;

        public PlayerHurtState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public void SetKnockback(Vector2 knockback)
        {
            pendingKnockback = knockback;
        }

        public override void Enter()
        {
            stunTimer = StunDuration;
            player.Combat?.ResetCombos();
            player.SetGravityScale(player.Data.baseGravityScale);
            player.SetVelocity(pendingKnockback);
            player.TriggerAnimator("Hurt");
        }

        public override void PhysicsUpdate()
        {
            stunTimer -= Time.fixedDeltaTime;
            player.ClampMaxFallSpeed();

            if (stunTimer <= 0f)
            {
                stateMachine.ChangeState(player.IsGrounded ? player.GetGroundedState() : player.FallState);
            }
        }
    }
}
