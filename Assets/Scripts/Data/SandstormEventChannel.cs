using System;
using UnityEngine;

namespace Sandbound.Data
{
    public enum SandstormState
    {
        Calm,
        Warning,
        Active
    }

    [CreateAssetMenu(fileName = "SandstormEventChannel", menuName = "Sandbound/Events/Sandstorm Event Channel")]
    public sealed class SandstormEventChannel : ScriptableObject
    {
        public event Action<SandstormState, float, float> OnSandstormUpdated;

        public void Raise(SandstormState state, float normalizedIntensity, float windPushX)
        {
            OnSandstormUpdated?.Invoke(state, normalizedIntensity, windPushX);
        }
    }
}
