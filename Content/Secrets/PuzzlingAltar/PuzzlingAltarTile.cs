using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent.Drawing;
using Terraria.GameContent.ObjectInteractions;
using Terraria.ID;
using Terraria.Localization;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>
	/// The Puzzling Altar (<see cref="PuzzlingAltarSystem"/>; art/secrets/altar): a table of the ruins' stone with a round bed in its top. Nothing takes it away, the Drill Containment Unit neither: it goes to dust by itself when its drawing is
	/// whole. A right click opens it (<see cref="AltarUISystem"/>).
	/// </summary>
	public class PuzzlingAltarTile : StructureThing
	{
		public const int Wide = 5, Tall = 3;

		public override int Columns => Wide;
		public override int RowsTall => Tall;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 16;
		protected override Color MapColor => new(124, 107, 224);

		protected override bool Guarded(int i, int j) => PuzzlingAltarSystem.Stands && !PuzzlingAltarSystem.Done;

		protected override bool Fixed(int i, int j) => true;

		/// <summary>Its picture ends one art pixel above its tiles: down by that much, its foot is on the floor.</summary>
		internal const int Sunk = 2;

		protected override int Lift(int i, int j) => -Sunk;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			TileID.Sets.HasOutlines[Type] = false;
			DustType = DustID.Stone;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) => (r, g, b) = (0.26f, 0.22f, 0.46f);

		public override bool HasSmartInteract(int i, int j, SmartInteractScanSettings settings) => true;

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = -1;
			player.cursorItemIconText = Language.GetTextValue(PuzzlingAltarSystem.TextKey + "Look");
		}

		public override bool RightClick(int i, int j) {
			AltarUISystem.Toggle();
			return true;
		}

		/// <summary>The quest's marker over it, as over every other quest's giver.</summary>
		public override void DrawEffects(int i, int j, SpriteBatch spriteBatch, ref Terraria.DataStructures.TileDrawInfo drawData) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX == 0 && tile.TileFrameY == 0) {
				Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomNonSolid);
			}
		}

		public override void SpecialDraw(int i, int j, SpriteBatch spriteBatch) => QuestMarkerRenderer.Draw(spriteBatch, i * 16f + Wide * 8f, j * 16f, i);

		// ---- set down and taken away by the quest alone -----------------------------------------------------------------------------------------------------------------

		/// <summary>All of it stands at <paramref name="at"/> (its upper left tile).</summary>
		internal static bool Whole(Point at) {
			int type = Terraria.ModLoader.ModContent.TileType<PuzzlingAltarTile>();
			for (int k = 0; k < Wide * Tall; k++) {
				if (!TileSafety.TryGetTile(at.X + k % Wide, at.Y + k / Wide, out Tile t) || !t.HasTile || t.TileType != type || t.TileFrameX != k % Wide * 18 || t.TileFrameY != k / Wide * 18) {
					return false;
				}
			}
			return true;
		}

		internal static void SetDown(Point at) {
			for (int k = 0; k < Wide * Tall; k++) {
				if (TileSafety.TryGetTile(at.X + k % Wide, at.Y + k / Wide, out Tile t, TileSafety.EditMargin)) {
					t.ClearTile();
					t.HasTile = true;
					t.TileType = (ushort)Terraria.ModLoader.ModContent.TileType<PuzzlingAltarTile>();
					t.TileFrameX = (short)(k % Wide * 18);
					t.TileFrameY = (short)(k / Wide * 18);
				}
			}
		}

		internal static void TakeAway(Point at) {
			int type = Terraria.ModLoader.ModContent.TileType<PuzzlingAltarTile>();
			for (int k = 0; k < Wide * Tall; k++) {
				if (TileSafety.TryGetTile(at.X + k % Wide, at.Y + k / Wide, out Tile t, TileSafety.EditMargin) && t.HasTile && t.TileType == type) {
					t.ClearTile();
				}
			}
		}
	}
}
