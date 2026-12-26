using Cogpunk.Content.DisposalFacility.Tiles;
using Cogpunk.Content.DisposalFacility.Walls;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Items
{
	/// <summary>The Ancient Disposal Facility's building materials (the Salamancer's hoard; its own walls give none): ordinary blocks and walls anywhere
	/// else, a block and four walls made from each other as vanilla's are.</summary>
	public abstract class FacilityBlockItem<TTile> : CogpunkItem where TTile : ModTile
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 100;
		}

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<TTile>());
			Item.value = Item.sellPrice(copper: 20);
		}
	}

	public class RepositoryConcrete : FacilityBlockItem<RepositoryConcreteTile>
	{
		public override void AddRecipes() {
			CreateRecipe().AddIngredient<RepositoryConcreteWall>(4).AddTile(TileID.WorkBenches).Register();
		}
	}

	public class LeadPlating : FacilityBlockItem<LeadPlatingTile>
	{
		public override void AddRecipes() {
			CreateRecipe().AddIngredient<ContainmentWall>(4).AddTile(TileID.WorkBenches).Register();
			CreateRecipe().AddIngredient<ServicePanelWall>(4).AddTile(TileID.WorkBenches).Register();
		}
	}

	public class HazardStripe : FacilityBlockItem<HazardStripeTile>
	{
	}

	public abstract class FacilityWallItem<TWall, TBlock> : CogpunkItem where TWall : ModWall where TBlock : ModItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 400;
		}

		public override void SetDefaults() {
			Item.DefaultToPlaceableWall(ModContent.WallType<TWall>());
		}

		public override void AddRecipes() {
			CreateRecipe(4).AddIngredient<TBlock>().AddTile(TileID.WorkBenches).Register();
		}
	}

	public class RepositoryConcreteWall : FacilityWallItem<RepositoryConcreteWallTile, RepositoryConcrete>
	{
	}

	public class ServicePanelWall : FacilityWallItem<ServicePanelWallTile, LeadPlating>
	{
	}

	public class ContainmentWall : FacilityWallItem<ContainmentWallTile, LeadPlating>
	{
	}
}
