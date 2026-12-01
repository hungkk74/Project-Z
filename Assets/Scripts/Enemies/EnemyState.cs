namespace Sandbound.Enemies
{
    public abstract class EnemyState
    {
        protected readonly VaelMeleeSoldier enemy;
        protected readonly EnemyStateMachine stateMachine;

        protected EnemyState(VaelMeleeSoldier enemy, EnemyStateMachine stateMachine)
        {
            this.enemy = enemy;
            this.stateMachine = stateMachine;
        }

        public virtual void Enter() { }
        public virtual void Exit() { }
        public virtual void PhysicsUpdate() { }
    }
}
