using System;
using System.Collections.Generic;
using Sandbound.Audio;
using Sandbound.Combat;
using Sandbound.Data;
using Sandbound.Items;
using Sandbound.Player.States;
using UnityEngine;

namespace Sandbound.Player
{
    [RequireComponent(typeof(Rigidbody2D), typeof(CapsuleCollider2D), typeof(PlayerInputHandler))]
    public sealed class PlayerController : MonoBehaviour
    {
        private static readonly int SpeedHash = Animator.StringToHash("Speed");
        private static readonly int VerticalVelocityHash = Animator.StringToHash("VerticalVelocity");
        private static readonly int IsGroundedHash = Animator.StringToHash("IsGrounded");
        private static readonly int IsWallSlidingHash = Animator.StringToHash("IsWallSliding");
        private static readonly int IsRollingHash = Animator.StringToHash("IsRolling");
        private static readonly int JumpTriggerHash = Animator.StringToHash("Jump");

        [Header("Configuration")]
        [SerializeField] private PlayerMovementData movementData;
        [SerializeField] private LayerMask groundLayer;
        [SerializeField] private SandstormEventChannel sandstormChannel;

        [Header("Visuals (Optional Animator in M1)")]
        [SerializeField] private Transform visualsPivot;
        [SerializeField] private Animator animator;

        [Header("Progression Flags")]
        [SerializeField] private bool canDoubleJump;

        private readonly Dictionary<string, int> cachedTriggerHashes = new Dictionary<string, int>();

        private Rigidbody2D rb;
        private bool hasValidAnimator;
        private float lastGroundedTime = float.NegativeInfinity;
        private float lastJumpExecutedTime = float.NegativeInfinity;
        private float lastRollEndedTime = float.NegativeInfinity;
        private float wallJumpLockTimer;
        private float wallReattachBlockTimer;
        private int remainingAirJumps;
        private int remainingAirRolls;
        private int shelterCount;
        private int quicksandCount;
        private float quicksandSpeedMultiplier = 1f;
        private float quicksandSinkSpeed;
        private float sandstormWindPushX;
        private IInteractable nearbyInteractable;

        public PlayerMovementData Data => movementData;
        public PlayerInputHandler Input { get; private set; }
        public PlayerCombat Combat { get; private set; }
        public PlayerHydration Hydration { get; private set; }
        public PlayerSkills Skills { get; private set; }
        public CrystalWallet Wallet { get; private set; }
        public Health PlayerHealth { get; private set; }
        public PlayerStateMachine StateMachine { get; private set; }

        public PlayerIdleState IdleState { get; private set; }
        public PlayerRunState RunState { get; private set; }
        public PlayerJumpState JumpState { get; private set; }
        public PlayerFallState FallState { get; private set; }
        public PlayerRollState RollState { get; private set; }
        public PlayerWallSlideState WallSlideState { get; private set; }
        public PlayerAttackState AttackState { get; private set; }
        public PlayerHurtState HurtState { get; private set; }
        public PlayerDeadState DeadState { get; private set; }

        public int FacingDirection { get; private set; } = 1;
        public bool IsGrounded { get; private set; }
        public bool IsTouchingWall { get; private set; }
        public bool IsInvulnerable { get; private set; }
        public bool IsSheltered => shelterCount > 0;
        public bool IsInQuicksand => quicksandCount > 0;
        public float SpeedMultiplier => IsInQuicksand ? quicksandSpeedMultiplier : 1f;
        public bool IsWallJumpLocked => wallJumpLockTimer > 0f;
        public bool CanAirJump => canDoubleJump && remainingAirJumps > 0;
        private bool CanCoyoteJump => IsGrounded || (Time.time - lastGroundedTime <= movementData.coyoteTime);

        public event Action<string> OnInteractPromptChanged;

        public Vector2 Velocity
        {
            get
            {
#if UNITY_6000_0_OR_NEWER
                return rb.linearVelocity;
#else
                return rb.velocity;
#endif
            }
            set
            {
#if UNITY_6000_0_OR_NEWER
                rb.linearVelocity = value;
#else
                rb.velocity = value;
#endif
            }
        }

