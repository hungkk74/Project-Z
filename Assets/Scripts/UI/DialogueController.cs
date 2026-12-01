using System;
using Sandbound.Core;
using Sandbound.Data;
using Sandbound.Player;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Sandbound.UI
{
    public sealed class DialogueController : MonoBehaviour
    {
        [Header("UI References")]
        [SerializeField] private GameObject rootPanel;
        [SerializeField] private Image portraitImage;
        [SerializeField] private TMP_Text speakerNameText;
        [SerializeField] private TMP_Text bodyText;
        [SerializeField, Min(5f)] private float charactersPerSecond = 45f;

        [Header("Optional Progression")]
        [SerializeField] private PlayerController player;
        [SerializeField] private ProgressionManager progression;

        private DialogueData currentDialogue;
        private int lineIndex;
        private int totalCharacters;
        private float visibleProgress;
        private bool isTyping;
        private bool isActive;

        public event Action<DialogueData> OnDialogueCompleted;

        private void Awake()
        {
            if (rootPanel != null)
            {
                rootPanel.SetActive(false);
            }
        }

        private void Update()
        {
            if (!isActive || !isTyping || bodyText == null)
            {
                return;
            }

            visibleProgress += charactersPerSecond * Time.unscaledDeltaTime;
            int visibleCount = Mathf.Min(totalCharacters, Mathf.FloorToInt(visibleProgress));
            bodyText.maxVisibleCharacters = visibleCount;

            if (visibleCount >= totalCharacters)
            {
                isTyping = false;
            }
        }

        public void StartDialogue(DialogueData dialogue)
        {
            if (dialogue == null || dialogue.lines == null || dialogue.lines.Length == 0)
            {
                return;
            }

            currentDialogue = dialogue;
            lineIndex = 0;
            isActive = true;
            player?.Input.SetInputEnabled(false);

            if (rootPanel != null)
            {
                rootPanel.SetActive(true);
            }

            ShowCurrentLine();
        }

        public void AdvanceOrSkip()
        {
            if (!isActive)
            {
                return;
            }

            if (isTyping)
            {
                isTyping = false;
                if (bodyText != null)
                {
                    bodyText.maxVisibleCharacters = totalCharacters;
                }
                return;
            }

            lineIndex++;
            if (lineIndex < currentDialogue.lines.Length)
            {
                ShowCurrentLine();
            }
            else
            {
                CloseDialogue();
            }
        }

        private void ShowCurrentLine()
        {
            DialogueLine line = currentDialogue.lines[lineIndex];
            if (speakerNameText != null) speakerNameText.text = line.speakerName;
            if (portraitImage != null)
            {
                portraitImage.sprite = line.portrait;
                portraitImage.enabled = line.portrait != null;
            }

            if (bodyText != null)
            {
                bodyText.text = line.text ?? string.Empty;
                totalCharacters = bodyText.text.Length;
                visibleProgress = 0f;
                bodyText.maxVisibleCharacters = 0;
                isTyping = totalCharacters > 0;
            }
        }

        private void CloseDialogue()
        {
            isActive = false;
            isTyping = false;
            if (rootPanel != null)
            {
                rootPanel.SetActive(false);
            }

            if (currentDialogue != null && progression != null)
            {
                if (currentDialogue.marksSeraRescued) progression.Data.seraRescued = true;
                if (currentDialogue.unlocksDoubleJump)
                {
                    progression.Data.doubleJumpUnlocked = true;
                    player?.UnlockDoubleJump(true);
                }
                progression.SaveProgress();
            }

            DialogueData completed = currentDialogue;
            currentDialogue = null;
            player?.Input.SetInputEnabled(true);
            OnDialogueCompleted?.Invoke(completed);
        }
    }
}
