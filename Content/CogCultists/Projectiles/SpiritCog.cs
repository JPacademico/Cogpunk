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

namespace Cogpunk.Content.CogCultists.Projectiles
{
	/// <summary>
	/// The Cog Cultist Mage's spirit cog (0.50.0, user: "a mage that casts spirit cogs"): a small burning ghost of the ritual
	/// cog the cultists worship, in the hostile Ember ramp with a white-hot hub. Spun by its frames (8 across 90 degrees: the
	/// four spokes repeat), never rotated. A spirit: it passes through walls, so it turns towards its target (<c>ai[0]</c>,
	/// the player it was cast at) by at most <see cref="TurnRate"/> a tick for its first <see cref="HomingTicks"/>, then
	/// flies straight and fades; it stops hurting <see cref="Harmless"/> ticks before it is gone. Damage set by the Mage
	/// through <c>ExpertStats.HostileProjectile</c>.
	/// </summary>
	public class SpiritCog : CogpunkProjectile
	{
		public const int Frames = 8, Cell = 26, FrameTicks = 2;           // 8 frames across 90 degrees: a turn a second
		public const int Lifetime = 180, HomingTicks = 40, FadeIn = 6, FadeOut = 20, Harmless = 12;
		public const float TurnRate = 0.035f;
		public const int TrailLength = 5;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = TrailLength;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 18;                               // the ring and teeth's middle (the tips are light, not body)
			Projectile.height = 18;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		private int Age => Lifetime - Projectile.timeLeft;

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			int who = (int)Projectile.ai[0];
			if (Age < HomingTicks && who >= 0 && who < Main.maxPlayers) {
				Player target = Main.player[who];
				if (target.active && !target.dead) {
					float speed = Projectile.velocity.Length();
					float want = (target.Center - Projectile.Center).ToRotation();
					float now = Projectile.velocity.ToRotation();
					float turn = MathHelper.Clamp(MathHelper.WrapAngle(want - now), -TurnRate, TurnRate);
					Projectile.velocity = (now + turn).ToRotationVector2() * speed;
				}
			}
			if (Main.dedServ) {
				return;
			}
			float a = Alpha;
			Lighting.AddLight(Projectile.Center, 0.36f * a, 0.24f * a, 0.07f * a);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Torch, out Dust d)) {
				d.noGravity = true;
				d.velocity = -Projectile.velocity * 0.15f;
				d.scale = 0.8f;
			}
		}

		/// <summary>0..1: fading in at the start, out at the end.</summary>
		private float Alpha => MathHelper.Clamp(Math.Min(Age / (float)FadeIn, Projectile.timeLeft / (float)FadeOut), 0f, 1f);

		public override bool CanHitPlayer(Player target) => Projectile.timeLeft > Harmless && Age >= FadeIn / 2;

		/// <summary>A cultist's shot gives Tetanus (0.58.0, user: "all cultists should aply tetanus"), on the hit player's client.</summary>
		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			if (target.whoAmI == Main.myPlayer) {
				target.AddBuff(ModContent.BuffType<Bosses.TrashTr0m.Buffs.TetanusDebuff>(), Bosses.TrashTr0m.Buffs.TetanusContactNPC.TouchTicks);
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || timeLeft <= 0) {
				return;                                              // faded out on its own: nothing to burst
			}
			SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.4f, Volume = 0.4f, MaxInstances = 4 }, Projectile.Center);
			for (int i = 0; i < 8; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Torch, out Dust d)) {
					d.noGravity = true;
					d.velocity *= 1.6f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			float a = Alpha;
			Vector2 half = new(Projectile.width * 0.5f, Projectile.height * 0.5f);
			for (int k = TrailLength - 1; k >= 1; k--) {
				Vector2 old = Projectile.oldPos[k];
				if (old == Vector2.Zero) {
					continue;
				}
				DrawCog(Main.spriteBatch, old + half - Main.screenPosition, a * 0.35f * (TrailLength - k) / TrailLength, Projectile.frame);
			}
			DrawCog(Main.spriteBatch, Projectile.Center - Main.screenPosition, a, Projectile.frame);
			return false;
		}

		/// <summary>One spirit cog, full-bright, centred on <paramref name="screenCenter"/> (whole pixels), at
		/// <paramref name="alpha"/> (the Mage draws its gathering ones through this too).</summary>
		public static void DrawCog(SpriteBatch spriteBatch, Vector2 screenCenter, float alpha, int frame) {
			if (alpha <= 0.01f) {
				return;
			}
			Texture2D texture = TextureAssets.Projectile[ModContent.ProjectileType<SpiritCog>()].Value;
			Rectangle source = new(0, Math.Clamp(frame, 0, Frames - 1) * Cell, Cell, Cell);
			if (source.Bottom > texture.Height) {
				return;                                              // the fallback texture: draw nothing rather than garbage
			}
			Vector2 at = (screenCenter - new Vector2(Cell * 0.5f)).Floor();
			spriteBatch.Draw(texture, at, source, Color.White * alpha, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}
	}
}
