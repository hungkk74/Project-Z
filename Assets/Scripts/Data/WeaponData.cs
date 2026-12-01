using System;
using Sandbound.Combat;
using UnityEngine;

namespace Sandbound.Data
{
    public enum WeaponKind
    {
        Melee,
        Ranged
    }

    public enum WeaponRarity
    {
        Common,
        Rare,
        Epic
    }

    [Serializable]
    public struct MeleeComboStep
    {
        public string animationTrigger;
        [Min(0.1f)] public float damageMultiplier;
        [Min(0.01f)] public float startupDuration;
        [Min(0.02f)] public float activeDuration;
        [Min(0.01f)] public float recoveryDuration;
        public Vector2 hitboxOffset;
        public Vector2 hitboxSize;
        public float lungeSpeed;
        public Vector2 knockbackForce;
        [Min(0f)] public float hitStopDuration;
        [Min(0f)] public float screenShakeIntensity;
    }

    [CreateAssetMenu(fileName = "WeaponData", menuName = "Sandbound/Data/Weapon")]
    public sealed class WeaponData : ScriptableObject
    {
        [Header("Identity")]
        public string weaponId = "curved_dagger";
        public string weaponName = "Dao Cong";
        public WeaponKind weaponKind = WeaponKind.Melee;
        public WeaponRarity rarity = WeaponRarity.Common;
        public Sprite icon;

        [Header("Base Combat")]
        [Min(1)] public int baseDamage = 18;
        [Min(0.05f)] public float comboResetWindow = 0.65f;

        [Header("Melee Combo (3 steps recommended)")]
        public MeleeComboStep[] comboSteps = new MeleeComboStep[]
        {
            new MeleeComboStep
            {
                animationTrigger = "Attack1",
                damageMultiplier = 1.0f,
                startupDuration = 0.05f,
                activeDuration = 0.09f,
                recoveryDuration = 0.10f,
                hitboxOffset = new Vector2(0.9f, 0f),
                hitboxSize = new Vector2(1.4f, 1.1f),
                lungeSpeed = 4.5f,
                knockbackForce = new Vector2(4f, 1.5f),
                hitStopDuration = 0.04f,
                screenShakeIntensity = 0.09f
            },
            new MeleeComboStep
            {
                animationTrigger = "Attack2",
                damageMultiplier = 1.15f,
                startupDuration = 0.05f,
                activeDuration = 0.09f,
                recoveryDuration = 0.10f,
                hitboxOffset = new Vector2(0.95f, 0.05f),
                hitboxSize = new Vector2(1.5f, 1.2f),
                lungeSpeed = 5.5f,
                knockbackForce = new Vector2(4.5f, 2f),
                hitStopDuration = 0.045f,
                screenShakeIntensity = 0.10f
            },
            new MeleeComboStep
            {
                animationTrigger = "Attack3",
                damageMultiplier = 1.6f,
                startupDuration = 0.08f,
                activeDuration = 0.12f,
                recoveryDuration = 0.16f,
                hitboxOffset = new Vector2(1.1f, 0.05f),
                hitboxSize = new Vector2(1.8f, 1.3f),
                lungeSpeed = 7.5f,
                knockbackForce = new Vector2(7.5f, 3f),
                hitStopDuration = 0.07f,
                screenShakeIntensity = 0.16f
            }
        };

        [Header("Ranged Settings")]
        public Projectile projectilePrefab;
        public string rangedAnimationTrigger = "Shoot";
        [Min(1f)] public float projectileSpeed = 20f;
        [Min(0.1f)] public float projectileLifetime = 1.6f;
        public Vector2 projectileSpawnOffset = new Vector2(0.65f, 0.1f);
        public Vector2 rangedKnockbackForce = new Vector2(3.5f, 1f);
        [Min(0.01f)] public float rangedStartupDuration = 0.05f;
        [Min(0.02f)] public float rangedRecoveryDuration = 0.22f;
        [Min(0f)] public float rangedCooldown = 0.38f;
        [Min(0f)] public float rangedHitStopDuration = 0.03f;
        [Min(0f)] public float rangedScreenShakeIntensity = 0.07f;
    }
}
