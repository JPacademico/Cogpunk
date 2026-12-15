using System;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife.Construction
{
	/// <summary>The two compacted structures (0.22.0).</summary>
	public enum StructureKind : byte { House, Bridge }

	/// <summary>What a cell of a structure becomes.</summary>
	public enum CellRole : byte { Block, Door, Wall, Table, Chair, Torch, Platform }

	/// <summary>
	/// Compacted structures (0.22.0, user: "add two new construction itens: 1 - compacted house, when used it creates a
	/// small town npc house (basic, wood walls, door, torches, and furniture). 2 - compacted bridge, when used creates a 50
	/// wooden platform bridge ... it should be only usable if theres no terrain blocking, it should not destroi terrain to
	/// fit"): where each cell of a structure goes, whether the world lets it go there, and the building itself.
	/// <para><b>The house</b> (<see cref="HouseRows"/>) is the smallest valid vanilla room: 10 x 6 tiles with its wooden
	/// frame (decompiled 1.4.4 <c>WorldGen.StartRoomCheck</c>: the flood fill is 8-way and counts the frame, at least 60
	/// tiles), wood walls behind every open cell (<c>CheckRoom</c>: a house wall or a solid tile within two tiles in each
	/// direction), a closed door, a table, a chair and two torches (<c>RoomNeeds</c>), its floor whole under the open
	/// columns for a home spot (<c>ScoreRoom</c>). Its door faces the player. <c>tools/sim/construction_sim.py</c> replays
	/// those checks on it. <b>The bridge</b> is 50 wood platforms in a row from the cursor the way the player faces.</para>
	/// <para><b>Nothing is destroyed to fit</b>: every cell must be empty, or hold only what vanilla's own block placement
	/// clears (decompiled <c>Player.PlaceThing_Tiles</c>: <c>Main.tileCut</c> but the Rolling Cactus,
	/// <c>TileID.Sets.BreakableWhenPlacing</c>, dripping liquid and sand: grass, vines, flowers, pots, small piles), which
	/// is broken as vanilla breaks it; no block, wall-mounted object or furniture is ever removed. The house also needs no
	/// liquid and, where its wood walls go, no wall but a house wall (kept as it is): a natural cave wall is terrain too.
	/// Solid cells (the frame, the door, the platforms) need no player or NPC in them (<c>Collision.EmptyTile</c>, as
	/// vanilla's placement). Nothing within <see cref="EdgeMargin"/> tiles of the world's edge (vanilla's room check
	/// refuses 10).</para>
	/// <para>Everything here reads and writes only through <see cref="TileSafety"/> and fixed-size loops (at most 60
	/// cells); the plan lives in static buffers (no allocation).</para>
	/// </summary>
	public static class ConstructionPlan
	{
		public const int HouseWidth = 10, HouseHeight = 6;
		public const int BridgeLength = 50;
		public const int EdgeMargin = 12;
		/// <summary>The anchor (the house's floor middle, the bridge's first plank) within this many tiles of the player.</summary>
		public const int ReachX = 24, ReachY = 16;
		/// <summary>How far a house drops onto the ground under the cursor.</summary>
		public const int DropTiles = 4;
		public const int MaxCells = 64;

		/// <summary>The house with its door on the left (mirrored for a door on the right): # block, D door, W wall,
		/// T table, C chair (faces the table), L torch; T, C and L have a wall behind them too.</summary>
		public static readonly string[] HouseRows = {
			"##########",
			"#WWWWWWWW#",
			"DWLWWWWLW#",
			"DWWCTTTWW#",
			"DWWCTTTWW#",
			"##########",
		};

		/// <summary>The plan's cells (world tiles) and roles, valid until the next <see cref="Build"/>.</summary>
		public static readonly int[] CellX = new int[MaxCells], CellY = new int[MaxCells];
		public static readonly CellRole[] Roles = new CellRole[MaxCells];
		public static readonly bool[] Blocked = new bool[MaxCells];
		public static int Count;
		public static int BlockedCount;
		public static bool DoorRight;
		public static StructureKind Kind;
		public static int AnchorX, AnchorY, Direction;

		// --- the plan ------------------------------------------------------------------------------------------

		/// <summary>Lays out <paramref name="kind"/> at the anchor (tiles) facing <paramref name="direction"/> (the bridge's
		/// way, or the side of the house's door: -1 left, 1 right) and marks every blocked cell.</summary>
		public static void Lay(StructureKind kind, int anchorX, int anchorY, int direction) {
			Kind = kind;
			AnchorX = anchorX;
			AnchorY = anchorY;
			Direction = direction < 0 ? -1 : 1;
			Count = 0;
			if (kind == StructureKind.House) {
				DoorRight = Direction > 0;
				int left = anchorX - HouseWidth / 2, top = anchorY - (HouseHeight - 1);
				for (int r = 0; r < HouseHeight; r++) {
					string row = HouseRows[r];
					for (int c = 0; c < HouseWidth; c++) {
						char ch = row[DoorRight ? HouseWidth - 1 - c : c];
						CellX[Count] = left + c;
						CellY[Count] = top + r;
						Roles[Count] = ch switch {
							'#' => CellRole.Block,
							'D' => CellRole.Door,
							'T' => CellRole.Table,
							'C' => CellRole.Chair,
							'L' => CellRole.Torch,
							_ => CellRole.Wall,
						};
						Count++;
					}
				}
			}
			else {
				for (int k = 0; k < BridgeLength; k++) {
					CellX[Count] = anchorX + k * Direction;
					CellY[Count] = anchorY;
					Roles[Count] = CellRole.Platform;
					Count++;
				}
			}
			Check();
		}

		/// <summary>The house's anchor for a cursor tile: the floor's middle at the cursor, dropped onto ground up to
		/// <see cref="DropTiles"/> below it (so pointing a little above the ground builds on it).</summary>
		public static void HouseAnchor(int cursorX, int cursorY, out int anchorX, out int anchorY) {
			anchorX = cursorX;
			anchorY = cursorY;
			for (int row = cursorY; row <= cursorY + DropTiles; row++) {
				if (Solid(anchorX, row)) {
					return;                                    // into the ground on the way down: it stays at the cursor (and shows red)
				}
				if (Solid(anchorX, row + 1)) {
					anchorY = row;                             // the floor rests on the ground
					return;
				}
			}
		}

		private static bool Solid(int x, int y) =>
			TileSafety.TryGetTile(x, y, out Tile tile) && tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType];

		/// <summary>Whether the anchor is within reach of <paramref name="player"/> (plus <paramref name="slack"/> tiles).</summary>
		public static bool InReach(Player player, int anchorX, int anchorY, int slack = 0) {
			int px = (int)(player.Center.X / 16f), py = (int)(player.Center.Y / 16f);
			return Math.Abs(anchorX - px) <= ReachX + slack && Math.Abs(anchorY - py) <= ReachY + slack;
		}

		// --- the checks ----------------------------------------------------------------------------------------

		private static void Check() {
			BlockedCount = 0;
			for (int k = 0; k < Count; k++) {
				Blocked[k] = !CellClear(CellX[k], CellY[k], Roles[k]);
				if (Blocked[k]) {
					BlockedCount++;
				}
			}
		}

		/// <summary>Re-checks the current plan (the world may have changed since it was laid).</summary>
		public static bool Recheck() {
			Check();
			return Count > 0 && BlockedCount == 0;
		}

		/// <summary>Whether a cell may take its role without destroying anything (see the class's notes).</summary>
		private static bool CellClear(int x, int y, CellRole role) {
			if (!TileSafety.InWorld(x, y, EdgeMargin) || !TileSafety.TryGetTile(x, y, out Tile tile)) {
				return false;
			}
			if (tile.HasTile && !Replaceable(tile.TileType)) {
				return false;                                  // terrain, furniture, anything vanilla wouldn't place over
			}
			bool house = Kind == StructureKind.House;
			if (house && tile.LiquidAmount > 0) {
				return false;
			}
			bool solid = role is CellRole.Block or CellRole.Door or CellRole.Platform;
			if (role is CellRole.Block or CellRole.Door && Bosses.Bezorro.BezorroArena.ContainsTile(x, y)) {
				return false;                                  // no blocks in Bezorro's arena (0.44.0; platforms may go)
			}
			if (solid && !Collision.EmptyTile(x, y, ignoreTiles: true)) {
				return false;                                  // a player or an NPC stands there
			}
			if (house && !solid && tile.WallType != WallID.None && !(tile.WallType < Main.wallHouse.Length && Main.wallHouse[tile.WallType])) {
				return false;                                  // a natural wall where a wood wall must go
			}
			return true;
		}

		/// <summary>What vanilla's own block placement breaks on its way (decompiled <c>Player.PlaceThing_Tiles</c>).</summary>
		public static bool Replaceable(int type) {
			if (type < 0 || type >= TileLoader.TileCount) {
				return false;
			}
			return (Main.tileCut[type] && type != TileID.RollingCactus) || TileID.Sets.BreakableWhenPlacing[type]
				|| type is TileID.WaterDrip or TileID.LavaDrip or TileID.HoneyDrip or TileID.SandDrip;
		}

		// --- building (the server, or a single player) ----------------------------------------------------------

		/// <summary>
		/// Builds the current plan when it is still clear: what vanilla would clear is broken first (with its drops), then
		/// blocks and platforms, walls, the door, the table and chair, the torches; the area is reframed and, on a server,
		/// sent as one tile square. False (nothing built) when any cell is blocked.
		/// </summary>
		public static bool Build() {
			if (Main.netMode == NetmodeID.MultiplayerClient || !Recheck()) {
				return false;
			}
			for (int k = 0; k < Count; k++) {
				if (TileSafety.TryGetTile(CellX[k], CellY[k], out Tile tile) && tile.HasTile) {
					WorldGen.KillTile(CellX[k], CellY[k]);       // grass, a pot, a vine: as vanilla's placement does
				}
			}
			if (!Recheck()) {
				return false;                                  // something refused to break
			}
			for (int k = 0; k < Count; k++) {
				CellRole role = Roles[k];
				if (role == CellRole.Block) {
					WorldGen.PlaceTile(CellX[k], CellY[k], TileID.WoodBlock, mute: true, forced: true);
				}
				else if (role == CellRole.Platform) {
					WorldGen.PlaceTile(CellX[k], CellY[k], TileID.Platforms, mute: true, forced: true);
				}
				else if (role != CellRole.Door && TileSafety.TryGetTile(CellX[k], CellY[k], out Tile tile) && tile.WallType == WallID.None) {
					WorldGen.PlaceWall(CellX[k], CellY[k], WallID.Wood, mute: true);
				}
			}
			if (Kind == StructureKind.House) {
				PlaceFurniture();
			}
			int x0 = int.MaxValue, y0 = int.MaxValue, x1 = int.MinValue, y1 = int.MinValue;
			for (int k = 0; k < Count; k++) {
				x0 = Math.Min(x0, CellX[k]);
				y0 = Math.Min(y0, CellY[k]);
				x1 = Math.Max(x1, CellX[k]);
				y1 = Math.Max(y1, CellY[k]);
			}
			WorldGen.RangeFrame(x0 - 1, y0 - 1, x1 + 1, y1 + 1);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, x0 - 1, y0 - 1, x1 - x0 + 3, y1 - y0 + 3);
			}
			return true;
		}

		/// <summary>The door (its middle tile: <c>WorldGen.PlaceDoor</c> wants the blocks above and below it), the table (its
		/// bottom middle: <c>TileObjectData</c>'s origin for 3x2), the chair (its bottom, facing the table) and the torches
		/// (on the walls just placed).</summary>
		private static void PlaceFurniture() {
			int doorX = -1, doorTop = int.MaxValue, tableX0 = int.MaxValue, tableX1 = int.MinValue, tableBottom = -1;
			int chairX = -1, chairBottom = -1;
			for (int k = 0; k < Count; k++) {
				int x = CellX[k], y = CellY[k];
				switch (Roles[k]) {
					case CellRole.Door:
						doorX = x;
						doorTop = Math.Min(doorTop, y);
						break;
					case CellRole.Table:
						tableX0 = Math.Min(tableX0, x);
						tableX1 = Math.Max(tableX1, x);
						tableBottom = Math.Max(tableBottom, y);
						break;
					case CellRole.Chair:
						chairX = x;
						chairBottom = Math.Max(chairBottom, y);
						break;
				}
			}
			if (doorX >= 0) {
				WorldGen.PlaceDoor(doorX, doorTop + 1, TileID.ClosedDoor);
			}
			if (tableBottom >= 0) {
				WorldGen.PlaceObject((tableX0 + tableX1) / 2, tableBottom, TileID.Tables, mute: true);
			}
			if (chairX >= 0) {
				int facing = tableX0 > chairX ? 1 : -1;
				WorldGen.PlaceObject(chairX, chairBottom, TileID.Chairs, mute: true, direction: facing);
			}
			for (int k = 0; k < Count; k++) {
				if (Roles[k] == CellRole.Torch) {
					WorldGen.PlaceTile(CellX[k], CellY[k], TileID.Torches, mute: true);
				}
			}
		}
	}
}
