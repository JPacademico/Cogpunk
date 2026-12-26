using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// Builds the Grotto-Garden (0.73.0, user: "a new underground jungle small area of our mod called "Grotto-Garden" (kind like an
	/// undergound jungle small oasis grotto) ... should be 40% smaller than a bee hive for reference. Use existing blocks and
	/// flowers/vegetation for this area"). Run by the world-generation pass (<see cref="GrottoGardenPass"/>, after vanilla's last pass)
	/// and by <see cref="GrottoGardenSystem"/> for an older world on its first load.
	/// <para><b>Size</b>: vanilla's hives measured 54 x 55 tiles on average (51 of them, in six worlds); the garden is <see
	/// cref="Columns"/> tiles wide inside and <see cref="CeilingTop"/> + the pool's depth tall, 37 x 33 with its walls.</para>
	/// <para><b>Shape</b>, from its snail's side to its entrance (mirrored in half of the worlds): a mound where the Magical Snail sits
	/// (<see cref="StandFrom"/>-<see cref="StandTo"/>, bare: it has eaten what grew there), a bed of seven planter boxes, each with one of
	/// the herbs it asks for, a pool under a small waterfall, and the bank where the way in opens: a passage to the nearest open
	/// cave (<see cref="PassageMax"/> tiles at most). Mud and jungle grass, jungle and flower walls, jungle plants, lily pads, bamboo and vines:
	/// all vanilla's; only the glowing vines are the mod's (<see cref="GlowVineTile"/>).</para>
	/// <para><b>No conflict</b>: every attempt is checked before a tile changes: inside the world, in the underground jungle (mostly mud and
	/// jungle grass), clear of protected structures (vanilla's and Cogpunk's), and holding nothing but natural ground and small natural
	/// things (never a hive, a chest, the temple, a cabin, an altar, a player's block or wall): so an older world's build can't touch
	/// anyone's work. Two solid tiles all round keep it dry. It asks <see cref="StructureRegistry"/> too, in a new world and an older one.</para>
	/// <para><b>Always one</b> (0.75.0, user: "make sure that one grotto garden allways generate on the world ... Only one garden grotto per
	/// world"): <see cref="TryBuild"/> asks for less and less (<see cref="Care"/>): a place whole in the mud beside a wide cave, then one
	/// with some air in it, then the best of every natural place in the jungle (<see cref="Sweep"/>) with a longer way in, dug blind if no
	/// cave can be reached, and without a jungle the best place underground. <see cref="GrottoGardenSystem"/> builds it only while the world has none.</para>
	/// </summary>
	internal static class GrottoGardenBuilder
	{
		public const int Half = 16, Columns = 2 * Half + 1;
		public const int CeilingTop = 24;                         // rows from the garden's floor to the top of its vault
		public const int Shell = 2;
		public const int StandFrom = 2, StandTo = 11;             // the mound's flat top, columns from the snail's side
		public const int BedFrom = 13, BedTo = 19;                // seven planter boxes
		public const int PoolFrom = 21, PoolTo = 28;
		public const int FallColumn = 29, FallLevel = 10;         // the waterfall's lip, over the pool's far end
		public const int PassageMin = 5, PassageMax = 34;
		public const int PassageHeight = 5;                       // a player's 2 x 3 tiles, with a step up or down on each side of them
		public const int Attempts = 9000, StrictAttempts = 6000;
		public const int SweepX = 6, SweepY = 5, SweepBest = 500; // the last stages: every place on this grid, the best of them tried
		public const int PassageFar = 90, PassageBlind = 14;
		public const int StructureGap = 3, HiveGap = 8;
		public const int CaveCells = 700, LooseCaveCells = 150;   // tiles a player can get to past the way in: a cave that leads somewhere

		/// <summary>The ground's height over the garden's floor in each column (the pool's under it).</summary>
		private static readonly int[] Ground = { 5, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, -2, -3, -4, -4, -4, -4, -3, -2, 0, 0, 1, 1 };

		/// <summary>The bed's planter boxes, in the order of the herbs' own tile styles (vanilla's: 3215 + style is the box's item; Deathweed's
		/// is the world's evil's, 2 corrupt or 3 crimson).</summary>
		private static readonly int[] BoxStyles = { 0, 1, 4, 2, 5, 7, 6 };

		/// <summary>What a place must offer, less from stage to stage: mostly mud and a cave that leads far; more air, a smaller cave; any
		/// natural ground in the jungle; any natural ground at all.</summary>
		public enum Care { Strict, Loose, Jungle, Anywhere }

		/// <summary>The result of a build: the inside's box, the row under the snail (tiles that must stay), where the snail's foot rests, its way
		/// in and the stage that found the place.</summary>
		public readonly struct Result
		{
			public readonly Rectangle Inside, Stand, Way;
			public readonly int Facing;                           // the way the snail looks: at the pool and the entrance
			public readonly Care Stage;

			public Result(Rectangle inside, Rectangle stand, Rectangle way, int facing, Care stage) {
				Inside = inside;
				Stand = stand;
				Way = way;
				Facing = facing;
				Stage = stage;
			}
		}

		private sealed class Plan
		{
			public int Cx, Floor, Dir;
			public readonly int[] Ceiling = new int[Columns];
			public readonly HashSet<Point> Open = new(), Lining = new(), Passage = new();
			public Point Mouth;                                   // where the passage meets the cave
			public readonly int[] Vine = new int[Columns];       // each column's vine: its length, under 0 a glowing one's, 0 none

			public int X(int column) => Cx + Dir * (column - Half);
			public int Y(int level) => Floor - 1 - level;         // level 0: the first row over the floor
		}

		// ---- what may be touched ----------------------------------------------------------------------------------------

		/// <summary>Small natural things that may be cleared: plants, webs, pots, rubble, stalactites.</summary>
		private static bool Small(int type) => type is TileID.JunglePlants or TileID.JunglePlants2 or TileID.JungleVines or TileID.JungleThorns or TileID.PlantDetritus
			or TileID.Pots or TileID.SmallPiles or TileID.LargePiles or TileID.LargePiles2 or TileID.Stalactite or TileID.Cobweb or TileID.ImmatureHerbs
			or TileID.MatureHerbs or TileID.BloomingHerbs or TileID.DyePlants or TileID.MushroomPlants or TileID.LongMoss or TileID.Plants or TileID.Vines;

		private static bool NaturalGround(int type) => type is TileID.Mud or TileID.JungleGrass or TileID.Stone or TileID.Dirt or TileID.ClayBlock or TileID.Silt
				or TileID.Marble or TileID.Granite or TileID.Sapphire or TileID.Ruby or TileID.Emerald or TileID.Topaz or TileID.Amethyst or TileID.Diamond
				or TileID.GreenMoss or TileID.BrownMoss or TileID.RedMoss or TileID.BlueMoss or TileID.PurpleMoss or TileID.LavaMoss
			|| type < TileID.Count && TileID.Sets.Ore[type];

		private static bool SolidCell(Tile t) => t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType];

		/// <summary>Natural ground, empty or a small natural thing; no wall a player (or a cabin) placed, no wire, no liquid but water.</summary>
		private static bool Natural(Tile t) {
			if (t.WallType != WallID.None && (t.WallType >= WallID.Count || Main.wallHouse[t.WallType]) || t.LiquidAmount > 0 && t.LiquidType != LiquidID.Water
				|| t.RedWire || t.BlueWire || t.GreenWire || t.YellowWire || t.HasActuator) {
				return false;
			}
			return !t.HasTile || NaturalGround(t.TileType) || Small(t.TileType);
		}

		// ---- the plan -----------------------------------------------------------------------------------------------------

		private static Plan MakePlan(UnifiedRandom rand, int cx, int floor) {
			Plan p = new() { Cx = cx, Floor = floor, Dir = rand.NextBool() ? 1 : -1 };
			double a = rand.NextDouble() * Math.Tau, b = rand.NextDouble() * Math.Tau;
			for (int i = 0; i < Columns; i++) {
				double u = (i - Half) / (Half + 1.2);
				double h = CeilingTop * Math.Sqrt(Math.Max(0.0, 1.0 - u * u)) + 0.9 * Math.Sin(a + i * 0.55) + 0.7 * Math.Sin(b + i * 1.3);
				p.Ceiling[i] = Math.Clamp((int)Math.Round(h), Math.Max(6, Ground[i] + 4), CeilingTop + 1);
			}
			// vines from the vault: the glowing ones in a loose rhythm, vanilla's between them, none in the waterfall's way
			for (int i = 1, next = 1 + rand.Next(3); i < Columns - 1; i++) {
				int room = p.Ceiling[i] - Math.Max(Ground[i], 0) - (i is >= StandFrom and <= StandTo ? 9 : 7);
				if (i is >= FallColumn - 2 || room < 1) {
					continue;
				}
				if (i >= next) {
					p.Vine[i] = -Math.Min(room, rand.Next(4, 11));
					next = i + rand.Next(3, 6);
				}
				else if (rand.Next(5) < 3) {
					p.Vine[i] = Math.Min(room, rand.Next(1, 8));
				}
			}
			for (int i = 0; i < Columns; i++) {
				for (int level = Ground[i]; level < p.Ceiling[i]; level++) {
					p.Open.Add(new Point(p.X(i), p.Y(level)));
				}
			}
			foreach (Point q in p.Open) {
				for (int x = q.X - Shell; x <= q.X + Shell; x++) {
					for (int y = q.Y - Shell; y <= q.Y + Shell; y++) {
						Point n = new(x, y);
						if (!p.Open.Contains(n)) {
							p.Lining.Add(n);
						}
					}
				}
			}
			return p;
		}

		/// <summary>The garden with its lining, its floor at <paramref name="floor"/> and its middle at <paramref name="cx"/>.</summary>
		private static Rectangle Footprint(int cx, int floor) =>
			new(cx - Half - Shell, floor - CeilingTop - 1 - Shell, Columns + 2 * Shell, CeilingTop + 5 + 2 * Shell);

		/// <summary>Inside the world and clear of every structure: the mod's own, in any world, and vanilla's while one is generated.</summary>
		private static bool Free(Rectangle box, bool retrofit) =>
			TileSafety.InWorld(box.Left - HiveGap, box.Top - HiveGap, TileSafety.EditMargin + 4) && TileSafety.InWorld(box.Right + HiveGap, box.Bottom + HiveGap, TileSafety.EditMargin + 4)
				&& StructureRegistry.IsFree(box, StructureGap, GrottoGardenSystem.StructureName)
				&& (retrofit || GenVars.structures == null || GenVars.structures.CanPlace(box, StructureGap));

		/// <summary>The garden and its lining on natural ground, in the jungle, clear of every structure and hive.</summary>
		private static bool Fits(Plan p, bool retrofit, Care care) {
			Rectangle box = Footprint(p.Cx, p.Floor);
			if (!Free(box, retrofit)) {
				return false;
			}
			bool strict = care == Care.Strict;
			int mud = 0, open = 0, wet = 0, total = 0;
			foreach (HashSet<Point> part in new[] { p.Open, p.Lining }) {
				foreach (Point q in part) {
					Tile t = Main.tile[q.X, q.Y];
					if (!Natural(t)) {
						return false;
					}
					total++;
					if (!SolidCell(t)) {
						open++;
						wet += t.LiquidAmount > 0 ? 1 : 0;
					}
					else if (t.TileType is TileID.Mud or TileID.JungleGrass) {
						mud++;
					}
				}
			}
			if (care <= Care.Loose && (mud < total * (strict ? 0.62 : 0.45) || open > total * (strict ? 0.28 : 0.48) || wet > total * (strict ? 0.03 : 0.12))) {
				return false;
			}
			for (int x = box.Left - HiveGap; x < box.Right + HiveGap; x += 2) {
				for (int y = box.Top - HiveGap; y < box.Bottom + HiveGap; y += 2) {
					Tile t = Main.tile[x, y];
					if (t.HasTile && t.TileType is TileID.Hive or TileID.LihzahrdBrick or TileID.LivingMahogany || t.WallType is WallID.HiveUnsafe or WallID.LihzahrdBrickUnsafe) {
						return false;
					}
				}
			}
			return true;
		}

		/// <summary>The shortest passage, <see cref="PassageHeight"/> tiles high, from the garden's far bank to an open, dry cave (<see cref="PassageMin"/>-<see
		/// cref="PassageMax"/> tiles off, <see cref="PassageFar"/> in the last stages; level or up to one tile in two), through no structure. False when
		/// there is none, but with <paramref name="blind"/>: then <see cref="PassageBlind"/> tiles of it are dug towards the caves all the same.</summary>
		private static bool FindPassage(Plan p, Care care, bool blind = false) {
			int best = int.MaxValue, far = care <= Care.Loose ? PassageMax : PassageFar, cells = care == Care.Strict ? CaveCells : LooseCaveCells;
			float bestSlope = 0f;
			int reach = -1;                                       // the longest way that stays in natural, dry ground
			for (int s = -4; s <= 4; s++) {
				float slope = s / 8f;
				for (int k = 0; k < Math.Min(best, far); k++) {
					int x = p.X(Columns - 1) + p.Dir * (k + 1), level = Level(slope, k);
					bool ok = true;
					int air = 0;
					for (int d = -1; d <= PassageHeight && ok; d++) {
						Point q = new(x, p.Y(level + d));
						ok = TileSafety.TryGetTile(q.X, q.Y, out Tile t, TileSafety.EditMargin + 4) && Natural(t) && t.LiquidAmount == 0;
						air += ok && !SolidCell(t) && d is >= 0 and < PassageHeight ? 1 : 0;
					}
					if (!ok || !StructureRegistry.IsFree(new Rectangle(x, p.Y(level + PassageHeight), 1, PassageHeight + 2), StructureGap, GrottoGardenSystem.StructureName)) {
						break;
					}
					if (best == int.MaxValue && k > reach && k < PassageBlind) {
						reach = k;
						bestSlope = slope;
					}
					if (k >= PassageMin && air == PassageHeight && CaveBeyond(p, slope, k, cells)) {
						best = k;
						bestSlope = slope;
						break;
					}
				}
			}
			if (best == int.MaxValue) {
				if (!blind || reach < 0) {
					return false;
				}
				best = reach;
			}
			for (int k = 0; k <= best; k++) {
				int x = p.X(Columns - 1) + p.Dir * (k + 1), level = Level(bestSlope, k);
				for (int d = 0; d < PassageHeight; d++) {
					p.Passage.Add(new Point(x, p.Y(level + d)));
				}
				p.Mouth = new Point(x, p.Y(level));
			}
			return true;
		}

		private static int Level(float slope, int k) => 1 + (int)Math.Round(slope * k + 0.5 * Math.Sin(k * 0.6));

		/// <summary>Past the passage's end (its column <paramref name="k"/>): an open space worth walking into (half of the 11 x 9 tiles ahead of it is air), dry, and a
		/// player (2 x 3 tiles) who comes down the passage can get to <paramref name="cells"/> tiles of it or more. They are followed from inside the passage: where it
		/// meets the cave a step up under a low ceiling can stop them (found 2026-12-25 in one world of twenty).</summary>
		private static bool CaveBeyond(Plan p, float slope, int k, int cells) {
			int x = p.X(Columns - 1) + p.Dir * (k + 1), level = Level(slope, k), air = 0;
			for (int dx = 0; dx < 11; dx++) {
				for (int dy = -3; dy <= 5; dy++) {
					if (!TileSafety.TryGetTile(x + p.Dir * dx, p.Y(level + dy), out Tile t, TileSafety.EditMargin) || t.LiquidAmount > 0) {
						return false;
					}
					air += SolidCell(t) ? 0 : 1;
				}
			}
			if (air < 50) {
				return false;
			}
			int back = Math.Max(0, k - 3), one = p.X(Columns - 1) + p.Dir * (back + 1);
			Point start = new(Math.Min(one, one + p.Dir), p.Y(Math.Max(Level(slope, back), Level(slope, back + 1))));
			HashSet<Point> seen = new() { start };
			Queue<Point> todo = new(seen);
			int beyond = 0;
			while (todo.Count > 0 && beyond < cells) {
				Point q = todo.Dequeue();
				for (int d = 0; d < 4; d++) {
					Point n = new(q.X + (d == 0 ? 1 : d == 1 ? -1 : 0), q.Y + (d == 2 ? 1 : d == 3 ? -1 : 0));
					if (Room(p, n, slope, k) && seen.Add(n)) {
						todo.Enqueue(n);
						beyond += Dug(p, n, slope, k) ? 0 : 1;
					}
				}
			}
			return beyond >= cells;
		}

		/// <summary>A tile of the passage's own air, up to its column <paramref name="last"/>.</summary>
		private static bool Dug(Plan p, Point q, float slope, int last) {
			int column = (q.X - p.X(Columns - 1)) * p.Dir - 1;
			if (column < 0 || column > last) {
				return false;
			}
			int floor = p.Y(Level(slope, column));
			return q.Y <= floor && q.Y > floor - PassageHeight;
		}

		/// <summary>A player's body fits with its lower left tile here, outside the garden, once the passage up to its column <paramref name="last"/> is dug.</summary>
		private static bool Room(Plan p, Point q, float slope, int last) {
			for (int dx = 0; dx < 2; dx++) {
				for (int dy = 0; dy < 3; dy++) {
					Point n = new(q.X + dx, q.Y - dy);
					if (Dug(p, n, slope, last)) {
						continue;
					}
					if (p.Open.Contains(n) || p.Lining.Contains(n) || !TileSafety.TryGetTile(n.X, n.Y, out Tile t, TileSafety.EditMargin) || SolidCell(t)) {
						return false;
					}
				}
			}
			return true;
		}

		// ---- the build ------------------------------------------------------------------------------------------------------

		/// <summary>Finds a place, asking for less and less (from <paramref name="from"/> on: the tests start further down), and builds the garden
		/// there (see the class's notes). False only in a world with no natural ground left for it.</summary>
		public static bool TryBuild(UnifiedRandom rand, bool retrofit, out Result result, Care from = Care.Strict) {
			result = default;
			int top = (int)Main.worldSurface + 70, bottom = Main.UnderworldLayer - 70;
			bool jungle = JungleColumns(top, bottom, out int left, out int right);
			Plan chosen = null;
			Care care = from;
			for (int a = from == Care.Strict ? 0 : StrictAttempts; jungle && from <= Care.Loose && a < Attempts && chosen == null; a++) {
				care = a < StrictAttempts ? Care.Strict : Care.Loose;
				int x = rand.Next(left, right + 1), y = rand.Next(top + CeilingTop, bottom);
				if (!TileSafety.TryGetTile(x, y, out Tile probe, 60) || !(probe.HasTile && probe.TileType is TileID.Mud or TileID.JungleGrass)) {
					continue;
				}
				Plan p = MakePlan(rand, x, y);
				if (Fits(p, retrofit, care) && FindPassage(p, care)) {
					chosen = p;
				}
			}
			if (chosen == null && jungle && from <= Care.Jungle) {
				care = Care.Jungle;
				chosen = Sweep(rand, retrofit, care, left, right, top, bottom);
			}
			if (chosen == null) {
				care = Care.Anywhere;
				chosen = Sweep(rand, retrofit, care, 80, Main.maxTilesX - 80, top, bottom);
			}
			if (chosen == null) {
				SafeLog.Warn("GrottoGarden.NoFit", "Grotto-Garden: no natural ground of {0} tiles was left for it anywhere underground.", Columns);
				return false;
			}
			Build(chosen, rand);
			int x0 = Math.Min(chosen.X(0), chosen.X(Columns - 1)), y0 = chosen.Y(CeilingTop);
			Rectangle inside = new(x0, y0, Columns, CeilingTop + 5);
			Rectangle stand = new(Math.Min(chosen.X(StandFrom), chosen.X(StandTo)), chosen.Y(Ground[StandFrom] - 1), StandTo - StandFrom + 1, 1);
			Rectangle way = Box(chosen.Passage);
			if (!retrofit) {
				GenVars.structures?.AddProtectedStructure(inside, Shell);
				GenVars.structures?.AddProtectedStructure(way, Shell);   // nothing that comes later may wall it in
			}
			result = new Result(inside, stand, way, chosen.Dir, care);
			SafeLog.Info("WorldGen.GrottoGarden", $"Grotto-Garden: at ({inside.X}, {inside.Y}), {inside.Width} x {inside.Height}, its way in {chosen.Passage.Count / PassageHeight} tiles long, stage {care}{(retrofit ? " (an older world)" : "")}.");
			return true;
		}

		private static Rectangle Box(HashSet<Point> cells) {
			int x0 = int.MaxValue, y0 = int.MaxValue, x1 = int.MinValue, y1 = int.MinValue;
			foreach (Point q in cells) {
				x0 = Math.Min(x0, q.X);
				y0 = Math.Min(y0, q.Y);
				x1 = Math.Max(x1, q.X);
				y1 = Math.Max(y1, q.Y);
			}
			return cells.Count == 0 ? default : new Rectangle(x0, y0, x1 - x0 + 1, y1 - y0 + 1);
		}

		/// <summary>The last stages: every place on a <see cref="SweepX"/> x <see cref="SweepY"/> grid of the span is weighed by what it holds (air,
		/// water and what isn't mud count against it), the <see cref="SweepBest"/> best are planned in earnest, and the first with a way to a cave
		/// is taken; when none has one, the best of them gets a way in that ends in the ground. Null when no place is natural ground.</summary>
		private static Plan Sweep(UnifiedRandom rand, bool retrofit, Care care, int left, int right, int top, int bottom) {
			List<(int Cost, int X, int Floor)> places = new();
			for (int x = left; x <= right; x += SweepX) {
				for (int floor = top + CeilingTop; floor < bottom; floor += SweepY) {
					Rectangle box = Footprint(x, floor);
					int cost = 0;
					for (int i = box.Left; i < box.Right && cost >= 0; i += 3) {
						for (int j = box.Top; j < box.Bottom; j += 3) {
							if (!TileSafety.TryGetTile(i, j, out Tile t, TileSafety.EditMargin + 4) || !Natural(t)) {
								cost = -1;
								break;
							}
							cost += SolidCell(t) ? t.TileType is TileID.Mud or TileID.JungleGrass ? 0 : 1 : t.LiquidAmount > 0 ? 4 : 2;
						}
					}
					if (cost >= 0) {
						places.Add((cost, x, floor));
					}
				}
			}
			places.Sort();
			Plan shut = null;
			for (int k = 0; k < places.Count && k < SweepBest; k++) {
				if (!Free(Footprint(places[k].X, places[k].Floor), retrofit)) {
					continue;
				}
				Plan p = MakePlan(rand, places[k].X, places[k].Floor);
				if (!Fits(p, retrofit, care)) {
					continue;
				}
				if (FindPassage(p, care)) {
					return p;
				}
				p.Passage.Clear();
				if (shut == null && FindPassage(p, care, blind: true)) {
					shut = p;
				}
			}
			return shut;
		}

		/// <summary>The underground jungle's span: the outermost columns with <c>8</c> jungle grass tiles or more (a column in four read).</summary>
		private static bool JungleColumns(int top, int bottom, out int left, out int right) {
			left = int.MaxValue;
			right = -1;
			for (int x = 80; x < Main.maxTilesX - 80; x += 4) {
				int grass = 0;
				for (int y = top; y < bottom && grass < 8; y++) {
					Tile t = Main.tile[x, y];
					grass += t.HasTile && t.TileType == TileID.JungleGrass ? 1 : 0;
				}
				if (grass >= 8) {
					left = Math.Min(left, x);
					right = Math.Max(right, x);
				}
			}
			return right - left > Columns;
		}

		private static void Build(Plan p, UnifiedRandom rand) {
			// 1. the lining: mud, whole (what was cut in two, a pot or a stalactite, goes with all of itself)
			foreach (Point q in p.Lining) {
				if (!p.Passage.Contains(q)) {
					Clear(q);
					Solid(q, TileID.Mud);
				}
			}
			// 2. the inside: air, water in the pool, walls of leaves with flowers in them
			double a = rand.NextDouble() * Math.Tau, b = rand.NextDouble() * Math.Tau;
			foreach (Point q in p.Open) {
				Clear(q);
				Tile t = Main.tile[q.X, q.Y];
				double leaf = Math.Sin(a + q.X * 0.42) + Math.Sin(b + q.Y * 0.5) + Math.Sin((q.X + q.Y) * 0.27 + a);
				t.WallType = leaf > 1.15 ? WallID.FlowerUnsafe : leaf < -1.5 ? WallID.GrassUnsafe : WallID.JungleUnsafe;
				bool water = q.Y >= p.Floor;
				t.LiquidType = LiquidID.Water;
				t.LiquidAmount = water ? byte.MaxValue : (byte)0;
			}
			// 3. the way in: nothing loose over it
			foreach (Point q in p.Passage) {
				Clear(q);
				Tile t = Main.tile[q.X, q.Y];
				t.WallType = WallID.JungleUnsafe;
				t.LiquidAmount = 0;
			}
			foreach (Point q in p.Passage) {
				for (int dx = -1; dx <= 1; dx++) {
					for (int dy = -2; dy <= 1; dy++) {
						Point n = new(q.X + dx, q.Y + dy);
						if (!p.Passage.Contains(n) && !p.Open.Contains(n) && TileSafety.TryGetTile(n.X, n.Y, out Tile t) && SolidCell(t)
							&& (dy != 0 && Math.Abs(dx) == 0 || TileID.Sets.Falling[t.TileType])) {
							Solid(n, TileID.Mud);                 // its floor and roof: mud, so that grass grows along it
						}
					}
				}
			}
			// 4. the lip the waterfall runs over: a notch of water behind half a block, on a ledge from the far wall
			for (int i = FallColumn; i < Columns; i++) {
				Solid(new Point(p.X(i), p.Y(FallLevel - 1)), TileID.Mud);
				for (int level = FallLevel + 1; level < p.Ceiling[i]; level++) {
					if (i > FallColumn + 1) {
						Solid(new Point(p.X(i), p.Y(level)), TileID.Mud);
					}
				}
			}
			for (int i = FallColumn + 2; i < Columns; i++) {
				Solid(new Point(p.X(i), p.Y(FallLevel)), TileID.Mud);
			}
			Solid(new Point(p.X(FallColumn), p.Y(FallLevel)), TileID.Mud);
			Tile lip = Main.tile[p.X(FallColumn), p.Y(FallLevel)];
			lip.IsHalfBlock = true;
			Tile spring = Main.tile[p.X(FallColumn + 1), p.Y(FallLevel)];
			spring.HasTile = false;
			spring.LiquidType = LiquidID.Water;
			spring.LiquidAmount = byte.MaxValue;
			// 5. grass wherever its mud meets the open
			HashSet<Point> edge = new();
			foreach (HashSet<Point> part in new[] { p.Open, p.Passage }) {
				foreach (Point q in part) {
					for (int dx = -1; dx <= 1; dx++) {
						for (int dy = -1; dy <= 1; dy++) {
							edge.Add(new Point(q.X + dx, q.Y + dy));
						}
					}
				}
			}
			foreach (Point q in edge) {
				if (TileSafety.TryGetTile(q.X, q.Y, out Tile t) && t.HasTile && t.TileType == TileID.Mud && Exposed(q)) {
					t.TileType = TileID.JungleGrass;
				}
			}
			WorldGen.RangeFrame(p.Cx - Half - 6, p.Y(CeilingTop) - 6, p.Cx + Half + 6, p.Floor + 9);
			// 6. its walls and vault lose their corners; its floor and the vines' holds stay square: nothing grows on a slope
			foreach (Point q in edge) {
				int column = (q.X - p.Cx) * p.Dir + Half;
				bool square = column is >= 0 and < Columns && (q.Y >= p.Y(Ground[column]) || p.Vine[column] != 0 && q.Y == p.Y(p.Ceiling[column]));
				if (!square && !p.Passage.Contains(new Point(q.X, q.Y - 1)) && Math.Abs(q.Y - p.Y(FallLevel)) > 1 && SolidCell(Main.tile[q.X, q.Y])) {
					Tile.SmoothSlope(q.X, q.Y, applyToNeighbors: false);
				}
			}
			Plant(p, rand);
			WorldGen.RangeFrame(p.Cx - Half - 6, p.Y(CeilingTop) - 6, p.Cx + Half + 6, p.Floor + 9);
			WorldGen.RangeFrame(Math.Min(p.X(Columns - 1), p.Mouth.X) - 3, Math.Min(p.Y(0), p.Mouth.Y) - 24, Math.Max(p.X(Columns - 1), p.Mouth.X) + 3, Math.Max(p.Y(0), p.Mouth.Y) + 24);
		}

		/// <summary>What grows in it: the bed's seven herbs, jungle plants, the pool's lilies and bamboo, vines and glowing vines.</summary>
		private static void Plant(Plan p, UnifiedRandom rand) {
			for (int k = 0; k <= BedTo - BedFrom; k++) {
				int x = p.X(BedFrom + k), y = p.Floor;
				Tile box = Main.tile[x, y];
				box.ClearTile();
				box.HasTile = true;
				box.TileType = TileID.PlanterBox;
				box.TileFrameX = 0;
				box.TileFrameY = (short)((k == 3 && WorldGen.crimson ? 3 : BoxStyles[k]) * 18);
				Solid(new Point(x, y + 1), TileID.Mud);
				Tile herb = Main.tile[x, y - 1];
				herb.ClearTile();
				herb.HasTile = true;
				herb.TileType = TileID.MatureHerbs;
				herb.TileFrameX = (short)(k * 18);
				herb.TileFrameY = 0;
			}
			for (int i = PoolFrom; i <= PoolTo; i++) {
				int x = p.X(i);
				if (i is PoolFrom + 1 or PoolFrom + 2) {
					Bamboo(x, p.Y(Ground[i]), p.Y(rand.Next(4, 8)));
				}
				else if (i is PoolTo - 2 or PoolTo - 4) {
					WorldGen.PlaceLilyPad(x, p.Floor);
				}
			}
			// the big leaves: one on each bank, and on the way in
			WorldGen.PlaceJunglePlant(p.X(FallColumn + 1), p.Y(Ground[FallColumn + 1]), TileID.PlantDetritus, rand.Next(12), 1);
			for (int i = 0; i < Columns; i++) {
				if (i is >= StandFrom and <= StandTo or >= BedFrom and <= BedTo or >= PoolFrom and <= PoolTo) {
					continue;                                     // the snail's mound is grazed bare
				}
				Grow(p.X(i), p.Y(Ground[i]), rand);
			}
			foreach (Point q in p.Passage) {
				if (rand.Next(3) != 0) {
					Grow(q.X, q.Y, rand);
				}
			}
			int glow = ModContent.TileType<GlowVineTile>();
			for (int i = 0; i < Columns; i++) {
				if (p.Vine[i] != 0) {
					Hang(p.X(i), p.Y(p.Ceiling[i] - 1), Math.Abs(p.Vine[i]), p.Vine[i] < 0 ? glow : TileID.JungleVines, rand);
				}
			}
			// and two at the passage's far end, to be seen from the cave
			for (int k = 0; k < 2; k++) {
				Point q = new(p.Mouth.X - p.Dir * (1 + 2 * k), p.Mouth.Y);
				while (p.Passage.Contains(new Point(q.X, q.Y - 1))) {
					q.Y--;
				}
				Hang(q.X, q.Y, 2, glow, rand);
			}
		}

		private static void Grow(int x, int y, UnifiedRandom rand) {
			if (!TileSafety.TryGetTile(x, y, out Tile t) || t.HasTile || t.LiquidAmount > 0 || !TileSafety.TryGetTile(x, y + 1, out Tile under) || !under.HasTile
				|| under.TileType != TileID.JungleGrass || under.IsHalfBlock || under.Slope != SlopeType.Solid) {
				return;
			}
			t.HasTile = true;
			bool tall = rand.Next(3) == 0;
			t.TileType = tall ? TileID.JunglePlants2 : TileID.JunglePlants;
			t.TileFrameX = (short)(rand.Next(8) * 18);            // never a spore or a Nature's Gift (144, 162)
			t.TileFrameY = 0;
		}

		/// <summary>A stalk from the pool's floor up through the water (vanilla's bamboo, <c>PlaceBamboo</c>'s tiles; framed with the rest).</summary>
		private static void Bamboo(int x, int bottom, int top) {
			for (int y = bottom; y >= top; y--) {
				if (!TileSafety.TryGetTile(x, y, out Tile t) || t.HasTile) {
					return;
				}
				t.HasTile = true;
				t.TileType = TileID.Bamboo;
				t.TileFrameX = t.TileFrameY = 0;
			}
		}

		private static void Hang(int x, int y, int length, int type, UnifiedRandom rand) {
			if (!TileSafety.TryGetTile(x, y - 1, out Tile above) || !SolidCell(above) || above.TileType != TileID.JungleGrass || above.BottomSlope) {
				return;
			}
			for (int k = 0; k < length; k++) {
				if (!TileSafety.TryGetTile(x, y + k, out Tile t) || t.HasTile || t.LiquidAmount > 0) {
					return;
				}
				t.HasTile = true;
				t.TileType = (ushort)type;
				t.TileFrameX = (short)(rand.Next(3) * 18);
				t.TileFrameY = 0;
			}
		}

		private static bool Exposed(Point q) {
			for (int dx = -1; dx <= 1; dx++) {
				for (int dy = -1; dy <= 1; dy++) {
					if (TileSafety.TryGetTile(q.X + dx, q.Y + dy, out Tile t) && !SolidCell(t)) {
						return true;
					}
				}
			}
			return false;
		}

		/// <summary>Empties a cell; an object there goes whole (its joined cells, at most a dozen).</summary>
		private static void Clear(Point q) {
			Tile t = Main.tile[q.X, q.Y];
			if (t.HasTile && Main.tileFrameImportant[t.TileType]) {
				int type = t.TileType, left = 12;
				Queue<Point> todo = new();
				todo.Enqueue(q);
				while (todo.Count > 0 && left > 0) {
					Point c = todo.Dequeue();
					if (!TileSafety.TryGetTile(c.X, c.Y, out Tile n) || !n.HasTile || n.TileType != type) {
						continue;
					}
					left--;
					n.HasTile = false;
					todo.Enqueue(new Point(c.X + 1, c.Y));
					todo.Enqueue(new Point(c.X - 1, c.Y));
					todo.Enqueue(new Point(c.X, c.Y + 1));
					todo.Enqueue(new Point(c.X, c.Y - 1));
				}
			}
			t.ClearTile();
			t.IsActuated = false;
		}

		private static void Solid(Point q, ushort type) {
			if (!TileSafety.TryGetTile(q.X, q.Y, out Tile t, TileSafety.EditMargin)) {
				return;
			}
			t.HasTile = true;
			t.TileType = type;
			t.Slope = SlopeType.Solid;
			t.IsHalfBlock = false;
			t.IsActuated = false;
			t.LiquidAmount = 0;
		}
	}
}
