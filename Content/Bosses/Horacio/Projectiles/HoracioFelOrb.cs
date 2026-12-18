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

namespace Cogpunk.Content.Bosses.Horacio.Projectiles
{
	/// <summary>
	/// Horacio's fel orb (0.58.0, user: "he briefly charges and shoots a homming fell energy hadouken that increases in size while
	/// it travels then vanishes after 2.5 seconds (loses speed while travels)"): thrown from his palms at <see cref="Horacio.OrbSpeed"/>,
	/// it slows to <see cref="EndSpeed"/>, grows from <see cref="StartSize"/> to <see cref="EndSize"/> game px across (its hitbox
	/// a little inside the flames) and turns towards its target (<c>ai[0]</c>) by at most <see cref="TurnRate"/> a tick for its
	/// first <see cref="HomingTicks"/>; after <see cref="Lifetime"/> ticks (2.5 s) it bursts and is gone, harmless for its last
	/// <see cref="FadeTicks"/>. Energy: it passes through walls. Its art comes in <see cref="Sizes"/> pre-drawn sizes
	/// (never scaled at runtime) of <see cref="SwirlFrames"/> swirl frames each.
	/// </summary>
	public class HoracioFelOrb : CogpunkProjectile
	{
		public const int Lifetime = 150, HomingTicks = 110, FadeTicks = 14;
		public const float EndSpeed = 2.5f, TurnRate = 0.04f;
		public const float StartSize = 24f, EndSize = 92f, HitShare = 0.72f;
		public const int Sizes = 12, SwirlFrames = 4, Cell = 96, Stride = 98, FrameTicks = 4;

		/// <summary>Each pre-drawn size, game px across (the generator's ORB_SIZES, 2x).</summary>
		private static readonly int[] SizePx = { 24, 28, 32, 36, 42, 48, 54, 60, 68, 76, 84, 92 };

		public override void SetDefaults() {
			Projectile.width = (int)(StartSize * HitShare);
			Projectile.height = (int)(StartSize * HitShare);
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		private int Age => Lifetime - Projectile.timeLeft;

		private float Progress => MathHelper.Clamp(Age / (float)Lifetime, 0f, 1f);

		/// <summary>Game px across now: eased out, so it swells fast at first and settles.</summary>
		private float Diameter {
			get {
				float u = Progress;
				return MathHelper.Lerp(StartSize, EndSize, 1f - (1f - u) * (1f - u));
			}
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			float u = Progress;
			float speed = MathHelper.Lerp(Horacio.OrbSpeed, EndSpeed, MathF.Sqrt(u));
			float now = Projectile.velocity.LengthSquared() > 0.01f ? Projectile.velocity.ToRotation() : 0f;
			int who = (int)Projectile.ai[0];
			if (Age < HomingTicks && who >= 0 && who < Main.maxPlayers) {
				Player target = Main.player[who];
				if (target.active && !target.dead) {
					float want = (target.Center - Projectile.Center).ToRotation();
					now += MathHelper.Clamp(MathHelper.WrapAngle(want - now), -TurnRate, TurnRate);
				}
			}
			Projectile.velocity = now.ToRotationVector2() * speed;
			int hit = Math.Max(8, (int)(Diameter * HitShare));
			if (Math.Abs(hit - Projectile.width) >= 2) {
				Projectile.Resize(hit, hit);                                 // grows round its centre
			}
			if (Main.dedServ) {
				return;
			}
			float a = Alpha;
			float d = Diameter / EndSize;
			Lighting.AddLight(Projectile.Center, 0.15f * a * (0.5f + d), 0.55f * a * (0.5f + d), 0.15f * a * (0.5f + d));
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust dust)) {
				dust.noGravity = true;
				dust.velocity = -Projectile.velocity * 0.2f + Main.rand.NextVector2Circular(1f, 1f);
				dust.scale = 1f + d * 0.6f;
			}
		}

		/// <summary>0..1: full, then fading out over its last ticks.</summary>
		private float Alpha => MathHelper.Clamp(Projectile.timeLeft / (float)FadeTicks, 0f, 1f);

		public override bool CanHitPlayer(Player target) => Projectile.timeLeft > FadeTicks;

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.3f, Volume = 0.8f, MaxInstances = 3 }, Projectile.Center);
			int count = 10 + (int)(Diameter / 6f);
			for (int i = 0; i < count && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(4f, 4f);
					d.scale = 1.3f;
				}
			}
		}

		/// <summary>The largest pre-drawn size not bigger than <paramref name="diameter"/>.</summary>
		public static int SizeIndex(float diameter) {
			int index = 0;
			for (int i = 0; i < SizePx.Length; i++) {
				if (SizePx[i] <= diameter + 0.5f) {
					index = i;
				}
			}
			return index;
		}

		public override bool PreDraw(ref Color lightColor) {
			int size = SizeIndex(Diameter);
			int frame = Age / FrameTicks % SwirlFrames;
			float a = Alpha;
			DrawOrb(Main.spriteBatch, Projectile.Center - Main.screenPosition, size, frame, a);
			return false;
		}

		/// <summary>One orb, full-bright, centred on <paramref name="screenCenter"/> (whole pixels), with a halo of the next size
		/// added behind it (light, not paint). Horacio draws the one gathering in his palms through this too.</summary>
		public static void DrawOrb(SpriteBatch sb, Vector2 screenCenter, int size, int frame, float alpha) {
			if (alpha <= 0.01f) {
				return;
			}
			Texture2D texture = TextureAssets.Projectile[ModContent.ProjectileType<HoracioFelOrb>()].Value;
			size = Math.Clamp(size, 0, Sizes - 1);
			frame = Math.Clamp(frame, 0, SwirlFrames - 1);
			Rectangle source = new(frame * Stride, size * Stride, Cell, Cell);
			if (source.Right > texture.Width || source.Bottom > texture.Height) {
				return;                                                  // the fallback texture: draw nothing rather than garbage
			}
			Vector2 at = (screenCenter - new Vector2(Cell * 0.5f)).Floor();
			int halo = Math.Min(Sizes - 1, size + 2);
			if (halo != size) {
				Rectangle hs = new(((frame + 2) % SwirlFrames) * Stride, halo * Stride, Cell, Cell);
				sb.Draw(texture, at, hs, new Color(80, 255, 100, 0) * (0.28f * alpha), 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			}
			sb.Draw(texture, at, source, Color.White * alpha, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}
	}
}
