using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.Mechanist.Accessories
{
	/// <summary>
	/// Glass Container. Crafted at a Work Bench or found in 10% of plain Wooden Chests
	/// (<see cref="Generation.GlassContainerPass"/>); upgraded at the Rust Polisher into the <see cref="BrassContainer"/>.
	/// <para>Not a Scrappy Trunk trinket on purpose: while it is the only trinket, every trunk would hold one, far
	/// above the user's 10%.</para>
	/// </summary>
	public class GlassContainer : SteamContainer
	{
		public const int Capacity = 15;
		public const int ChestChance = 10;               // percent of plain Wooden Chests
		public const int GlassCost = 8, BarCost = 2;      // 0.27.0: any Copper Bar, Copper or Tin (was Tin only)

		public override int SteamCapacity => Capacity;

		public override void SetDefaults() {
			Item.width = 20;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 20);
			Item.rare = ItemRarityID.Blue;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.Glass, GlassCost)
				.AddRecipeGroup(VanillaRecipeGroups.CopperBar, BarCost)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
