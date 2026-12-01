using System;
using Sandbound.Combat;
using Sandbound.Data;
using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Core
{
    public sealed class ProgressionManager : MonoBehaviour
    {
        [SerializeField] private UpgradeCatalogData upgradeCatalog;
        [SerializeField] private WeaponData[] weaponDatabase;

        public SaveData Data { get; private set; }
        public UpgradeCatalogData Catalog => upgradeCatalog;

        public event Action<SaveData> OnProgressionUpdated;

        private void Awake()
        {
            Reload();
        }

        public void InitializeForTest(UpgradeCatalogData catalog, SaveData initialData = null)
        {
            upgradeCatalog = catalog;
            Data = initialData ?? new SaveData();
        }

        public void Reload(string customPath = null)
        {
            Data = SaveSystem.Load(customPath);
            OnProgressionUpdated?.Invoke(Data);
        }

        public void SaveProgress(string customPath = null)
        {
            SaveSystem.Save(Data, customPath);
            OnProgressionUpdated?.Invoke(Data);
        }

        public void DepositRunCrystals(int amount, string customPath = null)
        {
            if (amount <= 0)
            {
                return;
            }

            Data.bankCrystals += amount;
            SaveProgress(customPath);
        }

        public int GetUpgradeCost(UpgradeType type)
        {
            if (upgradeCatalog == null || Data == null)
            {
                return int.MaxValue;
            }

            return type switch
            {
                UpgradeType.MaxHealth => upgradeCatalog.healthBaseCost + Data.maxHealthLevel * upgradeCatalog.healthCostStep,
                UpgradeType.MaxHydration => upgradeCatalog.hydrationBaseCost + Data.maxHydrationLevel * upgradeCatalog.hydrationCostStep,
                UpgradeType.DamageBonus => upgradeCatalog.damageBaseCost + Data.damageBonusLevel * upgradeCatalog.damageCostStep,
                UpgradeType.UnlockDoubleJump => upgradeCatalog.doubleJumpUnlockCost,
                _ => int.MaxValue
            };
        }

        public bool CanPurchaseUpgrade(UpgradeType type)
        {
            if (upgradeCatalog == null || Data == null)
            {
                return false;
            }

            bool atMax = type switch
            {
                UpgradeType.MaxHealth => Data.maxHealthLevel >= upgradeCatalog.healthMaxLevel,
                UpgradeType.MaxHydration => Data.maxHydrationLevel >= upgradeCatalog.hydrationMaxLevel,
                UpgradeType.DamageBonus => Data.damageBonusLevel >= upgradeCatalog.damageMaxLevel,
                UpgradeType.UnlockDoubleJump => Data.doubleJumpUnlocked,
                _ => true
            };

            return !atMax && Data.bankCrystals >= GetUpgradeCost(type);
        }

        public bool TryPurchaseUpgrade(UpgradeType type, string customPath = null)
        {
            if (!CanPurchaseUpgrade(type))
            {
                return false;
            }

            int cost = GetUpgradeCost(type);
            Data.bankCrystals -= cost;

            switch (type)
            {
                case UpgradeType.MaxHealth:
                    Data.maxHealthLevel++;
                    break;
                case UpgradeType.MaxHydration:
                    Data.maxHydrationLevel++;
                    break;
                case UpgradeType.DamageBonus:
                    Data.damageBonusLevel++;
                    break;
                case UpgradeType.UnlockDoubleJump:
                    Data.doubleJumpUnlocked = true;
                    break;
            }

            SaveProgress(customPath);
            return true;
        }

        public bool TryUnlockWeapon(string weaponId, int cost, string customPath = null)
        {
            if (Data == null || string.IsNullOrEmpty(weaponId) || Data.unlockedWeaponIds.Contains(weaponId) || Data.bankCrystals < cost)
            {
                return false;
            }

            Data.bankCrystals -= cost;
            Data.unlockedWeaponIds.Add(weaponId);
            SaveProgress(customPath);
            return true;
        }

        public int GetFlatDamageBonus()
        {
            return (upgradeCatalog != null && Data != null)
                ? Data.damageBonusLevel * upgradeCatalog.damagePerLevel
                : 0;
        }

        public void ApplyToPlayer(PlayerController player)
        {
            if (player == null || Data == null)
            {
                return;
            }

            player.UnlockDoubleJump(Data.doubleJumpUnlocked);

            if (upgradeCatalog != null)
            {
                Health health = player.GetComponent<Health>();
                if (health != null)
                {
                    int bonusHp = Data.maxHealthLevel * upgradeCatalog.healthPerLevel;
                    health.Initialize(health.MaxHealth + bonusHp, fillHealth: true);
                }

                PlayerHydration hydration = player.GetComponent<PlayerHydration>();
                if (hydration != null)
                {
                    float bonusWater = Data.maxHydrationLevel * upgradeCatalog.hydrationPerLevel;
                    hydration.Initialize(hydration.MaxHydration + bonusWater, fill: true);
                }
            }

            if (player.Combat != null)
            {
                player.Combat.SetBonusDamage(GetFlatDamageBonus());
                if (weaponDatabase != null)
                {
                    WeaponData primary = FindWeaponById(Data.equippedPrimaryWeaponId);
                    WeaponData secondary = FindWeaponById(Data.equippedSecondaryWeaponId);
                    if (primary != null) player.Combat.EquipWeapon(0, primary);
                    if (secondary != null) player.Combat.EquipWeapon(1, secondary);
                }
            }
        }

        private WeaponData FindWeaponById(string weaponId)
        {
            if (weaponDatabase == null || string.IsNullOrEmpty(weaponId))
            {
                return null;
            }

            for (int i = 0; i < weaponDatabase.Length; i++)
            {
                if (weaponDatabase[i] != null && weaponDatabase[i].weaponId == weaponId)
                {
                    return weaponDatabase[i];
                }
            }

            return null;
        }
    }
}
