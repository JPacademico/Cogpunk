using Cogpunk.Content.Research.Tiles;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research.Items
{
	/// <summary>
	/// Optional research furniture, made from wood and clay at a Work Bench.
	/// </summary>
	public class AncientResearchTable : CogpunkItem
	{
		public const int WoodCost = 20, ClayCost = 10;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<AncientResearchTableTile>());
			Item.width = 32;
			Item.height = 22;
			Item.maxStack = Item.CommonMaxStack;
			Item.rare = ItemRarityID.Green;
			Item.value = Item.sellPrice(silver: 50);
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(RecipeGroupID.Wood, WoodCost)
				.AddIngredient(ItemID.ClayBlock, ClayCost)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
