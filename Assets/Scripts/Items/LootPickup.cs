using Sandbound.Audio;
using Sandbound.Data;
using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Items
{
    public enum PickupKind
    {
        Crystal,
        WaterFlask,
        Weapon,
        Skill
    }

    [RequireComponent(typeof(Collider2D))]
    public sealed class LootPickup : MonoBehaviour, IInteractable
    {
        [Header("Pickup Type")]
        [SerializeField] private PickupKind pickupKind = PickupKind.Crystal;
        [SerializeField, Min(1)] private int amount = 5;
        [SerializeField] private float hydrationAmount = 35f;

        [Header("Item References")]
        [SerializeField] private WeaponData weaponData;
        [SerializeField] private SkillData skillData;
        [SerializeField] private LootTableData randomLootTable;
        [SerializeField] private bool rollRandomOnAwake;

        [Header("Visuals")]
        [SerializeField] private SpriteRenderer iconRenderer;

        public string InteractionPrompt
        {
            get
            {
                return pickupKind switch
                {
                    PickupKind.Weapon when weaponData != null => $"[F] Nhặt {weaponData.weaponName} ({weaponData.rarity})",
                    PickupKind.Skill when skillData != null => $"[F] Học {skillData.skillName} ({skillData.rarity})",
                    _ => string.Empty
                };
            }
        }

        private void Awake()
        {
            Collider2D col = GetComponent<Collider2D>();
            col.isTrigger = true;

            if (rollRandomOnAwake && randomLootTable != null)
            {
                InitializeFromLootTable(randomLootTable);
            }
            else
            {
                RefreshVisuals();
            }
        }

        public void InitializeFromLootTable(LootTableData table)
        {
            if (table == null)
            {
                return;
            }

            if (pickupKind == PickupKind.Weapon)
            {
                weaponData = table.RollWeapon();
            }
            else if (pickupKind == PickupKind.Skill)
            {
                skillData = table.RollSkill();
            }

            RefreshVisuals();
        }

        public void SetCrystalAmount(int crystalAmount)
        {
            pickupKind = PickupKind.Crystal;
            amount = Mathf.Max(1, crystalAmount);
            RefreshVisuals();
        }

        public bool CanInteract(PlayerController player)
        {
            if (player == null)
            {
                return false;
            }

            return (pickupKind == PickupKind.Weapon && weaponData != null)
                || (pickupKind == PickupKind.Skill && skillData != null);
        }

        public void Interact(PlayerController player)
        {
            if (!CanInteract(player))
            {
                return;
            }

            if (pickupKind == PickupKind.Weapon && player.Combat != null)
            {
                int slot = player.Combat.SecondaryWeapon == null ? 1 : 0;
                WeaponData dropped = player.Combat.GetWeapon(slot);
                player.Combat.EquipWeapon(slot, weaponData);

                if (dropped != null)
                {
                    weaponData = dropped;
                    RefreshVisuals();
                    player.RefreshInteractPrompt(this);
                }
                else
                {
                    player.ClearNearbyInteractable(this);
                    gameObject.SetActive(false);
                }
            }
            else if (pickupKind == PickupKind.Skill && player.Skills != null)
            {
                int slot = player.Skills.GetSkill(1) == null ? 1 : 0;
                SkillData dropped = player.Skills.GetSkill(slot);
                player.Skills.EquipSkill(slot, skillData);

                if (dropped != null)
                {
                    skillData = dropped;
                    RefreshVisuals();
                    player.RefreshInteractPrompt(this);
                }
                else
                {
                    player.ClearNearbyInteractable(this);
                    gameObject.SetActive(false);
                }
            }
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (!other.TryGetComponent(out PlayerController player))
            {
                return;
            }

            if (pickupKind == PickupKind.Crystal)
            {
                AudioManager.Instance?.PlaySfx(SfxKind.CrystalPickup);
                player.Wallet?.AddCrystals(amount);
                gameObject.SetActive(false);
                return;
            }

            if (pickupKind == PickupKind.WaterFlask)
            {
                AudioManager.Instance?.PlaySfx(SfxKind.WaterRestore);
                player.Hydration?.RestoreHydration(hydrationAmount);
                gameObject.SetActive(false);
                return;
            }

            if (CanInteract(player))
            {
                player.SetNearbyInteractable(this);
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            if (other.TryGetComponent(out PlayerController player))
            {
                player.ClearNearbyInteractable(this);
            }
        }

        private void RefreshVisuals()
        {
            if (iconRenderer == null)
            {
                return;
            }

            if (pickupKind == PickupKind.Weapon && weaponData != null && weaponData.icon != null)
            {
                iconRenderer.sprite = weaponData.icon;
            }
            else if (pickupKind == PickupKind.Skill && skillData != null && skillData.icon != null)
            {
                iconRenderer.sprite = skillData.icon;
            }
        }
    }
}
