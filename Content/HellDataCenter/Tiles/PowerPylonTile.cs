using System;
using System.Collections.Generic;
using System.Linq;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.HellDataCenter.Coils;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.DataStructures;
using Terraria.Enums;
using Terraria.GameContent.Drawing;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Content.HellDataCenter.Tiles
{
	/// <summary>
	/// The Tesla coils (until 0.99.0 masts with a ball on them; the name is the one worlds are saved with). What one does is its <see cref="TeslaCoilEntity"/>'s, what is seen of its charge <see cref="TeslaCoilArt"/>'s.
	/// <para>The data center's own (<see cref="CenterSystem.OwnCoil"/>) are traps of the place: nothing takes them away, the Drill Containment Unit neither. One a player has set down (<see cref="TeslaCoil"/>), there or anywhere else, is furniture: it needs a floor three
	/// tiles wide, and a pickaxe picks it up again. That one is an artifact (0.102.0), one to a world: standing, it counts as the world's (<see cref="ArtifactSystem.AuditWorldAndPlayers"/>), and taken up it is the very same one.</para>
	/// </summary>
	public class PowerPylonTile : CenterThing
	{
		public const int Wide = 3, Tall = 9;

		public override int Columns => Wide;
		public override int RowsTall => Tall;
		protected override Color MapColor => new(223, 185, 78);

		private static void TopLeft(int i, int j, out int left, out int top) {
			Tile tile = Main.tile[i, j];
			left = i - tile.TileFrameX / 18 % Wide;
			top = j - tile.TileFrameY / 18 % Tall;
		}

		/// <summary>Only the coils the building came with.</summary>
		protected override bool Guarded(int i, int j) {
			TopLeft(i, j, out int left, out int top);
			return base.Guarded(i, j) && CenterSystem.OwnCoil(left, top);
		}

		protected override bool Fixed(int i, int j) => true;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			Main.tileLavaDeath[Type] = false;
			TileObjectData.newTile.Width = Wide;
			TileObjectData.newTile.Height = Tall;
			TileObjectData.newTile.Origin = new Point16(1, Tall - 1);
			TileObjectData.newTile.CoordinateHeights = Enumerable.Repeat(16, Tall).ToArray();
			TileObjectData.newTile.CoordinateWidth = 16;
			TileObjectData.newTile.CoordinatePadding = 2;
			TileObjectData.newTile.UsesCustomCanPlace = true;
			TileObjectData.newTile.StyleHorizontal = true;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.newTile.AnchorBottom = new AnchorData(AnchorType.SolidTile | AnchorType.SolidWithTop | AnchorType.SolidSide, Wide, 0);
			TileObjectData.newTile.HookPostPlaceMyPlayer = ModContent.GetInstance<TeslaCoilEntity>().Generic_HookPostPlaceMyPlayer;
			TileObjectData.addTile(Type);
		}

		/// <summary>The building's own are never looked at again (its builder set them down whole); any other falls with its floor.</summary>
		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) => !Guarded(i, j);

		public override bool CanDrop(int i, int j) => !Guarded(i, j);

		/// <summary>A new item has an id of its own, and the world lets only one id be: the coil that is taken up gets the one it was set down with.</summary>
		public override IEnumerable<Item> GetItemDrops(int i, int j) {
			Item coil = new(ModContent.ItemType<TeslaCoil>());
			ulong id = ArtifactSystem.GetOwnerId(ArtifactSystem.IndexOf(coil.type));
			if (id != 0UL && coil.TryGetGlobalItem(out ArtifactGlobalItem mark)) {
				mark.InstanceId = id;
			}
			yield return coil;
		}

		public override void KillMultiTile(int i, int j, int frameX, int frameY) => ModContent.GetInstance<TeslaCoilEntity>().Kill(i, j);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (column != 1 || row > 6) {
				return;
			}
			TopLeft(i, j, out int left, out int top);
			if (!TeslaCoilArt.TryCoil(left, top, out TeslaCoilEntity coil)) {
				return;
			}
			float heat = TeslaCoilArt.Heat(coil);
			Vector3 hue = TeslaBolt.Hue(coil.Fed).ToVector3();
			if (row >= 2) {                                         // a ring of glass a row, the lowest in the seventh
				float lit = TeslaCoilArt.RingLit(coil.Charge, 6 - row);
				(r, g, b) = (0.62f * hue.X * lit + 0.55f * heat, 0.62f * hue.Y * lit + 0.16f * heat, 0.62f * hue.Z * lit);
			}
			else if (coil.Full) {
				float k = Flicker(i, j, 17f);
				(r, g, b) = (1.1f * hue.X * k, 1.1f * hue.Y * k, 1.1f * hue.Z * k);
			}
		}

		public override void DrawEffects(int i, int j, SpriteBatch spriteBatch, ref TileDrawInfo drawData) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX == 0 && tile.TileFrameY == 0) {
				TeslaCoilArt.Saw(i, j);
				Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomNonSolid);
			}
		}

		public override void SpecialDraw(int i, int j, SpriteBatch spriteBatch) => TeslaCoilArt.Draw(spriteBatch, i, j);
	}
}
