using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Level
{
    public sealed class SandstormController : MonoBehaviour
    {
        [SerializeField] private SandstormEventChannel sandstormChannel;

        [Header("Cycle Timings")]
        [SerializeField] private bool enableStormCycle = true;
        [SerializeField, Min(1f)] private float calmDuration = 35f;
        [SerializeField, Min(1f)] private float warningDuration = 4f;
        [SerializeField, Min(1f)] private float stormDuration = 12f;

        [Header("Wind Settings")]
        [SerializeField, Min(0f)] private float stormWindSpeed = 4.2f;
        [SerializeField] private bool alternateWindDirection = true;

        private float stateTimer;
        private int windDirection = -1;

        public SandstormState CurrentState { get; private set; } = SandstormState.Calm;
        public float CurrentWindPushX { get; private set; }

        private void Start()
        {
            EnterState(SandstormState.Calm);
        }

        private void Update()
        {
            if (!enableStormCycle)
            {
                return;
            }

            stateTimer -= Time.deltaTime;
            if (stateTimer > 0f)
            {
                return;
            }

            switch (CurrentState)
            {
                case SandstormState.Calm:
                    EnterState(SandstormState.Warning);
                    break;
                case SandstormState.Warning:
                    EnterState(SandstormState.Active);
                    break;
                case SandstormState.Active:
                    if (alternateWindDirection)
                    {
                        windDirection = -windDirection;
                    }
                    EnterState(SandstormState.Calm);
                    break;
            }
        }

        public void SetStormCycleEnabled(bool enabledCycle)
        {
            enableStormCycle = enabledCycle;
            if (!enabledCycle && CurrentState != SandstormState.Calm)
            {
                EnterState(SandstormState.Calm);
            }
        }

        public void TriggerImmediateStorm(float durationOverride = -1f, int direction = -1)
        {
            windDirection = direction >= 0 ? 1 : -1;
            EnterState(SandstormState.Active);
            if (durationOverride > 0f)
            {
                stateTimer = durationOverride;
            }
        }

        private void EnterState(SandstormState nextState)
        {
            CurrentState = nextState;

            switch (nextState)
            {
                case SandstormState.Calm:
                    stateTimer = calmDuration;
                    CurrentWindPushX = 0f;
                    sandstormChannel?.Raise(SandstormState.Calm, 0f, 0f);
                    break;

                case SandstormState.Warning:
                    stateTimer = warningDuration;
                    CurrentWindPushX = windDirection * stormWindSpeed * 0.25f;
                    sandstormChannel?.Raise(SandstormState.Warning, 0.35f, CurrentWindPushX);
                    break;

                case SandstormState.Active:
                    stateTimer = stormDuration;
                    CurrentWindPushX = windDirection * stormWindSpeed;
                    sandstormChannel?.Raise(SandstormState.Active, 1f, CurrentWindPushX);
                    break;
            }
        }
    }
}
