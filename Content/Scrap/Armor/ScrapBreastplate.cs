using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Armor
{
	/// <summary>Scrap armor body: more mana, steam and minion capacity. Set bonus: <see cref="ScrapHelmet"/>.</summary>
	[AutoloadEquip(EquipType.Body)]
	public class ScrapBreastplate : CogpunkItem
	{
		public const int ManaBonus = 20, SteamBonus = 20, MinionBonus = 1;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(ManaBonus, SteamBonus, MinionBonus);

		public override void Load() {
			AnimatedEquip.Register(this, EquipType.Body, ScrapHelmet.CogFrames, ScrapHelmet.CogTicksPerFrame);
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 20;
			Item.value = Item.sellPrice(silver: 50);
			Item.rare = ItemRarityID.White;
			Item.defense = 6;                                // 0.16.0 (user, 2026-12-03): 'revert scrap armor nerf, back to 16 total armor' (5/6/5)
		}

		public override void UpdateEquip(Player player) {
			player.statManaMax2 += ManaBonus;
			player.GetModPlayer<SteamPlayer>().SteamMaxBonus += SteamBonus;
			player.maxMinions += MinionBonus;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<RustedCog>(8)
				.AddRecipeGroup(RecipeGroupID.IronBar, 8)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
