using System.Collections;
using Sandbound.Core;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Combat
{
    public sealed class HitStopController : MonoBehaviour
    {
        [SerializeField] private CombatFeedbackChannel feedbackChannel;

        private Coroutine hitStopCoroutine;
        private float hitStopEndTime;

        private void OnEnable()
        {
            if (feedbackChannel != null)
            {
                feedbackChannel.OnHitFeedbackRequested += HandleHitFeedback;
            }
        }

        private void OnDisable()
        {
            if (feedbackChannel != null)
            {
                feedbackChannel.OnHitFeedbackRequested -= HandleHitFeedback;
            }

            if (hitStopCoroutine != null)
            {
                StopCoroutine(hitStopCoroutine);
                hitStopCoroutine = null;

                if (!IsGamePaused())
                {
                    Time.timeScale = 1f;
                }
            }
        }

        private void HandleHitFeedback(float hitStopDuration, float screenShakeIntensity)
        {
            if (hitStopDuration <= 0f || IsGamePaused())
            {
                return;
            }

            hitStopEndTime = Mathf.Max(hitStopEndTime, Time.unscaledTime + hitStopDuration);
            if (hitStopCoroutine == null)
            {
                hitStopCoroutine = StartCoroutine(HitStopRoutine());
            }
        }

        private IEnumerator HitStopRoutine()
        {
            Time.timeScale = 0f;

            while (Time.unscaledTime < hitStopEndTime)
            {
                if (IsGamePaused())
                {
                    hitStopCoroutine = null;
                    yield break;
                }

                yield return null;
            }

            if (!IsGamePaused())
            {
                Time.timeScale = 1f;
            }

            hitStopCoroutine = null;
        }

        private static bool IsGamePaused()
        {
            return GameManager.Instance != null && GameManager.Instance.CurrentState == GameState.Paused;
        }
    }
}
