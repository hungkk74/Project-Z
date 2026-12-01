using Sandbound.Core;
using Sandbound.Data;
using UnityEngine;
using UnityEngine.Rendering;

namespace Sandbound.Combat
{
    [RequireComponent(typeof(Camera))]
    public sealed class CameraShakeController : MonoBehaviour
    {
        [SerializeField] private CombatFeedbackChannel feedbackChannel;
        [SerializeField, Min(0.01f)] private float defaultShakeDuration = 0.12f;
        [SerializeField, Min(1)] private int pixelsPerUnit = 16;

        private Camera targetCamera;
        private float shakeTimeRemaining;
        private float shakeDuration;
        private float currentIntensity;
        private Vector2 currentPixelOffset;
        private Vector3 savedPosition;
        private bool hasAppliedOffset;

        private void Awake()
        {
            targetCamera = GetComponent<Camera>();
        }

        private void OnEnable()
        {
            if (feedbackChannel != null)
            {
                feedbackChannel.OnHitFeedbackRequested += HandleHitFeedback;
            }

            RenderPipelineManager.beginCameraRendering += OnBeginCameraRendering;
            RenderPipelineManager.endCameraRendering += OnEndCameraRendering;
        }

        private void OnDisable()
        {
            if (feedbackChannel != null)
            {
                feedbackChannel.OnHitFeedbackRequested -= HandleHitFeedback;
            }

            RenderPipelineManager.beginCameraRendering -= OnBeginCameraRendering;
            RenderPipelineManager.endCameraRendering -= OnEndCameraRendering;
            RestorePositionIfNeeded();
        }

        private void Update()
        {
            if (shakeTimeRemaining <= 0f)
            {
                currentPixelOffset = Vector2.zero;
                return;
            }

            shakeTimeRemaining = Mathf.Max(0f, shakeTimeRemaining - Time.unscaledDeltaTime);
            float normalizedTime = shakeDuration > 0f ? shakeTimeRemaining / shakeDuration : 0f;
            float amplitude = currentIntensity * normalizedTime;

            Vector2 rawOffset = Random.insideUnitCircle * amplitude;
            float pixelStep = 1f / pixelsPerUnit;
            currentPixelOffset = new Vector2(
                Mathf.Round(rawOffset.x / pixelStep) * pixelStep,
                Mathf.Round(rawOffset.y / pixelStep) * pixelStep);
        }

        private void HandleHitFeedback(float hitStopDuration, float screenShakeIntensity)
        {
            if (screenShakeIntensity <= 0f)
            {
                return;
            }

            shakeDuration = defaultShakeDuration;
            shakeTimeRemaining = defaultShakeDuration;
            currentIntensity = Mathf.Max(currentIntensity, screenShakeIntensity);
        }

        private void OnBeginCameraRendering(ScriptableRenderContext context, Camera cam)
        {
            if (cam != targetCamera
                || shakeTimeRemaining <= 0f
                || currentPixelOffset == Vector2.zero
                || (GameManager.Instance != null && GameManager.Instance.CurrentState == GameState.Paused))
            {
                return;
            }

            savedPosition = targetCamera.transform.position;
            targetCamera.transform.position = savedPosition + new Vector3(currentPixelOffset.x, currentPixelOffset.y, 0f);
            hasAppliedOffset = true;
        }

        private void OnEndCameraRendering(ScriptableRenderContext context, Camera cam)
        {
            if (cam != targetCamera)
            {
                return;
            }

            RestorePositionIfNeeded();
        }

        private void RestorePositionIfNeeded()
        {
            if (!hasAppliedOffset)
            {
                return;
            }

            targetCamera.transform.position = savedPosition;
            hasAppliedOffset = false;
            if (shakeTimeRemaining <= 0f)
            {
                currentIntensity = 0f;
            }
        }
    }
}
