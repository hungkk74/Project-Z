using System;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Combat
{
    public sealed class Health : MonoBehaviour, IDamageable
    {
        [Header("Stats")]
        [SerializeField, Min(1)] private int maxHealth = 100;
        [SerializeField, Min(0f)] private float postHitInvulnerabilityDuration;
        [SerializeField] private bool isPlayer;

        [Header("Feedback (Optional)")]
        [SerializeField] private DamageNumberChannel damageNumberChannel;
        [SerializeField] private Vector3 popupOffset = new Vector3(0f, 0.9f, 0f);

        private bool externalInvulnerable;
        private float postHitInvulnerableTimer;

        public int MaxHealth => maxHealth;
        public int CurrentHealth { get; private set; }
        public bool IsAlive => CurrentHealth > 0;
        public bool IsInvulnerable => externalInvulnerable || postHitInvulnerableTimer > 0f;

        public event Action<int, int> OnHealthChanged;
        public event Action<DamageInfo> OnDamaged;
        public event Action OnDied;

        private void Awake()
        {
            CurrentHealth = maxHealth;
        }

        private void Update()
        {
            if (postHitInvulnerableTimer > 0f)
            {
                postHitInvulnerableTimer -= Time.deltaTime;
            }
        }

        public void Initialize(int newMaxHealth, bool fillHealth = true)
        {
            maxHealth = Mathf.Max(1, newMaxHealth);
            CurrentHealth = fillHealth ? maxHealth : Mathf.Min(CurrentHealth, maxHealth);
            postHitInvulnerableTimer = 0f;
            externalInvulnerable = false;
            OnHealthChanged?.Invoke(CurrentHealth, maxHealth);
        }

        public void SetExternalInvulnerability(bool invulnerable)
        {
            externalInvulnerable = invulnerable;
        }

        public void Heal(int amount)
        {
            if (!IsAlive || amount <= 0)
            {
                return;
            }

            int nextHealth = Mathf.Min(maxHealth, CurrentHealth + amount);
            if (nextHealth == CurrentHealth)
            {
                return;
            }

            CurrentHealth = nextHealth;
            OnHealthChanged?.Invoke(CurrentHealth, maxHealth);
        }

        public void ApplyPassiveDrainDamage(int amount)
        {
            if (!IsAlive || amount <= 0)
            {
                return;
            }

            CurrentHealth = Mathf.Max(0, CurrentHealth - amount);
            OnHealthChanged?.Invoke(CurrentHealth, maxHealth);
            damageNumberChannel?.Raise(transform.position + popupOffset, amount, isPlayer);

            if (CurrentHealth == 0)
            {
                OnDied?.Invoke();
            }
        }

        public bool TakeDamage(in DamageInfo damageInfo)
        {
            if (!IsAlive || IsInvulnerable || damageInfo.Amount <= 0)
            {
                return false;
            }

            CurrentHealth = Mathf.Max(0, CurrentHealth - damageInfo.Amount);

            if (postHitInvulnerabilityDuration > 0f)
            {
                postHitInvulnerableTimer = postHitInvulnerabilityDuration;
            }

            OnHealthChanged?.Invoke(CurrentHealth, maxHealth);
            OnDamaged?.Invoke(damageInfo);
            damageNumberChannel?.Raise(transform.position + popupOffset, damageInfo.Amount, isPlayer);

            if (CurrentHealth == 0)
            {
                OnDied?.Invoke();
            }

            return true;
        }
    }
}
