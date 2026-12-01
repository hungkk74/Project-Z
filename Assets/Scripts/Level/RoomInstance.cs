using System;
using System.Collections.Generic;
using Sandbound.Combat;
using Sandbound.Data;
using Sandbound.Enemies;
using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Level
{
    public sealed class RoomInstance : MonoBehaviour
    {
        [Header("Connectors")]
        [SerializeField] private Transform entryPoint;
        [SerializeField] private Transform exitPoint;
        [SerializeField] private Transform playerSpawnPoint;
        [SerializeField] private RoomExitDoor exitDoor;

        private readonly List<Health> trackedEnemyHealths = new List<Health>();
        private int remainingEnemies;
        private bool hasEntered;

        public RoomData Data { get; private set; }
        public Vector3 EntryLocalPosition => entryPoint != null ? entryPoint.localPosition : Vector3.zero;
        public Vector3 ExitWorldPosition => exitPoint != null ? exitPoint.position : transform.position;
        public Vector3 PlayerSpawnWorldPosition => playerSpawnPoint != null
            ? playerSpawnPoint.position
            : (entryPoint != null ? entryPoint.position : transform.position);

        public event Action<RoomInstance> OnRoomEntered;
        public event Action<RoomInstance> OnRoomCleared;

        public void Initialize(RoomData roomData)
        {
            Data = roomData;
            trackedEnemyHealths.Clear();
            remainingEnemies = 0;

            EnemyBase[] enemies = GetComponentsInChildren<EnemyBase>(includeInactive: false);
            for (int i = 0; i < enemies.Length; i++)
            {
                Health h = enemies[i].GetComponent<Health>();
                if (h != null && h.IsAlive)
                {
                    trackedEnemyHealths.Add(h);
                    h.OnDied += HandleTrackedEnemyDied;
                    remainingEnemies++;
                }
            }

            if (exitDoor != null)
            {
                exitDoor.SetLocked(remainingEnemies > 0);
            }
        }

        private void OnDestroy()
        {
            for (int i = 0; i < trackedEnemyHealths.Count; i++)
            {
                if (trackedEnemyHealths[i] != null)
                {
                    trackedEnemyHealths[i].OnDied -= HandleTrackedEnemyDied;
                }
            }

            trackedEnemyHealths.Clear();
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (hasEntered || !other.TryGetComponent(out PlayerController _))
            {
                return;
            }

            hasEntered = true;
            OnRoomEntered?.Invoke(this);
        }

        private void HandleTrackedEnemyDied()
        {
            remainingEnemies = Mathf.Max(0, remainingEnemies - 1);
            if (remainingEnemies == 0)
            {
                exitDoor?.SetLocked(false);
                OnRoomCleared?.Invoke(this);
            }
        }
    }
}
