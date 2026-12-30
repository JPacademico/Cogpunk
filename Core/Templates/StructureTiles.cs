using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Core.Templates
{
	/// <summary>
	/// A tile one of the mod's buildings is made of (the Ancient Disposal Facility's until 0.98.0, the Hellish Data Center's too since): where it is <see cref="Guarded"/> nothing breaks, blows up, replaces or
	/// hammers it, and an actuator can't switch it off (<c>ActuatorGuard</c>), so the building's own way in is the only one; anywhere else it is a tile like any other.
	/// </summary>
	public abstract class GuardedTile : CogpunkTile
	{
		/// <summary>It stands in its building, and nobody is at work on that.</summary>
		protected abstract bool Guarded(int i, int j);

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) => !Guarded(i, j);

		public override bool CanExplode(int i, int j) => !Guarded(i, j);

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => !Guarded(i, j);

		public override bool Slope(int i, int j) => !Guarded(i, j);

		/// <summary>And whatever breaks tiles without asking first (<c>WorldGen.KillTile</c> itself asks nobody) only chips it.</summary>
		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) => fail |= Guarded(i, j);
	}

	/// <summary>A building's block. Those of one building join each other in one clump (<see cref="Joins"/>).</summary>
	public abstract class StructureBlock : GuardedTile
	{
		protected abstract Color MapColor { get; }

		/// <summary>The building's blocks, this one among them or not.</summary>
		protected abstract int[] Joins { get; }

		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			foreach (int other in Joins) {
				if (other != Type) {
					Main.tileMerge[Type][other] = Main.tileMerge[other][Type] = true;
				}
			}
			DustType = DustID.Stone;
			HitSound = SoundID.Tink;
			AddMapEntry(MapColor, CreateMapEntryName());
		}
	}

	/// <summary>A building's catwalk: a platform.</summary>
	public abstract class StructureCatwalk : GuardedTile
	{
		protected abstract Color MapColor { get; }

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileSolidTop[Type] = true;
			Main.tileSolid[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileTable[Type] = true;
			TileID.Sets.Platforms[Type] = true;
			TileID.Sets.DisableSmartCursor[Type] = true;
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileObjectData.newTile.CoordinateHeights = new[] { 16 };
			TileObjectData.newTile.CoordinateWidth = 16;
			TileObjectData.newTile.CoordinatePadding = 2;
			TileObjectData.newTile.StyleHorizontal = true;
			TileObjectData.newTile.StyleMultiplier = 27;
			TileObjectData.newTile.StyleWrapLimit = 27;
			TileObjectData.newTile.UsesCustomCanPlace = false;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.addTile(Type);
			AdjTiles = new int[] { TileID.Platforms };
			DustType = DustID.Iron;
			HitSound = SoundID.Tink;
			AddMapEntry(MapColor, CreateMapEntryName());
		}

		public override void PostSetDefaults() => Main.tileNoSunLight[Type] = false;
	}

	/// <summary>
	/// What stands in one of the mod's buildings: a thing of <see cref="Columns"/> x <see cref="RowsTall"/> tiles, its kinds side by side on its sheet, its frames under each other, its lights on a _Glow sheet
	/// drawn full-bright. Only the building's builder sets one down; it is no object of vanilla's (no <c>TileObjectData</c>), so nothing checks what it stands on.
	/// </summary>
	public abstract class StructureThing : GuardedTile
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

		/// <summary>Px along the sheet to the kind its light looks like now.</summary>
		protected virtual int GlowShift(int i, int j) => 0;

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (glow?.IsLoaded != true) {
				return;
			}
			Tile tile = Main.tile[i, j];
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange);
			spriteBatch.Draw(glow.Value, new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - Lift(i, j) - (int)Main.screenPosition.Y) + zero,
				new Rectangle(tile.TileFrameX + GlowShift(i, j), tile.TileFrameY + (Frames > 1 ? Main.tileFrame[Type] * AnimationFrameHeight : 0), 16, 16), Color.White * Brightness(i, j));
		}
	}
}
