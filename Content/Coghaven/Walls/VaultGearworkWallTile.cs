using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Walls
{
	/// <summary>
	/// Vault Gearwork Wall: the Jade Vault's back wall: a hammer strikes it and nothing happens, no explosion and no other
	/// wall takes its place, only the Drill Containment Unit does (<see cref="GuardedWall"/>), and it drops nothing.
	/// </summary>
	public class VaultGearworkWallTile : GuardedWall
	{
		public override void SetStaticDefaults() {
			Main.wallHouse[Type] = true;
			DustType = DustID.Copper;
			AddMapEntry(new Color(61, 40, 18));
		}

		protected override bool Guarded(int i, int j) => true;

		public override bool Drop(int i, int j, ref int type) => false;
	}
}
