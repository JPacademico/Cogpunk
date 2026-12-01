using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Items
{
	/// <summary>
	/// Hawk Eye: accessory dropped by <see cref="NPCs.Coghawk"/> (+<see cref="RangedCrit"/>% ranged critical strike chance).
	/// </summary>
	public class HawkEye : CogpunkItem
	{
		public const int RangedCrit = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(RangedCrit);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 50);
			Item.rare = ItemRarityID.Blue;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetCritChance(DamageClass.Ranged) += RangedCrit;
		}
	}
}
