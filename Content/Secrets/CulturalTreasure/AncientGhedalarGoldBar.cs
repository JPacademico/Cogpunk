using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Templates;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	public sealed class AncientGhedalarGoldBar : CogpunkItem
	{
		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 0;

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 22;
			Item.maxStack = 1;
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}
	}
}
