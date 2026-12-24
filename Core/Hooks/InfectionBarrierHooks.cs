using System;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Columns of the world the Corruption and the Crimson can't spread into, at any depth (0.63.0, for the Brazilian plum tree,
	/// <c>Content/Secrets/Umbuzeiro</c>: "this tree should stop evil biome spreading past it ... including on a straight line down
	/// across the whole underground"). Content sets the bands; vanilla spreads only where the world updates (the server, or a
	/// single player: decompiled <c>WorldGen.UpdateWorld</c>), so the bands live there and are cleared with the world.
	/// </summary>
	public static class InfectionBarrier
	{
		public const int MaxBands = 64;
		private static readonly int[] lo = new int[MaxBands], hi = new int[MaxBands];

		public static int Count { get; private set; }

		public static void Clear() => Count = 0;

		/// <summary>Protects columns <paramref name="x0"/> to <paramref name="x1"/> (either order), clamped to the world.</summary>
		public static void Add(int x0, int x1) {
			if (Count >= MaxBands) {
				SafeLog.Warn("InfectionBarrier.Full", "Evil-spread barrier: more than {0} bands; the rest are ignored.", MaxBands);
				return;
			}
			if (x1 < x0) {
				(x0, x1) = (x1, x0);
			}
			lo[Count] = Math.Max(0, x0);
			hi[Count] = Math.Min(Main.maxTilesX - 1, x1);
			Count++;
		}

		public static bool Protects(int x) {
			for (int k = 0; k < Count; k++) {
				if (x >= lo[k] && x <= hi[k]) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Whether any column from <paramref name="x0"/> to <paramref name="x1"/> is protected.</summary>
		public static bool Reaches(int x0, int x1) {
			for (int k = 0; k < Count; k++) {
				if (x1 >= lo[k] && x0 <= hi[k]) {
					return true;
				}
			}
			return false;
		}
	}

	/// <summary>
	/// Keeps the Corruption and the Crimson out of <see cref="InfectionBarrier"/>'s columns, and nothing else: the Hallow, player
	/// conversions (powders, the Clentaminator) and world generation are untouched (user, 0.63.1: "the tree should also block
	/// hardmode evil stripe but it should not affect hallow biome only crimson and corruption"). The paths, from the decompiled
	/// <c>WorldGen</c> (tModLoader v2026.08):
	/// <list type="bullet">
	/// <item>Hardmode's evil stripe: <c>smCallBack</c>'s "Hardmode Evil" pass runs <c>GERunner(..., good: false)</c>, which asks
	/// <c>TileLoader.Convert</c> and <c>WallLoader.Convert</c> before converting each tile and wall of its swath (vanilla's own
	/// conversion runs only when they return true). A veto registered for every tile and wall type, for the Corruption and the
	/// Crimson conversions only (<c>RegisterConversion</c>; the Hallow's conversion never asks it), refuses a protected column
	/// while that runner works on this thread.</item>
	/// <item>Hardmode's spread: <c>hardUpdateWorld</c> calls <c>SpreadInfectionToNearbyTile</c>, which converts a random tile
	/// within <c>range</c> through <c>WorldGen.Convert</c> and so through the same veto, armed only inside that call: a source
	/// by the line still spreads away from it.</item>
	/// <item>Grass, before Hardmode too: <c>UpdateWorld_GrassGrowth</c> calls <c>SpreadGrass(k, l, dirt, grass)</c> for each
	/// neighbour of a grass tile; corrupt and crimson grass (23, 199) spread onto dirt, their jungle grasses (661, 662) onto mud.
	/// Skipped when the grass is an evil one and its target column is protected.</item>
	/// <item>Walls: <c>UpdateWorld_OvergroundTile</c> and <c>UpdateWorld_UndergroundTile</c> turn a grass wall within two tiles of
	/// an evil source corrupt or crimson, and (<c>SpreadDesertWalls</c>) a sand wall evil, writing the wall directly. Around an
	/// evil source by a protected column the walls in reach are noted before the update and a protected one that turned evil
	/// gets its wall back after it (a fixed 5 x 5 buffer); a wall that turned hallowed stays.</item>
	/// </list>
	/// Hardmode's cave-wall decoration ("Hardmode Walls") only paints around evil blocks already there, so it is left alone.
	/// Detours and conversion vetoes (no tModLoader hook vetoes a spread in 1.4.4): if the detours can't be made the barrier is
	/// off and evil spreads as in vanilla; if the vetoes can't be registered the stripe goes through and a spread near the line
	/// is skipped whole (the 0.63.0 way).
	/// </summary>
	public sealed class InfectionBarrierHooks : ModSystem
	{
		private const int Reach = 2, Side = 2 * Reach + 1;      // the wall spreads' targets: two tiles each way

		private static bool hooked, vetoes, natural, noting;
		private static volatile int stripeThread;                // the thread running Hardmode's evil stripe, 0 if none
		private static readonly ushort[] wallBefore = new ushort[Side * Side];
		private static readonly bool[] noted = new bool[Side * Side];
		private static readonly TileLoader.ConvertTile vetoTile = VetoTile;
		private static readonly WallLoader.ConvertWall vetoWall = VetoWall;

		public override void Load() {
			try {
				On_WorldGen.SpreadGrass += SpreadGrass;
				On_WorldGen.SpreadInfectionToNearbyTile += SpreadInfection;
				On_WorldGen.UpdateWorld_OvergroundTile += OvergroundTile;
				On_WorldGen.UpdateWorld_UndergroundTile += UndergroundTile;
				On_WorldGen.GERunner += GERunner;
				hooked = true;
			}
			catch (Exception e) {
				SafeLog.Warn("InfectionBarrier.Hook", "Evil-spread barrier: the hooks failed ({0}); evil spreads as in vanilla.", e.Message);
			}
		}

		/// <summary>The vetoes, once every tile and wall type exists (<c>RegisterConversion</c> refuses a call during loading).</summary>
		public override void PostSetupContent() {
			if (!hooked) {
				return;
			}
			try {
				for (int t = 0; t < TileLoader.TileCount; t++) {
					TileLoader.RegisterConversion(t, BiomeConversionID.Corruption, vetoTile);
					TileLoader.RegisterConversion(t, BiomeConversionID.Crimson, vetoTile);
				}
				for (int w = 0; w < WallLoader.WallCount; w++) {
					WallLoader.RegisterConversion(w, BiomeConversionID.Corruption, vetoWall);
					WallLoader.RegisterConversion(w, BiomeConversionID.Crimson, vetoWall);
				}
				vetoes = true;
			}
			catch (Exception e) {
				SafeLog.Warn("InfectionBarrier.Veto", "Evil-spread barrier: the conversion vetoes failed ({0}); Hardmode's evil stripe isn't blocked.", e.Message);
			}
		}

		public override void Unload() {
			if (hooked) {
				On_WorldGen.SpreadGrass -= SpreadGrass;
				On_WorldGen.SpreadInfectionToNearbyTile -= SpreadInfection;
				On_WorldGen.UpdateWorld_OvergroundTile -= OvergroundTile;
				On_WorldGen.UpdateWorld_UndergroundTile -= UndergroundTile;
				On_WorldGen.GERunner -= GERunner;
				hooked = false;
			}
			vetoes = false;                                       // tModLoader drops the conversion tables itself
			InfectionBarrier.Clear();
		}

		public override void ClearWorld() {
			InfectionBarrier.Clear();
			natural = false;
		}

		private static bool Active => InfectionBarrier.Count > 0 && !WorldGen.gen;

		private static bool IsEvilConversion(int conversionType) =>
			conversionType == BiomeConversionID.Corruption || conversionType == BiomeConversionID.Crimson;

		private static bool IsEvilGrass(int type) =>
			type == TileID.CorruptGrass || type == TileID.CrimsonGrass || type == TileID.CorruptJungleGrass || type == TileID.CrimsonJungleGrass;

		private static bool IsEvilWall(int wall) =>
			wall >= 0 && wall < WallID.Sets.Corrupt.Length && (WallID.Sets.Corrupt[wall] || WallID.Sets.Crimson[wall]);

		// ---- the vetoes (registered for the Corruption and the Crimson only) ----

		/// <summary>Whether a Corruption or Crimson conversion at column <paramref name="i"/> is refused: inside a natural spread
		/// (the main thread) or the evil stripe's runner (its own thread), in a protected column.</summary>
		private static bool Refuses(int i) {
			if (!natural) {
				int stripe = stripeThread;
				if (stripe == 0 || stripe != Environment.CurrentManagedThreadId) {
					return false;
				}
			}
			return InfectionBarrier.Protects(i);
		}

		private static bool VetoTile(int i, int j, int type, int conversionType) => !Refuses(i);

		private static bool VetoWall(int i, int j, int type, int conversionType) => !Refuses(i);

		// ---- the detours ----

		private static void SpreadGrass(On_WorldGen.orig_SpreadGrass orig, int i, int j, int dirt, int grass, bool repeat, TileColorCache color) {
			if (Active && IsEvilGrass(grass) && InfectionBarrier.Protects(i)) {
				return;
			}
			orig(i, j, dirt, grass, repeat, color);
		}

		private static void SpreadInfection(On_WorldGen.orig_SpreadInfectionToNearbyTile orig, int x, int y, int conversionType, int range) {
			if (!Active || !IsEvilConversion(conversionType) || !InfectionBarrier.Reaches(x - range, x + range)) {
				orig(x, y, conversionType, range);
				return;
			}
			if (!vetoes) {
				return;                                           // no vetoes: the whole spread skipped by the line
			}
			bool was = natural;
			natural = true;
			try {
				orig(x, y, conversionType, range);
			}
			finally {
				natural = was;
			}
		}

		/// <summary>Hardmode's stripe: the evil runner works with the vetoes armed on its thread (<c>smCallBack</c> runs on a
		/// worker thread, the world keeps updating on the main one).</summary>
		private static void GERunner(On_WorldGen.orig_GERunner orig, int i, int j, double speedX, double speedY, bool good) {
			if (good || !vetoes || InfectionBarrier.Count == 0) {
				orig(i, j, speedX, speedY, good);
				return;
			}
			int was = stripeThread;
			stripeThread = Environment.CurrentManagedThreadId;
			try {
				orig(i, j, speedX, speedY, good);
			}
			finally {
				stripeThread = was;
			}
		}

		private static void OvergroundTile(On_WorldGen.orig_UpdateWorld_OvergroundTile orig, int i, int j, bool checkNPCSpawns, int wallDist) {
			if (!NoteWalls(i, j)) {
				orig(i, j, checkNPCSpawns, wallDist);
				return;
			}
			try {
				orig(i, j, checkNPCSpawns, wallDist);
				UndoEvilWalls(i, j);
			}
			finally {
				noting = false;
			}
		}

		private static void UndergroundTile(On_WorldGen.orig_UpdateWorld_UndergroundTile orig, int i, int j, bool checkNPCSpawns, int wallDist) {
			if (!NoteWalls(i, j)) {
				orig(i, j, checkNPCSpawns, wallDist);
				return;
			}
			try {
				orig(i, j, checkNPCSpawns, wallDist);
				UndoEvilWalls(i, j);
			}
			finally {
				noting = false;
			}
		}

		/// <summary>When (<paramref name="i"/>, <paramref name="j"/>) is an evil tile or wall that can reach a protected column,
		/// notes the protected walls in reach (true: <see cref="UndoEvilWalls"/> must follow).</summary>
		private static bool NoteWalls(int i, int j) {
			if (noting || !Active || !WorldGen.AllowedToSpreadInfections || !InfectionBarrier.Reaches(i - Reach, i + Reach)
				|| !TileSafety.TryGetTile(i, j, out Tile source, 1)) {
				return false;
			}
			int type = source.TileType;
			bool evil = IsEvilWall(source.WallType)
				|| source.HasTile && type < TileID.Sets.Corrupt.Length && (TileID.Sets.Corrupt[type] || TileID.Sets.Crimson[type]);
			if (!evil) {
				return false;
			}
			bool any = false;
			for (int dx = -Reach; dx <= Reach; dx++) {
				bool guarded = InfectionBarrier.Protects(i + dx);
				for (int dy = -Reach; dy <= Reach; dy++) {
					int k = (dx + Reach) * Side + dy + Reach;
					if (guarded && TileSafety.TryGetTile(i + dx, j + dy, out Tile t, 1)) {
						noted[k] = true;
						wallBefore[k] = t.WallType;
						any = true;
					}
					else {
						noted[k] = false;
					}
				}
			}
			noting = any;
			return any;
		}

		/// <summary>A noted wall that turned corrupt or crimson gets its wall back (framed and sent, as vanilla sends the change).</summary>
		private static void UndoEvilWalls(int i, int j) {
			for (int dx = -Reach; dx <= Reach; dx++) {
				for (int dy = -Reach; dy <= Reach; dy++) {
					int k = (dx + Reach) * Side + dy + Reach;
					if (!noted[k]) {
						continue;
					}
					int x = i + dx, y = j + dy;
					Tile t = Main.tile[x, y];
					ushort was = wallBefore[k];
					if (t.WallType == was || !IsEvilWall(t.WallType) || IsEvilWall(was)) {
						continue;
					}
					t.WallType = was;
					WorldGen.SquareWallFrame(x, y);
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendTileSquare(-1, x, y);
					}
				}
			}
		}
	}
}
