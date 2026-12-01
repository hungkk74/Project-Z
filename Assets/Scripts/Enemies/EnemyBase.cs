using Sandbound.Combat;
using Sandbound.Data;
using Sandbound.Items;
using UnityEngine;

namespace Sandbound.Enemies
{
    [RequireComponent(typeof(Rigidbody2D), typeof(Collider2D), typeof(Health))]
    public abstract class EnemyBase : MonoBehaviour
    {
        private static readonly int SpeedHash = Animator.StringToHash("Speed");
        private static readonly int DeadTriggerHash = Animator.StringToHash("Dead");

        [Header("Base Configuration")]
        [SerializeField] protected EnemyData enemyData;
        [SerializeField] protected LayerMask groundLayer;
        [SerializeField] protected LayerMask playerLayer;
        [SerializeField] protected LayerMask playerHurtboxLayer;

        [Header("Visuals & Drops")]
        [SerializeField] protected Transform visualsPivot;
        [SerializeField] protected SpriteRenderer bodyRenderer;
        [SerializeField] protected Animator animator;
        [SerializeField] protected Color telegraphColor = new Color(1f, 0.42f, 0.2f, 1f);
        [SerializeField] protected LootPickup crystalDropPrefab;

        protected Rigidbody2D rb;
        protected Collider2D bodyCollider;
        protected Hurtbox hurtbox;
        protected Health targetHealth;
        protected Color defaultBodyColor = Color.white;
        protected bool hasValidAnimator;
        protected bool isDead;
        protected float deathDisableTimer;
        protected int accumulatedPoiseDamage;

        public EnemyData Data => enemyData;
        public Health EnemyHealth { get; private set; }
        public Transform Target { get; protected set; }
        public int FacingDirection { get; protected set; } = 1;
        public bool IsDead => isDead;

        public Vector2 Velocity
        {
            get
            {
#if UNITY_6000_0_OR_NEWER
                return rb.linearVelocity;
#else
                return rb.velocity;
#endif
            }
            set
            {
#if UNITY_6000_0_OR_NEWER
                rb.linearVelocity = value;
#else
                rb.velocity = value;
#endif
            }
        }

        protected virtual void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            bodyCollider = GetComponent<Collider2D>();
            EnemyHealth = GetComponent<Health>();
            hurtbox = GetComponentInChildren<Hurtbox>();

            if (enemyData == null)
            {
                Debug.LogError($"{GetType().Name} requires an {nameof(EnemyData)} asset.", this);
                enabled = false;
                return;
            }

            if (bodyRenderer == null && visualsPivot != null)
            {
                bodyRenderer = visualsPivot.GetComponentInChildren<SpriteRenderer>();
            }

            if (bodyRenderer != null)
            {
                defaultBodyColor = bodyRenderer.color;
            }

            if (animator == null && visualsPivot != null)
            {
                animator = visualsPivot.GetComponentInChildren<Animator>();
            }

            hasValidAnimator = animator != null && animator.runtimeAnimatorController != null;
            rb.freezeRotation = true;
            EnemyHealth.Initialize(enemyData.maxHealth);
        }

        protected virtual void OnEnable()
        {
            if (EnemyHealth != null)
            {
                EnemyHealth.OnDamaged += HandleDamagedInternal;
                EnemyHealth.OnDied += HandleDiedInternal;
            }
        }

        protected virtual void OnDisable()
        {
            if (EnemyHealth != null)
            {
                EnemyHealth.OnDamaged -= HandleDamagedInternal;
                EnemyHealth.OnDied -= HandleDiedInternal;
            }

            SetTelegraphVisual(false);
        }

        protected virtual void Update()
        {
            if (isDead)
            {
                deathDisableTimer -= Time.deltaTime;
                if (deathDisableTimer <= 0f)
                {
                    gameObject.SetActive(false);
                }

                return;
            }

            UpdateBaseAnimator();
        }

        protected virtual void FixedUpdate()
        {
            if (isDead)
            {
                return;
            }

            ValidateTarget();
            TickAI();
        }

        protected abstract void TickAI();

        protected virtual void OnDamagedReceived(DamageInfo damageInfo, bool poiseBroken) { }

