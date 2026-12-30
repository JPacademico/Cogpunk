using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Content.Desert.Items;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// The <see cref="Stingwhip"/>'s lash (<see cref="LashProjectile"/>): a scorpion's tail, plate over plate, the Deathsting at its end. Every enemy it hits is tagged (<see cref="StingwhipDebuff"/>, the minions' target too)
	/// and poisoned for <see cref="PoisonTicks"/>; a hit with the tip (<see cref="WhipTip.Touches"/>, the last <see cref="TipPoints"/> control points) deals +<see cref="Stingwhip.TipBonusPercent"/>% with a crack and a jade
	/// spark; each further enemy in one lash takes <see cref="MultihitFactor"/> of the last one's damage.
	/// </summary>
	public class StingwhipProjectile : LashProjectile
	{
		public const float RangeMultiplier = 1f, MultihitFactor = 0.9f;
		public const int PoisonTicks = 240;                       // my call: 4 s
		public const int TipPoints = 5;                            // of 33: the sting and the last plates (3 of 21 until 0.97.0)

		protected override float Range => RangeMultiplier;
		protected override Color Sheen => new(255, 196, 96);
		protected override float GripLong => 14f;
		protected override float TipLong => 18f;
		protected override int SparkDust => DustID.GemEmerald;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (!WhipTip.Touches(Projectile, target.Hitbox, TipPoints)) {
				return;
			}
			modifiers.SourceDamage *= 1f + Stingwhip.TipBonusPercent / 100f;
			if (!Main.dedServ) {
				Vector2 tip = WhipTip.TipPoint(Projectile);
				SoundEngine.PlaySound(SoundID.Item153 with { Pitch = 0.5f, Volume = 0.7f, MaxInstances = 3 }, tip);
				for (int i = 0; i < 6 && CogpunkClientConfig.RollEffect(); i++) {
					if (SafeSpawn.TryNewDust(tip - new Vector2(3f), 6, 6, DustID.GemEmerald, out Dust d)) {
						d.velocity = Main.rand.NextVector2CircularEdge(2.4f, 2.4f);
						d.noGravity = true;
						d.scale = 0.9f;
					}
				}
			}
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(ModContent.BuffType<StingwhipDebuff>(), StingwhipDebuff.TagTicks);
			DeathstingPlayer.Poison(target, PoisonTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			Projectile.damage = (int)(Projectile.damage * MultihitFactor);
		}
	}

	/// <summary>
	/// The Desert whips' tags (the Stingwhip's and the Cacti Whip's; ExampleMod 1.4.4 <c>ExampleWhipDebuffNPC</c>): a minion or
	/// sentry hitting a tagged enemy deals the tag's damage more, per hit. Any NPC can be tagged, so it can't be narrowed by type.
	/// </summary>
	public sealed class DesertWhipTags : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => true;

		public override void ModifyHitByProjectile(NPC npc, Projectile projectile, ref NPC.HitModifiers modifiers) {
			if (projectile.npcProj || projectile.trap || !projectile.IsMinionOrSentryRelated) {
				return;
			}
			float scale = ProjectileID.Sets.SummonTagDamageMultiplier[projectile.type];
			if (npc.HasBuff<StingwhipDebuff>()) {
				modifiers.FlatBonusDamage += StingwhipDebuff.TagDamage * scale;
			}
			if (npc.HasBuff<CactiWhipDebuff>()) {
				modifiers.FlatBonusDamage += CactiWhipDebuff.TagDamage * scale;
			}
		}
	}
}
