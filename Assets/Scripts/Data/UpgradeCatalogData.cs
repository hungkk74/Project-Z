using UnityEngine;

namespace Sandbound.Data
{
    public enum UpgradeType
    {
        MaxHealth,
        MaxHydration,
        DamageBonus,
        UnlockDoubleJump
    }

    [CreateAssetMenu(fileName = "UpgradeCatalogData", menuName = "Sandbound/Data/Upgrade Catalog")]
    public sealed class UpgradeCatalogData : ScriptableObject
    {
        [Header("Health Upgrade")]
        [Min(1)] public int healthMaxLevel = 5;
        [Min(1)] public int healthPerLevel = 15;
        [Min(1)] public int healthBaseCost = 15;
        [Min(1)] public int healthCostStep = 10;

        [Header("Hydration Upgrade")]
        [Min(1)] public int hydrationMaxLevel = 5;
        [Min(1)] public float hydrationPerLevel = 15f;
        [Min(1)] public int hydrationBaseCost = 12;
        [Min(1)] public int hydrationCostStep = 8;

        [Header("Damage Upgrade")]
        [Min(1)] public int damageMaxLevel = 5;
        [Min(1)] public int damagePerLevel = 3;
        [Min(1)] public int damageBaseCost = 20;
        [Min(1)] public int damageCostStep = 15;

        [Header("Mobility & Weapon Unlocks")]
        [Min(1)] public int doubleJumpUnlockCost = 35;
        [Min(1)] public int windbladeUnlockCost = 30;
        public string windbladeWeaponId = "windblade_sword";
    }
}
