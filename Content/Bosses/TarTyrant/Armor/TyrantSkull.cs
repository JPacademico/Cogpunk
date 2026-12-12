using Cogpunk.Content.Research;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TarTyrant.Armor
{
	/// <summary>
	/// Tyrant Skull, a piece of the Tyrant armor, the set Tar Tyrant drops (at least one piece a kill, <see
	/// cref="TarTyrantLoot"/>). a summoner-mage set: <see cref="Defense"/> defense, +<see cref="Damage"/>% summon
	/// and magic damage, +<see cref="MinionSlots"/> minion slot.
	/// <para>Owns the set bonus: the tar claw (<see cref="TyrantArmorPlayer"/>: every 4 s a claw erupts under the
	/// closest enemy and scales with magic and summon damage), and +<see cref="SetCrit"/>% summon and magic critical
	/// strike chance. Summon crit applies to minions that can crit, including minions empowered by the Bottle of Lost Souls.
	/// </para>
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class TyrantSkull : CogpunkItem
	{
		public const int Defense = 5;
		public const int Damage = 12;
		public const int MinionSlots = 1;
		public const int SetCrit = 5;

		public static LocalizedText SetBonusText { get; private set; }

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(Damage, MinionSlots);

		public override void SetStaticDefaults() {
			SetBonusText = this.GetLocalization("SetBonus").WithFormatArgs(SetCrit);
		}

		public override void Unload() {
			SetBonusText = null;
		}

		public override void SetDefaults() {
			Item.width = 38;
			Item.height = 28;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
			Item.rare = ItemRarityID.Orange;            // Deerclops' drops (T3)
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Summon) += Damage / 100f;
			player.GetDamage(DamageClass.Magic) += Damage / 100f;
			player.maxMinions += MinionSlots;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return legs.type == ModContent.ItemType<TyrantSandals>()
				&& (body.type == ModContent.ItemType<TyrantCape>() || ResearchRecipes.IsGemRobeForArmorSet(body.type));
		}

		public override void UpdateArmorSet(Player player) {
			player.setBonus = SetBonusText.Value;
			player.GetModPlayer<TyrantArmorPlayer>().ClawSet = true;
			player.GetCritChance(DamageClass.Summon) += SetCrit;
			player.GetCritChance(DamageClass.Magic) += SetCrit;
		}
	}
}
