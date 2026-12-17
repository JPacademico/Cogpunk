using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;

namespace Cogpunk.Content.Bosses.Horacio.Projectiles
{
	/// <summary>
	/// The soul breath's fire: a ball of green soul flame from the grille in Horacio's belly. It turns gently towards its player
	/// (<c>ai[0]</c>, checked) for its first <see cref="HomingTicks"/> ticks (a turn of at most <see cref="MaxTurn"/> a tick: a
	/// sidestep beats it), then flies straight; walls put it out. Its own trail is its earlier positions drawn fading (fades in
	/// code, D4 rule 9). Boss cooldown slot.
	/// </summary>
	public class HoracioSoulFire : CogpunkProjectile
	{
		public const int Lifetime = 180, HomingTicks = 45;
		public const float MaxTurn = 0.022f;
		public const int Frames = 4, FrameTicks = 4;
		public const int FrameW = 32, FrameH = 32;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 4;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 18;
			Projectile.height = 18;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			int age = Lifetime - Projectile.timeLeft;
			int who = (int)Projectile.ai[0];
			if (age < HomingTicks && who >= 0 && who < Main.maxPlayers) {
				Player p = Main.player[who];
				if (p.active && !p.dead) {
					float speed = Projectile.velocity.Length();
					float have = Projectile.velocity.ToRotation();
					float want = (p.Center - Projectile.Center).ToRotation();
					float turn = MathHelper.WrapAngle(want - have);
					Projectile.velocity = (have + MathHelper.Clamp(turn, -MaxTurn, MaxTurn)).ToRotationVector2() * speed;
				}
			}
			Projectile.rotation = Projectile.velocity.ToRotation();
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.12f, 0.45f, 0.14f);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, DustID.CursedTorch, out Dust d)) {
				d.noGravity = true;
				d.velocity = -Projectile.velocity * 0.2f;
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 8 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(6f), 12, 12, DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(2.5f, 2.5f);
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * (FrameH + 2), FrameW, FrameH);
			Vector2 origin = new(FrameW * 0.5f + 6f, FrameH * 0.5f);     // the ball's middle (the art's flame trails left)
			for (int k = Projectile.oldPos.Length - 1; k >= 1; k--) {
				if (Projectile.oldPos[k] == Vector2.Zero) {
					continue;
				}
				float fade = 0.35f * (1f - k / (float)Projectile.oldPos.Length);
				Vector2 at = Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition;
				Main.EntitySpriteDraw(texture, at, source, Color.White * fade, Projectile.rotation, origin, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(texture, Projectile.Center - Main.screenPosition, source, Color.White, Projectile.rotation, origin, 1f,
				SpriteEffects.None);
			return false;
		}
	}
}
