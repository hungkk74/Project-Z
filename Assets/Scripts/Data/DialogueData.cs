using System;
using UnityEngine;

namespace Sandbound.Data
{
    [Serializable]
    public struct DialogueLine
    {
        public string speakerName;
        public Sprite portrait;
        [TextArea(2, 4)] public string text;
    }

    [CreateAssetMenu(fileName = "DialogueData", menuName = "Sandbound/Data/Dialogue")]
    public sealed class DialogueData : ScriptableObject
    {
        public string dialogueId = "sera_intro";
        public DialogueLine[] lines;
        public bool marksSeraRescued;
        public bool unlocksDoubleJump;
    }
}
