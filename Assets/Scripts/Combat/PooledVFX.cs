using System;
using UnityEngine;

namespace Sandbound.Combat
{
    public sealed class PooledVFX : MonoBehaviour
    {
        [SerializeField, Min(0.05f)] private float defaultLifetime = 0.35f;

        private Action<PooledVFX> returnToPool;
        private float remaining;
        private bool isReleased;

        public void Play(Vector3 position, Action<PooledVFX> onReturnToPool)
        {
            transform.position = position;
            returnToPool = onReturnToPool;
            remaining = defaultLifetime;
            isReleased = false;
        }

        private void Update()
        {
            if (isReleased)
            {
                return;
            }

            remaining -= Time.deltaTime;
            if (remaining <= 0f)
            {
                Release();
            }
        }

        private void Release()
        {
            if (isReleased)
            {
                return;
            }

            isReleased = true;
            if (returnToPool != null)
            {
                Action<PooledVFX> cb = returnToPool;
                returnToPool = null;
                cb.Invoke(this);
            }
            else
            {
                Destroy(gameObject);
            }
        }
    }
}
