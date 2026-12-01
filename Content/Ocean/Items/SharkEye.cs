using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Ocean.Items
{
	/// <summary>
	/// Shark Eye: accessory dropped by <see cref="NPCs.Cogtuna"/> (+<see cref="MeleeCrit"/>% melee critical strike chance).
	/// </summary>
	public class SharkEye : CogpunkItem
	{
		public const int MeleeCrit = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(MeleeCrit);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 75);
			Item.rare = ItemRarityID.Green;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetCritChance(DamageClass.Melee) += MeleeCrit;
		}
	}
}
