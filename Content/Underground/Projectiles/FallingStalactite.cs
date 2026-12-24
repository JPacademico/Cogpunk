using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Underground.Projectiles
{
	/// <summary>
	/// A stalactite that broke off the ceiling (<see cref="StalactiteTrapSystem"/>): it falls (gravity from rest, so a quick player
	/// steps out of the way), hurts the players it meets and shatters on the first floor. It looks exactly like the tile it was:
	/// vanilla's own stalactite sheet, the frame it hung with (<c>ai[0]</c> the frameX, its material; <c>ai[1]</c> its height, 1 or 2
	/// tiles). Hostile: players only. Its hitbox is the tip (the lowest tile, 10 x 16 px), the piece above drawn over it.
	/// </summary>
	public class FallingStalactite : ModProjectile
	{
		public const float Gravity = 0.32f, MaxFall = 14f;
		public const int Life = 240;

		public override string Texture => "Terraria/Images/Tiles_" + TileID.Stalactite;

		private int Height => Projectile.ai[1] >= 2f ? 2 : 1;

		private int FrameX => Math.Clamp((int)Projectile.ai[0], 0, 18 * 40);

		/// <summary>Icicles (frameX 0-36, decompiled <c>PlaceUncheckedStalactite</c>: on snow and ice) shatter as ice.</summary>
		private bool Ice => FrameX < 54;

		public override void SetDefaults() {
			Projectile.width = 10;
			Projectile.height = 16;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = false;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			Projectile.velocity.X = 0f;
			Projectile.velocity.Y = Math.Min(MaxFall, Projectile.velocity.Y + Gravity);
			Projectile.rotation = 0f;
			if (!Main.dedServ && Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				SoundEngine.PlaySound((Ice ? SoundID.Item50 : SoundID.Dig) with { Pitch = -0.3f, Volume = 0.6f }, Projectile.Center);
			}
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			Projectile.Kill();
			return false;
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound((Ice ? SoundID.Item27 : SoundID.Tink) with { Volume = 0.8f }, Projectile.Center);
			int dust = Ice ? DustID.Ice : DustID.Stone;
			int n = CogpunkClientConfig.RollEffect() ? 8 : 3;
			for (int k = 0; k < n; k++) {
				Vector2 v = new(Main.rand.NextFloat(-2.2f, 2.2f), Main.rand.NextFloat(-3f, -0.5f));
				SafeSpawn.TryNewDust(Projectile.Bottom + new Vector2(Main.rand.NextFloat(-6f, 6f), -4f), 0, 0, dust, out _, v.X, v.Y);
			}
		}

		/// <summary>Vanilla's stalactite sheet (loaded on demand, as every tile sheet), the frames it hung with.</summary>
		public override bool PreDraw(ref Color lightColor) {
			Main.instance.LoadTiles(TileID.Stalactite);
			Texture2D tex = TextureAssets.Tile[TileID.Stalactite].Value;
			int h = Height;
			Vector2 top = new(Projectile.Center.X - 8f, Projectile.Center.Y - 8f - (h - 1) * 16f);
			for (int k = 0; k < h; k++) {
				int frameY = h == 2 ? (k == 0 ? 0 : 18) : 72;
				Vector2 at = top + new Vector2(0f, k * 16f);
				Color light = Lighting.GetColor((int)(at.X + 8f) / 16, (int)(at.Y + 8f) / 16);
				Main.EntitySpriteDraw(tex, at - Main.screenPosition, new Rectangle(FrameX, frameY, 16, 16), light, 0f, Vector2.Zero, 1f,
					SpriteEffects.None);
			}
			return false;
		}
	}
}
