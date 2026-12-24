using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Armor
{
	/// <summary>
	/// Cog Cultist Hood, the head of the Cog Cultist armor (0.64.0, user: "add a new hardmode mechanist armor set crafted with
	/// enchanted cogs and cobalt/paladium: 1 - cog cultist hood, +12% mechanist damage and crit chance ... the set should give a
	/// total of 29 armor"): the cultists' indigo cowl and brass clockwork mask. <see cref="Defense"/> defense,
	/// +<see cref="DamageBonus"/>% Mechanist damage and +<see cref="CritBonus"/>% Mechanist crit. Owns the set bonus (<see
	/// cref="CogCultistArmorPlayer"/>): one more minion slot and a ghost cog that throws itself at enemies (0.64.1: one cog, Horacio's
	/// cycle: 2 s of spin, a throw for 120 Mechanist damage, one bounce; 0.70.0: 5% of what it deals comes back as life).
	/// <para>Anchor: Cobalt armor (terraria.wiki.gg, 1.4.4: the melee Helmet 14, the Breastplate 10, the Leggings 8, 32 in all;
	/// 23 with the ranged Mask, 21 with the magic Hat; 10/20/15 bars at an Iron or Lead Anvil). Mechanist armor anchors on the
	/// melee set (the Brass set on Molten); the user set 29: 11/10/8, the anchor's body and legs, the head the rest. Recipes: the
	/// anchor's bars (Cobalt or Palladium) and Enchanted Cogs, at the Mythril or Orichalcum Anvil where the cogs are made (my
	/// calls: 3/5/4 cogs, the user named no station).</para>
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class CogCultistHood : CogpunkItem
	{
		public const int Defense = 11;
		public const int DamageBonus = 12, CritBonus = 12;
		public const int BarCost = 10, CogCost = 3;

		public static LocalizedText SetBonusText { get; private set; }

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus, CritBonus);

		public override void SetStaticDefaults() {
			SetBonusText = this.GetLocalization("SetBonus").WithFormatArgs(CogCultistArmorPlayer.CogDamage,
				CogCultistGhostCog.ChargeTicks / 60, (int)System.Math.Round(CogCultistGhostCog.HealShare * 100f));
			ArmorIDs.Head.Sets.DrawHead[Item.headSlot] = false;     // the cowl and the mask cover the whole head
			Item.ResearchUnlockCount = 1;
		}

		public override void Unload() {
			SetBonusText = null;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 22;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
			Item.rare = ItemRarityID.LightRed;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage<MechanistDamage>() += DamageBonus / 100f;
			player.GetCritChance<MechanistDamage>() += CritBonus;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return body.type == ModContent.ItemType<CogCultistRobes>() && legs.type == ModContent.ItemType<CogCultistGreaves>();
		}

		public override void UpdateArmorSet(Player player) {
			player.setBonus = SetBonusText.Value;
			player.maxMinions += 1;
			player.GetModPlayer<CogCultistArmorPlayer>().SetBonus = true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(VanillaRecipeGroups.CobaltBar, BarCost)
				.AddIngredient<EnchantedCog>(CogCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
