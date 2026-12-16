using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Items
{
	/// <summary>
	/// Enchanted Cog (0.50.0, user: "enchanting residue ... can be used with 10 rusted cogs to craft a enchanted cog
	/// (hardmode crafting material)"): the Rusted Cog's own gear, scoured to clean brass by the residue, an ember rune
	/// burning on each quarter of its rim. <see cref="ResidueCost"/> Enchanting Residue and <see cref="CogCost"/> Rusted
	/// Cogs at a Mythril or Orichalcum Anvil (the Hardmode anvil: my call, the user named no station).
	/// </summary>
	public class EnchantedCog : CogpunkItem
	{
		public const int ResidueCost = 1, CogCost = 10;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 25;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 24;
			Item.maxStack = Item.CommonMaxStack;
			Item.value = Item.sellPrice(silver: 8);
			Item.rare = ItemRarityID.LightRed;
		}

		public override void PostUpdate() {
			if (!Main.dedServ) {
				Lighting.AddLight(Item.Center, 0.22f, 0.12f, 0.03f);
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<EnchantingResidue>(ResidueCost)
				.AddIngredient<RustedCog>(CogCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
