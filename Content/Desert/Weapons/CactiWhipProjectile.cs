using System;
using System.Collections.Generic;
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
	/// The <see cref="CactiWhip"/>'s lash (ExampleMod 1.4.4 <c>ExampleWhipProjectile</c>; the Tar Whip's <see cref="Segments"/>
	/// segments and range). Every enemy it hits is tagged (<see cref="CactiWhipDebuff"/>, the minions' target too); each of the
	/// first <see cref="SpikeHits"/> enemies of a lash throws <see cref="SpikeCount"/> spikes on through it (<see
	/// cref="CactiWhipSpike"/>: fanned <see cref="SpikeSpread"/> radians about the line from the owner through the enemy, <see
	/// cref="SpikeDamagePercent"/>% of the lash's damage, never back into that enemy). The spikes are the owner's (the hit is worked
	/// out on the owner's client); a spike's hit throws nothing (no chain). Each further enemy takes <see cref="MultihitFactor"/> of
	/// the last one's damage.
	/// </summary>
	public class CactiWhipProjectile : CogpunkProjectile
	{
		public const int Segments = 20;
		public const float RangeMultiplier = 1f;
		public const float MultihitFactor = 0.9f;
		public const int SpikeCount = 3;                           // my call
		public const int SpikeHits = 3;                            // my call: the first three enemies of a lash throw spikes
		public const int SpikeDamagePercent = 30;                  // my call
		public const float SpikeSpread = 0.35f, SpikeSpeed = 10f;
		public const int JointX = 7, JointY = 8;
		private const int FrameWidth = 14;
		private const int HandleY = 0, HandleHeight = 24;
		private const int SegmentY = 24, SegmentHeight = 16, SegmentKinds = 3;
		private const int TipY = 72, TipHeight = 22;
		private const int CordWidth = 2;
		private static readonly Color CordColor = new(46, 84, 30);   // Cactus 1: the stem between the spiny knots

		private static readonly List<Vector2> points = new(Segments + 2);

		private ref float SpikedEnemies => ref Projectile.localAI[0];   // the owner's count this lash

		public override void SetStaticDefaults() {
			ProjectileID.Sets.IsAWhip[Type] = true;
		}

		public override void SetDefaults() {
			Projectile.DefaultToWhip();
			Projectile.WhipSettings.Segments = Segments;
			Projectile.WhipSettings.RangeMultiplier = RangeMultiplier;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(ModContent.BuffType<CactiWhipDebuff>(), CactiWhipDebuff.TagTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			if (Projectile.owner == Main.myPlayer && SpikedEnemies < SpikeHits) {
				SpikedEnemies++;
				ThrowSpikes(owner, target, HitEffects.Times(Projectile, target, SpikeCount));   // a doubled hit throws them twice (0.40.0)
			}
			Projectile.damage = (int)(Projectile.damage * MultihitFactor);
		}

		/// <summary>Owner: the spikes fly on through <paramref name="target"/>, away from the owner (each immune to that enemy).</summary>
		private void ThrowSpikes(Player owner, NPC target, int count) {
			int damage = Math.Max(1, (int)Math.Round(Projectile.damage * SpikeDamagePercent / 100f));
			Vector2 away = (target.Center - owner.Center).SafeNormalize(Vector2.UnitX * owner.direction);
			for (int k = 0; k < count; k++) {
				float turn = count > 1 ? MathHelper.Lerp(-SpikeSpread, SpikeSpread, k / (float)(count - 1)) : 0f;
				Vector2 velocity = away.RotatedBy(turn) * SpikeSpeed;
				if (SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), target.Center, velocity, ModContent.ProjectileType<CactiWhipSpike>(),
					damage, 1f, out Projectile spike, Projectile.owner)) {
					spike.localNPCImmunity[target.whoAmI] = -1;
				}
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item17 with { Pitch = 0.3f, Volume = 0.6f, MaxInstances = 4 }, target.Center);
				for (int i = 0; i < 5 && CogpunkClientConfig.RollEffect(); i++) {
					if (SafeSpawn.TryNewDust(target.Center - new Vector2(6f), 12, 12, DustID.JunglePlants, out Dust d)) {
						d.velocity = away.RotatedByRandom(0.8f) * Main.rand.NextFloat(1.5f, 3.5f);
						d.scale = 0.8f;
					}
				}
			}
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
					continue;                                  // a spiny knot every other joint: the stem shows between them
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
	/// A Cacti Whip spike: the Cak-ti's cactus needle (its 16-heading sheet, <c>CaktiSpike.png</c>), straight and quick, then
	/// dropping (<see cref="GravityAfter"/> ticks); one hit, and it breaks on tiles. Whip damage (summon, melee speed), no crit
	/// of its own (a whip's), never spawns anything (no chain).
	/// </summary>
	public class CactiWhipSpike : CogpunkProjectile
	{
		public const int Life = 50, GravityAfter = 10;
		public const float Gravity = 0.2f, MaxFall = 12f;

		public override string Texture => "Cogpunk/Content/Desert/Weapons/CaktiSpike";

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.SummonMeleeSpeed;
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = Life;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override void AI() {
			if (Life - Projectile.timeLeft > GravityAfter) {
				Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Gravity, MaxFall);
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.6f, Volume = 0.3f, MaxInstances = 3 }, Projectile.Center);
			if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.JunglePlants, out Dust d)) {
				d.velocity *= 0.4f;
				d.scale = 0.7f;
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			const int Headings = 16, Cell = 18, Gap = 2;
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			float angle = Projectile.velocity.ToRotation();
			int h = float.IsFinite(angle) ? ((int)MathF.Round(angle / MathHelper.TwoPi * Headings) % Headings + Headings) % Headings : 0;
			Rectangle frame = new(0, h * (Cell + Gap), Cell, Cell);
			if (frame.Bottom > tex.Height) {
				return false;
			}
			Vector2 at = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			Main.EntitySpriteDraw(tex, new Vector2(MathF.Round(at.X), MathF.Round(at.Y)), frame, Projectile.GetAlpha(lightColor), 0f,
				new Vector2(Cell / 2f), 1f, SpriteEffects.None);
			return false;
		}
	}
}
