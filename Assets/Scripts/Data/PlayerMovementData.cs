using UnityEngine;

namespace Sandbound.Data
{
    [CreateAssetMenu(fileName = "PlayerMovementData", menuName = "Sandbound/Data/Player Movement")]
    public sealed class PlayerMovementData : ScriptableObject
    {
        [Header("Run")]
        [Min(0.1f)] public float runMaxSpeed = 8.5f;
        [Min(1f)] public float groundAcceleration = 85f;
        [Min(1f)] public float groundDeceleration = 95f;
        [Min(1f)] public float airAcceleration = 55f;
        [Min(1f)] public float airDeceleration = 40f;
        [Range(0.01f, 0.5f)] public float moveInputDeadzone = 0.15f;

        [Header("Jump")]
        [Min(1f)] public float jumpVelocity = 14f;
        [Min(1f)] public float doubleJumpVelocity = 12.5f;
        [Min(0.1f)] public float baseGravityScale = 3.5f;
        [Min(1f)] public float fallGravityMultiplier = 1.65f;
        [Min(1f)] public float maxFallSpeed = 18f;
        [Range(0.1f, 1f)] public float jumpCutMultiplier = 0.45f;
        [Range(0f, 0.3f)] public float coyoteTime = 0.1f;
        [Range(0f, 0.3f)] public float jumpBufferTime = 0.12f;
        public bool canDoubleJumpByDefault = false;

        [Header("Roll")]
        [Min(1f)] public float rollSpeed = 13.5f;
        [Min(0.05f)] public float rollDuration = 0.28f;
        [Min(0f)] public float rollIFrameDuration = 0.24f;
        [Min(0f)] public float rollCooldown = 0.45f;
        [Range(0f, 0.3f)] public float rollBufferTime = 0.1f;
        [Min(0f)] public float rollGravityScale = 1f;
        [Min(0)] public int maxAirRolls = 1;
        public bool canJumpCancelRoll = true;

        [Header("Combat Timing")]
        [Range(0f, 0.3f)] public float attackBufferTime = 0.14f;

        [Header("Wall Slide & Wall Jump")]
        [Min(0.5f)] public float wallSlideSpeed = 2.5f;
        public Vector2 wallJumpVelocity = new Vector2(8.5f, 13.5f);
        [Range(0f, 0.4f)] public float wallJumpControlLockTime = 0.12f;
        [Range(0f, 0.3f)] public float wallReattachCooldown = 0.1f;

        [Header("Collision Checks (PPU 16)")]
        public Vector2 groundCheckOffset = new Vector2(0f, -0.625f);
        public Vector2 groundCheckSize = new Vector2(0.55f, 0.12f);
        public Vector2 wallCheckOffset = new Vector2(0.42f, 0f);
        public Vector2 wallCheckSize = new Vector2(0.14f, 0.75f);
    }
}
