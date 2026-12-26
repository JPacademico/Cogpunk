using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Content.DisposalFacility.Tiles
{
	/// <summary>
	/// The Ancient Disposal Facility's own blocks: where it stands nothing breaks, blows up, replaces, hammers or switches one off (<see
	/// cref="FacilitySystem.Guards"/>; the actuators: <c>ActuatorGuard</c>), so the vines are the only way in; anywhere else they
	/// are blocks like any other. They join each other in one clump.
	/// </summary>
	public abstract class FacilityBlock : CogpunkTile
	{
		protected abstract Color MapColor { get; }

		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			foreach (int other in new[] { ModContent.TileType<RepositoryConcreteTile>(), ModContent.TileType<LeadPlatingTile>(), ModContent.TileType<HazardStripeTile>() }) {
				if (other != Type) {
					Main.tileMerge[Type][other] = Main.tileMerge[other][Type] = true;
				}
			}
			DustType = DustID.Stone;
			HitSound = SoundID.Tink;
			AddMapEntry(MapColor, CreateMapEntryName());
		}

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) => !FacilitySystem.Guards(i, j);

		public override bool CanExplode(int i, int j) => !FacilitySystem.Guards(i, j);

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => !FacilitySystem.Guards(i, j);

		public override bool Slope(int i, int j) => !FacilitySystem.Guards(i, j);

		/// <summary>And whatever breaks blocks without asking first (<c>WorldGen.KillTile</c> itself asks nobody) only chips it.</summary>
		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) => fail |= FacilitySystem.Guards(i, j);
	}

	/// <summary>Repository Concrete: grey-green, cast long ago.</summary>
	public class RepositoryConcreteTile : FacilityBlock
	{
		protected override Color MapColor => new(96, 124, 108);
	}

	/// <summary>Lead Plating: dark tread plate, round the containment hall.</summary>
	public class LeadPlatingTile : FacilityBlock
	{
		protected override Color MapColor => new(79, 85, 98);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			DustType = DustID.Lead;
		}
	}

	/// <summary>Hazard Stripes: worn yellow and black.</summary>
	public class HazardStripeTile : FacilityBlock
	{
		protected override Color MapColor => new(223, 185, 78);
	}

	/// <summary>The facility's catwalks: a platform of steel grating. Guarded where it stands, as its blocks are.</summary>
	public class CatwalkTile : CogpunkTile
	{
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
			AddMapEntry(new Color(162, 116, 42), CreateMapEntryName());
		}

		public override void PostSetDefaults() => Main.tileNoSunLight[Type] = false;

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) => !FacilitySystem.Guards(i, j);

		public override bool CanExplode(int i, int j) => !FacilitySystem.Guards(i, j);

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => !FacilitySystem.Guards(i, j);

		public override bool Slope(int i, int j) => !FacilitySystem.Guards(i, j);

		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) => fail |= FacilitySystem.Guards(i, j);
	}
}
