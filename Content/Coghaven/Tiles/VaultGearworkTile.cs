using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Tiles
{
	/// <summary>
	/// Vault Gearwork: the Jade Vault's shell, Jadey's arena under the Main Hall: the island's bronze gearwork a
	/// shade darker, its gear rack inlaid with jade teeth, so the hardened shell reads apart from the breakable core
	/// round it.
	/// <para>Unbreakable, as the Fundamental Ruins' arena (<see
	/// cref="Secrets.Ruins.Tiles.FundamentalArenaBrickTile"/>), but for the Drill Containment Unit (<see cref="GuardedTile"/>); world generation can't clear it either; it drops nothing (no item). It merges with Bronze
	/// Gearwork both ways so the core and the shell meet as one clump.</para>
	/// </summary>
	public class VaultGearworkTile : GuardedTile
	{
		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			int gearwork = ModContent.TileType<BronzeGearworkTile>();
			Main.tileMerge[Type][gearwork] = true;
			Main.tileMerge[gearwork][Type] = true;
			DustType = DustID.Copper;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(114, 74, 27), CreateMapEntryName());
		}

		protected override bool Guarded(int i, int j) => true;
	}
}
