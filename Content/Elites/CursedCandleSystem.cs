using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ObjectData;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Elites
{
	/// <summary>
	/// The Dungeon's Cursed Candles: a new world sets <see cref="Wanted"/> after vanilla's last pass; a world made before 0.63.0 gets
	/// them once on load (the server or a single player, before anyone joins), a world flag remembering the try. Spots: random cells
	/// round the Dungeon's entrance (<c>Main.dungeonX/Y</c>) with a Dungeon wall behind, dropped to the floor under them (at most
	/// <see cref="Drop"/> tiles), the candle's own placement rules (a floor, a platform or a table under it, vanilla's
	/// <c>WorldGen.PlaceTile</c>), no liquid, and at least <see cref="Apart"/> tiles from another candle; <see cref="Samples"/> tries.
	/// <para>0.63.1: the candle's first anchor (vanilla's on-table style) took tables and platforms only, so a 0.63.0 Dungeon could
	/// end up with fewer than two; such a world is counted once on load and topped up to <see cref="Wanted"/> (a second flag), never
	/// again after (a candle a player takes stays taken).</para>
	/// </summary>
	public sealed class CursedCandleSystem : ModSystem
	{
		public const int Wanted = 3, AtLeast = 2, Apart = 30, Samples = 6000, SearchHalfWidth = 220, SearchDepth = 320, Drop = 12;
		private static int placedFlag = -1, checkedFlag = -1;
		private static int nearby;

		/// <summary>Cursed Candles the last wide tile scan found round the local player (kept until the next scan, as vanilla keeps
		/// its Water Candle count).</summary>
		public static int NearbyCandles => nearby;

		internal static void NoteNearby() => nearby++;

		public override void ResetNearbyTileEffects() => nearby = 0;

		public override void Load() {
			placedFlag = WorldFlagSystem.Register("CursedCandlesPlaced");
			checkedFlag = WorldFlagSystem.Register("CursedCandlesChecked");
		}

		public override void Unload() {
			placedFlag = checkedFlag = -1;
			nearby = 0;
		}

		public override void ClearWorld() => nearby = 0;

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new CursedCandlePass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			if (placedFlag >= 0) {
				WorldFlagSystem.Flag(placedFlag) = true;
			}
			if (checkedFlag >= 0) {
				WorldFlagSystem.Flag(checkedFlag) = true;
			}
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient || placedFlag < 0 || checkedFlag < 0) {
				return;
			}
			bool placed = WorldFlagSystem.Get(placedFlag), counted = WorldFlagSystem.Get(checkedFlag);
			if (placed && counted) {
				return;
			}
			WorldFlagSystem.Flag(placedFlag) = true;
			WorldFlagSystem.Flag(checkedFlag) = true;
			try {
				List<Point> standing = new();
				if (placed) {
					FindStanding(standing);                          // a 0.63.0 world: what its first try left
					if (standing.Count >= AtLeast) {
						return;
					}
				}
				int n = PlaceInDungeon(new UnifiedRandom(Main.worldID ^ 0x43414E44), standing);
				SafeLog.Info("CursedCandle.Retrofit", $"Cursed Candles: an older world's Dungeon got {n} (it had {standing.Count - n}).");
			}
			catch (System.Exception e) {
				SafeLog.Warn("CursedCandle.RetrofitFailed", "Cursed Candles: the older world's placing failed ({0}).", e.Message);
			}
		}

		private static bool SearchBox(out int x0, out int x1, out int y0, out int y1) {
			x0 = System.Math.Max(TileSafety.EditMargin + 1, Main.dungeonX - SearchHalfWidth);
			x1 = System.Math.Min(Main.maxTilesX - TileSafety.EditMargin - 2, Main.dungeonX + SearchHalfWidth);
			y0 = System.Math.Max(TileSafety.EditMargin + 1, Main.dungeonY - 10);
			y1 = System.Math.Min(Main.maxTilesY - 220, Main.dungeonY + SearchDepth);
			return Main.dungeonX > 0 && x1 > x0 && y1 > y0;
		}

		/// <summary>The candles already in the search box (one pass over it, once a world).</summary>
		private static void FindStanding(List<Point> into) {
			if (!SearchBox(out int x0, out int x1, out int y0, out int y1)) {
				return;
			}
			int type = ModContent.TileType<CursedCandleTile>();
			for (int x = x0; x < x1; x++) {
				for (int y = y0; y < y1; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile && t.TileType == type) {
						into.Add(new Point(x, y));
					}
				}
			}
		}

		/// <summary>Candles in the Dungeon until <see cref="Wanted"/> stand, counting <paramref name="standing"/> (see the class notes);
		/// returns how many it placed.</summary>
		internal static int PlaceInDungeon(UnifiedRandom rand, List<Point> standing = null) {
			int type = ModContent.TileType<CursedCandleTile>();
			if (!SearchBox(out int x0, out int x1, out int y0, out int y1)) {
				return 0;
			}
			List<Point> placed = standing ?? new List<Point>();
			int before = placed.Count;
			for (int k = 0; k < Samples && placed.Count < Wanted; k++) {
				int x = rand.Next(x0, x1), y = rand.Next(y0, y1);
				if (!DungeonAir(x, y)) {
					continue;
				}
				for (int d = 0; d < Drop && DungeonAir(x, y + 1); d++) {
					y++;                                             // down to the floor under the sample
				}
				bool apart = true;
				foreach (Point q in placed) {
					if (System.Math.Abs(q.X - x) < Apart && System.Math.Abs(q.Y - y) < Apart) {
						apart = false;
						break;
					}
				}
				if (!apart || !WorldGen.PlaceTile(x, y, type, mute: true)) {
					continue;
				}
				if (TileSafety.TryGetTile(x, y, out Tile placedTile) && placedTile.HasTile && placedTile.TileType == type) {
					placed.Add(new Point(x, y));
				}
			}
			if (placed.Count < AtLeast) {
				SafeLog.Warn("CursedCandle.Few", "Cursed Candles: only {0} found a place in the Dungeon.", placed.Count);
			}
			return placed.Count - before;
		}

		/// <summary>An empty, dry cell with a Dungeon wall behind it.</summary>
		private static bool DungeonAir(int x, int y) => TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) && !t.HasTile
			&& t.LiquidAmount == 0 && t.WallType < Main.wallDungeon.Length && Main.wallDungeon[t.WallType];
	}

	/// <summary>The Cursed Candles' world-generation pass: after vanilla's last pass, so the Dungeon is furnished already.</summary>
	internal sealed class CursedCandlePass : SafeGenPass
	{
		public CursedCandlePass() : base("Cogpunk: Cursed Candles", 0.5) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.CursedCandles");
			CursedCandleSystem.PlaceInDungeon(WorldGen.genRand);
		}
	}
}
