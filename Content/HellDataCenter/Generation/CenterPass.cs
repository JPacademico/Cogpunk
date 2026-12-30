using Cogpunk.Core.WorldGeneration;
using Terraria.IO;
using Terraria.Localization;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.HellDataCenter.Generation
{
	/// <summary>Builds the Hellish Data Center after vanilla's last pass. Nothing else of the mod's is built in the Underworld, so its turn doesn't matter.</summary>
	internal sealed class CenterPass : SafeGenPass
	{
		public CenterPass() : base("Cogpunk: Hellish Data Center", 20.0) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.HellDataCenter");
			CenterSystem.Build(retrofit: false);
		}
	}
}
