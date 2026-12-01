using System;
using UnityEngine;

namespace Sandbound.Data
{
    [CreateAssetMenu(fileName = "CombatFeedbackChannel", menuName = "Sandbound/Events/Combat Feedback Channel")]
    public sealed class CombatFeedbackChannel : ScriptableObject
    {
        public event Action<float, float> OnHitFeedbackRequested;

        public void Raise(float hitStopDuration, float screenShakeIntensity)
        {
            OnHitFeedbackRequested?.Invoke(hitStopDuration, screenShakeIntensity);
        }
    }
}
