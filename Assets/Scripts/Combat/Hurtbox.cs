using UnityEngine;

namespace Sandbound.Combat
{
    [RequireComponent(typeof(Collider2D))]
    public sealed class Hurtbox : MonoBehaviour
    {
        public IDamageable Owner { get; private set; }

        private void Awake()
        {
            Owner = GetComponentInParent<IDamageable>();
            if (Owner == null)
            {
                Debug.LogError($"{nameof(Hurtbox)} could not find {nameof(IDamageable)} in parent hierarchy.", this);
            }
        }

        public bool ApplyHit(in DamageInfo damageInfo)
        {
            return Owner != null && Owner.TakeDamage(damageInfo);
        }
    }
}
