using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Accessories
{
	/// <summary>
	/// Red Cloth (Pano Vermelho), a matador's muleta. The Mechanical Bull drops it 1 time in <see
	/// cref="DropOneIn"/>. Worn, the next enemy that touches the wearer is sidestepped: no damage, no knockback,
	/// <see cref="ImmuneTicks"/> ticks of immunity, then it recharges for <see cref="RechargeTicks"/> ticks (<see
	/// cref="RedClothCooldown"/> shows the wait). Only an enemy's touch: projectiles, falls and the like still hurt.
	/// The rules live in <see cref="RedClothPlayer"/>.
	/// </summary>
	public class RedCloth : CogpunkItem
	{
		public const int DropOneIn = 10;
		public const int RechargeTicks = 40 * 60;           // 0.15.0 (user, 2026-12-03): 'should have a cooldown of 40 seconds now' (12 s before)
		public const int ImmuneTicks = 42;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(RechargeTicks / 60, ImmuneTicks / 60f);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 1);
			Item.rare = ItemRarityID.Orange;                // Westworld's drops' rarity (the Law Hat, the Sheriff's Badge)
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<RedClothPlayer>().Cloth = true;
		}
	}
}
