using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.Tiles
{
	/// <summary>
	/// The Hidden Grotto's shell (0.62.0, user: "make hidden grotto walls unbreakable so it can only be reached through the underwater
	/// tunel"): the rock round the grotto's chamber and its tunnel (<see cref="Generation.HiddenGrottoBuilder"/>'s liner, two cells
	/// round every carved cell) can't be broken, so the sea tunnel is the only way in.
	/// <para>It looks exactly like the natural ground it replaced (the grotto is hidden: a block that looks built would give it
	/// away): vanilla's own Stone sheet, framed and merged as Stone is (its merge rows copied in <see cref="Copy"/>), Stone's map
	/// colour (decompiled <c>MapHelper</c>: 128, 128, 128).</para>
	/// <para>Unbreakable, and not even the Drill Containment Unit takes it, as it does the dungeons (the user's: "it can only be reached through the underwater tunel"): no pickaxe, no explosion, no hammer, no actuator (vanilla's actuators ask
	/// <c>WorldGen.CanKillTile</c>), nothing replaces it, no slope; no conversion set, so no biome spread or Clentaminator turns it into
	/// a breakable block; world generation can't clear it. It drops nothing.</para>
	/// </summary>
	public class GrottoRockTile : ModTile
	{
		public override string Texture => "Terraria/Images/Tiles_" + TileID.Stone;

		public override void SetStaticDefaults() {
			Copy(Type, TileID.Stone);
			DustType = DustID.Stone;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(128, 128, 128));
		}

		/// <summary>The look and merges of <paramref name="vanilla"/> for <paramref name="type"/>, both ways, and the unbreakable
		/// block's sets.</summary>
		internal static void Copy(int type, int vanilla) {
			TileID.Sets.GeneralPlacementTiles[type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[type] = false;
			TileID.Sets.AvoidedByMeteorLanding[type] = true;             // a meteor asks nobody else, and would open it
			Main.tileSolid[type] = true;
			Main.tileBlockLight[type] = true;
			Main.tileMergeDirt[type] = Main.tileMergeDirt[vanilla];
			Main.tileStone[type] = Main.tileStone[vanilla];
			Main.tileSand[type] = false;                                    // never a falling block
			int count = TileLoader.TileCount;
			for (int t = 0; t < count; t++) {
				if (Main.tileMerge[vanilla][t]) {
					Main.tileMerge[type][t] = true;
				}
				if (Main.tileMerge[t][vanilla]) {
					Main.tileMerge[t][type] = true;
				}
			}
			Main.tileMerge[type][vanilla] = Main.tileMerge[vanilla][type] = true;
		}

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) {
			blockDamaged = false;
			return false;
		}

		public override bool CanExplode(int i, int j) => false;

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => false;

		public override bool Slope(int i, int j) => false;

		/// <summary>Nor what breaks tiles without asking first (<c>WorldGen.KillTile</c> itself asks nobody).</summary>
		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) => fail = true;

		public override bool CanDrop(int i, int j) => false;
	}

	/// <summary>The grotto's shell by the sea (<see cref="GrottoRockTile"/>): vanilla's Hardened Sand sheet and merges, its map
	/// colour (212, 192, 100), unbreakable.</summary>
	public class GrottoSandTile : ModTile
	{
		public override string Texture => "Terraria/Images/Tiles_" + TileID.HardenedSand;

		public override void SetStaticDefaults() {
			GrottoRockTile.Copy(Type, TileID.HardenedSand);
			Main.tileMerge[Type][ModContent.TileType<GrottoRockTile>()] = Main.tileMerge[ModContent.TileType<GrottoRockTile>()][Type] = true;
			Main.tileMerge[Type][TileID.Sand] = Main.tileMerge[TileID.Sand][Type] = true;
			Main.tileMerge[Type][TileID.Sandstone] = Main.tileMerge[TileID.Sandstone][Type] = true;
			DustType = DustID.Sand;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(212, 192, 100));
		}

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) {
			blockDamaged = false;
			return false;
		}

		public override bool CanExplode(int i, int j) => false;

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => false;

		public override bool Slope(int i, int j) => false;

		/// <summary>Nor what breaks tiles without asking first (<c>WorldGen.KillTile</c> itself asks nobody).</summary>
		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) => fail = true;

		public override bool CanDrop(int i, int j) => false;
	}
}
