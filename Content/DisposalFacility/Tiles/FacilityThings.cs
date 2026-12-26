using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Tiles
{
	/// <summary>
	/// What stands in the Ancient Disposal Facility: a thing of <see cref="Columns"/> x <see cref="RowsTall"/> tiles, its kinds side by side on its
	/// sheet, its frames under each other, its lights on a _Glow sheet drawn full-bright. Only the facility's builder sets one down, and there nothing
	/// takes it away again (<see cref="FacilitySystem.Guards"/>); it is no object of vanilla's (no <c>TileObjectData</c>), so nothing checks what it stands on.
	/// </summary>
	public abstract class FacilityThing : CogpunkTile
	{
		private Asset<Texture2D> glow;

		public abstract int Columns { get; }
		public abstract int RowsTall { get; }
		protected virtual int Frames => 1;
		protected virtual int TicksPerFrame => 12;
		protected abstract Color MapColor { get; }

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLighted[Type] = true;
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			TileID.Sets.DisableSmartCursor[Type] = true;
			AnimationFrameHeight = RowsTall * 18;
			DustType = DustID.Iron;
			HitSound = SoundID.Tink;
			AddMapEntry(MapColor, CreateMapEntryName());
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) => false;

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) => !FacilitySystem.Guards(i, j);

		public override bool CanExplode(int i, int j) => !FacilitySystem.Guards(i, j);

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => !FacilitySystem.Guards(i, j);

		public override bool CanDrop(int i, int j) => false;

		public override void AnimateTile(ref int frame, ref int frameCounter) {
			if (Frames > 1 && ++frameCounter >= TicksPerFrame) {
				frameCounter = 0;
				frame = (frame + 1) % Frames;
			}
		}

		/// <summary>Its kind at a tile of it, and which tile of it that is.</summary>
		protected int Kind(Tile tile, out int column, out int row) {
			int x = tile.TileFrameX / 18;
			column = x % Columns;
			row = tile.TileFrameY / 18;
			return x / Columns;
		}

		/// <summary>How bright its lights are now (1: full).</summary>
		protected virtual float Brightness(int i, int j) => 1f;

		/// <summary>Px higher than its tile it is drawn.</summary>
		protected virtual int Lift(int i, int j) => 0;

		public override void SetDrawPositions(int i, int j, ref int width, ref int offsetY, ref int height, ref short tileFrameX, ref short tileFrameY) => offsetY -= Lift(i, j);

		/// <summary>Px along the sheet to the kind it looks like now.</summary>
		protected virtual int GlowShift => 0;

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (glow?.IsLoaded != true) {
				return;
			}
			Tile tile = Main.tile[i, j];
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange);
			spriteBatch.Draw(glow.Value, new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - Lift(i, j) - (int)Main.screenPosition.Y) + zero,
				new Rectangle(tile.TileFrameX + GlowShift, tile.TileFrameY + (Frames > 1 ? Main.tileFrame[Type] * AnimationFrameHeight : 0), 16, 16), Color.White * Brightness(i, j));
		}
	}

	/// <summary>Drums of waste: two standing, one that leaks, three stacked.</summary>
	public class WasteDrumTile : FacilityThing
	{
		public override int Columns => 2;
		public override int RowsTall => 2;
		protected override Color MapColor => new(205, 163, 63);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Kind(Main.tile[i, j], out _, out int row) == 1 && row == 1) {
				(r, g, b) = (0.08f, 0.34f, 0.05f);
			}
		}
	}

	/// <summary>Specimen tanks: something asleep in one, something looking out of another, and one broken from the inside.</summary>
	public class SpecimenTankTile : FacilityThing
	{
		public override int Columns => 3;
		public override int RowsTall => 5;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 14;
		protected override Color MapColor => new(30, 160, 6);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			int kind = Kind(Main.tile[i, j], out _, out int row);
			if (kind < 2 ? row is >= 1 and <= 3 : row == 4) {
				float k = kind < 2 ? 0.92f + 0.08f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.7f + i * 0.3f) : 0.5f;
				(r, g, b) = (0.13f * k, 0.50f * k, 0.08f * k);
			}
		}
	}

	/// <summary>Consoles whose screens still run, some of them.</summary>
	public class FacilityConsoleTile : FacilityThing
	{
		public override int Columns => 3;
		public override int RowsTall => 2;
		protected override int Frames => 2;
		protected override int TicksPerFrame => 30;
		protected override Color MapColor => new(102, 109, 123);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY == 0) {
				(r, g, b) = (0.12f, 0.42f, 0.12f);
			}
		}
	}

	/// <summary>The facility's signs. Pointed at, one says what it warns of.</summary>
	public class WarningSignTile : FacilityThing
	{
		public override int Columns => 2;
		public override int RowsTall => 2;
		protected override Color MapColor => new(223, 185, 78);

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = -1;
			player.cursorItemIconText = Language.GetTextValue($"Mods.Cogpunk.DisposalFacility.Sign{Kind(Main.tile[i, j], out _, out _) + 1}");
		}
	}

	/// <summary>Storage casks as tall as three people; one has split.</summary>
	public class WasteCaskTile : FacilityThing
	{
		public override int Columns => 4;
		public override int RowsTall => 5;
		protected override Color MapColor => new(140, 164, 132);

		protected override float Brightness(int i, int j) => 0.86f + 0.14f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.3f + j * 0.4f);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Kind(Main.tile[i, j], out int column, out _) == 1 && column == 2) {
				float k = Brightness(i, j);
				(r, g, b) = (0.14f * k, 0.46f * k, 0.04f * k);
			}
		}
	}

	/// <summary>An amber lamp in its cage, hanging. A few of them have a loose wire.</summary>
	public class CageLampTile : FacilityThing
	{
		public override int Columns => 1;
		public override int RowsTall => 1;
		protected override Color MapColor => new(255, 199, 90);

		/// <summary>Under a catwalk, up against its thin grating.</summary>
		protected override int Lift(int i, int j) => TileSafety.TryGetTile(i, j - 1, out Tile above) && above.HasTile && TileID.Sets.Platforms[above.TileType] ? 8 : 0;

		protected override float Brightness(int i, int j) {
			if ((i * 7 + j * 13) % 5 != 0) {
				return 1f;
			}
			int t = (int)(Main.GameUpdateCount / 4 + (uint)(i * 31)) % 90;      // out for a moment, twice, then on again
			return t is 3 or 4 or 9 or 40 ? 0.15f : 1f;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			float k = Brightness(i, j);
			(r, g, b) = (1.06f * k, 0.76f * k, 0.44f * k);
		}
	}

	/// <summary>
	/// The jungle's vines, grown into the facility's mouth: strands of 1x1 pieces that hang from a block or from the piece above, a flower at some tips. Withered
	/// once Plantera is dead. Cut like vanilla's vines.
	/// </summary>
	public class OvergrowthTile : CogpunkTile
	{
		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileCut[Type] = true;
			Main.tileNoFail[Type] = true;
			Main.tileLavaDeath[Type] = true;
			Main.tileNoAttach[Type] = true;
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			DustType = DustID.JungleGrass;
			HitSound = SoundID.Grass;
			AddMapEntry(new Color(74, 124, 42), CreateMapEntryName());
		}

		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) {
			if (!TileSafety.TryGetTile(i, j - 1, out Tile above) || !above.HasTile || above.TileType != Type && (!Main.tileSolid[above.TileType] || Main.tileSolidTop[above.TileType])) {
				WorldGen.KillTile(i, j);
				return false;
			}
			Tile tile = Main.tile[i, j];
			bool tip = !TileSafety.TryGetTile(i, j + 1, out Tile below) || !below.HasTile || below.TileType != Type;
			tile.TileFrameX = (short)(i % 3 * 18);
			tile.TileFrameY = (short)(tip ? 18 : 0);
			return false;
		}

		public override void SetDrawPositions(int i, int j, ref int width, ref int offsetY, ref int height, ref short tileFrameX, ref short tileFrameY) {
			if (FacilitySystem.Unlocked) {
				tileFrameY += 36;
			}
		}
	}
}
