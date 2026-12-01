using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.Tiles
{
	/// <summary>
	/// Coralstone: the ruins' stone overgrown with coral where the sea reached it.
	/// <para>Merges with the ruins' other blocks. Not a general placement tile: later world generation keeps off the
	/// ruins. </para>
	/// </summary>
	public class FundamentalCoralTile : CogpunkTile
	{
		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			RuinBlocks.Merge(Type);
			DustType = DustID.Stone;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(206, 74, 56), CreateMapEntryName());
			RegisterItemDrop(ModContent.ItemType<Items.FundamentalCoral>());
		}
	}
}
