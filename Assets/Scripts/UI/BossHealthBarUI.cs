using Sandbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Sandbound.UI
{
    public sealed class BossHealthBarUI : MonoBehaviour
    {
        [SerializeField] private GameObject rootPanel;
        [SerializeField] private TMP_Text bossNameText;
        [SerializeField] private Image fillImage;

        private Health boundHealth;

        private void Awake()
        {
            Hide();
        }

        private void OnDisable()
        {
            Unbind();
        }

        public void Show(string title, Health health)
        {
            Unbind();
            boundHealth = health;

            if (rootPanel != null) rootPanel.SetActive(true);
            if (bossNameText != null) bossNameText.text = title;

            if (boundHealth != null)
            {
                boundHealth.OnHealthChanged += HandleHealthChanged;
                HandleHealthChanged(boundHealth.CurrentHealth, boundHealth.MaxHealth);
            }
        }

        public void Hide()
        {
            Unbind();
            if (rootPanel != null) rootPanel.SetActive(false);
        }

        private void Unbind()
        {
            if (boundHealth != null)
            {
                boundHealth.OnHealthChanged -= HandleHealthChanged;
                boundHealth = null;
            }
        }

        private void HandleHealthChanged(int current, int max)
        {
            if (fillImage != null)
            {
                fillImage.fillAmount = max > 0 ? (float)current / max : 0f;
            }
        }
    }
}
