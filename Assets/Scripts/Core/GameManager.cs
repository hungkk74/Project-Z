using System;
using UnityEngine;

namespace Sandbound.Core
{
    public enum GameState
    {
        Gameplay,
        Paused
    }

    public sealed class GameManager : MonoBehaviour
    {
        public static GameManager Instance { get; private set; }

        [Header("Performance")]
        [SerializeField, Min(30)] private int targetFrameRate = 60;

        public GameState CurrentState { get; private set; } = GameState.Gameplay;
        public event Action<bool> OnPauseStateChanged;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            DontDestroyOnLoad(gameObject);
            Application.targetFrameRate = targetFrameRate;
        }

        public void SetPaused(bool paused)
        {
            GameState nextState = paused ? GameState.Paused : GameState.Gameplay;
            if (CurrentState == nextState)
            {
                return;
            }

            CurrentState = nextState;
            Time.timeScale = paused ? 0f : 1f;
            OnPauseStateChanged?.Invoke(paused);
        }

        private void OnDestroy()
        {
            if (Instance == this)
            {
                Time.timeScale = 1f;
                Instance = null;
            }
        }
    }
}
