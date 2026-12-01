using System;
using UnityEngine;
using UnityEngine.Pool;

namespace Sandbound.Core
{
    public sealed class PrefabPool<T> : IDisposable where T : Component
    {
        private readonly ObjectPool<T> pool;

        public PrefabPool(T prefab, Transform parent = null, int defaultCapacity = 16, int maxSize = 128)
        {
            if (prefab == null)
            {
                throw new ArgumentNullException(nameof(prefab));
            }

            pool = new ObjectPool<T>(
                createFunc: () => UnityEngine.Object.Instantiate(prefab, parent),
                actionOnGet: item => item.gameObject.SetActive(true),
                actionOnRelease: item => item.gameObject.SetActive(false),
                actionOnDestroy: item =>
                {
                    if (item != null)
                    {
                        UnityEngine.Object.Destroy(item.gameObject);
                    }
                },
                collectionCheck: true,
                defaultCapacity: defaultCapacity,
                maxSize: maxSize
            );
        }

        public T Get(Vector3 position, Quaternion rotation)
        {
            T item = pool.Get();
            item.transform.SetPositionAndRotation(position, rotation);
            return item;
        }

        public void Release(T item)
        {
            if (item != null)
            {
                pool.Release(item);
            }
        }

        public void Dispose()
        {
            pool.Dispose();
        }
    }
}
