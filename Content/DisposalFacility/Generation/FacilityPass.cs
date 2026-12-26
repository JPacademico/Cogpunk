using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.IO;
using Terraria.Localization;
using Terraria.WorldBuilding;
using L = Cogpunk.Content.DisposalFacility.Generation.FacilityLayout;

namespace Cogpunk.Content.DisposalFacility.Generation
{
	/// <summary>
	/// Keeps a place for the Ancient Disposal Facility as soon as the ice biome exists: everything that asks for free ground after this (cabins, shrines,
	/// other mods' structures) then stays out of it. The middle of the ice under the surface, as far from the Dungeon's column as the ice allows.
	/// </summary>
	internal sealed class FacilitySitePass : SafeGenPass
	{
		public const int Under = 45, Over = 16;                   // tiles under the surface's line; over the ice's ragged bottom

		/// <summary>The place kept in the world being generated (empty: none).</summary>
		public static Rectangle Reserved;

		public FacilitySitePass() : base("Cogpunk: Ancient Disposal Facility (its place)", 0.1) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			Reserved = default;
			if (GenVars.snowMinX == null || GenVars.snowMaxX == null) {
				return;
			}
			int top = (int)Main.worldSurface + Under, bottom = Math.Min(GenVars.snowBottom, GenVars.snowMinX.Length - 1) - Over - L.Height;
			if (bottom < top) {
				bottom = top;
			}
			int y = top + (bottom - top) / 3;
			int left = 0, right = int.MaxValue;
			for (int k = y; k < y + L.Height && k < GenVars.snowMinX.Length; k++) {
				left = Math.Max(left, GenVars.snowMinX[k]);
				right = Math.Min(right, GenVars.snowMaxX[k]);
			}
			int middle = (left + right - L.Width) / 2, spare = Math.Max(0, (right - left - L.Width) / 2 - 6);
			int x = middle + (GenVars.dungeonLocation > middle + L.Width / 2 ? -spare : spare);
			Rectangle box = new(x, y, L.Width, L.Height);
			if (right == int.MaxValue || !TileSafety.InWorld(box.Left - 40, box.Top - 20, 20) || !TileSafety.InWorld(box.Right + 40, box.Bottom + 20, 20)) {
				return;
			}
			Reserved = box;
			GenVars.structures?.AddProtectedStructure(box, 2);
		}
	}

	/// <summary>Builds the Ancient Disposal Facility after vanilla's last pass and before every other structure of the mod: the ice is the
	/// smallest place any of them is bound to (<see cref="Order"/>).</summary>
	internal sealed class FacilityPass : SafeGenPass
	{
		public FacilityPass() : base("Cogpunk: Ancient Disposal Facility", 20.0) {
		}

		public override int Order => -10;

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.DisposalFacility");
			FacilitySystem.Build(retrofit: false);
		}
	}
}
