namespace Sandbound.Combat
{
    public interface IDamageable
    {
        bool IsAlive { get; }
        bool TakeDamage(in DamageInfo damageInfo);
    }
}
