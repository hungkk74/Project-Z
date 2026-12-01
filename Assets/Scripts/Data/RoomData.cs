using Sandbound.Level;
using UnityEngine;

namespace Sandbound.Data
{
    public enum BiomeType
    {
        BurningOutpost,
        DunesAndOasis,
        ZaruCanyon
    }

    public enum RoomKind
    {
        Start,
        Combat,
        Oasis,
        MiniBoss,
        Boss
    }

    [CreateAssetMenu(fileName = "RoomData", menuName = "Sandbound/Data/Room")]
    public sealed class RoomData : ScriptableObject
    {
        public string roomId = "outpost_01";
        public BiomeType biome = BiomeType.BurningOutpost;
        public RoomKind roomKind = RoomKind.Combat;
        public RoomInstance roomPrefab;
    }
}