        private void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            Input = GetComponent<PlayerInputHandler>();
            Combat = GetComponent<PlayerCombat>();
            Hydration = GetComponent<PlayerHydration>();
            Skills = GetComponent<PlayerSkills>();
            Wallet = GetComponent<CrystalWallet>();
            PlayerHealth = GetComponent<Health>();

            if (movementData == null)
            {
                Debug.LogError($"{nameof(PlayerController)} requires a {nameof(PlayerMovementData)} asset.", this);
                enabled = false;
                return;
            }

            if (animator == null && visualsPivot != null)
            {
                animator = visualsPivot.GetComponentInChildren<Animator>();
            }

            hasValidAnimator = animator != null && animator.runtimeAnimatorController != null;
            canDoubleJump = canDoubleJump || movementData.canDoubleJumpByDefault;
            remainingAirJumps = canDoubleJump ? 1 : 0;
            remainingAirRolls = movementData.maxAirRolls;

            rb.freezeRotation = true;
            rb.gravityScale = movementData.baseGravityScale;

            StateMachine = new PlayerStateMachine();
            IdleState = new PlayerIdleState(this, StateMachine);
            RunState = new PlayerRunState(this, StateMachine);
            JumpState = new PlayerJumpState(this, StateMachine);
            FallState = new PlayerFallState(this, StateMachine);
            RollState = new PlayerRollState(this, StateMachine);
            WallSlideState = new PlayerWallSlideState(this, StateMachine);
            AttackState = new PlayerAttackState(this, StateMachine);
            HurtState = new PlayerHurtState(this, StateMachine);
            DeadState = new PlayerDeadState(this, StateMachine);
        }

        private void OnEnable()
        {
            if (PlayerHealth != null)
            {
                PlayerHealth.OnDamaged += HandleDamaged;
                PlayerHealth.OnDied += HandleDied;
            }

            if (sandstormChannel != null)
            {
                sandstormChannel.OnSandstormUpdated += HandleSandstormUpdated;
            }
        }

        private void Start()
        {
            StateMachine.Initialize(IdleState);
        }

        private void OnDisable()
        {
            if (PlayerHealth != null)
            {
                PlayerHealth.OnDamaged -= HandleDamaged;
                PlayerHealth.OnDied -= HandleDied;
            }

            if (sandstormChannel != null)
            {
                sandstormChannel.OnSandstormUpdated -= HandleSandstormUpdated;
            }

            shelterCount = 0;
            quicksandCount = 0;
            quicksandSpeedMultiplier = 1f;
            quicksandSinkSpeed = 0f;
            sandstormWindPushX = 0f;
            nearbyInteractable = null;

            SetInvulnerable(false);
            if (movementData != null)
            {
                SetGravityScale(movementData.baseGravityScale);
            }

            if (StateMachine != null && IdleState != null && StateMachine.CurrentState != IdleState)
            {
                StateMachine.ChangeState(IdleState);
            }
        }

        private void Update()
        {
            HandleUtilityInputs();
            Hydration?.SetRunning(StateMachine.CurrentState == RunState && IsGrounded);
            StateMachine.CurrentState?.LogicUpdate();
            UpdateAnimatorParameters();
        }

        private void FixedUpdate()
        {
            UpdateTimers();
            UpdateCollisionChecks();
            StateMachine.CurrentState?.PhysicsUpdate();

            if (IsInQuicksand && Velocity.y <= 0f && quicksandSinkSpeed > 0f)
            {
                SetVelocityY(Mathf.Min(Velocity.y, -quicksandSinkSpeed));
            }
        }

        public void SetVelocity(Vector2 velocity) => Velocity = velocity;

        public void SetVelocityX(float x) => Velocity = new Vector2(x, Velocity.y);

        public void SetVelocityY(float y) => Velocity = new Vector2(Velocity.x, y);

        public void SetGravityScale(float scale) => rb.gravityScale = scale;

