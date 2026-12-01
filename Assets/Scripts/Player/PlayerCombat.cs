using System;
using System.Collections.Generic;
using Sandbound.Combat;
using Sandbound.Core;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Player
{
    public readonly struct ActiveAttackRequest
    {
        public readonly int SlotIndex;
        public readonly WeaponData Weapon;
        public readonly MeleeComboStep MeleeStep;
        public readonly float StartupDuration;
        public readonly float ActiveDuration;
        public readonly float RecoveryDuration;

        public bool IsRanged => Weapon.weaponKind == WeaponKind.Ranged;

        public ActiveAttackRequest(
            int slotIndex,
            WeaponData weapon,
            MeleeComboStep meleeStep,
            float startupDuration,
            float activeDuration,
            float recoveryDuration)
        {
            SlotIndex = slotIndex;
            Weapon = weapon;
            MeleeStep = meleeStep;
            StartupDuration = startupDuration;
            ActiveDuration = activeDuration;
            RecoveryDuration = recoveryDuration;
        }
    }

    public sealed class PlayerCombat : MonoBehaviour
    {
        [Header("Weapon Slots")]
        [SerializeField] private WeaponData primaryWeapon;
        [SerializeField] private WeaponData secondaryWeapon;

        [Header("Combat References")]
        [SerializeField] private Hitbox meleeHitbox;
        [SerializeField] private LayerMask enemyHurtboxLayer;
        [SerializeField] private LayerMask obstacleLayer;
        [SerializeField] private Transform projectileContainer;

        private readonly Dictionary<Projectile, PrefabPool<Projectile>> projectilePools = new Dictionary<Projectile, PrefabPool<Projectile>>();
        private readonly int[] comboIndices = new int[2];
        private readonly float[] comboResetDeadlines = new float[2];
        private readonly float[] rangedNextFireTimes = new float[2];

        private WeaponData lastUsedMeleeWeapon;
        private int bonusDamage;

        public WeaponData PrimaryWeapon => primaryWeapon;
        public WeaponData SecondaryWeapon => secondaryWeapon;
        public ActiveAttackRequest CurrentAttack { get; private set; }

        public event Action<int, WeaponData> OnWeaponEquipped;

        public void SetBonusDamage(int flatBonus) => bonusDamage = Mathf.Max(0, flatBonus);

        private void OnDestroy()
        {
            foreach (PrefabPool<Projectile> pool in projectilePools.Values)
            {
                pool.Dispose();
            }

            projectilePools.Clear();
        }

        public WeaponData GetWeapon(int slotIndex)
        {
            return slotIndex == 0 ? primaryWeapon : (slotIndex == 1 ? secondaryWeapon : null);
        }

        public void EquipWeapon(int slotIndex, WeaponData weapon)
        {
            if (slotIndex == 0)
            {
                primaryWeapon = weapon;
            }
            else if (slotIndex == 1)
            {
                secondaryWeapon = weapon;
            }
            else
            {
                return;
            }

            comboIndices[slotIndex] = 0;
            comboResetDeadlines[slotIndex] = 0f;
            rangedNextFireTimes[slotIndex] = 0f;
            OnWeaponEquipped?.Invoke(slotIndex, weapon);
        }

        public bool TryPrepareAttack(int slotIndex)
        {
            WeaponData weapon = GetWeapon(slotIndex);
            if (weapon == null)
            {
                return false;
            }

            if (weapon.weaponKind == WeaponKind.Ranged)
            {
                if (weapon.projectilePrefab == null || Time.time < rangedNextFireTimes[slotIndex])
                {
                    return false;
                }

                rangedNextFireTimes[slotIndex] = Time.time + weapon.rangedCooldown;
                CurrentAttack = new ActiveAttackRequest(
                    slotIndex,
                    weapon,
                    default,
                    weapon.rangedStartupDuration,
                    0.02f,
                    weapon.rangedRecoveryDuration);
                return true;
            }

            if (weapon.comboSteps == null || weapon.comboSteps.Length == 0)
            {
                return false;
            }

            if (lastUsedMeleeWeapon != weapon || Time.time > comboResetDeadlines[slotIndex])
            {
                comboIndices[slotIndex] = 0;
            }

            int stepIndex = comboIndices[slotIndex] % weapon.comboSteps.Length;
            MeleeComboStep step = weapon.comboSteps[stepIndex];

            comboIndices[slotIndex] = (stepIndex + 1) % weapon.comboSteps.Length;
            lastUsedMeleeWeapon = weapon;

            CurrentAttack = new ActiveAttackRequest(
                slotIndex,
                weapon,
                step,
                step.startupDuration,
                step.activeDuration,
                step.recoveryDuration);
            return true;
        }

        public void BeginMeleeSwing()
        {
            meleeHitbox?.BeginSwing();
        }

        public void EvaluateMeleeHit(int facingDirection)
        {
            if (meleeHitbox == null || CurrentAttack.Weapon == null || CurrentAttack.IsRanged)
            {
                return;
            }

            MeleeComboStep step = CurrentAttack.MeleeStep;
            int dir = facingDirection >= 0 ? 1 : -1;
            Vector2 worldCenter = (Vector2)transform.position + new Vector2(step.hitboxOffset.x * dir, step.hitboxOffset.y);
            int damageAmount = Mathf.Max(1, Mathf.RoundToInt((CurrentAttack.Weapon.baseDamage + bonusDamage) * step.damageMultiplier));

            DamageInfo damage = new DamageInfo(
                damageAmount,
                step.knockbackForce,
                worldCenter,
                gameObject,
                step.hitStopDuration,
                step.screenShakeIntensity);

            meleeHitbox.EvaluateHits(worldCenter, step.hitboxSize, dir, damage, enemyHurtboxLayer);
        }

        public void FireRangedProjectile(int facingDirection)
        {
            WeaponData weapon = CurrentAttack.Weapon;
            if (weapon == null || weapon.projectilePrefab == null)
            {
                return;
            }

            PrefabPool<Projectile> pool = GetOrCreatePool(weapon.projectilePrefab);
            int dir = facingDirection >= 0 ? 1 : -1;
            Vector2 spawnPos = (Vector2)transform.position + new Vector2(weapon.projectileSpawnOffset.x * dir, weapon.projectileSpawnOffset.y);

            Projectile projectile = pool.Get(spawnPos, Quaternion.identity);
            DamageInfo damage = new DamageInfo(
                weapon.baseDamage + bonusDamage,
                weapon.rangedKnockbackForce,
                spawnPos,
                gameObject,
                weapon.rangedHitStopDuration,
                weapon.rangedScreenShakeIntensity);

            projectile.Launch(
                spawnPos,
                dir,
                weapon.projectileSpeed,
                weapon.projectileLifetime,
                damage,
                enemyHurtboxLayer,
                obstacleLayer,
                item => pool.Release(item));
        }

        public void MarkComboWindowOpen()
        {
            if (CurrentAttack.Weapon != null && !CurrentAttack.IsRanged)
            {
                comboResetDeadlines[CurrentAttack.SlotIndex] = Time.time + CurrentAttack.Weapon.comboResetWindow;
            }
        }

        public void ResetCombos()
        {
            comboIndices[0] = 0;
            comboIndices[1] = 0;
            comboResetDeadlines[0] = 0f;
            comboResetDeadlines[1] = 0f;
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

        private void OnDrawGizmosSelected()
        {
            if (primaryWeapon == null || primaryWeapon.weaponKind != WeaponKind.Melee || primaryWeapon.comboSteps == null || primaryWeapon.comboSteps.Length == 0)
            {
                return;
            }

            MeleeComboStep preview = primaryWeapon.comboSteps[0];
            Gizmos.color = new Color(1f, 0.45f, 0.1f, 0.85f);
            Vector2 center = (Vector2)transform.position + preview.hitboxOffset;
            Gizmos.DrawWireCube(center, preview.hitboxSize);
        }
    }
}
