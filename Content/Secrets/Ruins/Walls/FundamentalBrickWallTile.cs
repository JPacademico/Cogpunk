using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.Walls
{
	/// <summary>A wall of the Fundamental Ruins: there nothing takes it but the Drill Containment Unit (0.100.0; until then a hammer did, and with four of them a brick nobody could take up again), in the Hidden Grotto not even that;
	/// anywhere else it is a wall like any other.</summary>
	public abstract class RuinWall : GuardedWall
	{
		protected override bool Guarded(int i, int j) => FundamentalRuinsSystem.Guards(i, j);

		protected override bool Fixed(int i, int j) => !FundamentalRuinsSystem.ContainsTile(new Point(i, j));
	}

	/// <summary>The Fundamental Ruins' brick wall: the bond a step darker than the blocks.</summary>
	public class FundamentalBrickWallTile : RuinWall
	{
		public override void SetStaticDefaults() {
			Main.wallHouse[Type] = true;
			DustType = DustID.Stone;
			AddMapEntry(new Color(23, 52, 48));
			RegisterItemDrop(ModContent.ItemType<Items.FundamentalBrickWall>());
		}
	}
}
