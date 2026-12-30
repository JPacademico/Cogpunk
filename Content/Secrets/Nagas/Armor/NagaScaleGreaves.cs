using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>Naga Scale Greaves (0.83.0; the set and its anchor: <see cref="NagaScaleHood"/>): the nagas' gold belt and tabard over scaled legs, and a tail that
	/// drags, hangs and flies as it would (<see cref="NagaTail"/>).</summary>
	[AutoloadEquip(EquipType.Legs)]
	public class NagaScaleGreaves : CogpunkItem
	{
		public const int Defense = 12, CritBonus = 11, SpeedBonus = 10;
		public const int BarCost = 15, ScaleCost = 6;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(CritBonus, SpeedBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 22;
			Item.value = Item.sellPrice(gold: 4, silver: 50);
			Item.rare = ItemRarityID.Lime;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetCritChance(DamageClass.Magic) += CritBonus;
			player.moveSpeed += SpeedBonus / 100f;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(VanillaRecipeGroups.MythrilBar, BarCost)
				.AddIngredient<NagaScale>(ScaleCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
