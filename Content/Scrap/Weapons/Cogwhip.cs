using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Weapons
{
	/// <summary>An early whip with a weighted cog on a braided rope lash.</summary>
	public sealed class Cogwhip : CogpunkItem
	{
		public const int Damage = 15, TagDamage = 4;
		public const int CogCost = 8, RopeCost = 20;
		public const float Knockback = 1f, ShootSpeed = 4f;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(TagDamage);

		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 1;

		public override void SetDefaults() {
			Item.DefaultToWhip(ModContent.ProjectileType<CogwhipProjectile>(), Damage, Knockback, ShootSpeed);
			Item.width = 48;
			Item.height = 42;
			Item.rare = ItemRarityID.White;
			Item.value = Item.sellPrice(silver: 40);
		}

		public override bool MeleePrefix() => true;

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<RustedCog>(CogCost)
				.AddIngredient(ItemID.Rope, RopeCost)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
