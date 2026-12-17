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
	/// Soul fire erupts along the ground toward Horacio's target after a rage slam. Each pillar waits for <c>ai[1]</c> ticks,
	/// shows a glowing crack for <see cref="WarnTicks"/>, then deals damage for <see cref="BurnTicks"/>. It uses the boss cooldown slot.
	/// </summary>
	public class HoracioEruption : CogpunkProjectile
	{
		public const int Width = 32, Height = 112;
		public const int WarnTicks = 32, BurnTicks = 24, FadeTicks = 12;
		public const int Frames = 8, FrameW = 32, FrameH = 112;                // crack 2, burst 4, gutter 2

		private int Age => (int)Projectile.ai[2];

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
		}

		public override void SetDefaults() {
			Projectile.width = Width;
			Projectile.height = Height;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 300;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool ShouldUpdatePosition() => false;

		public override void AI() {
			Projectile.ai[2]++;
			int t = Age - (int)Projectile.ai[1];
			if (t > WarnTicks + BurnTicks + FadeTicks) {
				Projectile.Kill();
				return;
			}
			if (Main.dedServ || t < 0) {
				return;
			}
			if (t < WarnTicks) {
				if (t % 4 == 0 && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Projectile.Bottom - new Vector2(12f, 6f), 24, 4, DustID.CursedTorch, out Dust d, 0f, -1f)) {
					d.noGravity = true;
				}
			}
			else if (t == WarnTicks) {
				Terraria.Audio.SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.2f, Volume = 0.7f, MaxInstances = 3 }, Projectile.Bottom);
			}
			if (t >= WarnTicks && t < WarnTicks + BurnTicks) {
				Lighting.AddLight(Projectile.Center, 0.15f, 0.55f, 0.18f);
			}
		}

		public override bool CanHitPlayer(Player target) {
			int t = Age - (int)Projectile.ai[1];
			return t >= WarnTicks + 2 && t < WarnTicks + BurnTicks;
		}

		public override bool PreDraw(ref Color lightColor) {
			int t = Age - (int)Projectile.ai[1];
			if (t < 0) {
				return false;
			}
			int frame;
			if (t < WarnTicks) {
				frame = (t / 6) % 2;
			}
			else if (t < WarnTicks + BurnTicks) {
				frame = 2 + Math.Min(3, (t - WarnTicks) / 3 % 4);
			}
			else {
				frame = 6 + Math.Min(1, (t - WarnTicks - BurnTicks) / (FadeTicks / 2));
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, frame * (FrameH + 2), FrameW, FrameH);
			Vector2 bottom = Projectile.Bottom - Main.screenPosition;
			Vector2 position = new((int)(bottom.X - FrameW * 0.5f), (int)(bottom.Y - FrameH + 2f));
			Main.EntitySpriteDraw(texture, position, source, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}
}
