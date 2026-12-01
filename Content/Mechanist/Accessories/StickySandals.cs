using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Accessories
{
	public sealed class StickySandals : CogpunkItem
	{
		public const int AccelerationBonus = 10;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(AccelerationBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			CogpunkSets.ScrappyTrunkTrinket[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 50);
			Item.rare = ItemRarityID.Blue;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.runAcceleration *= 1f + AccelerationBonus / 100f;
			player.GetModPlayer<SteamPlayer>().CanStandStillWhileOverheated = true;
		}
	}
}
