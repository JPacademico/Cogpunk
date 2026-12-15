using Cogpunk.Content.Junkyard.Tiles;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Accessories
{
	public sealed class AdvancedContainer : SteamContainer
	{
		public const int Capacity = 25;
		public const int DamagePercent = 15;
		public const int RegenerationPercent = 10;

		public override int SteamCapacity => Capacity;

		public override LocalizedText Tooltip => this.GetLocalization(nameof(Tooltip)).WithFormatArgs(Capacity, DamagePercent, RegenerationPercent);

		public override void SetDefaults() {
			Item.width = 36;
			Item.height = 36;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 5);
			Item.rare = ItemRarityID.Pink;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			base.UpdateAccessory(player, hideVisual);
			player.GetDamage<MechanistDamage>() += DamagePercent / 100f;
			player.GetModPlayer<SteamPlayer>().SteamRegenMultiplier += RegenerationPercent / 100f;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<BrassContainer>()
				.AddIngredient<PolishedCog>()
				.AddIngredient<MechanistEmblem>()
				.AddIngredient(ItemID.SoulofSight)
				.AddIngredient(ItemID.SoulofMight)
				.AddIngredient(ItemID.SoulofFright)
				.AddTile<RustPolisherTile>()
				.Register();
		}
	}
}
