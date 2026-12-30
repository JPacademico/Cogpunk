using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// The omen of the glaives come true (0.92.0, <see cref="FellOmenPlayer"/>): one cut of fell fire over the enemy it was foretold for. Only the look, for everybody: the damage was a strike of its own on
	/// the owner's client. It stays on its enemy (<c>ai[0]</c>) while there is one, and lies one of four ways (<c>ai[1]</c>: flips, nothing is turned).
	/// </summary>
	public class FellOmenCut : CogpunkProjectile
	{
		public const int Frames = 6, FrameTicks = 3, Cell = 96, Stride = 98;

		private int Age => Frames * FrameTicks - Projectile.timeLeft;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Frames * FrameTicks;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		public override void AI() {
			int k = (int)Projectile.ai[0];
			if (k >= 0 && k < Main.maxNPCs && Main.npc[k].active && MathSafety.IsFinite(Main.npc[k].Center)) {
				Projectile.Center = Main.npc[k].Center;
			}
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				SoundEngine.PlaySound(SoundID.Item71 with { Pitch = 0.45f, Volume = 0.45f, MaxInstances = 4 }, Projectile.Center);
			}
			float fresh = Projectile.timeLeft / (float)(Frames * FrameTicks);
			Lighting.AddLight(Projectile.Center, 0.35f * fresh, 0.75f * fresh, 0.10f * fresh);
			if (Age == FrameTicks * 2) {
				Vector2 along = new Vector2(((int)Projectile.ai[1] & 1) == 0 ? 1f : -1f, ((int)Projectile.ai[1] & 2) == 0 ? -1f : 1f) * 24f;
				for (int n = -2; n <= 2 && CogpunkClientConfig.RollEffect(); n++) {
					if (SafeSpawn.TryNewDust(Projectile.Center + along * (n / 2f) - new Vector2(4f), 8, 8, DustID.CursedTorch, out Dust d)) {
						d.noGravity = true;
						d.velocity = along * (n * 0.03f) + Main.rand.NextVector2Circular(1.4f, 1.4f);
						d.scale = 1.2f;
					}
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int frame = System.Math.Clamp(Age / FrameTicks, 0, Frames - 1), way = (int)Projectile.ai[1];
			Rectangle source = new(0, frame * Stride, Cell, Cell);
			if (source.Bottom > tex.Height) {
				return false;
			}
			SpriteEffects flips = ((way & 1) == 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally) | ((way & 2) == 0 ? SpriteEffects.None : SpriteEffects.FlipVertically);
			Main.EntitySpriteDraw(tex, new Vector2((int)(Projectile.Center.X - Main.screenPosition.X), (int)(Projectile.Center.Y - Main.screenPosition.Y)), source, Color.White, 0f,
				source.Size() * 0.5f, 1f, flips);
			return false;
		}
	}
}
