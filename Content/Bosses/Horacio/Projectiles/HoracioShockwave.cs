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
	/// The landing's high shockwave (0.58.0, user: "every time he lands from a jump he sends a high shockwave both directions"): a
	/// tall crest of green soul fire and broken stone that runs along the ground away from his feet. Its hitbox is the crest's tall
	/// front (<see cref="Width"/> x <see cref="Height"/>, a little inside the flames; the low tail behind it is only light), so it
	/// takes wings, a double jump or a high jump to clear (T5: D3 assumes wings), and it is telegraphed by the leap itself and
	/// the mark where he lands. It follows the terrain like Trash-Tr0m's (every tick the surface under its leading edge: up a step of at most
	/// <see cref="MaxStepUp"/> tiles or down a drop of at most <see cref="MaxDrop"/>; a taller wall or a deeper pit breaks it),
	/// deterministic on synced tiles, at most MaxStepUp + MaxDrop + 2 bounds-checked reads a tick. Boss cooldown slot (D3).
	/// </summary>
	public class HoracioShockwave : CogpunkProjectile
	{
		public const int Width = 26, Height = 100;
		public const float RangePx = 1600f;
		public const int Lifetime = (int)(RangePx / Horacio.ShockwaveSpeed) + 1;
		public const int MaxStepUp = 3, MaxDrop = 8;
		public const int Frames = 4, FrameTicks = 4;
		public const int FrameW = 48, FrameH = 112, FrontInset = 4;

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
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			int dir = Projectile.velocity.X >= 0f ? 1 : -1;
			Projectile.direction = Projectile.spriteDirection = dir;
			float front = Projectile.Center.X + dir * Projectile.width * 0.5f;
			if (!FindSurface(front, Projectile.Bottom.Y, out float ground)) {
				Projectile.Kill();
				return;
			}
			Projectile.velocity.Y = ground - Projectile.Bottom.Y;
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.1f, 0.4f, 0.12f);
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				SafeSpawn.TryTileDust((int)(Projectile.Center.X / 16f) - dir, (int)(ground / 16f));
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, 10, DustID.CursedTorch, out Dust d, 0f, -2f)) {
					d.noGravity = true;
				}
			}
		}

		/// <summary>Top of the nearest solid surface at <paramref name="worldX"/>: up the solid column from the row the wave stands on
		/// (at most <see cref="MaxStepUp"/> tiles), or down to the first solid tile (at most <see cref="MaxDrop"/>).</summary>
		public static bool FindSurface(float worldX, float bottom, out float ground) {
			int x = (int)(worldX / 16f);
			int row = (int)((bottom - 1f) / 16f) + 1;
			if (Solid(x, row)) {
				for (int y = row; y >= row - MaxStepUp; y--) {
					if (!Solid(x, y - 1)) {
						ground = y * 16f;
						return true;
					}
				}
				ground = bottom;
				return false;
			}
			for (int y = row + 1; y <= row + MaxDrop; y++) {
				if (Solid(x, y)) {
					ground = y * 16f;
					return true;
				}
			}
			ground = bottom;
			return false;
		}

		private static bool Solid(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile tile, 1) && tile.HasTile && !tile.IsActuated
				&& (Main.tileSolid[tile.TileType] || Main.tileSolidTop[tile.TileType]);
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 10 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, i % 2 == 0 ? DustID.CursedTorch : DustID.Smoke,
					out Dust d, 0f, -2f)) {
					d.velocity *= 1.4f;
					d.noGravity = i % 2 == 0;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * (FrameH + 2), FrameW, FrameH);
			Vector2 bottom = Projectile.Bottom - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY + 2f);
			// the art runs left with its tall front at its left edge: that front rides the hitbox's leading edge, the tail trails
			float left = Projectile.spriteDirection == 1 ? bottom.X + Width * 0.5f + FrontInset - FrameW : bottom.X - Width * 0.5f - FrontInset;
			Vector2 position = new((int)left & ~1, (int)(bottom.Y - FrameH));
			SpriteEffects fx = Projectile.spriteDirection == 1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Main.EntitySpriteDraw(texture, position, source, Color.White * Projectile.Opacity, 0f, Vector2.Zero, 1f, fx);
			return false;
		}
	}
}
