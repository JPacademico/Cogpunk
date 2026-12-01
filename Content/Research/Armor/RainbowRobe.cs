using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research.Armor
{
	/// <summary>The Rainbow Robe, unlocked by the research node "RGBT": the Jade Robe's cut in bands of every gem.</summary>
	[AutoloadEquip(EquipType.Body)]
	public class RainbowRobe : CogpunkItem
	{
		public const int Defense = 6, ManaBonus = 60, ManaCostReduction = 12, MagicDamage = 5;
		public const int WizardCrit = 10, MagicHatMana = 60;
		public const int GemCost = 3;
		public const float ExtraSpread = 0.1f;                 // radians either side, in turn

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(ManaBonus, ManaCostReduction, MagicDamage);

		public override void Load() {
			if (Main.netMode == NetmodeID.Server) {
				return;
			}
			EquipLoader.AddEquipTexture(Mod, $"{Texture}_{EquipType.Legs}", EquipType.Legs, this);
		}

		public override void SetStaticDefaults() {
			ArmorIDs.Body.Sets.HidesHands[Item.bodySlot] = false;
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 18;
			Item.height = 14;
			Item.defense = Defense;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.Orange;
		}

		public override void UpdateEquip(Player player) {
			player.statManaMax2 += ManaBonus;
			player.manaCost -= ManaCostReduction / 100f;
			player.GetDamage(DamageClass.Magic) += MagicDamage / 100f;
			player.GetModPlayer<RainbowRobePlayer>().Worn = true;
		}

		public override void SetMatch(bool male, ref int equipSlot, ref bool robes) {
			robes = true;
			int legs = EquipLoader.GetEquipSlot(Mod, Name, EquipType.Legs);
			if (legs > 0) {
				equipSlot = legs;
			}
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return head.type == ItemID.WizardHat || head.type == ItemID.MagicHat;
		}

		public override void UpdateArmorSet(Player player) {
			if (player.armor[0].type == ItemID.WizardHat) {
				player.setBonus = Language.GetTextValue("ArmorSetBonus.Wizard");
				player.GetCritChance(DamageClass.Magic) += WizardCrit;
			}
			else {
				player.setBonus = Language.GetTextValue("ArmorSetBonus.MagicHat");
				player.statManaMax2 += MagicHatMana;
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(ResearchRecipes.GemRobes)
				.AddIngredient(ItemID.Amethyst, GemCost)
				.AddIngredient(ItemID.Topaz, GemCost)
				.AddIngredient(ItemID.Sapphire, GemCost)
				.AddIngredient(ItemID.Emerald, GemCost)
				.AddIngredient(ItemID.Ruby, GemCost)
				.AddIngredient(ItemID.Diamond, GemCost)
				.AddIngredient(ItemID.Amber, GemCost)
				.AddIngredient<Gems.Items.Jade>(GemCost)
				.AddTile(TileID.Loom)
				.Register();
		}
	}

	/// <summary>
	/// The Rainbow Robe's extra shot: the owner, as a gem mage weapon fires, sends one more of the shot's projectile
	/// (the shot's own type, damage and knockback), turned <see cref="RainbowRobe.ExtraSpread"/> to one side, then
	/// the other. No mana: the use already paid.
	/// </summary>
	public sealed class RainbowRobePlayer : ModPlayer
	{
		public bool Worn;
		private bool side;

		public override void ResetEffects() {
			Worn = false;
		}

		public override bool Shoot(Item item, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			if (!Worn || Player.whoAmI != Main.myPlayer || type <= ProjectileID.None || item == null
				|| !item.DamageType.CountsAsClass(DamageClass.Magic) || !ResearchRecipes.IsGemWeapon(item)) {
				return true;
			}
			side = !side;
			Vector2 turned = velocity.RotatedBy(side ? RainbowRobe.ExtraSpread : -RainbowRobe.ExtraSpread);
			SafeSpawn.TryNewProjectile(source, position, turned, type, damage, knockback, out _, Player.whoAmI);
			return true;
		}
	}
}
