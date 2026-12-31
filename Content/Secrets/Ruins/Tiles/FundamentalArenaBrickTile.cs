using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.Tiles
{
	/// <summary>
	/// Ancient Brick: the Fundamental Ruins' arena, slate ashlar with verdigris in its joints, an older and harder
	/// stone than the ruins' brick (it reads as different on purpose).
	/// <para>Unbreakable, but for the Drill Containment Unit (<see cref="GuardedTile"/>); world generation can't clear it either; it drops nothing. Merges with the ruins' other blocks (<see
	/// cref="RuinBlocks.Merge"/>).</para>
	/// </summary>
	public class FundamentalArenaBrickTile : GuardedTile
	{
		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			RuinBlocks.Merge(Type);
			DustType = DustID.Stone;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(61, 66, 78), CreateMapEntryName());
		}

		protected override bool Guarded(int i, int j) => true;
	}
}
