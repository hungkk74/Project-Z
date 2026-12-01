using System;
using System.Collections.Generic;
using UnityEngine;

namespace Sandbound.Data
{
    [CreateAssetMenu(fileName = "LootTableData", menuName = "Sandbound/Data/Loot Table")]
    public sealed class LootTableData : ScriptableObject
    {
        [Header("Rarity Weights")]
        [Range(0f, 100f)] public float commonWeight = 65f;
        [Range(0f, 100f)] public float rareWeight = 25f;
        [Range(0f, 100f)] public float epicWeight = 10f;

        [Header("Pools")]
        public WeaponData[] weaponPool;
        public SkillData[] skillPool;

        private readonly List<WeaponData> scratchWeapons = new List<WeaponData>();
        private readonly List<SkillData> scratchSkills = new List<SkillData>();

        public WeaponRarity RollRarity(Func<float, float, float> randomRange = null)
        {
            float total = commonWeight + rareWeight + epicWeight;
            if (total <= 0f)
            {
                return WeaponRarity.Common;
            }

            float roll = (randomRange ?? UnityEngine.Random.Range)(0f, total);
            if (roll < commonWeight)
            {
                return WeaponRarity.Common;
            }

            if (roll < commonWeight + rareWeight)
            {
                return WeaponRarity.Rare;
            }

            return WeaponRarity.Epic;
        }

        public WeaponData RollWeapon(Func<float, float, float> randomRange = null, Func<int, int, int> randomInt = null)
        {
            if (weaponPool == null || weaponPool.Length == 0)
            {
                return null;
            }

            WeaponRarity targetRarity = RollRarity(randomRange);
            scratchWeapons.Clear();
            for (int i = 0; i < weaponPool.Length; i++)
            {
                if (weaponPool[i] != null && weaponPool[i].rarity == targetRarity)
                {
                    scratchWeapons.Add(weaponPool[i]);
                }
            }

            Func<int, int, int> nextInt = randomInt ?? UnityEngine.Random.Range;
            if (scratchWeapons.Count > 0)
            {
                return scratchWeapons[nextInt(0, scratchWeapons.Count)];
            }

            return weaponPool[nextInt(0, weaponPool.Length)];
        }

        public SkillData RollSkill(Func<float, float, float> randomRange = null, Func<int, int, int> randomInt = null)
        {
            if (skillPool == null || skillPool.Length == 0)
            {
                return null;
            }

            WeaponRarity targetRarity = RollRarity(randomRange);
            scratchSkills.Clear();
            for (int i = 0; i < skillPool.Length; i++)
            {
                if (skillPool[i] != null && skillPool[i].rarity == targetRarity)
                {
                    scratchSkills.Add(skillPool[i]);
                }
            }

            Func<int, int, int> nextInt = randomInt ?? UnityEngine.Random.Range;
            if (scratchSkills.Count > 0)
            {
                return scratchSkills[nextInt(0, scratchSkills.Count)];
            }

            return skillPool[nextInt(0, skillPool.Length)];
        }
    }
}
