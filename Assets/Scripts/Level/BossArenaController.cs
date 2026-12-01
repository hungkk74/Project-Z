using System;
using Sandbound.Enemies;
using Sandbound.Player;
using Sandbound.UI;
using UnityEngine;

namespace Sandbound.Level
{
    public sealed class BossArenaController : MonoBehaviour
    {
        [SerializeField] private ZaruBoss zaruBoss;
        [SerializeField] private string bossTitle = "ZARU — Ấu Trùng Sandwyrm";
        [SerializeField] private RoomExitDoor entryGate;
        [SerializeField] private RoomExitDoor exitGate;
        [SerializeField] private BossHealthBarUI bossHealthBarUI;

        private bool encounterStarted;

        public event Action OnChapter1BossVictory;

        private void Awake()
        {
            if (entryGate != null) entryGate.SetLocked(false);
            if (exitGate != null) exitGate.SetLocked(true);
        }

        private void OnEnable()
        {
            if (zaruBoss != null)
            {
                zaruBoss.OnBossDefeated += HandleBossDefeated;
            }
        }

        private void OnDisable()
        {
            if (zaruBoss != null)
            {
                zaruBoss.OnBossDefeated -= HandleBossDefeated;
            }
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (encounterStarted || !other.TryGetComponent(out PlayerController player))
            {
                return;
            }

            encounterStarted = true;
            entryGate?.SetLocked(true);

            if (zaruBoss != null)
            {
                zaruBoss.BeginEncounter(player.transform);
                bossHealthBarUI?.Show(bossTitle, zaruBoss.EnemyHealth);
            }
        }

        private void HandleBossDefeated()
        {
            entryGate?.SetLocked(false);
            exitGate?.SetLocked(false);
            bossHealthBarUI?.Hide();
            OnChapter1BossVictory?.Invoke();
        }
    }
}
