using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.Items
{
	/// <summary>
	/// Jade-shaper Pendant, Jadey's Expert item, in her treasure bag only. The save itself is <see
	/// cref="JadeShaperPlayer"/>'s: <see cref="StatueTicks"/> ticks as a jade statue (<see
	/// cref="Buffs.JadeStatue"/>), then <see cref="CooldownTicks"/> ticks of <see cref="Buffs.JadeShaperRest"/>.
	/// </summary>
	public class JadeShaperPendant : CogpunkItem
	{
		public const int StatueTicks = 150;
		public const int CooldownTicks = 3 * 60 * 60;
		public const int RecoveryHeal = 50;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(StatueTicks / 60f, CooldownTicks / 3600, RecoveryHeal);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 32;
			Item.accessory = true;
			Item.expert = true;
			Item.rare = ItemRarityID.Expert;
			Item.value = Item.sellPrice(gold: 3);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<JadeShaperPlayer>().Pendant = true;
		}
	}
}
