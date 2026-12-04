using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Accessories
{
	/// <summary>
	/// Oxidated Ring (Anel Oxidado): a copper ring crusted with verdigris, found in Scrappy Trunks (user, 2026-12-03:
	/// "add a new accessory that can be found on rusted chests called "oxidated ring" it should give +1 to all damage
	/// (flat, for attacks and not for damaging effects like fire)"). +<see cref="FlatDamage"/> damage to every attack:
	/// vanilla's flat damage on the Generic class (<c>StatModifier.Flat</c>, added after the multipliers to every
	/// weapon's damage, so its tooltip shows it), which every class inherits; damage over time (On Fire!, poison) is
	/// lost life, not a weapon's damage, so it gets nothing. Polished at the Rust Polisher into the <see
	/// cref="PolishedRing"/>.
	/// <para>A Scrappy Trunk trinket (<see cref="CogpunkSets.ScrappyTrunkTrinket"/>): a quarter of the trunks hold it while
	/// the set has four trinkets.</para>
	/// </summary>
	public class OxidatedRing : CogpunkItem
	{
		public const int FlatDamage = 1;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(FlatDamage);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			CogpunkSets.ScrappyTrunkTrinket[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 40);
			Item.rare = ItemRarityID.Blue;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetDamage(DamageClass.Generic).Flat += FlatDamage;
		}
	}
}
