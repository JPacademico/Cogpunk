using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>
	/// Naga Scale Hood, the head of the Naga Scale armor, a mage's set (0.83.0, user: "Add a new armour for mage class made with naga scales and mythril/orichalcum. The full set
	/// bonus should be that the next debuff aplyed to the player in nullified restoring 75 health and mana and increasing casting speed for the next 20 seconds, it should have a
	/// 2 minute cooldown and not work for area global debuffs"): the nagas' own head, its hood spread, a gold crown on its brow, the wearer two lights in the dark under it (redrawn
	/// in 0.84.0). It hides their head. Owns the set bonus (<see cref="NagaArmorPlayer"/>).
	/// <para>Anchor (0.94.0, user: "make so the ruins now only open after all 4 mech bosses are defeated. buff ... the naga armor set to match the progression level", and as in 0.84.0 "with a bit more damage but a bit
	/// less defense"): Chlorophyte armor with its Headgear (decompiled 1.4.4 <c>Player.GrantArmorBenefits</c>, <c>UpdateArmorSets</c>: 38 defense, +21% damage, +15% critical strike chance, +80 mana, -17% mana cost,
	/// +5% speed, a leaf crystal's 100 damage every 50 ticks at whoever is hit). This set: 35 defense, +35%, +24%, +120 mana, -15%, +10%: a cast is worth 20% more, about what the crystal adds. Until then beside
	/// Hallowed armor: 28 defense, +25%, +18%, +100 mana, -12%, +8%.</para>
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class NagaScaleHood : CogpunkItem
	{
		public const int Defense = 7, DamageBonus = 19, CritBonus = 13, ManaBonus = 80;
		public const int BarCost = 10, ScaleCost = 4;

		public static LocalizedText SetBonusText { get; private set; }

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus, CritBonus, ManaBonus);

		public override void SetStaticDefaults() {
			SetBonusText = this.GetLocalization("SetBonus").WithFormatArgs(NagaArmorPlayer.Restored, SerpentsHaste.CastingSpeed, SerpentsHaste.ManaSaved, NagaArmorPlayer.HasteTicks / 60,
				NagaArmorPlayer.RechargeTicks / 3600);
			ArmorIDs.Head.Sets.DrawHead[Item.headSlot] = false;                 // nothing of their face or hair under it
			Item.ResearchUnlockCount = 1;
		}

		public override void Unload() {
			SetBonusText = null;
		}

		public override void SetDefaults() {
			Item.width = 40;
			Item.height = 26;
			Item.value = Item.sellPrice(gold: 6);
			Item.rare = ItemRarityID.Lime;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Magic) += DamageBonus / 100f;
			player.GetCritChance(DamageClass.Magic) += CritBonus;
			player.statManaMax2 += ManaBonus;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return body.type == ModContent.ItemType<NagaScaleVestments>() && legs.type == ModContent.ItemType<NagaScaleGreaves>();
		}

		public override void UpdateArmorSet(Player player) {
			player.setBonus = SetBonusText.Value;
			player.GetModPlayer<NagaArmorPlayer>().Worn = true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(VanillaRecipeGroups.MythrilBar, BarCost)
				.AddIngredient<NagaScale>(ScaleCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
