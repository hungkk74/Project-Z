using Sandbound.Data;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Sandbound.UI
{
    public sealed class CutscenePlayer : MonoBehaviour
    {
        [SerializeField] private CutsceneData cutsceneData;
        [SerializeField] private Image slideImage;
        [SerializeField] private TMP_Text captionText;
        [SerializeField, Min(5f)] private float charactersPerSecond = 40f;

        private int slideIndex;
        private int totalCharacters;
        private float visibleProgress;
        private bool isTyping;

        private void Start()
        {
            if (cutsceneData != null && cutsceneData.slides != null && cutsceneData.slides.Length > 0)
            {
                ShowSlide(0);
            }
            else
            {
                FinishCutscene();
            }
        }

        private void Update()
        {
            if (!isTyping || captionText == null)
            {
                return;
            }

            visibleProgress += charactersPerSecond * Time.unscaledDeltaTime;
            int count = Mathf.Min(totalCharacters, Mathf.FloorToInt(visibleProgress));
            captionText.maxVisibleCharacters = count;
            if (count >= totalCharacters)
            {
                isTyping = false;
            }
        }

        public void NextOrSkipSlide()
        {
            if (cutsceneData == null || cutsceneData.slides == null)
            {
                FinishCutscene();
                return;
            }

            if (isTyping)
            {
                isTyping = false;
                if (captionText != null) captionText.maxVisibleCharacters = totalCharacters;
                return;
            }

            slideIndex++;
            if (slideIndex < cutsceneData.slides.Length)
            {
                ShowSlide(slideIndex);
            }
            else
            {
                FinishCutscene();
            }
        }

        public void SkipAll()
        {
            FinishCutscene();
        }

        private void ShowSlide(int index)
        {
            slideIndex = index;
            CutsceneSlide slide = cutsceneData.slides[index];
            if (slideImage != null)
            {
                slideImage.sprite = slide.illustration;
                slideImage.enabled = slide.illustration != null;
            }

            if (captionText != null)
            {
                captionText.text = slide.caption ?? string.Empty;
                totalCharacters = captionText.text.Length;
                visibleProgress = 0f;
                captionText.maxVisibleCharacters = 0;
                isTyping = totalCharacters > 0;
            }
        }

        private void FinishCutscene()
        {
            if (cutsceneData != null && !string.IsNullOrEmpty(cutsceneData.nextSceneName))
            {
                SceneManager.LoadScene(cutsceneData.nextSceneName);
            }
        }
    }
}
