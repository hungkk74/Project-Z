using System;
using UnityEngine;

namespace Sandbound.Data
{
    [Serializable]
    public struct CutsceneSlide
    {
        public Sprite illustration;
        [TextArea(2, 4)] public string caption;
    }

    [CreateAssetMenu(fileName = "CutsceneData", menuName = "Sandbound/Data/Cutscene")]
    public sealed class CutsceneData : ScriptableObject
    {
        public string cutsceneId = "chapter1_intro";
        public CutsceneSlide[] slides;
        public string nextSceneName = "HubCamp";
    }
}
