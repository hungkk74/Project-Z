using System;
using UnityEngine;

namespace Sandbound.Data
{
    public enum VFXKind
    {
        HitSpark,
        DustBurst,
        SandExplosion
    }

    [CreateAssetMenu(fileName = "VFXChannel", menuName = "Sandbound/Events/VFX Channel")]
    public sealed class VFXChannel : ScriptableObject
    {
        public event Action<VFXKind, Vector3> OnVFXRequested;

        public void Raise(VFXKind kind, Vector3 worldPosition)
        {
            OnVFXRequested?.Invoke(kind, worldPosition);
        }
    }
}
