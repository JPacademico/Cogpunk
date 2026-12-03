using Cogpunk.Content.OldBrassTown.Weapons;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Items
{
	/// <summary>
	/// Law Vest: body piece of the Old West ranged Law armor set. Grants +<see cref="ReloadSpeedBonus"/>% reload
	/// speed for weapons that reload (<see cref="GunCylinderPlayer"/>).
	/// </summary>
	[AutoloadEquip(EquipType.Body)]
	public class LawVest : CogpunkItem
	{
		public const int Defense = 6;
		public const int ReloadSpeedBonus = 25;
		public const int BarCost = 14, FeatherCost = 4, SilkCost = 8;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(ReloadSpeedBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 22;
			Item.value = Item.sellPrice(silver: 90);
			Item.rare = ItemRarityID.Orange;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetModPlayer<GunCylinderPlayer>().ReloadSpeedBonus += ReloadSpeedBonus / 100f;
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
