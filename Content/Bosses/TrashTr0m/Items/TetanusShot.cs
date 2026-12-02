using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Items
{
	/// <summary>
	/// Tetanus Shot: an accessory, a glass vaccine syringe (steel plunger and flanges, brass hub); it makes its wearer
	/// immune to <see cref="TetanusDebuff"/>. Recipe: <see cref="GlassCost"/> Glass and <see cref="MetalCost"/> Rusted
	/// Metal at a Work Bench, locked until the research node "Causes Autism" (<see
	/// cref="Research.ResearchNodes.CausesAutism"/>, <see cref="Research.ResearchRecipes"/>).
	/// </summary>
	public class TetanusShot : CogpunkItem
	{
		public const int GlassCost = 8, MetalCost = 5;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.accessory = true;
			Item.rare = ItemRarityID.Blue;
			Item.value = Item.sellPrice(silver: 40);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			int tetanus = ModContent.BuffType<TetanusDebuff>();
			if (tetanus > 0 && tetanus < player.buffImmune.Length) {
				player.buffImmune[tetanus] = true;
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.Glass, GlassCost)
				.AddIngredient<RustedMetal>(MetalCost)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
