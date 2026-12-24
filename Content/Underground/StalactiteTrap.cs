using Cogpunk.Content.Underground.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Underground
{
	/// <summary>
	/// Falling stalactites (0.62.0, user: "make so all stalactites and icicles have a small chance to drop from the ceiling when a
	/// player is passing dealing 60 damage if it hits like its a natural trap").
	/// <para>Every hanging piece of vanilla's stalactite tile (<see cref="TileID.Stalactite"/>, decompiled
	/// <c>WorldGen.PlaceUncheckedStalactite</c>: frameY 0 over 18 for the two-tall ones, 72 for the small; frameY 36, 54 and 90 are
	/// the stalagmites standing on floors, never touched) counts: icicles, stone, pearlstone, ebonstone, crimstone, the spider caves'
	/// webbed ones and the hives' honey drips. Every <see cref="ScanEvery"/> ticks the server (or a single player) looks straight
	/// up from each living player's head over <see cref="ScanColumns"/> columns, at most <see cref="ScanUp"/> rows, to the first
	/// thing in the way: if that is a hanging stalactite, it breaks off 1 time in <see cref="OneIn"/> (a player standing under one
	/// for 12 s on average; walking under one, a few percent) and falls (<see cref="FallingStalactite"/>), hurting players for
	/// <see cref="ExpertDamage"/> in Expert (half in Classic, 1.5x in Master: <see cref="ExpertStats.WorldHazard"/>).</para>
	/// <para>D0: tiles through <see cref="TileSafety"/>, every loop capped, one fall per player a scan. D2: the server breaks the tile
	/// (message 17, action 4: kill without an item) and spawns the hostile projectile, which vanilla syncs.</para>
	/// </summary>
	public sealed class StalactiteTrapSystem : ModSystem
	{
		public const int ScanEvery = 15;
		public const int ScanColumns = 3;               // the player's 2-tile width, rounded out to 3 columns round its centre
		public const int ScanUp = 18;
		public const int OneIn = 50;
		public const int ExpertDamage = 60;
		public const float Knockback = 3f;

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Main.GameUpdateCount % ScanEvery != 0) {
				return;
			}
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost) {
					continue;
				}
				int cx = (int)(player.Center.X / 16f);
				int head = (int)(player.Top.Y / 16f) - 1;
				for (int c = 0; c < ScanColumns; c++) {
					int x = cx - ScanColumns / 2 + c;
					if (TryFindHanging(x, head, out int top, out int height) && Main.rand.NextBool(OneIn)) {
						Drop(x, top, height);
						break;                                   // one fall per player a scan
					}
				}
			}
		}

		/// <summary>A hanging stalactite piece (frameY 0, 18 or 72).</summary>
		public static bool IsHanging(Tile t) => t.HasTile && t.TileType == TileID.Stalactite && (t.TileFrameY == 0 || t.TileFrameY == 18 || t.TileFrameY == 72);

		/// <summary>Up column <paramref name="x"/> from row <paramref name="from"/>: the first non-empty cell, when it is a hanging
		/// stalactite (its top row and height out); false at a block, another object or after <see cref="ScanUp"/> rows.</summary>
		private static bool TryFindHanging(int x, int from, out int top, out int height) {
			top = height = 0;
			for (int y = from; y > from - ScanUp; y--) {
				if (!TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin)) {
					return false;
				}
				if (!t.HasTile) {
					continue;
				}
				if (!IsHanging(t)) {
					return false;                                // a block, a platform or something else above the head
				}
				if (t.TileFrameY == 72) {
					top = y;
					height = 1;
					return true;
				}
				int y0 = t.TileFrameY == 18 ? y - 1 : y;        // the two-tall one: its top piece sits over the tip
				if (!TileSafety.TryGetTile(x, y0, out Tile upper, TileSafety.EditMargin) || !IsHanging(upper) || upper.TileFrameY != 0) {
					return false;
				}
				top = y0;
				height = 2;
				return true;
			}
			return false;
		}

		/// <summary>Server or singleplayer: the stalactite at (<paramref name="x"/>, <paramref name="top"/>) breaks off (its tiles go,
		/// no item; clients told) and falls.</summary>
		private static void Drop(int x, int top, int height) {
			if (!TileSafety.TryGetTile(x, top, out Tile t, TileSafety.EditMargin)) {
				return;
			}
			int frameX = t.TileFrameX;
			for (int k = height - 1; k >= 0; k--) {
				WorldGen.KillTile(x, top + k, fail: false, effectOnly: false, noItem: true);
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.TileManipulation, -1, -1, null, 4, x, top + k);
				}
			}
			Vector2 at = new(x * 16f + 8f, (top + height - 1) * 16f + 8f);          // the tip's centre: the hitbox
			SafeSpawn.TryNewProjectile(new EntitySource_TileBreak(x, top), at, Vector2.Zero, ModContent.ProjectileType<FallingStalactite>(),
				ExpertStats.WorldHazard(ExpertDamage), Knockback, out _, Main.myPlayer, frameX, height);
		}
	}
}
