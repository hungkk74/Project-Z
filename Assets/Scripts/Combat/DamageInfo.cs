using UnityEngine;

namespace Sandbound.Combat
{
    public readonly struct DamageInfo
    {
        public readonly int Amount;
        public readonly Vector2 Knockback;
        public readonly Vector2 HitPoint;
        public readonly GameObject Attacker;
        public readonly float HitStopDuration;
        public readonly float ScreenShakeIntensity;

        public DamageInfo(
            int amount,
            Vector2 knockback,
            Vector2 hitPoint,
            GameObject attacker,
            float hitStopDuration = 0f,
            float screenShakeIntensity = 0f)
        {
            Amount = amount;
            Knockback = knockback;
            HitPoint = hitPoint;
            Attacker = attacker;
            HitStopDuration = hitStopDuration;
            ScreenShakeIntensity = screenShakeIntensity;
        }
    }
}
