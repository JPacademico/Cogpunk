using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.Tiles
{
	/// <summary>
	/// Rubble: the collapses that close the Fundamental Ruins' tunnels. Broken stone with dark gaps, ragged where it
	/// shows, so a collapse reads at a glance; the glyphs clear it (<see cref="FundamentalRuinsSystem"/>), and nothing else but the Drill Containment Unit (<see cref="GuardedTile"/>).
	/// Merges with the ruins' other blocks.
	/// </summary>
	public class FundamentalRubbleTile : GuardedTile
	{
		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			RuinBlocks.Merge(Type);
			DustType = DustID.Stone;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(42, 70, 66), CreateMapEntryName());
		}

		protected override bool Guarded(int i, int j) => true;
	}
}
