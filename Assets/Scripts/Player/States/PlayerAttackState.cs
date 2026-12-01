using Sandbound.Audio;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Player.States
{
    public sealed class PlayerAttackState : PlayerState
    {
        private float elapsed;
        private bool activeStarted;
        private bool rangedFired;
        private bool comboWindowMarked;

        public PlayerAttackState(PlayerController player, PlayerStateMachine stateMachine)
            : base(player, stateMachine) { }

        public override void Enter()
        {
            BeginCurrentAttack();
        }

        public override void Exit()
        {
            player.Combat?.MarkComboWindowOpen();
        }

        public override void PhysicsUpdate()
        {
            if (player.Combat == null || player.Combat.CurrentAttack.Weapon == null)
            {
                stateMachine.ChangeState(player.IsGrounded ? player.GetGroundedState() : player.FallState);
                return;
            }

            if (player.TryExecuteBufferedRoll())
            {
                return;
            }

            ActiveAttackRequest attack = player.Combat.CurrentAttack;
            float activeEnd = attack.StartupDuration + attack.ActiveDuration;
            float totalDuration = activeEnd + attack.RecoveryDuration;

            elapsed += Time.fixedDeltaTime;

            if (elapsed < attack.StartupDuration)
            {
                ApplyAttackMotion(attack, isStartupOrActive: true);
            }
            else if (elapsed < activeEnd)
            {
                ApplyAttackMotion(attack, isStartupOrActive: true);

                if (!activeStarted)
                {
                    activeStarted = true;
                    if (attack.IsRanged)
                    {
                        if (!rangedFired)
                        {
                            rangedFired = true;
                            AudioManager.Instance?.PlaySfx(SfxKind.CrossbowShoot);
                            player.Combat.FireRangedProjectile(player.FacingDirection);
                        }
                    }
                    else
                    {
                        AudioManager.Instance?.PlaySfx(SfxKind.MeleeSwing);
                        player.Combat.BeginMeleeSwing();
                    }
                }

                if (!attack.IsRanged)
                {
                    player.Combat.EvaluateMeleeHit(player.FacingDirection);
                }
            }
            else
            {
                if (!comboWindowMarked)
                {
                    comboWindowMarked = true;
                    player.Combat.MarkComboWindowOpen();
                }

                ApplyAttackMotion(attack, isStartupOrActive: false);

                if (!attack.IsRanged && player.TryPrepareBufferedAttack())
                {
                    BeginCurrentAttack();
                    return;
                }
            }

            if (elapsed >= totalDuration)
            {
                stateMachine.ChangeState(player.IsGrounded ? player.GetGroundedState() : player.FallState);
            }
        }

        private void BeginCurrentAttack()
        {
            elapsed = 0f;
            activeStarted = false;
            rangedFired = false;
            comboWindowMarked = false;

            float moveX = player.Input.MoveInput.x;
            player.UpdateFacingFromInput(moveX);

            if (player.Combat != null)
            {
                ActiveAttackRequest attack = player.Combat.CurrentAttack;
                string trigger = attack.IsRanged
                    ? attack.Weapon.rangedAnimationTrigger
                    : attack.MeleeStep.animationTrigger;
                player.TriggerAnimator(trigger);
            }
        }

        private void ApplyAttackMotion(in ActiveAttackRequest attack, bool isStartupOrActive)
        {
            if (!attack.IsRanged && isStartupOrActive && Mathf.Abs(attack.MeleeStep.lungeSpeed) > 0.01f)
            {
                player.SetVelocityX(player.FacingDirection * attack.MeleeStep.lungeSpeed);
            }
            else if (player.IsGrounded)
            {
                player.ApplyHorizontalMovement(0f, player.Data.groundAcceleration, player.Data.groundDeceleration);
            }
            else
            {
                player.ApplyHorizontalMovement(player.Input.MoveInput.x, player.Data.airAcceleration, player.Data.airDeceleration);
            }

            player.ClampMaxFallSpeed();
        }
    }
}
