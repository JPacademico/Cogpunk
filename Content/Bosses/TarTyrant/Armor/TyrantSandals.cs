using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TarTyrant.Armor
{
	/// <summary>
	/// Tyrant Sandals: <see cref="Defense"/> defense and immunity to fall damage. Set bonus: <see
	/// cref="TyrantSkull"/>.
	/// <para>Berserker look: a tar loincloth on a belt of vertebrae and bone-soled sandals; the legs between are the
	/// wearer's own skin (vanilla draws it under leg armor: <c>ArmorIDs.Legs.Sets.HidesBottomSkin</c> is false by
	/// default).</para>
	/// </summary>
	[AutoloadEquip(EquipType.Legs)]
	public class TyrantSandals : CogpunkItem
	{
		public const int Defense = 5;

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 20;
			Item.value = Item.sellPrice(gold: 1, silver: 20);
			Item.rare = ItemRarityID.Orange;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.noFallDmg = true;
		}
	}
}