        public void SetInvulnerable(bool invulnerable)
        {
            IsInvulnerable = invulnerable;
            RefreshHealthInvulnerability();
        }

        public void RefreshHealthInvulnerability()
        {
            bool totalInvulnerable = IsInvulnerable || (Skills != null && Skills.IsBarrierActive);
            PlayerHealth?.SetExternalInvulnerability(totalInvulnerable);
        }

        public void ClampMaxFallSpeed()
        {
            if (Velocity.y < -movementData.maxFallSpeed)
            {
                SetVelocityY(-movementData.maxFallSpeed);
            }
        }

        public PlayerState GetGroundedState()
        {
            return Mathf.Abs(Input.MoveInput.x) > movementData.moveInputDeadzone
                ? RunState
                : IdleState;
        }

        public void UnlockDoubleJump(bool unlocked)
        {
            canDoubleJump = unlocked;
            if (unlocked && IsGrounded)
            {
                remainingAirJumps = 1;
            }
        }

        public void SetFacing(int direction)
        {
            if (direction == 0)
            {
                return;
            }

            int normalized = direction > 0 ? 1 : -1;
            if (normalized == FacingDirection)
            {
                return;
            }

            FacingDirection = normalized;
            if (visualsPivot != null)
            {
                Vector3 scale = visualsPivot.localScale;
                scale.x = Mathf.Abs(scale.x) * FacingDirection;
                visualsPivot.localScale = scale;
            }
        }

        public void UpdateFacingFromInput(float moveX)
        {
            if (Mathf.Abs(moveX) > movementData.moveInputDeadzone)
            {
                SetFacing(moveX > 0f ? 1 : -1);
            }
        }

        public void ApplyHorizontalMovement(float inputX, float acceleration, float deceleration)
        {
            if (IsWallJumpLocked)
            {
                return;
            }

            float baseTarget = Mathf.Abs(inputX) > movementData.moveInputDeadzone
                ? Mathf.Sign(inputX) * movementData.runMaxSpeed * SpeedMultiplier
                : 0f;

            float windPush = (IsSheltered || StateMachine.CurrentState == DeadState) ? 0f : sandstormWindPushX;
            float targetSpeed = baseTarget + windPush;

            float accelRate = Mathf.Abs(baseTarget) > 0.01f ? acceleration : deceleration;
            float nextVelX = Mathf.MoveTowards(Velocity.x, targetSpeed, accelRate * Time.fixedDeltaTime);
            SetVelocityX(nextVelX);
        }

        public void EnterShelter() => shelterCount++;

        public void ExitShelter() => shelterCount = Mathf.Max(0, shelterCount - 1);

        public void EnterQuicksand(float speedMultiplier, float sinkSpeed)
        {
            quicksandCount++;
            quicksandSpeedMultiplier = Mathf.Min(quicksandSpeedMultiplier, Mathf.Clamp(speedMultiplier, 0.1f, 1f));
            quicksandSinkSpeed = Mathf.Max(quicksandSinkSpeed, sinkSpeed);
        }

        public void ExitQuicksand()
        {
            quicksandCount = Mathf.Max(0, quicksandCount - 1);
            if (quicksandCount == 0)
            {
                quicksandSpeedMultiplier = 1f;
                quicksandSinkSpeed = 0f;
            }
        }

        public void SetNearbyInteractable(IInteractable interactable)
        {
            nearbyInteractable = interactable;
            OnInteractPromptChanged?.Invoke(interactable != null ? interactable.InteractionPrompt : string.Empty);
        }

        public void ClearNearbyInteractable(IInteractable interactable)
        {
            if (nearbyInteractable == interactable)
            {
                nearbyInteractable = null;
                OnInteractPromptChanged?.Invoke(string.Empty);
            }
        }

        public void RefreshInteractPrompt(IInteractable interactable)
        {
            if (nearbyInteractable == interactable)
            {
                OnInteractPromptChanged?.Invoke(interactable.InteractionPrompt);
            }
        }

