using System;
using UnityEngine;

namespace Sandbound.Items
{
    public sealed class CrystalWallet : MonoBehaviour
    {
        public int RunCrystals { get; private set; }

        public event Action<int> OnRunCrystalsChanged;

        public void AddCrystals(int amount)
        {
            if (amount <= 0)
            {
                return;
            }

            RunCrystals += amount;
            OnRunCrystalsChanged?.Invoke(RunCrystals);
        }

        public int ExtractAllRunCrystals()
        {
            int extracted = RunCrystals;
            RunCrystals = 0;
            OnRunCrystalsChanged?.Invoke(RunCrystals);
            return extracted;
        }
    }
}
