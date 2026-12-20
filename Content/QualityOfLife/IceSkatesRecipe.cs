using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife
{
	public sealed class IceSkatesRecipe : ModSystem
	{
		public override void AddRecipes() {
			Recipe.Create(ItemID.IceSkates)
				.AddRecipeGroup(RecipeGroupID.IronBar, 5)
				.AddIngredient(ItemID.Silk, 3)
				.AddIngredient(ItemID.IceBlock, 10)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
