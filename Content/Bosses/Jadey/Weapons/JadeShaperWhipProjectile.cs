using System.Collections.Generic;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// The <see cref="JadeShaperWhip"/>'s lash (<see cref="LashProjectile"/>): blades of jade strung on Jadey's red cord, a rope dart at the end, at range x<see cref="RangeMultiplier"/>. A hit on an enemy turned to jade deals
	/// x<see cref="PetrifiedBonus"/> (<see cref="ModifyHitNPC"/>, the owner's client, where vanilla works out a player's hit); every enemy it hits is tagged (<see cref="JadeShaperWhipDebuff"/>) and becomes the minions'
	/// target; each further enemy in one lash takes <see cref="MultihitFactor"/> of the last one's damage.
	/// </summary>
	public class JadeShaperWhipProjectile : LashProjectile
	{
		public const float RangeMultiplier = 1.05f, PetrifiedBonus = 1.5f, MultihitFactor = 0.92f;

		private static Asset<Texture2D> glow;

		protected override float Range => RangeMultiplier;
		protected override Color Sheen => new(96, 236, 172);
		protected override float TipLong => 22f;
		protected override int SparkDust => DustID.GemEmerald;

		public override void Load() => glow = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Jadey/Weapons/JadeShaperWhipProjectile_Glow");

		public override void Unload() => glow = null;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= PetrifiedBonus;
			}
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			target.AddBuff(ModContent.BuffType<JadeShaperWhipDebuff>(), JadeShaperWhipDebuff.TagTicks);
			JadeCurseNPC.Hit(target);
			Main.player[Projectile.owner].MinionAttackTargetNPC = target.whoAmI;
			Projectile.damage = (int)(Projectile.damage * MultihitFactor);
			if (!Main.dedServ && JadeCurseNPC.Petrified(target) && CogpunkClientConfig.RollEffect()) {
				for (int i = 0; i < 6; i++) {
					if (SafeSpawn.TryNewDust(target.position, target.width, target.height, DustID.GemEmerald, out Dust shard)) {
						shard.velocity = Main.rand.NextVector2Circular(3f, 3f);
						shard.noGravity = true;
					}
				}
			}
		}

		protected override void DrawLash(Texture2D sheet, List<Vector2> on, float done, float seen, float from) {
			base.DrawLash(sheet, on, done, seen, from);
			if (from <= 0f && glow?.IsLoaded == true) {
				LashRibbon.Lay(glow.Value, 0, GripLong, LashRibbon.Measure(on) - TipLong, 0.85f, 4, lit: true);
			}
		}

		// Jade motes off the dart while the lash is out.
		protected override void LashSeen(float done) {
			if (done is > 0.3f and < 0.85f && Main.rand.NextBool(4) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Points[^1] - new Vector2(4f), 8, 8, DustID.GemEmerald, out Dust mote)) {
				mote.velocity *= 0.3f;
				mote.noGravity = true;
				mote.scale = 0.9f;
			}
		}
	}
}
