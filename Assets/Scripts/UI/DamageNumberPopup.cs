using System;
using TMPro;
using UnityEngine;

namespace Sandbound.UI
{
    public sealed class DamageNumberPopup : MonoBehaviour
    {
        [SerializeField] private TMP_Text textMesh;
        [SerializeField, Min(0.1f)] private float floatSpeed = 1.4f;
        [SerializeField, Min(0.1f)] private float lifetime = 0.55f;

        private Action<DamageNumberPopup> returnToPool;
        private Color baseColor;
        private float elapsed;
        private bool isReleased;

        private void Awake()
        {
            if (textMesh == null)
            {
                textMesh = GetComponentInChildren<TMP_Text>();
            }
        }

        public void Show(Vector3 worldPosition, int amount, Color color, Action<DamageNumberPopup> onReturnToPool)
        {
            transform.position = worldPosition;
            returnToPool = onReturnToPool;
            baseColor = color;
            elapsed = 0f;
            isReleased = false;

            if (textMesh != null)
            {
                textMesh.color = color;
                textMesh.SetText("{0}", amount);
            }
        }

        private void Update()
        {
            if (isReleased)
            {
                return;
            }

            elapsed += Time.deltaTime;
            transform.position += Vector3.up * (floatSpeed * Time.deltaTime);

            if (textMesh != null)
            {
                float alpha = Mathf.Clamp01(1f - (elapsed / lifetime));
                Color c = baseColor;
                c.a = alpha;
                textMesh.color = c;
            }

            if (elapsed >= lifetime)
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
                Action<DamageNumberPopup> cb = returnToPool;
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
