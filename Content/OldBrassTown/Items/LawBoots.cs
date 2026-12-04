using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Items
{
	/// <summary>
	/// Law Boots: leg piece of the Old West ranged Law armor set. Grants <see cref="AmmoSavePercent"/>% chance to not
	/// consume ammo.
	/// </summary>
	[AutoloadEquip(EquipType.Legs)]
	public class LawBoots : CogpunkItem
	{
		public const int Defense = 4;
		public const int AmmoSavePercent = 20;                       // 0.17.0 (user: 'law boots should give 20% chance to not consume instead of 10%')
		public const int BarCost = 10, FeatherCost = 3, SilkCost = 6;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(AmmoSavePercent);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 20;
			Item.value = Item.sellPrice(silver: 75);
			Item.rare = ItemRarityID.Orange;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetModPlayer<LawArmorPlayer>().AmmoSaveBonus = true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient(ItemID.Feather, FeatherCost)
				.AddIngredient(ItemID.Silk, SilkCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
