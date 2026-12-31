using Cogpunk.Content.Bosses.Bezorro;
using Cogpunk.Content.Bosses.CursedConductor;
using Cogpunk.Content.Junkyard;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The secret puzzle's five Fundamental Stones. Every stone is a style of <see cref="FundamentalStoneTile"/>
	/// with its own sigil and its own verse of a poem in the Ghedalari script (<see cref="GhedalariScript.Verses"/>).
	/// <para>The guardians' kills are world flags (saved by name, sent with the world data when the boss dies), so
	/// every client opens the same stones at once and for good.</para>
	/// <para>World generation only; every tile bounds-checked; a spot that isn't clear is refused, never forced (a
	/// solid block, a chest, any frame-important piece or the world's edge in the footprint), and only loose plants
	/// are cleared.</para>
	/// </summary>
	public static class FundamentalStones
	{
		public const int Count = 5;
		/// <summary>The stones, by their sigils' places in the sheet. The fleur's stood on the tar pit's floor until 0.78.0 (user: "Remove the stone on the botton of the
		/// tar pit, i will build another place for it on the future"); since 0.98.0 it feeds the Hellish Data Center, in its core. The cross's stands by the world's spawn point since 0.99.0 (<see cref="SpawnStoneSystem"/>).</summary>
		public const int Fleur = 0, Westworld = 1, Ruins = 2, Cross = 3;
		/// <summary>The fifth stone (the wave's sigil), in the Hidden Grotto under the right beach (0.28.0).</summary>
		public const int Grotto = 4;

		/// <summary>True once stone <paramref name="style"/>'s guardian (its area's boss) has been killed in this world: the
		/// Cursed Conductor for Westworld's, Bezorro for the ruins' (0.44.0, his touch wakes him), Duke Fishron for the
		/// Hidden Grotto's (0.28.0, user: "For this fundamental stone shield disable the player has to first defeat duke
		/// fishroom"), the Moon Lord for the cross's (0.99.0, user: "allways located on spawn and looses its shield when moonlord is defeated"). The fleur's gets its own with the data center's boss, which the
		/// user will give; until then it stays sealed.</summary>
		public static bool GuardianDefeated(int style) => style switch {
			Westworld => CursedConductorSystem.Downed,
			Ruins => BezorroSystem.Downed,
			Grotto => NPC.downedFishron,
			Cross => NPC.downedMoonlord,
			_ => false,
		};

		/// <summary>The stone wears its shield: it can't be read or woken yet.</summary>
		public static bool Sealed(int style) => !GuardianDefeated(style);

		/// <summary>World generation: stone <paramref name="style"/> with its left column at <paramref name="left"/>, standing on
		/// row <paramref name="floorY"/> (it fills the <see cref="FundamentalStoneTile.Height"/> rows above). Liquid and walls
		/// stay; loose cuttable plants in its way are cleared; anything else in its way refuses it (false).</summary>
		public static bool TryPlace(int style, int left, int floorY) {
			if (style < 0 || style >= Count) {
				return false;
			}
			int type = ModContent.TileType<FundamentalStoneTile>();
			int top = floorY - FundamentalStoneTile.Height;
			for (int x = left; x < left + FundamentalStoneTile.Width; x++) {
				for (int y = top; y < floorY; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile tile, TileSafety.EditMargin)) {
						return false;
					}
					if (tile.HasTile && !(Main.tileCut[tile.TileType] && !Main.tileFrameImportant[tile.TileType])) {
						return false;                              // a block or an object is there: not this spot
					}
				}
			}
			for (int dx = 0; dx < FundamentalStoneTile.Width; dx++) {
				for (int dy = 0; dy < FundamentalStoneTile.Height; dy++) {
					Tile tile = Main.tile[left + dx, top + dy];
					tile.ClearTile();
					tile.HasTile = true;
					tile.TileType = (ushort)type;
					tile.TileFrameX = (short)(style * FundamentalStoneTile.StyleWidth + dx * 18);
					tile.TileFrameY = (short)(dy * 18);
				}
			}
			return true;
		}

		/// <summary>Server or singleplayer, once a world is loaded: a world made before 0.78.0 still has the fleur's stone on its tar pit's floor. Its tiles go; the tar they
		/// stood in stays (<c>ClearTile</c> leaves liquid and walls). True when there was one.</summary>
		internal static bool RemoveFromTarPit() {
			Rectangle pool = JunkyardSystem.PoolArea;
			if (pool.Width <= 0 || pool.Height <= 0) {
				return false;
			}
			int type = ModContent.TileType<FundamentalStoneTile>(), gone = 0;
			for (int x = pool.Left - 4; x < pool.Right + 4; x++) {
				for (int y = pool.Top - 4; y < pool.Bottom + 4; y++) {
					if (TileSafety.TryGetTile(x, y, out Tile tile, TileSafety.EditMargin) && tile.HasTile && tile.TileType == type && tile.TileFrameX / FundamentalStoneTile.StyleWidth == Fleur) {
						tile.ClearTile();
						gone++;
					}
				}
			}
			return gone > 0;
		}
	}
}