        public bool TryExecuteBufferedJump()
        {
            if (!Input.HasBufferedJump(movementData.jumpBufferTime))
            {
                return false;
            }

            if (CanCoyoteJump)
            {
                Input.ConsumeJumpBuffer();
                PerformGroundJump();
                StateMachine.ChangeState(JumpState);
                return true;
            }

            if (CanAirJump)
            {
                Input.ConsumeJumpBuffer();
                PerformAirJump();
                StateMachine.ChangeState(JumpState);
                return true;
            }

            return false;
        }

        public bool TryExecuteBufferedRoll(int? directionOverride = null)
        {
            if (!CanStartRoll() || !Input.HasBufferedRoll(movementData.rollBufferTime))
            {
                return false;
            }

            Input.ConsumeRollBuffer();
            RollState.SetDirectionOverride(directionOverride);
            StateMachine.ChangeState(RollState);
            return true;
        }

        public bool TryPrepareBufferedAttack()
        {
            if (Combat == null)
            {
                return false;
            }

            if (Input.HasBufferedPrimaryAttack(movementData.attackBufferTime) && Combat.TryPrepareAttack(0))
            {
                Input.ConsumePrimaryAttackBuffer();
                return true;
            }

            if (Input.HasBufferedSecondaryAttack(movementData.attackBufferTime) && Combat.TryPrepareAttack(1))
            {
                Input.ConsumeSecondaryAttackBuffer();
                return true;
            }

            return false;
        }

        public bool TryExecuteBufferedAttack()
        {
            if (!TryPrepareBufferedAttack())
            {
                return false;
            }

            StateMachine.ChangeState(AttackState);
            return true;
        }

        public bool CanStartRoll()
        {
            bool cooldownReady = Time.time >= lastRollEndedTime + movementData.rollCooldown;
            bool airAllowed = IsGrounded || remainingAirRolls > 0;
            return cooldownReady && airAllowed;
        }

        public void ConsumeAirRoll()
        {
            remainingAirRolls = Mathf.Max(0, remainingAirRolls - 1);
        }

        public bool CanWallSlide()
        {
            if (IsGrounded || wallReattachBlockTimer > 0f || !IsTouchingWall || Velocity.y > 0.1f)
            {
                return false;
            }

            float moveX = Input.MoveInput.x;
            return Mathf.Abs(moveX) > movementData.moveInputDeadzone
                && Mathf.Sign(moveX) == FacingDirection;
        }

        public void PerformGroundJump()
        {
            ExecuteJumpImpulse(movementData.jumpVelocity);
        }

        public void PerformAirJump()
        {
            remainingAirJumps = Mathf.Max(0, remainingAirJumps - 1);
            ExecuteJumpImpulse(movementData.doubleJumpVelocity);
        }

        public void PerformWallJump(int wallDirection)
        {
            int pushDirection = -wallDirection;
            SetFacing(pushDirection);
            SetVelocity(new Vector2(pushDirection * movementData.wallJumpVelocity.x, movementData.wallJumpVelocity.y));

            wallJumpLockTimer = movementData.wallJumpControlLockTime;
            wallReattachBlockTimer = movementData.wallReattachCooldown;
            lastJumpExecutedTime = Time.time;
            lastGroundedTime = float.NegativeInfinity;
            TriggerJumpAnimation();
        }

        public void MarkRollEnded()
        {
            lastRollEndedTime = Time.time;
        }

        private void ExecuteJumpImpulse(float jumpSpeed)
        {
            SetVelocityY(jumpSpeed);
            lastJumpExecutedTime = Time.time;
            lastGroundedTime = float.NegativeInfinity;
            TriggerJumpAnimation();
        }

        public void TriggerAnimator(string triggerName)
        {
            if (!hasValidAnimator || !animator.isActiveAndEnabled || string.IsNullOrEmpty(triggerName))
            {
                return;
            }

            if (!cachedTriggerHashes.TryGetValue(triggerName, out int hash))
            {
                hash = Animator.StringToHash(triggerName);
                cachedTriggerHashes.Add(triggerName, hash);
            }

            animator.SetTrigger(hash);
        }

