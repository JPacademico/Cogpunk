using System.Collections.Generic;
using Cogpunk.Content.Junkyard.Tar;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Weapons
{
	/// <summary>
	/// The <see cref="TarWhip"/>'s lash (<see cref="LashProjectile"/>): a spine sunk in wet tar, its ribs through it, a bone hook at the end, and drops that hang off it (0.97.0, user: "improve the design for the tar whip ... so
	/// everything dont just look like a buch of conected balls"). Range x<see cref="RangeMultiplier"/> (the Spinal Tap's is x0.95, decompiled <c>Projectile.VanillaWhipSettings</c>, case 952). Every enemy it hits is tagged
	/// (<see cref="TarWhipDebuff"/>, the minions' target too) and coated in the Tar Plague for <see cref="PlagueTicks"/> ticks; each further enemy in one lash takes <see cref="MultihitFactor"/> of the last one's damage (the
	/// Spinal Tap's -10%, decompiled <c>Projectile.Damage</c>).
	/// </summary>
	public class TarWhipProjectile : LashProjectile
	{
		public const float RangeMultiplier = 1f, MultihitFactor = 0.9f;
		public const int PlagueTicks = 120;

		protected override float Range => RangeMultiplier;
		protected override Color Sheen => new(150, 160, 190);
		protected override float GripLong => 14f;
		protected override float TipLong => 32f;
		protected override int SparkDust => ModContent.DustType<TarSplash>();

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(ModContent.BuffType<TarWhipDebuff>(), TarWhipDebuff.TagTicks);
			TarPlague.InflictOn(target, PlagueTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			Projectile.damage = (int)(Projectile.damage * MultihitFactor);
		}

		// Tar flicks off it while it is out.
		protected override void LashSeen(float done) {
			if (done is < 0.3f or > 0.8f || !Main.rand.NextBool(3) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			int k = Points.Count - 1 - Main.rand.Next(Points.Count / 3);
			if (SafeSpawn.TryNewDust(Points[k] - new Vector2(4f), 8, 8, ModContent.DustType<TarSplash>(), out Dust drop)) {
				drop.velocity = (Points[k] - Points[k - 1]).SafeNormalize(Vector2.Zero) * 1.5f;
			}
		}

		protected override void DrawLash(Texture2D sheet, List<Vector2> on, float done, float seen, float from) {
			base.DrawLash(sheet, on, done, seen, from);
			if (from <= 0f) {
				Drops(sheet, 1, LashRibbon.Measure(on), done, Projectile.identity);
			}
		}

		/// <summary>The drops that hang off tar along the line measured last: they swell, and are flung short again as it cracks.</summary>
		internal static void Drops(Texture2D sheet, int strips, float whole, float done, int own) {
			for (int k = 0; k < 7; k++) {
				float along = whole - 46f - 34f * k - (own * 7 + k * 13) % 11;
				if (along > 30f) {
					LashRibbon.Drop(sheet, strips, along, (int)(done * 7f + (own + k * 5) % 3) % 3, 1f);
				}
			}
		}
	}
}
