using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>Naga Scale Vestments (0.83.0; the set and its anchor: <see cref="NagaScaleHood"/>): scale rows between gold bands on the shoulders, a gold collar with fangs under it,
	/// the nagas' ribbed throat down the chest with three bars on it that light up again as the set recovers (<see cref="NagaLightsLayer"/>). The hands are bare.</summary>
	[AutoloadEquip(EquipType.Body)]
	public class NagaScaleVestments : CogpunkItem
	{
		public const int Defense = 16, DamageBonus = 16, ManaBonus = 40, ManaSaved = 15;
		public const int BarCost = 20, ScaleCost = 8;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus, ManaBonus, ManaSaved);

		public override void SetStaticDefaults() {
			ArmorIDs.Body.Sets.HidesHands[Item.bodySlot] = false;
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 28;
			Item.value = Item.sellPrice(gold: 5);
			Item.rare = ItemRarityID.Lime;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Magic) += DamageBonus / 100f;
			player.statManaMax2 += ManaBonus;
			player.manaCost -= ManaSaved / 100f;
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
