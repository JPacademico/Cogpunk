using Cogpunk.Content.Ascension.Tiles;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Ascension.Items
{
	/// <summary>The Ascension Table (0.101.0): the Banned Cultist sells it. Places an <see cref="AscensionTableTile"/>.</summary>
	public class AscensionTable : CogpunkItem
	{
		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 1;

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<AscensionTableTile>());
			Item.width = 48;
			Item.height = 34;
			Item.value = Item.buyPrice(gold: 15);
			Item.rare = ItemRarityID.LightPurple;
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) => itemGroup = ContentSamples.CreativeHelper.ItemGroup.CraftingObjects;
	}
}
