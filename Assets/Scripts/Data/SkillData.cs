using Sandbound.Combat;
using UnityEngine;

namespace Sandbound.Data
{
    public enum SkillKind
    {
        Shockwave,
        ProjectileVolley,
        SandBarrier
    }

    [CreateAssetMenu(fileName = "SkillData", menuName = "Sandbound/Data/Skill")]
    public sealed class SkillData : ScriptableObject
    {
        [Header("Identity")]
        public string skillId = "sand_wave";
        public string skillName = "Sóng Cát";
        public WeaponRarity rarity = WeaponRarity.Common;
        public SkillKind skillKind = SkillKind.Shockwave;
        public Sprite icon;

        [Header("Combat & Timing")]
        [Min(0.2f)] public float cooldown = 6f;
        [Min(0)] public int damage = 28;
        public Vector2 knockbackForce = new Vector2(8f, 3f);
        [Min(0f)] public float duration = 0.25f;
        [Min(0f)] public float hitStopDuration = 0.05f;
        [Min(0f)] public float screenShakeIntensity = 0.14f;

        [Header("Shockwave")]
        public Vector2 areaOffset = new Vector2(0.8f, 0f);
        public Vector2 areaSize = new Vector2(3.2f, 1.8f);

        [Header("Projectile Volley")]
        public Projectile projectilePrefab;
        [Min(1)] public int projectileCount = 3;
        [Min(1f)] public float projectileSpeed = 18f;
        [Min(0.1f)] public float projectileLifetime = 1.2f;
        public float verticalSpreadStep = 0.35f;
    }
}
