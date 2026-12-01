using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Armor
{
	/// <summary>Spare Helmet: a Wooden Helmet reinforced with a spinning brass ear cog and leather brow strap.</summary>
	[AutoloadEquip(EquipType.Head)]
	public class SpareHelmet : CogpunkItem
	{
		public const int Defense = 3;
		public const int DamageBonus = 3;
		public const int CritBonus = 3;
		public const int CogCost = 2;
		public const int CogFrames = 4;
		public const int CogTicksPerFrame = 8;

		public static LocalizedText SetBonusText { get; private set; }

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus, CritBonus);

		public override void Load() {
			AnimatedEquip.Register(this, EquipType.Head, CogFrames, CogTicksPerFrame);
		}

		public override void Unload() {
			SetBonusText = null;
		}

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			SetBonusText = this.GetLocalization("SetBonus");
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 22;
			Item.value = Item.sellPrice(silver: 4);
			Item.rare = ItemRarityID.White;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Generic) += DamageBonus / 100f;
			player.GetCritChance(DamageClass.Generic) += CritBonus;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return body.type == ModContent.ItemType<SpareVest>() && legs.type == ModContent.ItemType<SpareBoots>();
		}

		public override void UpdateArmorSet(Player player) {
			player.setBonus = SetBonusText.Value;
			player.GetModPlayer<SpareArmorPlayer>().SparkOnHurt = true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.WoodHelmet)
				.AddIngredient<RustedCog>(CogCost)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
