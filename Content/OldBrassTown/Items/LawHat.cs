using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Items
{
	/// <summary>
	/// Law Hat: head piece of the Old West ranged Law armor set. Grants +<see cref="RangedDamageBonus"/>% ranged
	/// damage and +<see cref="RangedCritBonus"/>% ranged critical strike chance; full set bonus grants +<see
	/// cref="SetBulletCrit"/>% critical strike chance to weapons that consume bullets. Crafted from Tarnished Brass,
	/// Feather, and Silk after unlocking the <c>AManOfPrinciples</c> research node.
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class LawHat : CogpunkItem
	{
		public const int Defense = 4;
		public const int RangedDamageBonus = 5;
		public const int RangedCritBonus = 5;
		public const int SetBulletCrit = 10;
		public const int BarCost = 8, FeatherCost = 3, SilkCost = 5;

		public static LocalizedText SetBonusText { get; private set; }

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(RangedDamageBonus, RangedCritBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			SetBonusText = this.GetLocalization("SetBonus").WithFormatArgs(SetBulletCrit);
			if (Item.headSlot >= 0) {
				ArmorIDs.Head.Sets.DrawHatHair[Item.headSlot] = true;
			}
		}

		public override void Unload() {
			SetBonusText = null;
		}

		public override void SetDefaults() {
			Item.width = 34;
			Item.height = 20;
			Item.value = Item.sellPrice(silver: 60);
			Item.rare = ItemRarityID.Orange;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Ranged) += RangedDamageBonus / 100f;
			player.GetCritChance(DamageClass.Ranged) += RangedCritBonus;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return body.type == ModContent.ItemType<LawVest>() && legs.type == ModContent.ItemType<LawBoots>();
		}

		public override void UpdateArmorSet(Player player) {
			player.setBonus = SetBonusText.Value;
			player.GetModPlayer<LawArmorPlayer>().BulletCritSetBonus = true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient(ItemID.Feather, FeatherCost)
				.AddIngredient(ItemID.Silk, SilkCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}

	public sealed class LawArmorPlayer : ModPlayer
	{
		public bool BulletCritSetBonus;
		public bool AmmoSaveBonus;

		public override void ResetEffects() {
			BulletCritSetBonus = false;
			AmmoSaveBonus = false;
		}

		public override void ModifyWeaponCrit(Item item, ref float crit) {
			if (BulletCritSetBonus && item != null && item.useAmmo == AmmoID.Bullet) {
				crit += LawHat.SetBulletCrit;
			}
		}

		public override bool CanConsumeAmmo(Item weapon, Item ammo) {
			if (AmmoSaveBonus && Main.rand.NextFloat() < LawBoots.AmmoSavePercent / 100f) {
				return false;
			}
			return true;
		}
	}
}
