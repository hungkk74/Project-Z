using Sandbound.Core;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.UI
{
    public sealed class DamageNumberSpawner : MonoBehaviour
    {
        [SerializeField] private DamageNumberChannel damageNumberChannel;
        [SerializeField] private DamageNumberPopup popupPrefab;
        [SerializeField] private Color enemyDamageColor = new Color(1f, 0.88f, 0.35f, 1f);
        [SerializeField] private Color playerDamageColor = new Color(1f, 0.3f, 0.3f, 1f);

        private PrefabPool<DamageNumberPopup> pool;

        private void Awake()
        {
            if (popupPrefab == null)
            {
                Debug.LogError($"{nameof(DamageNumberSpawner)} requires a {nameof(DamageNumberPopup)} prefab.", this);
                enabled = false;
                return;
            }

            pool = new PrefabPool<DamageNumberPopup>(popupPrefab, transform, defaultCapacity: 16, maxSize: 64);
        }

        private void OnEnable()
        {
            if (damageNumberChannel != null)
            {
                damageNumberChannel.OnPopupRequested += HandlePopupRequested;
            }
        }

        private void OnDisable()
        {
            if (damageNumberChannel != null)
            {
                damageNumberChannel.OnPopupRequested -= HandlePopupRequested;
            }
        }

        private void OnDestroy()
        {
            pool?.Dispose();
        }

        private void HandlePopupRequested(Vector3 worldPosition, int amount, bool isPlayerDamage)
        {
            if (pool == null)
            {
                return;
            }

            Vector3 jitter = new Vector3(Random.Range(-0.18f, 0.18f), Random.Range(0f, 0.12f), 0f);
            DamageNumberPopup popup = pool.Get(worldPosition + jitter, Quaternion.identity);
            Color color = isPlayerDamage ? playerDamageColor : enemyDamageColor;
            popup.Show(worldPosition + jitter, amount, color, item => pool.Release(item));
        }
    }
}
