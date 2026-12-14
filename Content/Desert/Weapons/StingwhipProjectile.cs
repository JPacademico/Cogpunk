using System.Collections.Generic;
using Cogpunk.Content.Desert.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// The <see cref="Stingwhip"/>'s lash (ExampleMod 1.4.4 <c>ExampleWhipProjectile</c>): vanilla's whip AI and collision, the Tar
	/// Whip's <see cref="Segments"/> segments at range x<see cref="RangeMultiplier"/>. Every enemy it hits is tagged (<see
	/// cref="StingwhipDebuff"/>, the minions' target too) and poisoned for <see cref="PoisonTicks"/>; a hit with the tip (<see
	/// cref="WhipTip.Touches"/>, the last <see cref="TipPoints"/> control points) deals +<see cref="Stingwhip.TipBonusPercent"/>%
	/// with a crack and a jade spark; each further enemy in one lash takes <see cref="MultihitFactor"/> of the last one's damage.
	/// Drawn from <c>StingwhipProjectile.png</c> (a brass grip, three tail segments, the Deathsting) over a brass cord.
	/// </summary>
	public class StingwhipProjectile : CogpunkProjectile
	{
		public const int Segments = 20;
		public const float RangeMultiplier = 1f;
		public const int PoisonTicks = 240;                       // my call: 4 s
		public const float MultihitFactor = 0.9f;
		public const int TipPoints = 3;                            // my call: the sting and the two joints before it
		public const int JointX = 7, JointY = 8;
		private const int FrameWidth = 14;
		private const int HandleY = 0, HandleHeight = 24;
		private const int SegmentY = 24, SegmentHeight = 16, SegmentKinds = 3;
		private const int TipY = 72, TipHeight = 22;
		private const int CordWidth = 2;
		private static readonly Color CordColor = new(90, 58, 23);   // Brass 1: the tendon between the plates

		private static readonly List<Vector2> points = new(Segments + 2);

		public override void SetStaticDefaults() {
			ProjectileID.Sets.IsAWhip[Type] = true;
		}

		public override void SetDefaults() {
			Projectile.DefaultToWhip();
			Projectile.WhipSettings.Segments = Segments;
			Projectile.WhipSettings.RangeMultiplier = RangeMultiplier;
		}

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

		public override bool PreDraw(ref Color lightColor) {
			points.Clear();
			Projectile.FillWhipControlPoints(Projectile, points);
			if (points.Count < 2) {
				return false;
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			SpriteEffects flip = Projectile.spriteDirection < 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally;
			Vector2 origin = new(JointX, JointY);
			for (int i = 0; i < points.Count - 1; i++) {
				Vector2 diff = points[i + 1] - points[i];
				Color color = Lighting.GetColor(points[i].ToTileCoordinates(), CordColor);
				Main.EntitySpriteDraw(pixel, points[i] - Main.screenPosition, new Rectangle(0, 0, 1, 1), color, diff.ToRotation() - MathHelper.PiOver2,
					new Vector2(0.5f, 0f), new Vector2(CordWidth, diff.Length() + 1f), SpriteEffects.None);
			}
			for (int i = 0; i < points.Count - 1; i++) {
				Rectangle frame;
				if (i == 0) {
					frame = new Rectangle(0, HandleY, FrameWidth, HandleHeight);
				}
				else if (i == points.Count - 2) {
					frame = new Rectangle(0, TipY, FrameWidth, TipHeight);
				}
				else if (i % 2 == 1) {
					continue;                                  // a plate every other joint: the cord shows between them
				}
				else {
					frame = new Rectangle(0, SegmentY + (i / 2 % SegmentKinds) * SegmentHeight, FrameWidth, SegmentHeight);
				}
				Vector2 diff = points[i + 1] - points[i];
				Color color = Lighting.GetColor(points[i].ToTileCoordinates());
				Main.EntitySpriteDraw(texture, points[i] - Main.screenPosition, frame, color, diff.ToRotation() - MathHelper.PiOver2, origin, 1f, flip);
			}
			return false;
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
