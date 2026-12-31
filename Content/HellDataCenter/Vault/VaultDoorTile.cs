using Cogpunk.Content.HellDataCenter.Tiles;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Drawing;
using Terraria.ID;

namespace Cogpunk.Content.HellDataCenter.Vault
{
	/// <summary>The blast door before the room with the highest locker (<see cref="CoilVault"/>): solid, and nothing takes it away, the Drill Containment Unit neither; it goes up when the building's six coils have fed.</summary>
	public class VaultDoorTile : CenterThing
	{
		public const int Wide = 2, Tall = 5;

		public override int Columns => Wide;
		public override int RowsTall => Tall;
		protected override Color MapColor => new(223, 185, 78);

		protected override bool Fixed(int i, int j) => true;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			Main.tileLavaDeath[Type] = false;
			TileID.Sets.DrawsWalls[Type] = true;                          // as a shut door of vanilla's
			TileID.Sets.NotReallySolid[Type] = true;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) => (r, g, b) = CoilVault.FedCount > 0 ? (0.10f, 0.22f, 0.02f) : (0.04f, 0.08f, 0.14f);

		public override void DrawEffects(int i, int j, SpriteBatch spriteBatch, ref TileDrawInfo drawData) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX == 0 && tile.TileFrameY == 0) {
				Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomSolid);
			}
		}

		public override void SpecialDraw(int i, int j, SpriteBatch spriteBatch) => CoilVault.DrawLamps(spriteBatch, i, j);
	}
}
