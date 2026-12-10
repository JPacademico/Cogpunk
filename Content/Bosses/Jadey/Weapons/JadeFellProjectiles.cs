using System;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>A free-flying crescent launched in the direction of an infused basic slash.</summary>
	public sealed class JadeFellSlash : CogpunkProjectile
	{
		public const float DamageScale = 0.80f;
		public const float Speed = 12f;
		public const int Life = 24;
		public const float Radius = 42f;
		public const float Sweep = 1.8f;
		public const float HubOffset = 24f;
		public const float Tilt = 0.28f;

		public override string Texture => "Cogpunk/Content/Bosses/Jadey/Weapons/JadeCursedGlaives";

		private float Angle => Projectile.velocity.ToRotation() + (Projectile.ai[0] == 0f ? Tilt : -Tilt);
		private Vector2 Hub => Projectile.Center - Projectile.velocity.SafeNormalize(Vector2.UnitX) * HubOffset;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.ignoreWater = true;
			Projectile.tileCollide = true;
			Projectile.timeLeft = Life;
		}

		public override bool? CanCutTiles() => false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 hub = Hub;
			float start = Angle - Sweep * 0.5f;
			Vector2 from = FellArc.PointAt(hub, start, Radius);
			for (int segment = 1; segment <= FellArc.Segments; segment++) {
				Vector2 to = FellArc.PointAt(hub, start + Sweep * segment / FellArc.Segments, Radius);
				if (SwingPose.CapsuleHitsRect(from, to, FellArc.Thickness * 0.5f, targetHitbox)) {
					return Collision.CanHitLine(Projectile.position, Projectile.width, Projectile.height,
						targetHitbox.TopLeft(), targetHitbox.Width, targetHitbox.Height);
				}
				from = to;
			}
			return false;
		}

		public override void AI() {
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.2f, 0.68f, 0.33f);
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) =>
			JadeGlaiveResearch.Modify(Main.player[Projectile.owner], target, thrown: false, ref modifiers);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner == Main.myPlayer) {
				bool petrified = JadeCurseNPC.Petrified(target);
				JadeCurseNPC.Hit(target);
				JadeGlaiveResearch.AfterHit(Main.player[Projectile.owner], target, petrified);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			FellArc.Draw(Hub, Angle, Radius, Sweep, MathHelper.Clamp(Projectile.timeLeft / 6f, 0.2f, 1f));
			return false;
		}
	}

	/// <summary>Extra damage around an infused thrown glaive, with its own per-enemy hit timer on both legs of the throw.</summary>
	public sealed class JadeFellThrowAura : CogpunkProjectile
	{
		public const float DamageScale = 0.50f;
		public const int HitCooldown = 30;
		public const int Radius = 54;
		public const float SpinRate = 0.33f;
		public const float BladeSweep = 0.95f;
		public const int Blades = 3;

		private JadeGlaiveThrown parent;
		private bool Active => parent != null && parent.Projectile.active && parent.FellAuraActive;

		public override string Texture => "Cogpunk/Content/Bosses/Jadey/Weapons/JadeCursedGlaives";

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
				&& Collision.CanHitLine(center, 1, 1, targetHitbox.TopLeft(), targetHitbox.Width, targetHitbox.Height);
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) =>
			JadeGlaiveResearch.Modify(Main.player[Projectile.owner], target, thrown: false, ref modifiers);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) =>
			JadeGlaiveResearch.AfterHit(Main.player[Projectile.owner], target, JadeCurseNPC.Petrified(target));

		public override bool PreDraw(ref Color lightColor) {
			if (Active) {
				for (int blade = 0; blade < Blades; blade++) {
					float angle = Projectile.rotation + blade * MathHelper.TwoPi / Blades;
					FellArc.Draw(parent.Projectile.Center, angle - 0.24f, Radius - 8f, BladeSweep, 0.46f);
					FellArc.Draw(parent.Projectile.Center, angle, Radius - 4f, BladeSweep, 0.9f);
				}
			}
			return false;
		}
	}

	internal static class FellArc
	{
		public const int Segments = 12;
		public const float Thickness = 10f;

		internal static Vector2 PointAt(Vector2 center, float angle, float radius) =>
			center + new Vector2(MathF.Cos(angle), MathF.Sin(angle)) * radius;

		internal static void Draw(Vector2 center, float angle, float radius, float sweep, float opacity) {
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Vector2 from = PointAt(center, angle - sweep * 0.5f, radius) - Main.screenPosition;
			for (int segment = 1; segment <= Segments; segment++) {
				float progress = segment / (float)Segments;
				Vector2 to = PointAt(center, angle + sweep * (progress - 0.5f), radius) - Main.screenPosition;
				Vector2 span = to - from;
				float thickness = Math.Max(2f, Thickness * MathF.Sin(MathHelper.Pi * (progress - 0.5f / Segments)));
				float length = span.Length() + 1f;
				float rotation = span.ToRotation();
				Rectangle source = new(0, 0, 1, 1);
				Vector2 origin = new(0f, 0.5f);
				Main.EntitySpriteDraw(pixel, from, source, new Color(16, 76, 33) * opacity, rotation, origin,
					new Vector2(length, thickness), SpriteEffects.None);
				Main.EntitySpriteDraw(pixel, from, source, new Color(72, 204, 62) * opacity, rotation, origin,
					new Vector2(length, thickness * 0.62f), SpriteEffects.None);
				Main.EntitySpriteDraw(pixel, from, source, new Color(226, 252, 150) * opacity, rotation, origin,
					new Vector2(length, thickness * 0.24f), SpriteEffects.None);
				from = to;
			}
		}
	}
}
