using System;
using System.Collections.Generic;
using Cogpunk.Content.HellDataCenter.Coils;
using Cogpunk.Content.HellDataCenter.Tiles;
using Cogpunk.Content.HellDataCenter.Walls;
using Cogpunk.Content.Gems.Tiles;
using Cogpunk.Content.Scrap.Tiles;
using Cogpunk.Content.Secrets;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.Utilities;
using Terraria.WorldBuilding;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter.Generation
{
	/// <summary>
	/// Builds the Hellish Data Center from its map (<see cref="CenterLayout"/>) at its one place, the Underworld's right end.
	/// <para>In a new world everything there makes way. In an older one the place must be as the Underworld left it (<see cref="Fits"/>): one block, wall, chest or piece of furniture somebody put there and it is
	/// not built; only what a traveller leaves behind (torches, ropes, a few platforms or rails: <see cref="MostLitter"/> tiles) doesn't count, and goes. The Underworld's own locked shadow chests stand there now and
	/// then (vanilla sets a few down in its ash groves): they are set down again elsewhere in it, with what they held.</para>
	/// <para><b>How high it stands</b> (<see cref="Place"/>): the Underworld's lava lies at another height in every world (120 to 140 tiles over its lower edge, in ten of them), and it settles again whenever a world is
	/// loaded: a causeway under it would be flooded, and the gate and the hall behind it. So the causeway stands <see cref="Freeboard"/> tiles over the lava before it, and where that would take the building too far out
	/// of the Underworld, a levee holds the rest back (<see cref="Levee"/>). What runs in all the same is gone again after a load (<see cref="Mend"/>).</para>
	/// <para>Plating four tiles thick round every room, the ash between them made whole, so no cave opens into it; its lava, catwalks and things; and the fleur's Fundamental Stone in the core's ring (the stone had no
	/// place since 0.78.0).</para>
	/// </summary>
	public static class CenterBuilder
	{
		public const int Shell = 4, MostLitter = 60;
		/// <summary>The causeway's height over the lava before it; how far before the front that is looked at; how high the building may reach and how low (its box's upper row, over the world's lower edge).</summary>
		public const int Freeboard = 3, SeaColumns = 110, PocketColumns = 180, HighestTop = 226, LowestTop = 186;
		/// <summary>Where the causeway stands over the lower edge in a world without lava there.</summary>
		private const int DryCauseway = 130;

		/// <summary>It is being built or mended: nothing is guarded.</summary>
		public static bool Working { get; private set; }

		/// <summary>For each cell of the map, how far the nearest open one is, up to <see cref="Shell"/> + 1. Worked out for a build or a mending, then let go.</summary>
		private static byte[] near;

		// ---- the place -----------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Its place in this world: the right end, as high as the lava before it asks. <paramref name="sea"/>: the row that lava stands at (0: none).</summary>
		public static Rectangle Place(out int sea) {
			int x = Main.maxTilesX - CenterSystem.RightGap - L.Width;
			sea = Sea(x - SeaColumns, x + 18);
			int causeway = sea > 0 ? sea - Freeboard : Main.maxTilesY - DryCauseway;
			return new Rectangle(x, Math.Clamp(causeway - L.Ground, Main.maxTilesY - HighestTop, Main.maxTilesY - LowestTop), L.Width, L.Height);
		}

		/// <summary>The highest row at which lava lies open, at least six deep, in six or more of these columns.</summary>
		private static int Sea(int from, int to) {
			for (int y = Main.maxTilesY - 180; y < Main.maxTilesY - 60; y++) {
				int wide = 0;
				for (int x = Math.Max(20, from); x < to; x++) {
					bool surface = LavaAt(x, y) && Main.tile[x, y - 1].LiquidAmount == 0 && !SolidCell(Main.tile[x, y - 1]);
					for (int d = 1; d < 6 && surface; d++) {
						surface = LavaAt(x, y + d);
					}
					wide += surface ? 1 : 0;
				}
				if (wide >= 6) {
					return y;
				}
			}
			return 0;
		}

		private static bool LavaAt(int x, int y) {
			Tile t = Main.tile[x, y];
			return t.LiquidAmount > 0 && t.LiquidType == LiquidID.Lava && !SolidCell(t);
		}

		public static bool Fits(Rectangle place, bool retrofit, out string why) {
			why = null;
			if (place.X < Main.maxTilesX / 2 || !TileSafety.InWorld(place.X, place.Y, 40) || !TileSafety.InWorld(place.Right, place.Bottom, 20)) {
				why = "the world is too small for it";
			}
			else if (!StructureRegistry.IsFree(place, 2, CenterSystem.StructureName)) {
				why = "another structure stands there";
			}
			else if (retrofit) {
				Measure();
				try {
					why = Built(place);
				}
				finally {
					near = null;
				}
			}
			return why == null;
		}

		/// <summary>What somebody has put where it would stand; null when that is nothing.</summary>
		private static string Built(Rectangle place) {
			for (int c = 0; c < Main.maxChests; c++) {
				Chest chest = Main.chest[c];
				if (chest != null && place.Contains(chest.x, chest.y) && !(Style(chest) == LockedShadow || Style(chest) == OpenShadow && Empty(chest))) {
					return $"there is a chest at ({chest.x}, {chest.y})";
				}
			}
			int litter = 0;
			for (int x = place.Left; x < place.Right; x++) {
				for (int y = place.Top; y < place.Bottom; y++) {
					if (Wanted(x - place.Left, y - place.Top, y) == Leave) {
						continue;
					}
					Tile t = Main.tile[x, y];
					if (t.WallType > WallID.None && Main.wallHouse[t.WallType]) {
						return $"there is a wall at ({x}, {y})";
					}
					if (!t.HasTile || Natural(t.TileType) || t.TileType == TileID.Containers && t.TileFrameX / 36 is LockedShadow or OpenShadow) {
						continue;                                // the chests are looked at above
					}
					if (!Litter(t.TileType)) {
						return $"there is something built at ({x}, {y})";
					}
					if (++litter > MostLitter) {
						return $"there is a bridge or a road through it, at ({x}, {y})";
					}
				}
			}
			return null;
		}

		private const int OpenShadow = 3, LockedShadow = 4;         // styles of TileID.Containers

		private static int Style(Chest chest) {
			Tile t = Main.tile[chest.x, chest.y];
			return t.HasTile && t.TileType == TileID.Containers ? t.TileFrameX / 36 : -1;
		}

		private static bool Empty(Chest chest) => !Array.Exists(chest.item, static i => i != null && !i.IsAir);

		private static bool Litter(int type) => type is TileID.Torches or TileID.MinecartTrack or TileID.WoodenBeam || TileID.Sets.Platforms[type] || Main.tileRope[type];

		/// <summary>What the Underworld (and the rock over it) is made of and grows, and the traps vanilla sets in it.</summary>
		private static bool Natural(int type) => type is TileID.Ash or TileID.AshGrass or TileID.Hellstone or TileID.Obsidian or TileID.Stone or TileID.Dirt or TileID.Mud or TileID.ClayBlock or TileID.Silt or TileID.Sand
			or TileID.JungleGrass or TileID.TreeAsh or TileID.AshPlants or TileID.AshVines or TileID.Pots or TileID.SmallPiles or TileID.LargePiles or TileID.LargePiles2 or TileID.LavaDrip or TileID.WaterDrip or TileID.Stalactite
			or TileID.GeyserTrap or TileID.Traps or TileID.PressurePlates or TileID.Boulder or TileID.Statues or TileID.Heart or TileID.ExposedGems or TileID.Sapphire or TileID.Ruby or TileID.Emerald or TileID.Topaz or TileID.Amethyst or TileID.Diamond
			or TileID.Cobweb or TileID.Granite or TileID.Marble or TileID.Slush or TileID.SnowBlock or TileID.MushroomGrass or TileID.MushroomPlants or TileID.MushroomTrees
			|| TileID.Sets.Ore[type] || TileID.Sets.IsATreeTrunk[type] || Main.tileMoss[type] || Main.tileCut[type] && !Main.tileContainer[type]
			|| TileID.Sets.Conversion.Stone[type] || TileID.Sets.Conversion.Ice[type] || TileID.Sets.Conversion.Sandstone[type] || TileID.Sets.Conversion.HardenedSand[type]
			|| type == ModContent.TileType<RustedScrapTile>() || type == ModContent.TileType<JadeTile>();

		// ---- the build ------------------------------------------------------------------------------------------------------------------------------------

		private static bool Open(char cell) => cell != ' ' && !CenterSystem.Solid(cell);

		private static void Measure() {
			near = new byte[L.Width * L.Height];
			Array.Fill(near, (byte)(Shell + 1));
			for (int y = 0; y < L.Height; y++) {
				for (int x = 0; x < L.Width; x++) {
					if (!Open(L.Rows[y][x])) {
						continue;
					}
					for (int j = Math.Max(0, y - Shell); j <= Math.Min(L.Height - 1, y + Shell); j++) {
						for (int i = Math.Max(0, x - Shell); i <= Math.Min(L.Width - 1, x + Shell); i++) {
							byte d = (byte)Math.Max(Math.Abs(i - x), Math.Abs(j - y));
							if (d < near[j * L.Width + i]) {
								near[j * L.Width + i] = d;
							}
						}
					}
				}
			}
		}

		private const int Air = -1, Ground = -2, Leave = -3;

		/// <summary>What the map wants at a cell: its block, or one of the three above. Where it reaches out of the Underworld the rock between its plating is left as it is.</summary>
		private static int Wanted(int x, int y, int row) => L.Rows[y][x] switch {
			' ' => Leave,
			'A' => Ground,
			'#' => near[y * L.Width + x] <= Shell ? ModContent.TileType<InfernalPlatingTile>() : row < Main.UnderworldLayer ? Leave : Ground,
			'P' => ModContent.TileType<InfernalPlatingTile>(),
			'B' => ModContent.TileType<CultBrassTile>(),
			'G' => ModContent.TileType<HellGrateTile>(),
			'C' => ModContent.TileType<FelConduitTile>(),
			_ => Air,
		};

		private static int WallAt(int x, int y) => near[y * L.Width + x] > 1 ? 0 : L.Walls[y / 2][x / 2] switch {
			'p' => ModContent.WallType<InfernalPanelWallTile>(),
			'r' => ModContent.WallType<ServerRackWallTile>(),
			'a' => ModContent.WallType<CultMasonryWallTile>(),
			's' => ModContent.WallType<LiftShaftWallTile>(),
			'h' => ModContent.WallType<ScorchedBrickWallTile>(),
			'w' => ModContent.WallType<HellWindowWallTile>(),
			'u' => ModContent.WallType<StainedGlassWallTile>(),
			_ => 0,
		};

		private static bool SolidCell(Tile t) => t.HasTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType] && !Main.tileFrameImportant[t.TileType];

		private static void Block(Tile t, int type) {
			t.ClearTile();
			t.HasTile = true;
			t.TileType = (ushort)type;
			t.IsActuated = false;
			t.LiquidAmount = 0;
		}

		private static void Lava(Tile t) {
			t.LiquidType = LiquidID.Lava;
			t.LiquidAmount = byte.MaxValue;
		}

		public static void Build(Rectangle area, int sea, bool retrofit) {
			Measure();
			Working = true;
			try {
				UnifiedRandom rand = new(area.X * 7919 + area.Y);
				List<Homeless> homeless = Clear(area);
				for (int y = 0; y < L.Height; y++) {
					for (int x = 0; x < L.Width; x++) {
						int want = Wanted(x, y, area.Y + y);
						if (want == Leave) {
							continue;
						}
						Tile t = Main.tile[area.X + x, area.Y + y];
						t.RedWire = t.BlueWire = t.GreenWire = t.YellowWire = false;
						t.HasActuator = false;
						if (want == Ground) {
							if (!SolidCell(t) || TileID.Sets.Falling[t.TileType] || t.IsActuated || t.IsHalfBlock || t.Slope != SlopeType.Solid) {
								Block(t, TileID.Ash);
							}
							t.LiquidAmount = 0;
						}
						else if (want >= 0) {
							Block(t, want);
						}
						else {
							t.ClearTile();
							t.IsActuated = false;
							t.LiquidAmount = 0;
							if (L.Rows[y][x] == '~') {
								Lava(t);
							}
							else if (L.Rows[y][x] == '=') {
								Walk(t);
							}
						}
						t.WallType = (ushort)WallAt(x, y);
					}
				}
				Levee(area, sea);
				Drain(area, retrofit);
				WorldGen.RangeFrame(area.Left - 3, area.Top - 3, area.Right + 3, area.Bottom + 3);
				Furnish(area, rand);
				bool stone = Stone(area);
				WorldGen.RangeFrame(area.Left - 3, area.Top - 3, area.Right + 3, area.Bottom + 3);
				int moved = SetDown(homeless, area, rand);
				if (!retrofit) {
					GenVars.structures?.AddProtectedStructure(area, 2);
				}
				SafeLog.Info("WorldGen.DataCenter", $"Hellish Data Center: at ({area.X}, {area.Y}), {L.Things.Length} things in it, its stone {(stone ? "in its ring" : "MISSING")}, {moved} of {homeless.Count} chests moved{(retrofit ? " (an older world)" : "")}.");
			}
			finally {
				Working = false;
				near = null;
			}
		}

		/// <summary>Where the lava before it stands too high all the same: a ridge of ash across the bank's outer end, up to <see cref="Freeboard"/> tiles over it, its sides one to one.</summary>
		private static void Levee(Rectangle area, int sea) {
			if (sea <= 0 || sea >= area.Y + L.Ground) {
				return;
			}
			int crest = Math.Max(sea - Freeboard, area.Y + 30);
			for (int x = 0; x < 14; x++) {
				for (int y = crest + Math.Max(0, Math.Abs(x - 6) - 2); y < area.Y + L.Height; y++) {
					Tile t = Main.tile[area.X + x, y];
					if (!SolidCell(t)) {
						Block(t, TileID.Ash);
						t.WallType = WallID.None;
					}
				}
			}
		}

		/// <summary>The lava that hangs over the causeway's height before the front, in the ceiling's pockets: it falls when the world next settles and lifts the sea over the causeway (0.98.0, the seed "ten"). In a new world
		/// <see cref="PocketColumns"/> columns of it are gone; in an old one, where it has long come to rest, only what the building has opened.</summary>
		private static void Drain(Rectangle area, bool retrofit) {
			int from = Math.Max(20, area.X - (retrofit ? 12 : PocketColumns)), to = area.X + L.Front;
			for (int x = from; x < to; x++) {
				for (int y = Math.Max(20, area.Y - 20); y < area.Y + L.Ground + Freeboard - 1; y++) {
					if (LavaAt(x, y)) {
						Main.tile[x, y].LiquidAmount = 0;
					}
				}
			}
		}

		private static void Walk(Tile t) {
			t.HasTile = true;
			t.TileType = (ushort)ModContent.TileType<HellCatwalkTile>();
			t.TileFrameX = t.TileFrameY = 0;
		}

		/// <summary>A chest that stood where the building is now: its tile, its style, what it holds.</summary>
		private readonly record struct Homeless(ushort Type, int Style, Item[] Items);

		/// <summary>Every object with a piece in the box goes whole; the chests that hold anything are given back to be set down elsewhere.</summary>
		private static List<Homeless> Clear(Rectangle area) {
			List<Homeless> taken = new();
			for (int c = 0; c < Main.maxChests; c++) {
				Chest chest = Main.chest[c];
				if (chest == null || !area.Intersects(new Rectangle(chest.x, chest.y, 2, 2))) {
					continue;
				}
				Tile t = Main.tile[chest.x, chest.y];
				if (!Empty(chest)) {
					bool known = t.HasTile && t.TileType is TileID.Containers or TileID.Containers2;
					taken.Add(new Homeless(known ? t.TileType : TileID.Containers, known ? t.TileFrameX / 36 : LockedShadow, chest.item));
				}
				for (int i = 0; i < 4; i++) {
					Main.tile[chest.x + i % 2, chest.y + i / 2].ClearTile();
				}
				Main.chest[c] = null;
			}
			for (int x = area.Left; x < area.Right; x++) {
				for (int y = area.Top; y < area.Bottom; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile && Main.tileFrameImportant[t.TileType] && Wanted(x - area.Left, y - area.Top, y) != Leave) {
						Whole(x, y, t.TileType, 60);
					}
				}
			}
			return taken;
		}

		/// <summary>The chests that stood there, each on the Underworld's own ground somewhere before the front (nearer first), on two blocks of ash, out of the lava; one that finds no place gives what it holds to the
		/// building's lockers. How many stand again.</summary>
		private static int SetDown(List<Homeless> homeless, Rectangle area, UnifiedRandom rand) {
			int given = 0;
			foreach (Homeless chest in homeless) {
				bool stands = false;
				for (int a = 0; a < 6000 && !stands; a++) {
					int x = rand.Next(Math.Max(60, area.Left - 200 - a), area.Left - 6), y = rand.Next(Main.UnderworldLayer + 12, Main.maxTilesY - 60);
					if (!TileSafety.TryGetTile(x, y, out Tile here, 40) || here.HasTile || here.LiquidAmount > 0 || here.WallType != WallID.None || !Ash(x, y + 1) || !Ash(x + 1, y + 1) || StructureRegistry.At(x, y, 4)) {
						continue;
					}
					int index = WorldGen.PlaceChest(x, y, chest.Type, true, chest.Style);
					if (index >= 0 && index < Main.maxChests && Main.chest[index] != null) {
						Fill(Main.chest[index], chest.Items);
						stands = true;
						given++;
					}
				}
				for (int c = 0; c < Main.maxChests && !stands; c++) {
					stands = Main.chest[c] != null && area.Contains(Main.chest[c].x, Main.chest[c].y) && Fill(Main.chest[c], chest.Items);
				}
			}
			return given;
		}

		private static bool Ash(int x, int y) {
			Tile t = Main.tile[x, y];
			return t.HasTile && t.TileType is TileID.Ash or TileID.AshGrass && !t.IsActuated && !t.IsHalfBlock && t.Slope == SlopeType.Solid;
		}

		/// <summary>Puts all of <paramref name="items"/> into the chest's free slots; false (and nothing done) when they don't fit.</summary>
		private static bool Fill(Chest chest, Item[] items) {
			int free = 0, needed = 0;
			foreach (Item i in chest.item) {
				free += i == null || i.IsAir ? 1 : 0;
			}
			foreach (Item i in items) {
				needed += i != null && !i.IsAir ? 1 : 0;
			}
			if (needed > free) {
				return false;
			}
			int slot = 0;
			foreach (Item i in items) {
				if (i == null || i.IsAir) {
					continue;
				}
				while (chest.item[slot] != null && !chest.item[slot].IsAir) {
					slot++;
				}
				chest.item[slot++] = i;
			}
			return true;
		}

		private static void Whole(int x, int y, int type, int left) {
			if (left <= 0 || !TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) || !t.HasTile || t.TileType != type) {
				return;
			}
			t.ClearTile();
			Whole(x + 1, y, type, left - 1);
			Whole(x - 1, y, type, left - 1);
			Whole(x, y + 1, type, left - 1);
			Whole(x, y - 1, type, left - 1);
		}

		private static bool Stone(Rectangle area) => FundamentalStones.TryPlace(FundamentalStones.Fleur, area.X + L.StoneX, area.Y + L.StoneFloor);

		/// <summary>The stone stands whole; if a piece of it is gone, what is left makes way for a new one. True when it was mended.</summary>
		private static bool MendStone(Rectangle area) {
			int type = ModContent.TileType<FundamentalStoneTile>(), whole = 0;
			for (int pass = 0; pass < 2; pass++) {
				for (int x = area.X + L.StoneX; x < area.X + L.StoneX + FundamentalStoneTile.Width; x++) {
					for (int y = area.Y + L.StoneFloor - FundamentalStoneTile.Height; y < area.Y + L.StoneFloor; y++) {
						Tile t = Main.tile[x, y];
						if (t.HasTile && t.TileType == type) {
							if (pass == 0) {
								whole++;
							}
							else {
								t.ClearTile();
							}
						}
					}
				}
				if (whole == FundamentalStoneTile.Width * FundamentalStoneTile.Height) {
					return false;
				}
			}
			return Stone(area);
		}

		// ---- what stands in it --------------------------------------------------------------------------------------------------------------------------------

		private static StructureThing Thing(char what) => what switch {
			'r' => ModContent.GetInstance<ServerRackTile>(),
			't' => ModContent.GetInstance<TapeMainframeTile>(),
			'c' => ModContent.GetInstance<CultConsoleTile>(),
			'p' => ModContent.GetInstance<AscensionPodTile>(),
			'O' => ModContent.GetInstance<OperatingRigTile>(),
			'm' => ModContent.GetInstance<MindShelfTile>(),
			'k' => ModContent.GetInstance<HellCrateTile>(),
			'F' => ModContent.GetInstance<GreatFanTile>(),
			'l' => ModContent.GetInstance<FelLanternTile>(),
			'e' => ModContent.GetInstance<EmberLampTile>(),
			'I' => ModContent.GetInstance<AscendedIdolTile>(),
			'b' => ModContent.GetInstance<CultBannerTile>(),
			'M' => ModContent.GetInstance<SteamOrganTile>(),
			's' => ModContent.GetInstance<HellSignTile>(),
			'T' => ModContent.GetInstance<LogTerminalTile>(),
			'y' => ModContent.GetInstance<PowerPylonTile>(),
			'h' => ModContent.GetInstance<HeatPumpTile>(),
			'V' => ModContent.GetInstance<PartsConveyorTile>(),
			'd' => ModContent.GetInstance<CandleStandTile>(),
			'w' => ModContent.GetInstance<CultPewTile>(),
			'g' => ModContent.GetInstance<HangingCageTile>(),
			'i' or 'j' => ModContent.GetInstance<HellStrandTile>(),
			_ => null,
		};

		private static void Furnish(Rectangle area, UnifiedRandom rand) {
			int lockers = 0;
			foreach (L.Thing thing in L.Things) {
				if (thing.What == 'q') {
					Locker(area, thing.X, thing.Y, rand, best: ++lockers == 6, coil: thing.Kind == L.TopLocker);
					continue;
				}
				StructureThing kind = Thing(thing.What);
				if (kind != null) {
					Put(kind, area.X + thing.X, area.Y + thing.Y - (thing.What is 'l' or 'e' or 'b' or 'g' or 'i' or 'j' or 's' or 'F' or 'M' ? 0 : kind.RowsTall - 1), thing.Kind);
				}
			}
		}

		/// <summary>A thing of whole tiles by its upper left one. Nothing checks it but the map's own generator, which refuses to write a map with a thing that has no room or nothing to stand on.</summary>
		private static void Put(StructureThing thing, int left, int top, int kind) {
			for (int i = 0; i < thing.Columns; i++) {
				for (int j = 0; j < thing.RowsTall; j++) {
					if (TileSafety.TryGetTile(left + i, top + j, out Tile t, TileSafety.EditMargin)) {
						t.HasTile = true;
						t.TileType = thing.Type;
						t.TileFrameX = (short)((kind * thing.Columns + i) * 18);
						t.TileFrameY = (short)(j * 18);
					}
				}
			}
		}

		private static void Locker(Rectangle area, int x, int y, UnifiedRandom rand, bool best, bool coil) {
			Item kind = new();
			kind.SetDefaults(ItemID.SteampunkChest);
			int index = WorldGen.PlaceChest(area.X + x, area.Y + y, (ushort)kind.createTile, false, kind.placeStyle);
			if (index < 0 || index >= Main.maxChests || Main.chest[index] == null) {
				SafeLog.Warn("DataCenter.NoLocker", "Hellish Data Center: a locker didn't fit at {0}.", (area.X + x) + ", " + (area.Y + y));
				return;
			}
			CenterLoot.Fill(Main.chest[index], rand, best, coil);
		}

		/// <summary>The server or a single player, as a world is loaded: each of its Tesla coils has what makes it work (a world's first load after its making, or after 0.98.0, when they were only things to look at).</summary>
		public static void WakeCoils() {
			TeslaCoilEntity kind = ModContent.GetInstance<TeslaCoilEntity>();
			foreach (Point at in L.Coils) {
				int left = CenterSystem.Area.X + at.X, top = CenterSystem.Area.Y + at.Y - PowerPylonTile.Tall + 1;
				if (kind.IsTileValidForEntity(left, top) && kind.Find(left, top) < 0) {
					kind.Place(left, top);
				}
			}
		}

		// ---- keeping it whole -----------------------------------------------------------------------------------------------------------------------------------

		/// <summary>The server or a single player, as a world is loaded: what is missing of its blocks, walls and catwalks is put back, the lava in it and before it stands where it should and nowhere else, and its stone
		/// stands. What players put in its rooms stays. <paramref name="whole"/>: false when somebody has dug in it: then only its stone is looked at. Returns the cells mended.</summary>
		public static int Mend(bool whole = true) {
			Measure();
			int mended = 0;
			Rectangle area = CenterSystem.Area;
			Working = true;
			try {
				for (int y = 0; y < L.Height; y++) {
					for (int x = 0; x < L.Width; x++) {
						if (!whole && !(Vault.CoilVault.Shut && Vault.CoilVault.InShell(x, y))) {
							continue;                                // dug: only what keeps the vault shut is looked after
						}
						int want = Wanted(x, y, area.Y + y);
						if (want is Leave or Ground) {
							continue;
						}
						Tile t = Main.tile[area.X + x, area.Y + y];
						char cell = L.Rows[y][x];
						if (want >= 0 && (!t.HasTile || t.TileType != want || t.IsActuated || t.IsHalfBlock || t.Slope != SlopeType.Solid)) {
							Block(t, want);
							mended++;
						}
						else if (cell == '=' && !t.HasTile) {
							Walk(t);
							mended++;
						}
						else if (cell == '~' && !SolidCell(t) && (t.LiquidAmount < 250 || t.LiquidType != LiquidID.Lava)) {
							Lava(t);
							mended++;
						}
						else if (cell != '~' && want == Air && t.LiquidAmount > 0 && t.LiquidType == LiquidID.Lava) {
							t.LiquidAmount = 0;                     // it ran in as the world settled
							mended++;
						}
						int wall = WallAt(x, y);
						if (wall > 0 && t.WallType == WallID.None) {
							t.WallType = (ushort)wall;
							mended++;
						}
					}
				}
				mended += MendStone(area) ? 1 : 0;
				if (mended > 0) {
					WorldGen.RangeFrame(area.Left - 1, area.Top - 1, area.Right + 1, area.Bottom + 1);
					SafeLog.Info("DataCenter.Mended", $"Hellish Data Center: {mended} cells of it put back.");
				}
			}
			finally {
				Working = false;
				near = null;
			}
			return mended;
		}
	}
}
