using System;
using Cogpunk.Content.Foliage;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Client-side zero-allocation foliage sway solver (<c>docs/design/visual-techniques-study.md</c> §4):
	/// combines ambient wind / cavern air currents with spring-damper impulse rustling whenever players, NPCs,
	/// or projectiles pass through <see cref="CogpunkFoliageTile"/> plants.
	/// <para>D0: fixed power-of-two masked tile hash table (<see cref="CellCount"/> entries) so any world coordinate maps
	/// safely in O(1) without out-of-range indexing; static arrays cleared on unload. D1: compact active-cell list iterates
	/// only currently rustling tiles (typically 0–24 per frame), zero heap allocations.</para>
	/// </summary>
	public sealed class FoliageSwaySystem : ModSystem
	{
		private const int MaskX = 255;                  // 256 columns
		private const int MaskY = 127;                  // 128 rows
		private const int CellCount = 256 * 128;        // 32,768 wrapped screen-vicinity slots
		private const int MaxActive = 512;
		private const float Stiffness = 0.085f;
		private const float Damping = 0.88f;
		private const float MaxAngle = 2.35f;           // in lean-frame units (-2..+2)

		private static float[] angle;
		private static float[] velocity;
		private static bool[] active;
		private static int[] activeIndices;
		private static int activeCount;
		private static int foliageTileType = -1;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			angle = new float[CellCount];
			velocity = new float[CellCount];
			active = new bool[CellCount];
			activeIndices = new int[MaxActive];
			activeCount = 0;
		}

		public override void PostSetupContent() {
			if (!Main.dedServ) {
				foliageTileType = ModContent.TileType<CogpunkFoliageTile>();
			}
		}

		public override void Unload() {
			angle = null;
			velocity = null;
			active = null;
			activeIndices = null;
			activeCount = 0;
			foliageTileType = -1;
		}

		public override void ClearWorld() {
			if (angle == null) {
				return;
			}
			for (int k = 0; k < activeCount; k++) {
				int idx = activeIndices[k];
				angle[idx] = 0f;
				velocity[idx] = 0f;
				active[idx] = false;
			}
			activeCount = 0;
		}

		private static int IndexOf(int i, int j) => (i & MaskX) | ((j & MaskY) << 8);

		/// <summary>Injects an angular lean impulse into the plant at (<paramref name="i"/>, <paramref name="j"/>).</summary>
		public static void Rustle(int i, int j, float impulse, int dustType = -1) {
			if (Main.dedServ || angle == null) {
				return;
			}
			int idx = IndexOf(i, j);
			float prevVel = velocity[idx];
			velocity[idx] = MathHelper.Clamp(velocity[idx] + impulse, -1.65f, 1.65f);

			if (!active[idx] && activeCount < MaxActive) {
				active[idx] = true;
				activeIndices[activeCount++] = idx;
			}

			if (MathF.Abs(prevVel) < 0.18f && MathF.Abs(impulse) >= 0.45f) {
				Vector2 worldPos = new(i * 16 + 8, j * 16 + 8);
				SoundEngine.PlaySound(SoundID.Grass with { Volume = 0.24f, Pitch = Main.rand.NextFloat(0.1f, 0.35f), MaxInstances = 4 }, worldPos);
				if (dustType >= 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(new Vector2(i * 16 + 2, j * 16 + 4), 12, 10, dustType, out Dust d)) {
					d.velocity = new Vector2(impulse * 1.4f, Main.rand.NextFloat(-1.4f, -0.4f));
					d.scale = 0.75f;
					d.noGravity = true;
				}
			}
		}

		/// <summary>Returns the quantized lean frame in <c>0..4</c> (<c>2</c> = upright rest) combining ambient wind/draft
		/// and entity pass-through spring sway.</summary>
		public static int GetLeanFrame(int i, int j, int biomeStyle) {
			float time = Main.GlobalTimeWrappedHourly;
			float wind;
			if (biomeStyle <= 1) {
				// Surface / sky-island wind with rolling spatial gust ripples
				float w = MathHelper.Clamp(Main.windSpeedCurrent, -0.8f, 0.8f);
				float gust = MathF.Sin(time * 2.2f + i * 0.38f + j * 0.17f) * (0.35f + MathF.Abs(w) * 1.15f);
				wind = w * 1.85f + gust;
			}
			else {
				// Gentle subterranean cavern draft so underground fronds/scrub still breathe softly
				wind = MathF.Sin(time * 1.35f + i * 0.47f + j * 0.23f) * 0.58f;
			}

			float rustle = angle != null ? angle[IndexOf(i, j)] : 0f;
			int lean = (int)MathF.Round(MathHelper.Clamp(wind + rustle, -2f, 2f));
			return Math.Clamp(lean + 2, 0, 4);
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gamePaused || angle == null || foliageTileType < 0) {
				return;
			}

			// 1. Step spring-damper physics on active rustled cells only
			for (int k = activeCount - 1; k >= 0; k--) {
				int idx = activeIndices[k];
				float a = angle[idx];
				float v = (velocity[idx] - a * Stiffness) * Damping;
				a = MathHelper.Clamp(a + v, -MaxAngle, MaxAngle);
				if (MathF.Abs(a) < 0.02f && MathF.Abs(v) < 0.015f) {
					angle[idx] = 0f;
					velocity[idx] = 0f;
					active[idx] = false;
					activeIndices[k] = activeIndices[--activeCount];
				}
				else {
					angle[idx] = a;
					velocity[idx] = v;
				}
			}

			// 2. Rustle plants overlapped by moving players, NPCs, and projectiles near the local camera
			Rectangle screenWorld = new(
				(int)Main.screenPosition.X - 64,
				(int)Main.screenPosition.Y - 64,
				Main.screenWidth + 128,
				Main.screenHeight + 128);

			foreach (Player p in Main.ActivePlayers) {
				if (!p.dead && screenWorld.Intersects(p.Hitbox)) {
					CheckEntityRustle(p.Hitbox, p.velocity);
				}
			}

			for (int n = 0; n < Main.maxNPCs; n++) {
				NPC npc = Main.npc[n];
				if (npc.active && screenWorld.Intersects(npc.Hitbox)) {
					CheckEntityRustle(npc.Hitbox, npc.velocity);
				}
			}

			for (int p = 0; p < Main.maxProjectiles; p++) {
				Projectile proj = Main.projectile[p];
				if (proj.active && screenWorld.Intersects(proj.Hitbox)) {
					CheckEntityRustle(proj.Hitbox, proj.velocity);
				}
			}
		}

		private static void CheckEntityRustle(Rectangle box, Vector2 vel) {
			float speedSq = vel.LengthSquared();
			if (speedSq < 0.2f) {
				return;
			}
			int x0 = Math.Max(10, box.Left / 16);
			int x1 = Math.Min(Main.maxTilesX - 11, box.Right / 16);
			int y0 = Math.Max(10, box.Top / 16);
			int y1 = Math.Min(Main.maxTilesY - 11, box.Bottom / 16);
			if (x1 - x0 > 8 || y1 - y0 > 8) {
				return; // skip giant boss hitboxes larger than 8 tiles to keep loop tiny
			}
			float centerX = box.Center.X;
			for (int x = x0; x <= x1; x++) {
				for (int y = y0; y <= y1; y++) {
					Tile t = Main.tile[x, y];
					if (!t.HasTile || t.TileType != foliageTileType) {
						continue;
					}
					float push = MathF.Abs(vel.X) > 0.35f
						? MathHelper.Clamp(vel.X * 0.16f, -1.15f, 1.15f)
						: ((x * 16 + 8 < centerX ? -0.65f : 0.65f) * MathHelper.Clamp(MathF.Abs(vel.Y) * 0.12f, 0.2f, 0.9f));
					int biome = Math.Clamp(t.TileFrameY / 18, 0, 3);
					Rustle(x, y, push, CogpunkFoliageTile.DustForBiome(biome));
				}
			}
		}
	}
}
