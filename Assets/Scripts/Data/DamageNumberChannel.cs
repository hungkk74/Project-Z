using System;
using UnityEngine;

namespace Sandbound.Data
{
    [CreateAssetMenu(fileName = "DamageNumberChannel", menuName = "Sandbound/Events/Damage Number Channel")]
    public sealed class DamageNumberChannel : ScriptableObject
    {
        public event Action<Vector3, int, bool> OnPopupRequested;

        public void Raise(Vector3 worldPosition, int amount, bool isPlayerDamage)
        {
            OnPopupRequested?.Invoke(worldPosition, amount, isPlayerDamage);
        }
    }
}
