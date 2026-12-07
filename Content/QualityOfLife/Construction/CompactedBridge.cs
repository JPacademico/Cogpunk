using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.QualityOfLife.Construction
{
	/// <summary>
	/// Compacted Bridge (0.22.0, user: "compacted bridge, when used creates a 50 wooden platform bridge"): 50 wood platforms
	/// laid in a row from the cursor the way you face (<see cref="ConstructionPlan.BridgeLength"/>). It costs what they cost
	/// by hand: 25 Wood (2 platforms a Wood, decompiled 1.4.4 recipe; no crafting station).
	/// </summary>
	public class CompactedBridge : CompactedStructureItem
	{
		public const int Wood = 25;

		public override StructureKind Kind => StructureKind.Bridge;

		public override void SetDefaults() {
			base.SetDefaults();
			Item.value = Item.buyPrice(copper: 50);
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.Wood, Wood)
				.Register();
		}
	}
}
