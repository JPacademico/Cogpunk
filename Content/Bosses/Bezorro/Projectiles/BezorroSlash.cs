using System;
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

namespace Cogpunk.Content.Bosses.Bezorro.Projectiles
{
	/// <summary>
	/// Bezorro's slash wave: a crescent of white steel-light edged in his violet, flying straight. <c>ai[0]</c> = <see
	/// cref="Flurry"/> (the flurry's nine, user: "fires a flurry of slahes projectyles for 3 seconds (9 projectyles total, each
	/// targeting a different player if possible)") or <see cref="Counter"/> (the parry's "counter attack slash that sends a high
	/// damage slash projectile": two trailing echoes, a brighter glow). It hits along its front edge (a capsule across its
	/// flight, the sprite's crescent), breaks on walls, and is gone in <see cref="Lifetime"/> ticks. Boss cooldown slot (D3).
	/// </summary>
	public class BezorroSlash : CogpunkProjectile
	{
		public const float Flurry = 0f, Counter = 1f;
		public const int Lifetime = 120;
		public const int Frames = 3, FrameTicks = 3;
		public const int FrameWidth = 28, FrameHeight = 48;            // 40 x 72 until he was made smaller (0.71.0)
		public const float EdgeHalf = 20f, EdgeRadius = 7f, EdgeForward = 7f;

		private bool IsCounter => Projectile.ai[0] == Counter;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 4;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 22;
			Projectile.height = 22;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			Projectile.ignoreWater = true;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			Projectile.rotation = Projectile.velocity.ToRotation();
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.45f, 0.42f, 0.75f);
			if (Main.rand.NextBool(IsCounter ? 2 : 4) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(6f), 12, 12, Main.rand.NextBool() ? DustID.SilverFlame : DustID.PurpleTorch,
					out Dust d)) {
				d.noGravity = true;
				d.velocity = -Projectile.velocity * 0.15f + Main.rand.NextVector2Circular(0.6f, 0.6f);
				d.scale = 0.9f;
			}
		}

		/// <summary>The crescent's front edge: a capsule across the flight, <see cref="EdgeHalf"/> each side of the middle.</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 fwd = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			Vector2 side = new(-fwd.Y, fwd.X);
			Vector2 mid = Projectile.Center + fwd * EdgeForward;
			Vector2 a = mid - side * EdgeHalf, b = mid + side * EdgeHalf;
			for (int k = 0; k <= 6; k++) {
				Vector2 p = Vector2.Lerp(a, b, k / 6f);
				Vector2 c = Vector2.Clamp(p, targetHitbox.TopLeft(), targetHitbox.BottomRight());
				if (Vector2.DistanceSquared(p, c) <= EdgeRadius * EdgeRadius) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Like every hit of his, it ignores half the defense (<see cref="Bezorro.Pierce"/>).</summary>
		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			Bezorro.Pierce(ref modifiers);
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.4f, Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
				for (int i = 0; i < 8 && CogpunkClientConfig.RollEffect(); i++) {
					if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(8f), 16, 16, i % 2 == 0 ? DustID.SilverFlame : DustID.PurpleTorch,
						out Dust d)) {
						d.noGravity = true;
						d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					}
				}
			}
			return true;
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int frame = Math.Clamp(Projectile.frame, 0, Frames - 1);
			Rectangle src = new(0, frame * (FrameHeight + 2), FrameWidth, FrameHeight);
			if (src.Bottom > tex.Height) {
				return false;
			}
			Vector2 origin = new(FrameWidth * 0.5f, FrameHeight * 0.5f);
			Vector2 at = Projectile.Center - Main.screenPosition;
			if (IsCounter) {
				Vector2 back = Projectile.velocity.SafeNormalize(Vector2.UnitX);
				for (int k = 2; k >= 1; k--) {
					Main.EntitySpriteDraw(tex, at - back * 10f * k, src, new Color(124, 107, 224, 0) * (0.45f / k), Projectile.rotation, origin,
						1f, SpriteEffects.None);
				}
			}
			Main.EntitySpriteDraw(tex, at, src, Color.White, Projectile.rotation, origin, 1f, SpriteEffects.None);
			Main.EntitySpriteDraw(tex, at, src, new Color(198, 189, 255, 0) * (IsCounter ? 0.55f : 0.3f), Projectile.rotation, origin, 1f,
				SpriteEffects.None);
			return false;
		}
	}
}
