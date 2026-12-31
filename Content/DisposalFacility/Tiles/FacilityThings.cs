using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Tiles
{
	/// <summary>What stands in the Ancient Disposal Facility (<see cref="StructureThing"/>): only the facility's builder sets one down, and there nothing but the Drill Containment Unit takes it away again (<see cref="FacilitySystem.Guards"/>).</summary>
	public abstract class FacilityThing : StructureThing
	{
		protected override bool Guarded(int i, int j) => FacilitySystem.Guards(i, j);

		protected override void Dug(int i, int j) {
			base.Dug(i, j);
			FacilitySystem.NoteDug();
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
