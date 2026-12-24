using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Armor
{
	/// <summary>
	/// Cog Cultist Greaves (0.64.0, user: "3 - cog cultist greaves, +7% mechanist attackspeed and -10% steam comsuption"): <see
	/// cref="Defense"/> defense (Cobalt Leggings'), +<see cref="AttackSpeedBonus"/>% Mechanist attack speed and <see
	/// cref="SteamCostReduction"/>% less steam a use. Indigo leg wraps, gilt knee guards and the cultists' steel-toed boots;
	/// under the robes they don't show (a robe draws its skirt in their place). Set bonus: <see cref="CogCultistHood"/>.
	/// </summary>
	[AutoloadEquip(EquipType.Legs)]
	public class CogCultistGreaves : CogpunkItem
	{
		public const int Defense = 8;
		public const int AttackSpeedBonus = 7, SteamCostReduction = 10;
		public const int BarCost = 15, CogCost = 4;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(AttackSpeedBonus, SteamCostReduction);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 22;
			Item.height = 18;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
			Item.rare = ItemRarityID.LightRed;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetAttackSpeed<MechanistDamage>() += AttackSpeedBonus / 100f;
			player.GetModPlayer<SteamPlayer>().SteamCostMultiplier -= SteamCostReduction / 100f;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(VanillaRecipeGroups.CobaltBar, BarCost)
				.AddIngredient<EnchantedCog>(CogCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
