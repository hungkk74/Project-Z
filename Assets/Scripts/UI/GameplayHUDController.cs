using Sandbound.Combat;
using Sandbound.Data;
using Sandbound.Items;
using Sandbound.Player;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Sandbound.UI
{
    public sealed class GameplayHUDController : MonoBehaviour
    {
        [Header("Player References")]
        [SerializeField] private PlayerController player;
        [SerializeField] private SandstormEventChannel sandstormChannel;

        [Header("Bars & Counters")]
        [SerializeField] private Image healthFillImage;
        [SerializeField] private TMP_Text healthText;
        [SerializeField] private Image hydrationFillImage;
        [SerializeField] private TMP_Text crystalText;

        [Header("Equipment Slots")]
        [SerializeField] private TMP_Text primaryWeaponText;
        [SerializeField] private TMP_Text secondaryWeaponText;
        [SerializeField] private TMP_Text primarySkillText;
        [SerializeField] private Image primarySkillCooldownOverlay;
        [SerializeField] private TMP_Text secondarySkillText;
        [SerializeField] private Image secondarySkillCooldownOverlay;

        [Header("Prompts & Sandstorm")]
        [SerializeField] private TMP_Text interactPromptText;
        [SerializeField] private Image sandstormOverlayImage;
        [SerializeField] private TMP_Text sandstormStatusText;
        [SerializeField] private Color stormOverlayColor = new Color(0.76f, 0.45f, 0.22f, 1f);

        private Health playerHealth;
        private PlayerHydration playerHydration;
        private PlayerCombat playerCombat;
        private PlayerSkills playerSkills;
        private CrystalWallet playerWallet;

        private float targetStormAlpha;

        private void Awake()
        {
            if (player != null)
            {
                playerHealth = player.GetComponent<Health>();
                playerHydration = player.GetComponent<PlayerHydration>();
                playerCombat = player.GetComponent<PlayerCombat>();
                playerSkills = player.GetComponent<PlayerSkills>();
                playerWallet = player.GetComponent<CrystalWallet>();
            }
        }

        private void OnEnable()
        {
            if (playerHealth != null)
            {
                playerHealth.OnHealthChanged += HandleHealthChanged;
                HandleHealthChanged(playerHealth.CurrentHealth, playerHealth.MaxHealth);
            }

            if (playerHydration != null)
            {
                playerHydration.OnHydrationChanged += HandleHydrationChanged;
                HandleHydrationChanged(playerHydration.CurrentHydration, playerHydration.MaxHydration);
            }

            if (playerCombat != null)
            {
                playerCombat.OnWeaponEquipped += HandleWeaponEquipped;
                HandleWeaponEquipped(0, playerCombat.PrimaryWeapon);
                HandleWeaponEquipped(1, playerCombat.SecondaryWeapon);
            }

            if (playerSkills != null)
            {
                playerSkills.OnSkillEquipped += HandleSkillEquipped;
                playerSkills.OnSkillCooldownUpdated += HandleSkillCooldown;
                HandleSkillEquipped(0, playerSkills.GetSkill(0));
                HandleSkillEquipped(1, playerSkills.GetSkill(1));
            }

            if (playerWallet != null)
            {
                playerWallet.OnRunCrystalsChanged += HandleCrystalsChanged;
                HandleCrystalsChanged(playerWallet.RunCrystals);
            }

            if (player != null)
            {
                player.OnInteractPromptChanged += HandleInteractPromptChanged;
                HandleInteractPromptChanged(string.Empty);
            }

            if (sandstormChannel != null)
            {
                sandstormChannel.OnSandstormUpdated += HandleSandstormUpdated;
            }
        }

        private void OnDisable()
        {
            if (playerHealth != null) playerHealth.OnHealthChanged -= HandleHealthChanged;
            if (playerHydration != null) playerHydration.OnHydrationChanged -= HandleHydrationChanged;
            if (playerCombat != null) playerCombat.OnWeaponEquipped -= HandleWeaponEquipped;
            if (playerSkills != null)
            {
                playerSkills.OnSkillEquipped -= HandleSkillEquipped;
                playerSkills.OnSkillCooldownUpdated -= HandleSkillCooldown;
            }
            if (playerWallet != null) playerWallet.OnRunCrystalsChanged -= HandleCrystalsChanged;
            if (player != null) player.OnInteractPromptChanged -= HandleInteractPromptChanged;
            if (sandstormChannel != null) sandstormChannel.OnSandstormUpdated -= HandleSandstormUpdated;
        }

        private void Update()
        {
            if (sandstormOverlayImage == null)
            {
                return;
            }

            float shelteredScale = (player != null && player.IsSheltered) ? 0.35f : 1f;
            Color c = stormOverlayColor;
            c.a = Mathf.MoveTowards(sandstormOverlayImage.color.a, targetStormAlpha * shelteredScale, 1.5f * Time.deltaTime);
            sandstormOverlayImage.color = c;
        }

        private void HandleHealthChanged(int current, int max)
        {
            if (healthFillImage != null)
            {
                healthFillImage.fillAmount = max > 0 ? (float)current / max : 0f;
            }

            if (healthText != null)
            {
                healthText.SetText("{0}/{1}", current, max);
            }
        }

        private void HandleHydrationChanged(float current, float max)
        {
            if (hydrationFillImage != null)
            {
                hydrationFillImage.fillAmount = max > 0f ? current / max : 0f;
            }
        }

        private void HandleCrystalsChanged(int amount)
        {
            if (crystalText != null)
            {
                crystalText.SetText("{0}", amount);
            }
        }

        private void HandleWeaponEquipped(int slot, WeaponData weapon)
        {
            TMP_Text target = slot == 0 ? primaryWeaponText : secondaryWeaponText;
            if (target != null)
            {
                target.text = weapon != null ? weapon.weaponName : "---";
            }
        }

        private void HandleSkillEquipped(int slot, SkillData skill)
        {
            TMP_Text target = slot == 0 ? primarySkillText : secondarySkillText;
            if (target != null)
            {
                target.text = skill != null ? skill.skillName : "---";
            }
        }

        private void HandleSkillCooldown(int slot, float remaining, float total)
        {
            Image overlay = slot == 0 ? primarySkillCooldownOverlay : secondarySkillCooldownOverlay;
            if (overlay != null)
            {
                overlay.fillAmount = total > 0f ? Mathf.Clamp01(remaining / total) : 0f;
            }
        }

        private void HandleInteractPromptChanged(string prompt)
        {
            if (interactPromptText != null)
            {
                interactPromptText.text = prompt;
                interactPromptText.gameObject.SetActive(!string.IsNullOrEmpty(prompt));
            }
        }

        private void HandleSandstormUpdated(SandstormState state, float normalizedIntensity, float _)
        {
            targetStormAlpha = normalizedIntensity * 0.55f;

            if (sandstormStatusText != null)
            {
                sandstormStatusText.text = state switch
                {
                    SandstormState.Warning => "CẢNH BÁO BÃO CÁT!",
                    SandstormState.Active => (player != null && player.IsSheltered) ? "ĐANG TRÚ BÃO" : "BÃO CÁT ĐANG ĐỔ BỘ",
                    _ => string.Empty
                };
            }
        }
    }
}