        private void TriggerJumpAnimation()
        {
            AudioManager.Instance?.PlaySfx(SfxKind.Jump);
            if (hasValidAnimator && animator.isActiveAndEnabled)
            {
                animator.SetTrigger(JumpTriggerHash);
            }
        }

        private void HandleDamaged(DamageInfo damageInfo)
        {
            if (PlayerHealth == null || !PlayerHealth.IsAlive)
            {
                return;
            }

            AudioManager.Instance?.PlaySfx(SfxKind.PlayerHurt);
            HurtState.SetKnockback(damageInfo.Knockback);
            StateMachine.ChangeState(HurtState);
        }

        private void HandleDied()
        {
            StateMachine.ChangeState(DeadState);
        }

        private void HandleSandstormUpdated(SandstormState state, float intensity, float windPushX)
        {
            sandstormWindPushX = windPushX;
        }

        private void HandleUtilityInputs()
        {
            if (StateMachine.CurrentState == DeadState || StateMachine.CurrentState == HurtState)
            {
                return;
            }

            if (Input.ConsumeInteractPressed() && nearbyInteractable != null && nearbyInteractable.CanInteract(this))
            {
                nearbyInteractable.Interact(this);
            }

            if (Skills != null)
            {
                if (Input.ConsumeSkill1Pressed())
                {
                    Skills.TryUseSkill(0, FacingDirection);
                }

                if (Input.ConsumeSkill2Pressed())
                {
                    Skills.TryUseSkill(1, FacingDirection);
                }
            }
        }

        private void UpdateTimers()
        {
            if (wallJumpLockTimer > 0f)
            {
                wallJumpLockTimer -= Time.fixedDeltaTime;
            }

            if (wallReattachBlockTimer > 0f)
            {
                wallReattachBlockTimer -= Time.fixedDeltaTime;
            }
        }

        private void UpdateCollisionChecks()
        {
            Vector2 origin = transform.position;
            Vector2 groundCenter = origin + movementData.groundCheckOffset;
            bool rawGrounded = Physics2D.OverlapBox(groundCenter, movementData.groundCheckSize, 0f, groundLayer) != null;

            // Ignore floor overlap right after jump takeoff so upward impulse isn't immediately re-grounded.
            IsGrounded = rawGrounded && (Time.time - lastJumpExecutedTime > 0.08f);

            if (IsGrounded)
            {
                lastGroundedTime = Time.time;
                remainingAirJumps = canDoubleJump ? 1 : 0;
                remainingAirRolls = movementData.maxAirRolls;
            }

            Vector2 wallCenter = origin + new Vector2(movementData.wallCheckOffset.x * FacingDirection, movementData.wallCheckOffset.y);
            IsTouchingWall = Physics2D.OverlapBox(wallCenter, movementData.wallCheckSize, 0f, groundLayer) != null;
        }

        private void UpdateAnimatorParameters()
        {
            if (!hasValidAnimator || !animator.isActiveAndEnabled)
            {
                return;
            }

            animator.SetFloat(SpeedHash, Mathf.Abs(Velocity.x));
            animator.SetFloat(VerticalVelocityHash, Velocity.y);
            animator.SetBool(IsGroundedHash, IsGrounded);
            animator.SetBool(IsWallSlidingHash, StateMachine.CurrentState == WallSlideState);
            animator.SetBool(IsRollingHash, StateMachine.CurrentState == RollState);
        }

        private void OnDrawGizmosSelected()
        {
            if (movementData == null)
            {
                return;
            }

            Vector2 origin = transform.position;
            int dir = FacingDirection == 0 ? 1 : FacingDirection;

            Gizmos.color = IsGrounded ? Color.green : Color.yellow;
            Gizmos.DrawWireCube(origin + movementData.groundCheckOffset, movementData.groundCheckSize);

            Gizmos.color = IsTouchingWall ? Color.cyan : Color.red;
            Vector2 wallCenter = origin + new Vector2(movementData.wallCheckOffset.x * dir, movementData.wallCheckOffset.y);
            Gizmos.DrawWireCube(wallCenter, movementData.wallCheckSize);
        }
    }
}
