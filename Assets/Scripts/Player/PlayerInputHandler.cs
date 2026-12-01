using UnityEngine;
using UnityEngine.InputSystem;

namespace Sandbound.Player
{
    public sealed class PlayerInputHandler : MonoBehaviour
    {
        private struct BufferedButton
        {
            private bool hasBufferedPress;
            private float lastPressedTime;

            public void RecordPress()
            {
                hasBufferedPress = true;
                lastPressedTime = Time.time;
            }

            public bool IsBuffered(float window)
            {
                return hasBufferedPress && (Time.time - lastPressedTime <= window);
            }

            public void Consume()
            {
                hasBufferedPress = false;
            }
        }

        [SerializeField] private InputActionAsset inputActions;
        [SerializeField] private string actionMapName = "Player";

        private InputActionMap playerMap;
        private InputAction moveAction;
        private InputAction jumpAction;
        private InputAction rollAction;
        private InputAction attackPrimaryAction;
        private InputAction attackSecondaryAction;
        private InputAction skill1Action;
        private InputAction skill2Action;
        private InputAction interactAction;

        private bool inputEnabled = true;
        private BufferedButton jumpBuffer;
        private BufferedButton rollBuffer;
        private BufferedButton primaryAttackBuffer;
        private BufferedButton secondaryAttackBuffer;
        private BufferedButton skill1Buffer;
        private BufferedButton skill2Buffer;
        private BufferedButton interactBuffer;

        public Vector2 MoveInput => (inputEnabled && Time.timeScale > 0f && moveAction != null)
            ? moveAction.ReadValue<Vector2>()
            : Vector2.zero;

        public bool JumpHeld { get; private set; }

        private void Awake()
        {
            if (inputActions == null)
            {
                Debug.LogError($"{nameof(PlayerInputHandler)} requires an {nameof(InputActionAsset)} reference.", this);
                enabled = false;
                return;
            }

            playerMap = inputActions.FindActionMap(actionMapName, throwIfNotFound: false);
            if (playerMap == null)
            {
                Debug.LogError($"Action Map '{actionMapName}' not found in {inputActions.name}.", this);
                enabled = false;
                return;
            }

            moveAction = playerMap.FindAction("Move", throwIfNotFound: false);
            jumpAction = playerMap.FindAction("Jump", throwIfNotFound: false);
            rollAction = playerMap.FindAction("Roll", throwIfNotFound: false);
            attackPrimaryAction = playerMap.FindAction("AttackPrimary", throwIfNotFound: false);
            attackSecondaryAction = playerMap.FindAction("AttackSecondary", throwIfNotFound: false);
            skill1Action = playerMap.FindAction("Skill1", throwIfNotFound: false);
            skill2Action = playerMap.FindAction("Skill2", throwIfNotFound: false);
            interactAction = playerMap.FindAction("Interact", throwIfNotFound: false);

            if (moveAction == null || jumpAction == null || rollAction == null)
            {
                Debug.LogError($"Missing Move/Jump/Roll actions in Action Map '{actionMapName}'.", this);
                playerMap = null;
                enabled = false;
            }
        }

        private void OnEnable()
        {
            if (playerMap == null)
            {
                return;
            }

            jumpAction.performed += OnJumpPerformed;
            jumpAction.canceled += OnJumpCanceled;
            rollAction.performed += OnRollPerformed;

            if (attackPrimaryAction != null)
            {
                attackPrimaryAction.performed += OnAttackPrimaryPerformed;
            }

            if (attackSecondaryAction != null)
            {
                attackSecondaryAction.performed += OnAttackSecondaryPerformed;
            }

            if (skill1Action != null) skill1Action.performed += OnSkill1Performed;
            if (skill2Action != null) skill2Action.performed += OnSkill2Performed;
            if (interactAction != null) interactAction.performed += OnInteractPerformed;

            playerMap.Enable();
        }

