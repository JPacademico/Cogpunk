using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>The <see cref="Cakti"/>'s cactus needle: it sticks, stacks and bursts (<see cref="StickingNeedle"/>).</summary>
	public class CaktiSpike : StickingNeedle
	{
		public const int BurstCount = 7;
		public const int BurstDamageMultiplier = 4;
		/// <summary>The needle's strip, shared with Mechactus and his Core's form (0.64.5).</summary>
		public const string NeedleTexture = "Cogpunk/Content/Desert/Weapons/CaktiSpike";

		protected override int NeedlesToBurst => BurstCount;

		protected override double BurstMultiplier => BurstDamageMultiplier * CactusResearch.BurstBonus(Projectile);

		protected override bool PiercesOnce => CactusResearch.OwnerResearch(Projectile)?.Has(ResearchNodes.PenetratingThorns) == true;

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Ranged;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = 180;
			Projectile.extraUpdates = 1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			NeedleDamage = Cakti.Damage;
		}

		public override void OnSpawn(IEntitySource source) {
			if (source is EntitySource_ItemUse itemUse) {
				NeedleDamage = itemUse.Player.GetWeaponDamage(itemUse.Item);
			}
			else if (source is EntitySource_Parent { Entity: Projectile { ModProjectile: CaktiSpike earlier } }) {
				NeedleDamage = earlier.NeedleDamage;
			}
		}
	}
}
