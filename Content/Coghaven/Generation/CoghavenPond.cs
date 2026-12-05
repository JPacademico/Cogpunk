using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.Utilities;

namespace Cogpunk.Content.Coghaven.Generation
{
	/// <summary>
	/// The koi pond's jungle look (0.18.0, user: "the small pond water should look like jungle waters and spawn with some details
	/// (lily pads, water plants)"): its floor jungle grass; vanilla's jungle plants on it, short and tall (vanilla lets them
	/// stand in water: neither is on <c>WorldGen.PlaceTile</c>'s list of what water refuses, decompiled); lily pads on the
	/// surface (vanilla's <c>WorldGen.PlaceLilyPad</c>, decompiled: jungle grass under them makes them the jungle's, and it keeps
	/// them sparse, at most three within five tiles). The water is drawn as the jungle's while in Coghaven (<see
	/// cref="CoghavenWater"/>). Used by world generation (<see cref="CoghavenPass"/>) and by the retrofit of older worlds (<see
	/// cref="CoghavenGardenRetrofit"/>). Bounds-checked; a bounded pass over the pond's columns.
	/// </summary>
	internal static class CoghavenPond
	{
		public const int PlantOneIn = 2, TallPlantOneIn = 3, LilyPadOneIn = 2;

		/// <summary>Columns <paramref name="x0"/>..<paramref name="x1"/> of a pond whose water starts at row <paramref name="top"/>
		/// and whose floor is row <paramref name="floorY"/> (the row under the water).</summary>
		public static void Decorate(int x0, int x1, int top, int floorY, UnifiedRandom rand) {
			for (int x = x0; x <= x1; x++) {
				if (!TileSafety.TryGetTile(x, floorY, out Tile floor, TileSafety.EditMargin)) {
					continue;
				}
				floor.HasTile = true;
				floor.TileType = TileID.JungleGrass;
				floor.Slope = SlopeType.Solid;
				floor.IsHalfBlock = false;
				floor.LiquidAmount = 0;
			}
			for (int x = x0; x <= x1; x++) {
				if (rand.NextBool(PlantOneIn) && TileSafety.InWorld(x, floorY - 1, TileSafety.EditMargin)) {
					WorldGen.PlaceTile(x, floorY - 1, rand.NextBool(TallPlantOneIn) ? TileID.JunglePlants2 : TileID.JunglePlants, mute: true);
				}
			}
			for (int x = x0; x <= x1; x++) {
				if (rand.NextBool(LilyPadOneIn) && TileSafety.InWorld(x, top + 1, TileSafety.EditMargin)) {
					WorldGen.PlaceLilyPad(x, top + 1);
				}
			}
		}
	}
}
