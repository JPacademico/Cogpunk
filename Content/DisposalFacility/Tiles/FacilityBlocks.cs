using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Tiles
{
	/// <summary>
	/// The Ancient Disposal Facility's own blocks: where it stands nothing but the Drill Containment Unit breaks, blows up, replaces, hammers or switches one off (<see cref="FacilitySystem.Guards"/>, <see cref="GuardedTile"/>), so
	/// the vines are the only way in; anywhere else they are blocks like any other.
	/// </summary>
	public abstract class FacilityBlock : StructureBlock
	{
		protected override int[] Joins => new[] { ModContent.TileType<RepositoryConcreteTile>(), ModContent.TileType<LeadPlatingTile>(), ModContent.TileType<HazardStripeTile>() };

		protected override bool Guarded(int i, int j) => FacilitySystem.Guards(i, j);

		protected override void Dug(int i, int j) => FacilitySystem.NoteDug();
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
	public class CatwalkTile : StructureCatwalk
	{
		protected override Color MapColor => new(162, 116, 42);

		protected override bool Guarded(int i, int j) => FacilitySystem.Guards(i, j);

		protected override void Dug(int i, int j) => FacilitySystem.NoteDug();
	}
}
