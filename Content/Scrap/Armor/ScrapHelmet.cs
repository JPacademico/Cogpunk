using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Armor
{
	/// <summary>
	/// Scrap armor head: increased damage and crit. Also owns the set bonus: 12% movement speed and,
	/// while moving, a bouncing cog lobbed every 0.75 s at the nearest enemy, or behind the player when none is near
	/// (<see cref="ScrapArmorPlayer"/>). The brass cogs on all three pieces spin through <see
	/// cref="AnimatedEquip"/>.
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class ScrapHelmet : CogpunkItem
	{
		public const int CogFrames = 4;
		public const int CogTicksPerFrame = 6;      // one tooth step every 0.1 s
		public const int MoveSpeedBonus = 12;
		public const int DamageBonus = 5, CritBonus = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus, CritBonus);

		public static LocalizedText SetBonusText { get; private set; }

		public override void Load() {
			AnimatedEquip.Register(this, EquipType.Head, CogFrames, CogTicksPerFrame);
		}

		public override void Unload() {
			SetBonusText = null;
		}

		public override void SetStaticDefaults() {
			SetBonusText = this.GetLocalization("SetBonus").WithFormatArgs(MoveSpeedBonus, ScrapArmorPlayer.CogInterval / 60f,
				ScrapArmorPlayer.CogDamage);
		}

		public override void SetDefaults() {
			Item.width = 26;
			Item.height = 24;
			Item.value = Item.sellPrice(silver: 30);
			Item.rare = ItemRarityID.White;
			Item.defense = 5;                                // 0.16.0 (user, 2026-12-03): 'revert scrap armor nerf, back to 16 total armor' (5/6/5)
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Generic) += DamageBonus / 100f;
			player.GetCritChance(DamageClass.Generic) += CritBonus;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) {
			return body.type == ModContent.ItemType<ScrapBreastplate>() && legs.type == ModContent.ItemType<ScrapLeggings>();
		}

		public override void UpdateArmorSet(Player player) {
			player.setBonus = SetBonusText.Value;
			player.moveSpeed += MoveSpeedBonus / 100f;
			player.GetModPlayer<ScrapArmorPlayer>().CogVolley = true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<RustedCog>(6)
				.AddRecipeGroup(VanillaRecipeGroups.GoldBar, 4)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
