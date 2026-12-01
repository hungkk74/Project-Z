using UnityEngine;

namespace Sandbound.Data
{
    [CreateAssetMenu(fileName = "EnemyData", menuName = "Sandbound/Data/Enemy")]
    public sealed class EnemyData : ScriptableObject
    {
        [Header("Identity & Stats")]
        public string enemyId = "vael_soldier";
        public string enemyName = "Lính Vael";
        [Min(1)] public int maxHealth = 60;
        [Min(0)] public int crystalDropAmount = 5;

        [Header("Movement & Detection")]
        [Min(0.5f)] public float patrolSpeed = 2.4f;
        [Min(0.5f)] public float chaseSpeed = 4.6f;
        [Min(0.5f)] public float detectionRange = 8.5f;
        [Min(1f)] public float loseTargetRange = 12f;
        [Min(0.2f)] public float attackRange = 1.35f;
        [Min(0.2f)] public float groundCheckAheadDistance = 0.55f;
        [Min(0.2f)] public float groundCheckDownDistance = 1.15f;
        [Min(0.1f)] public float wallCheckDistance = 0.5f;

        [Header("Attack")]
        [Min(1)] public int attackDamage = 15;
        [Min(0.05f)] public float attackWindupDuration = 0.42f;
        [Min(0.02f)] public float attackActiveDuration = 0.12f;
        [Min(0.05f)] public float attackRecoveryDuration = 0.45f;
        [Min(0.1f)] public float attackCooldown = 0.85f;
        public Vector2 attackHitboxOffset = new Vector2(0.85f, 0f);
        public Vector2 attackHitboxSize = new Vector2(1.25f, 1.1f);
        public Vector2 attackKnockback = new Vector2(6f, 2.5f);
        [Min(0f)] public float hitStopOnPlayerHit = 0.05f;
        [Min(0f)] public float screenShakeOnPlayerHit = 0.14f;

        [Header("Stagger & Feedback")]
        [Min(0f)] public float staggerDuration = 0.28f;
        [Min(0)] public int poiseThreshold = 1;
        [Min(0.02f)] public float hitFlashDuration = 0.1f;
    }
}
