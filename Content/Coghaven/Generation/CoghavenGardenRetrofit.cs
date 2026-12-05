using Cogpunk.Content.Coghaven.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using B = Cogpunk.Content.Coghaven.Generation.CoghavenBlueprints;

namespace Cogpunk.Content.Coghaven.Generation
{
	/// <summary>
	/// Coghaven's 0.18.0 fixes for a world built before them (user: "improve coghaven generation as it has some problems like some
	/// bumps on the ground that generates and is visualy disruptive ... the small pond water should look like jungle waters and
	/// spawn with some details (lily pads, water plants)"), once, on the server's (or a single player's) first world tick; a world
	/// flag keeps it to once, and a new world, built with them, sets it as it is generated. Only what still matches the old
	/// blueprint exactly is touched, nothing else:
	/// <list type="bullet">
	/// <item>the gate's four plinths (a sloped flagstone mound, <c>( f )</c>, under each pillar, on the row over the terrace) are
	/// taken off when all four are still there;</item>
	/// <item>the koi pond's floor, still flagstone under water in every column, becomes jungle grass with water plants and lily
	/// pads (<see cref="CoghavenPond"/>).</item>
	/// </list>
	/// The pagoda's top is left as it is: centring it means rebuilding the tower one column wider, which would cut into what
	/// players built there; new worlds get the symmetric one. The edits are framed and sent to the clients (<c>SendTileSquare</c>).
	/// </summary>
	public sealed class CoghavenGardenRetrofit : ModSystem
	{
		private static readonly int[] PillarX = { 2, 8, 16, 22 };          // the gate's pillars (gate columns; the blueprint's)
		private static int flag = -1;

		public override void Load() {
			flag = WorldFlagSystem.Register("CoghavenGarden018");
		}

		public override void PostWorldGen() {
			WorldFlagSystem.Flag(flag) = true;                              // a new world is built with the fixes
		}

		public override void PostUpdateWorld() {
			if (flag < 0 || WorldFlagSystem.Get(flag)) {
				return;
			}
			WorldFlagSystem.Flag(flag) = true;                              // once, whether anything matches or not
			if (!CoghavenSystem.Exists) {
				return;
			}
			ushort stone = (ushort)ModContent.TileType<PalaceFlagstoneTile>();
			int left = CoghavenSystem.Area.Left, gate = left + B.GateX;
			int surface = FindSurface(gate, stone);
			if (surface < 0) {
				SafeLog.Info("Coghaven.Garden018", "Coghaven: its gate's plinths weren't found; the garden is left as it is.");
				return;
			}
			int flattened = 0;
			for (int k = 0; k < PillarX.Length; k++) {
				int x = gate + PillarX[k];
				for (int dx = -1; dx <= 1; dx++) {
					if (TileSafety.TryGetTile(x + dx, surface - 1, out Tile tile, TileSafety.EditMargin)) {
						tile.ClearTile();
						flattened++;
					}
				}
			}
			WorldGen.RangeFrame(gate - 1, surface - 2, gate + B.Gate[0].Length + 1, surface + 1);
			bool pond = PondMatches(left, surface, stone);
			if (pond) {
				int x0 = left + B.PondLeft, x1 = left + B.PondRight, floorY = surface + CoghavenPass.PondDepth;
				CoghavenPond.Decorate(x0, x1, surface, floorY, WorldGen.genRand);
				WorldGen.RangeFrame(x0 - 1, surface - 1, x1 + 1, floorY + 1);
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, gate, surface - 2, B.Gate[0].Length + 1, 4);
				if (pond) {
					NetMessage.SendTileSquare(-1, left + B.PondLeft - 1, surface - 1, B.PondRight - B.PondLeft + 3, CoghavenPass.PondDepth + 3);
				}
			}
			SafeLog.Info("Coghaven.Garden018", $"Coghaven: took {flattened} plinth cells off its gate{(pond ? " and gave its pond a jungle floor" : "")}.");
		}

		/// <summary>The terrace row under the gate, found from its plinths: every pillar's <c>( f )</c> on one row, the terrace
		/// under each (the old blueprint exactly); -1 when they don't all match.</summary>
		private static int FindSurface(int gate, ushort stone) {
			int top = CoghavenSystem.Area.Top, bottom = CoghavenSystem.Area.Bottom;
			for (int y = bottom; y >= top; y--) {
				bool all = true;
				for (int k = 0; k < PillarX.Length && all; k++) {
					int x = gate + PillarX[k];
					all = Is(x - 1, y, stone, SlopeType.SlopeDownRight) && Is(x, y, stone, SlopeType.Solid)
						&& Is(x + 1, y, stone, SlopeType.SlopeDownLeft) && Is(x, y + 1, stone, SlopeType.Solid);
				}
				if (all) {
					return y + 1;
				}
			}
			return -1;
		}

		/// <summary>The pond as the old blueprint left it: every floor cell flagstone with water over it.</summary>
		private static bool PondMatches(int left, int surface, ushort stone) {
			int floorY = surface + CoghavenPass.PondDepth;
			for (int i = B.PondLeft; i <= B.PondRight; i++) {
				if (!Is(left + i, floorY, stone, SlopeType.Solid) || !TileSafety.TryGetTile(left + i, floorY - 1, out Tile over, TileSafety.EditMargin)
					|| over.LiquidAmount == 0 || over.LiquidType != LiquidID.Water) {
					return false;
				}
			}
			return true;
		}

		private static bool Is(int x, int y, ushort type, SlopeType slope) {
			return TileSafety.TryGetTile(x, y, out Tile tile, TileSafety.EditMargin) && tile.HasTile && tile.TileType == type && tile.Slope == slope
				&& !tile.IsHalfBlock;
		}
	}
}
