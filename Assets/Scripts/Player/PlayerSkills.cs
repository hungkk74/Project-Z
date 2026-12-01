using System;
using System.Collections.Generic;
using Sandbound.Combat;
using Sandbound.Core;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Player
{
    public sealed class PlayerSkills : MonoBehaviour
    {
        [Header("Skill Slots")]
        [SerializeField] private SkillData primarySkill;
        [SerializeField] private SkillData secondarySkill;

        [Header("Combat References")]
        [SerializeField] private Hitbox skillHitbox;
        [SerializeField] private LayerMask enemyHurtboxLayer;
        [SerializeField] private LayerMask obstacleLayer;
        [SerializeField] private Transform projectileContainer;

        private readonly Dictionary<Projectile, PrefabPool<Projectile>> projectilePools = new Dictionary<Projectile, PrefabPool<Projectile>>();
        private readonly float[] cooldownTimers = new float[2];

        private Health playerHealth;
        private PlayerController playerController;
        private float barrierTimer;

        public bool IsBarrierActive => barrierTimer > 0f;

        public event Action<int, SkillData> OnSkillEquipped;
        public event Action<int, float, float> OnSkillCooldownUpdated;

        private void Awake()
        {
            playerHealth = GetComponent<Health>();
            playerController = GetComponent<PlayerController>();
        }

        private void Update()
        {
            for (int i = 0; i < cooldownTimers.Length; i++)
            {
                if (cooldownTimers[i] <= 0f)
                {
                    continue;
                }

                cooldownTimers[i] = Mathf.Max(0f, cooldownTimers[i] - Time.deltaTime);
                SkillData skill = GetSkill(i);
                float total = skill != null ? skill.cooldown : 1f;
                OnSkillCooldownUpdated?.Invoke(i, cooldownTimers[i], total);
            }

            if (barrierTimer > 0f)
            {
                barrierTimer -= Time.deltaTime;
                if (barrierTimer <= 0f)
                {
                    barrierTimer = 0f;
                    RefreshPlayerInvulnerability();
                }
            }
        }

        private void OnDisable()
        {
            if (barrierTimer > 0f)
            {
                barrierTimer = 0f;
                RefreshPlayerInvulnerability();
            }
        }

        private void RefreshPlayerInvulnerability()
        {
            if (playerController != null)
            {
                playerController.RefreshHealthInvulnerability();
            }
            else
            {
                playerHealth?.SetExternalInvulnerability(IsBarrierActive);
            }
        }

        private void OnDestroy()
        {
            foreach (PrefabPool<Projectile> pool in projectilePools.Values)
            {
                pool.Dispose();
            }

            projectilePools.Clear();
        }

        public SkillData GetSkill(int slotIndex)
        {
            return slotIndex == 0 ? primarySkill : (slotIndex == 1 ? secondarySkill : null);
        }

        public float GetRemainingCooldown(int slotIndex)
        {
            return (slotIndex >= 0 && slotIndex < cooldownTimers.Length) ? cooldownTimers[slotIndex] : 0f;
        }

        public void EquipSkill(int slotIndex, SkillData skill)
        {
            if (slotIndex == 0)
            {
                primarySkill = skill;
            }
            else if (slotIndex == 1)
            {
                secondarySkill = skill;
            }
            else
            {
                return;
            }

            cooldownTimers[slotIndex] = 0f;
            OnSkillEquipped?.Invoke(slotIndex, skill);
            OnSkillCooldownUpdated?.Invoke(slotIndex, 0f, skill != null ? skill.cooldown : 1f);
        }

        public bool TryUseSkill(int slotIndex, int facingDirection)
        {
            if (slotIndex < 0 || slotIndex >= cooldownTimers.Length || cooldownTimers[slotIndex] > 0f)
            {
                return false;
            }

            SkillData skill = GetSkill(slotIndex);
            if (skill == null)
            {
                return false;
            }

            ExecuteSkill(skill, facingDirection);
            cooldownTimers[slotIndex] = skill.cooldown;
            OnSkillCooldownUpdated?.Invoke(slotIndex, skill.cooldown, skill.cooldown);
            return true;
        }

        private void ExecuteSkill(SkillData skill, int facingDirection)
        {
            int dir = facingDirection >= 0 ? 1 : -1;

            switch (skill.skillKind)
            {
                case SkillKind.Shockwave:
                    if (skillHitbox != null)
                    {
                        Vector2 center = (Vector2)transform.position + new Vector2(skill.areaOffset.x * dir, skill.areaOffset.y);
                        DamageInfo dmg = new DamageInfo(
                            skill.damage,
                            skill.knockbackForce,
                            center,
                            gameObject,
                            skill.hitStopDuration,
                            skill.screenShakeIntensity);

                        skillHitbox.BeginSwing();
                        skillHitbox.EvaluateHits(center, skill.areaSize, dir, dmg, enemyHurtboxLayer);
                    }
                    break;

                case SkillKind.ProjectileVolley:
                    if (skill.projectilePrefab != null)
                    {
                        PrefabPool<Projectile> pool = GetOrCreatePool(skill.projectilePrefab);
                        int count = Mathf.Max(1, skill.projectileCount);
                        float startOffsetY = -0.5f * (count - 1) * skill.verticalSpreadStep;

                        for (int i = 0; i < count; i++)
                        {
                            float yOffset = startOffsetY + i * skill.verticalSpreadStep;
                            Vector2 spawnPos = (Vector2)transform.position + new Vector2(0.65f * dir, yOffset);
                            Projectile projectile = pool.Get(spawnPos, Quaternion.identity);

                            DamageInfo dmg = new DamageInfo(
                                skill.damage,
                                skill.knockbackForce,
                                spawnPos,
                                gameObject,
                                skill.hitStopDuration,
                                skill.screenShakeIntensity);

                            projectile.Launch(
                                spawnPos,
                                dir,
                                skill.projectileSpeed,
                                skill.projectileLifetime,
                                dmg,
                                enemyHurtboxLayer,
                                obstacleLayer,
                                item => pool.Release(item));
                        }
                    }
                    break;

                case SkillKind.SandBarrier:
                    barrierTimer = Mathf.Max(barrierTimer, skill.duration);
                    RefreshPlayerInvulnerability();
                    break;
            }
        }

        private PrefabPool<Projectile> GetOrCreatePool(Projectile prefab)
        {
            if (!projectilePools.TryGetValue(prefab, out PrefabPool<Projectile> pool))
            {
                pool = new PrefabPool<Projectile>(prefab, projectileContainer, defaultCapacity: 12, maxSize: 64);
                projectilePools.Add(prefab, pool);
            }

            return pool;
        }
    }
}
