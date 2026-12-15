using System;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Jadey.Weapons.JadeGlaiveFormRigData;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// A free-flying crescent launched in the direction of an infused basic slash (Fell Energy, 0.35.0).
	/// <para>0.36.0 (user, 2026-12-10: "decrease the size of the slash projectiles (also make them cooler, and make so they pierce
	/// once) to match the phanton slash effect that the weapon already has"): drawn from a sheet in the phantom slash's own
	/// style (art/bosses/jadey/make_glaive_forms_art.py: the fel ramp in bands, one bright cutting edge, tips tapering to points;
	/// a heading a row, <see cref="F.FellHeadings"/> of them, so it is never turned in game; forming, two full frames, breaking),
	/// two thirds of 0.35.0's size (a 48 px crescent where it was 66), with two fading copies behind it, a jade light and
	/// sparks off its tips. It pierces once: the first enemy it cuts doesn't stop it, the second does (<c>penetrate</c> 2, each
	/// enemy once). Its hits are the crescent itself: capsules along its cutting edge.</para>
	/// </summary>
	public sealed class JadeFellSlash : CogpunkProjectile
	{
		public const float DamageScale = 0.80f;
		public const float Speed = 12f;
		public const int Life = 24;
		public const int FormingTicks = 4, BreakingTicks = 6, ShimmerTicks = 3;
		public const float HitHalfWidth = 5f;                   // px each side of the crescent's middle line
		public const int Segments = 6;

		private ref float Age => ref Projectile.localAI[0];

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = 6;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = 2;                              // pierces once: the second enemy ends it
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.ignoreWater = true;
			Projectile.tileCollide = true;
			Projectile.timeLeft = Life;
		}

		public override bool? CanCutTiles() => false;

		/// <summary>The crescent's middle line: an arc about its outer circle's centre, behind the projectile's centre.</summary>
		private void Arc(out Vector2 centre, out float radius, out float angle) {
			Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			radius = F.FellRadius - F.FellThickness * 0.5f;
			centre = Projectile.Center - dir * (F.FellRadius - F.FellAhead);
			angle = dir.ToRotation();
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Arc(out Vector2 centre, out float radius, out float angle);
			float half = F.FellHalfSweep * 0.85f;                  // the tips are points: the hits stop short of them
			Vector2 from = centre + (angle - half).ToRotationVector2() * radius;
			for (int k = 1; k <= Segments; k++) {
				Vector2 to = centre + (angle - half + 2f * half * k / Segments).ToRotationVector2() * radius;
				if (SwingPose.CapsuleHitsRect(from, to, HitHalfWidth, targetHitbox)) {
					return Collision.CanHitLine(Projectile.position, Projectile.width, Projectile.height,
						targetHitbox.TopLeft(), targetHitbox.Width, targetHitbox.Height);
				}
				from = to;
			}
			return false;
		}

		public override void AI() {
			Age++;
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.18f, 0.6f, 0.28f);
			if (Age % 3f == 0f && CogpunkClientConfig.RollEffect()) {
				// a spark off one tip, left behind
				Arc(out Vector2 centre, out float radius, out float angle);
				float side = Age % 6f == 0f ? 1f : -1f;
				Vector2 tip = centre + (angle + side * F.FellHalfSweep * 0.9f).ToRotationVector2() * F.FellRadius;
				if (SafeSpawn.TryNewDust(tip - new Vector2(2f), 4, 4, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = -Projectile.velocity * 0.15f;
					d.scale = 0.75f;
				}
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) =>
			JadeGlaiveResearch.Modify(Main.player[Projectile.owner], target, thrown: false, ref modifiers);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			bool petrified = JadeCurseNPC.Petrified(target), cursed = JadeCurseNPC.Cursed(target);
			JadeCurseNPC.Hit(target);
			JadeGlaiveResearch.OnHit(Main.player[Projectile.owner], target, hit, damageDone, petrified, cursed, Projectile);
			if (!Main.dedServ && CogpunkClientConfig.RollEffect()) {
				Burst(target.Center, 5);
			}
		}

		public override void OnKill(int timeLeft) {
			if (!Main.dedServ && CogpunkClientConfig.RollEffect()) {
				Burst(Projectile.Center, 3);
			}
		}

		private void Burst(Vector2 at, int count) {
			for (int k = 0; k < count; k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = Projectile.velocity * 0.2f + Main.rand.NextVector2Circular(2f, 2f);
					d.scale = 0.9f;
				}
			}
		}

		/// <summary>The frame for its age: forming, then the two full frames in turn, then breaking up before it fades.</summary>
		private int FrameIndex() {
			int age = (int)Age;
			if (age < FormingTicks) {
				return 0;
			}
			if (Projectile.timeLeft <= BreakingTicks) {
				return 3;
			}
			return 1 + (age / ShimmerTicks) % 2;
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			int stride = F.FellCell + 2;
			float a = Projectile.velocity.ToRotation();
			int heading = ((int)MathF.Round(a / MathHelper.TwoPi * F.FellHeadings) % F.FellHeadings + F.FellHeadings) % F.FellHeadings;
			Rectangle frame = new(FrameIndex() * stride, heading * stride, F.FellCell, F.FellCell);
			if (frame.Bottom > sheet.Height || frame.Right > sheet.Width) {
				return false;
			}
			GlaiveForm form = JadeGlaiveResearch.FormOf(Main.player[Projectile.owner]);
			Color tint = form == GlaiveForm.Fellflame ? new Color(255, 255, 140, 0) : new Color(255, 255, 255, 0);
			float fade = MathHelper.Clamp(Projectile.timeLeft / (float)BreakingTicks, 0.35f, 1f);
			Vector2 origin = new(F.FellCell / 2f);
			// two fading copies behind it, every other cached position: the crescent's wake
			for (int k = 2; k >= 1; k--) {
				Vector2 old = Projectile.oldPos[Math.Min(k * 2, Projectile.oldPos.Length - 1)];
				if (old == Vector2.Zero) {
					continue;
				}
				Vector2 wake = old + Projectile.Size / 2f - Main.screenPosition;
				Main.EntitySpriteDraw(sheet, Snap(wake), frame, tint * (fade * 0.32f / k), 0f, origin, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(sheet, Snap(Projectile.Center - Main.screenPosition), frame, tint * fade, 0f, origin, 1f, SpriteEffects.None);
			return false;
		}

		/// <summary>On the 2 px art grid, so the crescent's pixels sit on the sprites' own.</summary>
		private static Vector2 Snap(Vector2 v) => new(MathF.Round(v.X / 2f) * 2f, MathF.Round(v.Y / 2f) * 2f);
	}

	/// <summary>
	/// Extra damage around an infused thrown glaive, with its own per-enemy hit timer on both legs of the throw (Fell Energy,
	/// 0.35.0). 0.36.0 (user: "improve the slash fan aura visuals that the throw attack has"): three jade crescents chasing round
	/// the glaive in its own spin plane (tipped back like the thrown glaive), drawn from a sheet of <see cref="F.AuraFrames"/>
	/// phases of their 120-degree cycle (art/bosses/jadey/make_glaive_forms_art.py), turning with the glaive (mirrored when it
	/// flies left), the last phase faintly behind the current one, with a jade light. The Jade Demon Glaive's fan, like its
	/// throw, reaches through terrain.
	/// </summary>
	public sealed class JadeFellThrowAura : CogpunkProjectile
	{
		public const float DamageScale = 0.50f;
		public const int HitCooldown = 30;
		public const int Radius = 54;
		public const float SpinRate = 0.33f;

		private JadeGlaiveThrown parent;
		private bool Active => parent != null && parent.Projectile.active && parent.FellAuraActive;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = Radius * 2;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = HitCooldown;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = 20;                         // allows the parent's packet to arrive on another client
		}

		public override bool ShouldUpdatePosition() => false;
		public override bool? CanDamage() => Active ? null : false;
		public override bool? CanCutTiles() => false;

		public override void AI() {
			int index = Projectile.GetByUUID(Projectile.owner, Projectile.ai[0]);
			if (index < 0 || Main.projectile[index].ModProjectile is not JadeGlaiveThrown glaive
				|| (parent != null && parent != glaive)) {
				if (parent != null || Projectile.owner == Main.myPlayer) {
					Projectile.Kill();
				}
				parent = null;
				return;
			}
			parent = glaive;
			Projectile.Center = glaive.Projectile.Center;
			Projectile.timeLeft = 2;
			Projectile.rotation = MathHelper.WrapAngle(Projectile.rotation + SpinRate);
			if (!Main.dedServ && Active) {
				Lighting.AddLight(Projectile.Center, 0.26f, 0.78f, 0.40f);
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 center = Projectile.Center;
			Vector2 nearest = Vector2.Clamp(center, targetHitbox.TopLeft(), targetHitbox.BottomRight());
			return Vector2.DistanceSquared(center, nearest) <= Radius * Radius
				&& (parent?.ThroughTerrain == true || Collision.CanHitLine(center, 1, 1, targetHitbox.TopLeft(), targetHitbox.Width, targetHitbox.Height));
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) =>
			JadeGlaiveResearch.Modify(Main.player[Projectile.owner], target, thrown: false, ref modifiers);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) =>
			JadeGlaiveResearch.OnHit(Main.player[Projectile.owner], target, hit, damageDone, JadeCurseNPC.Petrified(target), JadeCurseNPC.Cursed(target),
				Projectile);

		public override bool PreDraw(ref Color lightColor) {
			if (!Active) {
				return false;
			}
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			int strideY = F.AuraHeight + 2;
			bool left = parent.Projectile.velocity.X < 0f;          // the glaive spins the way it flies: so does its fan
			float phase = (Projectile.rotation % (MathHelper.TwoPi / 3f) + MathHelper.TwoPi / 3f) % (MathHelper.TwoPi / 3f);
			int f = (int)(phase / (MathHelper.TwoPi / 3f) * F.AuraFrames) % F.AuraFrames;
			int back = (f + F.AuraFrames - 1) % F.AuraFrames;
			Rectangle frame = new(0, f * strideY, F.AuraWidth, F.AuraHeight), last = new(0, back * strideY, F.AuraWidth, F.AuraHeight);
			if (frame.Bottom > sheet.Height || last.Bottom > sheet.Height) {
				return false;
			}
			GlaiveForm form = JadeGlaiveResearch.FormOf(Main.player[Projectile.owner]);
			Color tint = form == GlaiveForm.Fellflame ? new Color(255, 255, 150, 0) : new Color(255, 255, 255, 0);
			float pulse = 0.9f + 0.1f * MathF.Sin(Main.GlobalTimeWrappedHourly * 9f);
			Vector2 at = parent.Projectile.Center - Main.screenPosition;
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			Vector2 origin = new(F.AuraWidth / 2f, F.AuraHeight / 2f);
			SpriteEffects flip = left ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Main.EntitySpriteDraw(sheet, at, last, tint * 0.35f, 0f, origin, 1f, flip);
			Main.EntitySpriteDraw(sheet, at, frame, tint * pulse, 0f, origin, 1f, flip);
			return false;
		}
	}
}