        private void OnDisable()
        {
            if (playerMap == null)
            {
                return;
            }

            jumpAction.performed -= OnJumpPerformed;
            jumpAction.canceled -= OnJumpCanceled;
            rollAction.performed -= OnRollPerformed;

            if (attackPrimaryAction != null)
            {
                attackPrimaryAction.performed -= OnAttackPrimaryPerformed;
            }

            if (attackSecondaryAction != null)
            {
                attackSecondaryAction.performed -= OnAttackSecondaryPerformed;
            }

            if (skill1Action != null) skill1Action.performed -= OnSkill1Performed;
            if (skill2Action != null) skill2Action.performed -= OnSkill2Performed;
            if (interactAction != null) interactAction.performed -= OnInteractPerformed;

            playerMap.Disable();
            ClearBufferedInputs();
        }

        public void SetInputEnabled(bool isEnabled)
        {
            inputEnabled = isEnabled;
            if (!isEnabled)
            {
                ClearBufferedInputs();
            }
        }

        public bool HasBufferedJump(float bufferDuration) => inputEnabled && jumpBuffer.IsBuffered(bufferDuration);
        public void ConsumeJumpBuffer() => jumpBuffer.Consume();

        public bool HasBufferedRoll(float bufferDuration) => inputEnabled && rollBuffer.IsBuffered(bufferDuration);
        public void ConsumeRollBuffer() => rollBuffer.Consume();

        public bool HasBufferedPrimaryAttack(float bufferDuration) => inputEnabled && primaryAttackBuffer.IsBuffered(bufferDuration);
        public void ConsumePrimaryAttackBuffer() => primaryAttackBuffer.Consume();

        public bool HasBufferedSecondaryAttack(float bufferDuration) => inputEnabled && secondaryAttackBuffer.IsBuffered(bufferDuration);
        public void ConsumeSecondaryAttackBuffer() => secondaryAttackBuffer.Consume();

        public bool ConsumeSkill1Pressed()
        {
            if (!inputEnabled || !skill1Buffer.IsBuffered(0.15f)) return false;
            skill1Buffer.Consume();
            return true;
        }

        public bool ConsumeSkill2Pressed()
        {
            if (!inputEnabled || !skill2Buffer.IsBuffered(0.15f)) return false;
            skill2Buffer.Consume();
            return true;
        }

        public bool ConsumeInteractPressed()
        {
            if (!inputEnabled || !interactBuffer.IsBuffered(0.15f)) return false;
            interactBuffer.Consume();
            return true;
        }

        private void ClearBufferedInputs()
        {
            JumpHeld = false;
            jumpBuffer.Consume();
            rollBuffer.Consume();
            primaryAttackBuffer.Consume();
            secondaryAttackBuffer.Consume();
            skill1Buffer.Consume();
            skill2Buffer.Consume();
            interactBuffer.Consume();
        }

        private bool CanAcceptPress() => inputEnabled && Time.timeScale > 0f;

        private void OnJumpPerformed(InputAction.CallbackContext context)
        {
            if (!CanAcceptPress())
            {
                return;
            }

            JumpHeld = true;
            jumpBuffer.RecordPress();
        }

        private void OnJumpCanceled(InputAction.CallbackContext context)
        {
            JumpHeld = false;
        }

        private void OnRollPerformed(InputAction.CallbackContext context)
        {
            if (CanAcceptPress())
            {
                rollBuffer.RecordPress();
            }
        }

        private void OnAttackPrimaryPerformed(InputAction.CallbackContext context)
        {
            if (CanAcceptPress())
            {
                primaryAttackBuffer.RecordPress();
            }
        }

        private void OnAttackSecondaryPerformed(InputAction.CallbackContext context)
        {
            if (CanAcceptPress())
            {
                secondaryAttackBuffer.RecordPress();
            }
        }

        private void OnSkill1Performed(InputAction.CallbackContext context)
        {
            if (CanAcceptPress()) skill1Buffer.RecordPress();
        }

        private void OnSkill2Performed(InputAction.CallbackContext context)
        {
            if (CanAcceptPress()) skill2Buffer.RecordPress();
        }

        private void OnInteractPerformed(InputAction.CallbackContext context)
        {
            if (CanAcceptPress()) interactBuffer.RecordPress();
        }
    }
}
