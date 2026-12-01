using System;
using Sandbound.Combat;
using UnityEngine;

namespace Sandbound.Player
{
    public sealed class PlayerHydration : MonoBehaviour
    {
        [Header("Hydration")]
        [SerializeField, Min(10f)] private float maxHydration = 100f;
        [SerializeField, Min(0f)] private float passiveDrainPerSecond = 0.85f;
        [SerializeField, Min(1f)] private float runningDrainMultiplier = 1.6f;
        [SerializeField, Min(0f)] private float rollHydrationCost = 4f;

        [Header("Dehydration Penalty")]
        [SerializeField, Min(0.2f)] private float dehydrationDamageInterval = 1.5f;
        [SerializeField, Min(1)] private int dehydrationDamageAmount = 4;

        private Health health;
        private int oasisCount;
        private float oasisRegenPerSecond;
        private float dehydrationTimer;
        private bool isRunning;

        public float MaxHydration => maxHydration;
        public float CurrentHydration { get; private set; }
        public bool IsDehydrated => CurrentHydration <= 0.01f;

        public event Action<float, float> OnHydrationChanged;

        private void Awake()
        {
            health = GetComponent<Health>();
            CurrentHydration = maxHydration;
        }

        private void Update()
        {
            if (health != null && !health.IsAlive)
            {
                return;
            }

            if (oasisCount > 0)
            {
                RestoreHydration(oasisRegenPerSecond * Time.deltaTime);
                dehydrationTimer = 0f;
                return;
            }

            float drain = passiveDrainPerSecond * (isRunning ? runningDrainMultiplier : 1f) * Time.deltaTime;
            ConsumeHydration(drain);

            if (IsDehydrated && health != null)
            {
                dehydrationTimer += Time.deltaTime;
                if (dehydrationTimer >= dehydrationDamageInterval)
                {
                    dehydrationTimer = 0f;
                    health.ApplyPassiveDrainDamage(dehydrationDamageAmount);
                }
            }
            else
            {
                dehydrationTimer = 0f;
            }
        }

        public void Initialize(float newMaxHydration, bool fill = true)
        {
            maxHydration = Mathf.Max(10f, newMaxHydration);
            CurrentHydration = fill ? maxHydration : Mathf.Min(CurrentHydration, maxHydration);
            dehydrationTimer = 0f;
            OnHydrationChanged?.Invoke(CurrentHydration, maxHydration);
        }

        public void SetRunning(bool running) => isRunning = running;

        public void NotifyRollUsed() => ConsumeHydration(rollHydrationCost);

        public void RestoreHydration(float amount)
        {
            if (amount <= 0f || CurrentHydration >= maxHydration)
            {
                return;
            }

            CurrentHydration = Mathf.Min(maxHydration, CurrentHydration + amount);
            OnHydrationChanged?.Invoke(CurrentHydration, maxHydration);
        }

        public void ConsumeHydration(float amount)
        {
            if (amount <= 0f || CurrentHydration <= 0f)
            {
                return;
            }

            CurrentHydration = Mathf.Max(0f, CurrentHydration - amount);
            OnHydrationChanged?.Invoke(CurrentHydration, maxHydration);
        }

        public void EnterOasis(float regenPerSecond)
        {
            oasisCount++;
            oasisRegenPerSecond = Mathf.Max(oasisRegenPerSecond, regenPerSecond);
        }

        public void ExitOasis()
        {
            oasisCount = Mathf.Max(0, oasisCount - 1);
            if (oasisCount == 0)
            {
                oasisRegenPerSecond = 0f;
            }
        }
    }
}
