using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.Junkyard.Tiles;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Accessories
{
	/// <summary>
	/// Polished Cog: +<see cref="SteamRegenBonus"/>% steam regeneration (<see cref="SteamPlayer.SteamRegenMultiplier"/>,
	/// which scales every refill). A Scrappy Trunk trinket (<see cref="CogpunkSets.ScrappyTrunkTrinket"/>), or crafted
	/// at the Rust Polisher from <see cref="CogCost"/> Rusted Cogs and <see cref="MetalCost"/> Polished Metal.
	/// <para>0.15.0 (user, 2026-12-03: "polished cog should cost 40 rusted cogs and 5 polished metal now, but give +7%
	/// steam regen instead of the speed while overheated"): until then +20% movement speed while overheated, from 60
	/// Rusted Cogs. The steam is the owner's (<see cref="SteamPlayer"/>), so the bonus only matters on the owner's
	/// client, where it is applied like every steam bonus (every side runs it harmlessly).</para>
	/// </summary>
	public class PolishedCog : CogpunkItem
	{
		public const int SteamRegenBonus = 7;
		public const int CogCost = 40, MetalCost = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(SteamRegenBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			CogpunkSets.ScrappyTrunkTrinket[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 50);
			Item.rare = ItemRarityID.Blue;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<SteamPlayer>().SteamRegenMultiplier += SteamRegenBonus / 100f;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<RustedCog>(CogCost)
				.AddIngredient<PolishedMetal>(MetalCost)
				.AddTile<RustPolisherTile>()
				.Register();
		}
	}
}
