using System;
using System.Collections.Generic;

namespace Sandbound.Data
{
    [Serializable]
    public sealed class SaveData
    {
        public int bankCrystals;
        public int maxHealthLevel;
        public int maxHydrationLevel;
        public int damageBonusLevel;
        public bool doubleJumpUnlocked;
        public bool seraRescued;
        public bool chapter1Completed;

        public List<string> unlockedWeaponIds = new List<string> { "curved_dagger", "sand_crossbow" };
        public string equippedPrimaryWeaponId = "curved_dagger";
        public string equippedSecondaryWeaponId = "sand_crossbow";

        public float masterVolume = 1f;
        public float bgmVolume = 0.7f;
        public float sfxVolume = 0.85f;
    }
}
