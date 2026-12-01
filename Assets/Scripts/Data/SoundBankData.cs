using UnityEngine;

namespace Sandbound.Data
{
    public enum SfxKind
    {
        Jump,
        Roll,
        MeleeSwing,
        CrossbowShoot,
        HitImpact,
        PlayerHurt,
        CrystalPickup,
        WaterRestore,
        BossRoar,
        UiClick
    }

    [CreateAssetMenu(fileName = "SoundBankData", menuName = "Sandbound/Data/Sound Bank")]
    public sealed class SoundBankData : ScriptableObject
    {
        [Header("Background Music")]
        public AudioClip hubBgm;
        public AudioClip desertBgm;
        public AudioClip bossBgm;

        [Header("SFX")]
        public AudioClip jump;
        public AudioClip roll;
        public AudioClip meleeSwing;
        public AudioClip crossbowShoot;
        public AudioClip hitImpact;
        public AudioClip playerHurt;
        public AudioClip crystalPickup;
        public AudioClip waterRestore;
        public AudioClip bossRoar;
        public AudioClip uiClick;

        public AudioClip GetSfxClip(SfxKind kind)
        {
            return kind switch
            {
                SfxKind.Jump => jump,
                SfxKind.Roll => roll,
                SfxKind.MeleeSwing => meleeSwing,
                SfxKind.CrossbowShoot => crossbowShoot,
                SfxKind.HitImpact => hitImpact,
                SfxKind.PlayerHurt => playerHurt,
                SfxKind.CrystalPickup => crystalPickup,
                SfxKind.WaterRestore => waterRestore,
                SfxKind.BossRoar => bossRoar,
                SfxKind.UiClick => uiClick,
                _ => null
            };
        }
    }
}
