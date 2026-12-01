using System;
using System.Collections.Generic;
using Sandbound.Data;
using Sandbound.Player;
using UnityEngine;

namespace Sandbound.Level
{
    public sealed class LevelGenerator : MonoBehaviour
    {
        [Header("Player")]
        [SerializeField] private PlayerController player;

        [Header("Chapter 1 Pools")]
        [SerializeField] private RoomData[] allRooms;
        [SerializeField, Min(1)] private int outpostCombatCount = 2;
        [SerializeField, Min(1)] private int dunesCombatCount = 2;

        private readonly List<RoomInstance> spawnedRooms = new List<RoomInstance>();
        private readonly List<RoomData> filterBuffer = new List<RoomData>();

        public BiomeType CurrentBiome { get; private set; } = BiomeType.BurningOutpost;

        public event Action<BiomeType, string> OnBiomeChanged;

        private void Start()
        {
            if (allRooms != null && allRooms.Length > 0)
            {
                GenerateChapter1Run();
            }
        }

        private void OnDestroy()
        {
            ClearSpawnedRooms();
        }

        public void GenerateChapter1Run()
        {
            ClearSpawnedRooms();

            List<RoomData> sequence = BuildChapter1Sequence();
            Vector3 nextAnchor = transform.position;

            for (int i = 0; i < sequence.Count; i++)
            {
                RoomData data = sequence[i];
                if (data == null || data.roomPrefab == null)
                {
                    continue;
                }

                RoomInstance instance = Instantiate(data.roomPrefab, transform);
                instance.transform.position = nextAnchor - instance.EntryLocalPosition;
                instance.Initialize(data);
                instance.OnRoomEntered += HandleRoomEntered;

                spawnedRooms.Add(instance);
                nextAnchor = instance.ExitWorldPosition;
            }

            if (spawnedRooms.Count > 0 && player != null)
            {
                player.transform.position = spawnedRooms[0].PlayerSpawnWorldPosition;
                HandleRoomEntered(spawnedRooms[0]);
            }
        }

        public List<RoomData> BuildChapter1Sequence(Func<int, int, int> randomInt = null)
        {
            var sequence = new List<RoomData>(8);
            Func<int, int, int> nextInt = randomInt ?? UnityEngine.Random.Range;

            // Biome 1: Tiền Đồn Cháy
            AddMatchingRoom(sequence, BiomeType.BurningOutpost, RoomKind.Start, nextInt);
            for (int i = 0; i < outpostCombatCount; i++)
            {
                AddMatchingRoom(sequence, BiomeType.BurningOutpost, RoomKind.Combat, nextInt);
            }

            // Biome 2: Đồi Cát & Ốc Đảo
            AddMatchingRoom(sequence, BiomeType.DunesAndOasis, RoomKind.Oasis, nextInt);
            for (int i = 0; i < dunesCombatCount; i++)
            {
                AddMatchingRoom(sequence, BiomeType.DunesAndOasis, RoomKind.Combat, nextInt);
            }
            AddMatchingRoom(sequence, BiomeType.DunesAndOasis, RoomKind.MiniBoss, nextInt);

            // Biome 3: Hẻm Núi Zaru
            AddMatchingRoom(sequence, BiomeType.ZaruCanyon, RoomKind.Oasis, nextInt);
            AddMatchingRoom(sequence, BiomeType.ZaruCanyon, RoomKind.Boss, nextInt);

            return sequence;
        }

        private void AddMatchingRoom(List<RoomData> target, BiomeType biome, RoomKind kind, Func<int, int, int> nextInt)
        {
            if (allRooms == null)
            {
                return;
            }

            filterBuffer.Clear();
            for (int i = 0; i < allRooms.Length; i++)
            {
                RoomData r = allRooms[i];
                if (r != null && r.biome == biome && r.roomKind == kind)
                {
                    filterBuffer.Add(r);
                }
            }

            if (filterBuffer.Count > 0)
            {
                target.Add(filterBuffer[nextInt(0, filterBuffer.Count)]);
            }
        }

        private void HandleRoomEntered(RoomInstance room)
        {
            if (room?.Data == null)
            {
                return;
            }

            CurrentBiome = room.Data.biome;
            OnBiomeChanged?.Invoke(CurrentBiome, GetBiomeDisplayName(CurrentBiome));
        }

        private void ClearSpawnedRooms()
        {
            for (int i = 0; i < spawnedRooms.Count; i++)
            {
                if (spawnedRooms[i] != null)
                {
                    spawnedRooms[i].OnRoomEntered -= HandleRoomEntered;
                    Destroy(spawnedRooms[i].gameObject);
                }
            }

            spawnedRooms.Clear();
        }

        public static string GetBiomeDisplayName(BiomeType biome)
        {
            return biome switch
            {
                BiomeType.BurningOutpost => "Tiền Đồn Cháy",
                BiomeType.DunesAndOasis => "Đồi Cát & Ốc Đảo",
                BiomeType.ZaruCanyon => "Hẻm Núi Zaru",
                _ => "Kharsa"
            };
        }
    }
}
