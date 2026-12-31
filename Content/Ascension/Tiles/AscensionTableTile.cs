using Cogpunk.Content.Ascension.Items;
using Cogpunk.Content.Ascension.UI;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.Enums;
using Terraria.GameContent.ObjectInteractions;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Content.Ascension.Tiles
{
	/// <summary>
	/// The Ascension Table: a stone altar of the cult's with a ring of brass turning over it round a floating orb, 4x3 tiles. A right click opens its window (<see cref="AscensionUISystem.Toggle"/>), and the Hollow and Cleansing Orbs are
	/// made at it. Animated like the Combinator: <see cref="Frames"/> frames on a <see cref="FrameHeight"/> px stride, its lights on a _Glow sheet drawn full-bright.
	/// </summary>
	public class AscensionTableTile : CogpunkTile
	{
		public const int Width = 4, Height = 3, Frames = 8, TicksPerFrame = 6, FrameHeight = 56;       // 16 + 2 + 16 + 2 + 18 + 2

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLavaDeath[Type] = false;
			Main.tileLighted[Type] = true;
			TileID.Sets.HasOutlines[Type] = true;
			TileID.Sets.DisableSmartCursor[Type] = true;
			TileID.Sets.IgnoredByNpcStepUp[Type] = true;
			DustType = DustID.Stone;
			AnimationFrameHeight = FrameHeight;

			TileObjectData.newTile.CopyFrom(TileObjectData.Style3x3);
			TileObjectData.newTile.Width = Width;
			TileObjectData.newTile.Origin = new Point16(1, Height - 1);
			TileObjectData.newTile.CoordinateHeights = new[] { 16, 16, 18 };
			TileObjectData.newTile.AnchorBottom = new AnchorData(AnchorType.SolidTile | AnchorType.SolidWithTop | AnchorType.SolidSide, Width, 0);
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.addTile(Type);

			AddMapEntry(new Color(124, 96, 178), CreateMapEntryName());
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() => glow = null;

		public override bool HasSmartInteract(int i, int j, SmartInteractScanSettings settings) => true;

		public override void NumDust(int i, int j, bool fail, ref int num) => num = fail ? 1 : 3;

		public override void AnimateTile(ref int frame, ref int frameCounter) {
			if (++frameCounter >= TicksPerFrame) {
				frameCounter = 0;
				frame = (frame + 1) % Frames;
			}
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) => (r, g, b) = (0.30f, 0.22f, 0.46f);

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (glow?.IsLoaded != true) {
				return;
			}
			Tile tile = Main.tile[i, j];
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange);
			int tall = tile.TileFrameY % FrameHeight == 36 ? 18 : 16;
			spriteBatch.Draw(glow.Value, new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y + 2) + zero, new Rectangle(tile.TileFrameX, tile.TileFrameY + Main.tileFrame[Type] * FrameHeight, 16, tall), Color.White);
		}

		/// <summary>The table's upper left tile from any of its tiles.</summary>
		public static Point TopLeft(int i, int j) {
			Tile tile = Main.tile[i, j];
			return new Point(i - tile.TileFrameX / 18 % Width, j - tile.TileFrameY % FrameHeight / 18);
		}

		public override bool RightClick(int i, int j) {
			AscensionUISystem.Toggle(TopLeft(i, j));
			return true;
		}

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = ModContent.ItemType<AscensionTable>();
		}
	}
}