        protected virtual void OnDeathSequenceStarted() { }

        protected virtual void UpdateBaseAnimator()
        {
            if (hasValidAnimator && animator.isActiveAndEnabled)
            {
                animator.SetFloat(SpeedHash, Mathf.Abs(Velocity.x));
            }
        }

        public void SetVelocity(Vector2 velocity) => Velocity = velocity;

        public void SetVelocityX(float x) => Velocity = new Vector2(x, Velocity.y);

        public void SetVelocityY(float y) => Velocity = new Vector2(Velocity.x, y);

        public void SetFacing(int direction)
        {
            if (direction == 0)
            {
                return;
            }

            int normalized = direction > 0 ? 1 : -1;
            if (normalized == FacingDirection)
            {
                return;
            }

            FacingDirection = normalized;
            if (visualsPivot != null)
            {
                Vector3 scale = visualsPivot.localScale;
                scale.x = Mathf.Abs(scale.x) * FacingDirection;
                visualsPivot.localScale = scale;
            }
        }

        public bool TryDetectPlayer()
        {
            if (HasValidTarget())
            {
                return true;
            }

            Collider2D hit = Physics2D.OverlapCircle(transform.position, enemyData.detectionRange, playerLayer);
            if (hit == null)
            {
                return false;
            }

            Target = hit.transform;
            hit.TryGetComponent(out targetHealth);
            return HasValidTarget();
        }

        public bool HasValidTarget()
        {
            if (Target == null || !Target.gameObject.activeInHierarchy)
            {
                return false;
            }

            if (targetHealth != null && !targetHealth.IsAlive)
            {
                return false;
            }

            float sqrDist = (Target.position - transform.position).sqrMagnitude;
            return sqrDist <= enemyData.loseTargetRange * enemyData.loseTargetRange;
        }

        public bool HasGroundAhead()
        {
            Vector2 origin = (Vector2)transform.position + Vector2.right * (FacingDirection * enemyData.groundCheckAheadDistance);
            RaycastHit2D hit = Physics2D.Raycast(origin, Vector2.down, enemyData.groundCheckDownDistance, groundLayer);
            return hit.collider != null;
        }

        public bool IsHittingWall()
        {
            RaycastHit2D hit = Physics2D.Raycast(transform.position, Vector2.right * FacingDirection, enemyData.wallCheckDistance, groundLayer);
            return hit.collider != null;
        }

        public virtual void SetTelegraphVisual(bool active)
        {
            if (bodyRenderer != null)
            {
                bodyRenderer.color = active ? telegraphColor : defaultBodyColor;
            }
        }

        private void ValidateTarget()
        {
            if (Target != null && !HasValidTarget())
            {
                Target = null;
                targetHealth = null;
            }
        }

        private void HandleDamagedInternal(DamageInfo damageInfo)
        {
            if (isDead || !EnemyHealth.IsAlive)
            {
                return;
            }

            accumulatedPoiseDamage += damageInfo.Amount;
            bool poiseBroken = enemyData.poiseThreshold <= 0 || accumulatedPoiseDamage >= enemyData.poiseThreshold;
            if (poiseBroken)
            {
                accumulatedPoiseDamage = 0;
            }

            OnDamagedReceived(damageInfo, poiseBroken);
        }

        private void HandleDiedInternal()
        {
            if (isDead)
            {
                return;
            }

            isDead = true;
            deathDisableTimer = 0.12f;
            SetTelegraphVisual(false);
            Velocity = Vector2.zero;
            rb.simulated = false;

            if (bodyCollider != null)
            {
                bodyCollider.enabled = false;
            }

            if (hurtbox != null)
            {
                hurtbox.gameObject.SetActive(false);
            }

            if (hasValidAnimator && animator.isActiveAndEnabled)
            {
                animator.SetTrigger(DeadTriggerHash);
            }

            if (crystalDropPrefab != null && enemyData.crystalDropAmount > 0)
            {
                LootPickup drop = Instantiate(crystalDropPrefab, transform.position, Quaternion.identity);
                drop.SetCrystalAmount(enemyData.crystalDropAmount);
            }

            OnDeathSequenceStarted();
        }
    }
}
