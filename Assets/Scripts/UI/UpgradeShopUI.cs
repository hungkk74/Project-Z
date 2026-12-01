using Sandbound.Audio;
using Sandbound.Core;
using Sandbound.Data;
using TMPro;
using UnityEngine;

namespace Sandbound.UI
{
    public sealed class UpgradeShopUI : MonoBehaviour
    {
        [SerializeField] private ProgressionManager progression;
        [SerializeField] private TMP_Text bankCrystalsText;
        [SerializeField] private TMP_Text healthUpgradeText;
        [SerializeField] private TMP_Text hydrationUpgradeText;
        [SerializeField] private TMP_Text damageUpgradeText;
        [SerializeField] private TMP_Text doubleJumpText;
        [SerializeField] private TMP_Text windbladeUnlockText;

        private void OnEnable()
        {
            if (progression != null)
            {
                progression.OnProgressionUpdated += HandleProgressionUpdated;
                RefreshLabels(progression.Data);
            }
        }

        private void OnDisable()
        {
            if (progression != null)
            {
                progression.OnProgressionUpdated -= HandleProgressionUpdated;
            }
        }

        public void BuyHealthUpgrade() => TryBuy(UpgradeType.MaxHealth);
        public void BuyHydrationUpgrade() => TryBuy(UpgradeType.MaxHydration);
        public void BuyDamageUpgrade() => TryBuy(UpgradeType.DamageBonus);
        public void BuyDoubleJumpUnlock() => TryBuy(UpgradeType.UnlockDoubleJump);

        public void BuyWindbladeUnlock()
        {
            if (progression == null || progression.Catalog == null)
            {
                return;
            }

            if (progression.TryUnlockWeapon(progression.Catalog.windbladeWeaponId, progression.Catalog.windbladeUnlockCost))
            {
                AudioManager.Instance?.PlaySfx(SfxKind.CrystalPickup);
            }
        }

        public void ClosePanel()
        {
            gameObject.SetActive(false);
        }

        private void TryBuy(UpgradeType type)
        {
            if (progression != null && progression.TryPurchaseUpgrade(type))
            {
                AudioManager.Instance?.PlaySfx(SfxKind.CrystalPickup);
            }
        }

        private void HandleProgressionUpdated(SaveData data) => RefreshLabels(data);

        private void RefreshLabels(SaveData data)
        {
            if (data == null || progression == null || progression.Catalog == null)
            {
                return;
            }

            UpgradeCatalogData cat = progression.Catalog;
            if (bankCrystalsText != null) bankCrystalsText.SetText("Lệ Thủy Tinh: {0}", data.bankCrystals);

            if (healthUpgradeText != null)
            {
                healthUpgradeText.text = data.maxHealthLevel >= cat.healthMaxLevel
                    ? "Máu Tối Đa: MAX"
                    : $"Máu +{cat.healthPerLevel} (Lv.{data.maxHealthLevel}/{cat.healthMaxLevel}) - {progression.GetUpgradeCost(UpgradeType.MaxHealth)}";
            }

            if (hydrationUpgradeText != null)
            {
                hydrationUpgradeText.text = data.maxHydrationLevel >= cat.hydrationMaxLevel
                    ? "Bình Nước: MAX"
                    : $"Nước +{cat.hydrationPerLevel} (Lv.{data.maxHydrationLevel}/{cat.hydrationMaxLevel}) - {progression.GetUpgradeCost(UpgradeType.MaxHydration)}";
            }

            if (damageUpgradeText != null)
            {
                damageUpgradeText.text = data.damageBonusLevel >= cat.damageMaxLevel
                    ? "Sát Thương: MAX"
                    : $"Sát Thương +{cat.damagePerLevel} (Lv.{data.damageBonusLevel}/{cat.damageMaxLevel}) - {progression.GetUpgradeCost(UpgradeType.DamageBonus)}";
            }

            if (doubleJumpText != null)
            {
                doubleJumpText.text = data.doubleJumpUnlocked
                    ? "Nhảy Kép: ĐÃ MỞ"
                    : $"Mở Nhảy Kép - {cat.doubleJumpUnlockCost}";
            }

            if (windbladeUnlockText != null)
            {
                bool unlocked = data.unlockedWeaponIds.Contains(cat.windbladeWeaponId);
                windbladeUnlockText.text = unlocked
                    ? "Kiếm Lưỡi Gió: ĐÃ MỞ"
                    : $"Mở Kiếm Lưỡi Gió - {cat.windbladeUnlockCost}";
            }
        }
    }
}
