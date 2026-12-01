using System.Collections.Generic;
using Sandbound.Core;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Combat
{
    public sealed class VFXSpawner : MonoBehaviour
    {
        [SerializeField] private VFXChannel vfxChannel;
        [SerializeField] private PooledVFX hitSparkPrefab;
        [SerializeField] private PooledVFX dustBurstPrefab;
        [SerializeField] private PooledVFX sandExplosionPrefab;

        private readonly Dictionary<VFXKind, PrefabPool<PooledVFX>> pools = new Dictionary<VFXKind, PrefabPool<PooledVFX>>();

        private void Awake()
        {
            RegisterPool(VFXKind.HitSpark, hitSparkPrefab);
            RegisterPool(VFXKind.DustBurst, dustBurstPrefab);
            RegisterPool(VFXKind.SandExplosion, sandExplosionPrefab);
        }

        private void OnEnable()
        {
            if (vfxChannel != null)
            {
                vfxChannel.OnVFXRequested += HandleVFXRequested;
            }
        }

        private void OnDisable()
        {
            if (vfxChannel != null)
            {
                vfxChannel.OnVFXRequested -= HandleVFXRequested;
            }
        }

        private void OnDestroy()
        {
            foreach (PrefabPool<PooledVFX> pool in pools.Values)
            {
                pool.Dispose();
            }

            pools.Clear();
        }

        private void RegisterPool(VFXKind kind, PooledVFX prefab)
        {
            if (prefab != null)
            {
                pools[kind] = new PrefabPool<PooledVFX>(prefab, transform, defaultCapacity: 8, maxSize: 32);
            }
        }

        private void HandleVFXRequested(VFXKind kind, Vector3 worldPosition)
        {
            if (!pools.TryGetValue(kind, out PrefabPool<PooledVFX> pool))
            {
                return;
            }

            PooledVFX vfx = pool.Get(worldPosition, Quaternion.identity);
            vfx.Play(worldPosition, item => pool.Release(item));
        }
    }
}
