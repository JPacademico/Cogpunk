using Cogpunk.Core.Combat;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.Scrap.Weapons
{
	/// <summary>A twisted rope with a brass grip, collars and a weighted cog for a tip (<see cref="LashProjectile"/>).</summary>
	public class CogwhipProjectile : LashProjectile
	{
		public const int TagTicks = 240;
		public const float RangeMultiplier = 0.75f, MultihitFactor = 0.5f;

		protected virtual float LashFalloff => MultihitFactor;
		protected virtual int TagBuff => BuffID.BlandWhipEnemyDebuff;

		protected override float Range => RangeMultiplier;
		protected override Color Sheen => new(232, 176, 104);
		protected override float GripLong => 10f;
		protected override float TipLong => 14f;
		protected override int SparkDust => DustID.Copper;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(TagBuff, TagTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			Projectile.damage = (int)(Projectile.damage * LashFalloff);
		}
	}
}
