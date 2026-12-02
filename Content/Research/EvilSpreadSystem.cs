using System;
using Cogpunk.Core.Safety;
using Mono.Cecil.Cil;
using MonoMod.Cil;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	internal sealed class EvilSpreadSystem : ModSystem
	{
		private const int SpreadOneIn = 5;
		private static bool slowSpread = true;
		private static bool naturalUpdate;
		private static bool skipEvilGrass;

		public override void Load() {
			On_WorldGen.UpdateWorld_Inner += DuringWorldUpdate;
			On_WorldGen.SpreadInfectionToNearbyTile += SpreadInfection;
			On_WorldGen.UpdateWorld_GrassGrowth += UpdateGrassGrowth;
			On_WorldGen.SpreadGrass += SpreadGrass;
			On_WorldGen.SpreadDesertWalls += SpreadDesertWalls;
			IL_WorldGen.UpdateWorld_OvergroundTile += SlowGrassWalls;
			IL_WorldGen.UpdateWorld_UndergroundTile += SlowGrassWalls;
		}

		public override void PreUpdateWorld() {
			bool anyPlayer = false;
			foreach (Player player in Main.ActivePlayers) {
				anyPlayer = true;
				if (player.GetModPlayer<ResearchPlayer>().SlowEvilSpread) {
					slowSpread = true;
					return;
				}
			}
			slowSpread = !anyPlayer;
		}

		private static void DuringWorldUpdate(On_WorldGen.orig_UpdateWorld_Inner orig) {
			naturalUpdate = Main.netMode != NetmodeID.MultiplayerClient && !WorldGen.gen && !WorldGen.generatingWorld;
			try {
				orig();
			}
			finally {
				naturalUpdate = false;
			}
		}

		private static bool AllowSpread() => !naturalUpdate || !slowSpread || Main.rand.NextBool(SpreadOneIn);

		private static void SpreadInfection(On_WorldGen.orig_SpreadInfectionToNearbyTile orig, int x, int y, int conversionType, int range) {
			if (conversionType is not (BiomeConversionID.Corruption or BiomeConversionID.Crimson) || AllowSpread()) {
				orig(x, y, conversionType, range);
			}
		}

		private static bool IsEvilGrass(int type) => type is TileID.CorruptGrass or TileID.CrimsonGrass
			or TileID.CorruptJungleGrass or TileID.CrimsonJungleGrass;

		private static void UpdateGrassGrowth(On_WorldGen.orig_UpdateWorld_GrassGrowth orig, int i, int j,
			int minI, int maxI, int minJ, int maxJ, bool underground) {
			if (!naturalUpdate || !slowSpread || !TileSafety.TryGetTile(i, j, out Tile tile, 10)
				|| !IsEvilGrass(tile.TileType) || AllowSpread()) {
				orig(i, j, minI, maxI, minJ, maxJ, underground);
				return;
			}
			// Surface growth can try the same conversion twice. Share the roll across both calls.
			bool previous = skipEvilGrass;
			skipEvilGrass = true;
			try {
				orig(i, j, minI, maxI, minJ, maxJ, underground);
			}
			finally {
				skipEvilGrass = previous;
			}
		}

		private static void SpreadGrass(On_WorldGen.orig_SpreadGrass orig, int i, int j, int dirt, int grass, bool repeat, TileColorCache color) {
			if (!skipEvilGrass || !IsEvilGrass(grass)) {
				orig(i, j, dirt, grass, repeat, color);
			}
		}

		private static void SpreadDesertWalls(On_WorldGen.orig_SpreadDesertWalls orig, int wallDist, int i, int j) {
			if (naturalUpdate && slowSpread && TileSafety.TryGetTile(i, j, out Tile tile, 10)) {
				int wall = tile.WallType, type = tile.TileType;
				bool desert = WallID.Sets.Conversion.Sandstone[wall] || WallID.Sets.Conversion.HardenedSand[wall]
					|| (tile.HasTile && TileID.Sets.Conversion.Sandstone[type]);
				// Follow vanilla's conversion precedence when the source tile and wall have different infections.
				bool evil = WallID.Sets.Crimson[wall] || TileID.Sets.Crimson[type]
					|| (!(WallID.Sets.Hallow[wall] || TileID.Sets.Hallow[type]) && (WallID.Sets.Corrupt[wall] || TileID.Sets.Corrupt[type]));
				if (desert && evil && !AllowSpread()) {
					return;
				}
			}
			orig(wallDist, i, j);
		}

		private static void SlowGrassWalls(ILContext il) {
			PatchGrassWall(il, WallID.CorruptGrassUnsafe);
			PatchGrassWall(il, WallID.CrimsonGrassUnsafe);
		}

		private static void PatchGrassWall(ILContext il, int wall) {
			// The branch skips both the wall assignment and its tile-sync packet when vanilla found no infected source.
			var cursor = new ILCursor(il);
			if (!cursor.TryGotoNext(MoveType.Before,
				i => i.MatchBrfalse(out _), i => i.MatchLdsflda<Main>(nameof(Main.tile)),
				i => i.MatchLdloc(out _), i => i.MatchLdloc(out _), i => i.MatchCall<Tilemap>("get_Item"),
				i => i.MatchStloc(out _), i => i.MatchLdloca(out _), i => i.MatchCall<Tile>("get_wall"),
				i => i.MatchLdcI4(wall), i => i.OpCode == OpCodes.Stind_I2)) {
				SafeLog.Warn($"EvilSpread.{il.Method.Name}.{wall}", "Could not apply evil wall spread reduction in {0} for wall {1}.", il.Method.Name, wall);
				return;
			}
			cursor.EmitDelegate<Func<bool, bool>>(static canSpread => canSpread && AllowSpread());
		}
	}
}
