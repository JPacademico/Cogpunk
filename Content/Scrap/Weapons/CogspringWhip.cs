using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Weapons
{
	/// <summary>A post-Skeletron Cogwhip upgrade that fires a bouncing cog for each enemy hit.</summary>
	public sealed class CogspringWhip : CogpunkItem
	{
		public const int Damage = 28, TagDamage = 7;
		public const int BrassCost = 8, BoneCost = 25;
		public const float Knockback = 2f, ShootSpeed = 5f;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(TagDamage);

		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 1;

		public override void SetDefaults() {
			Item.DefaultToWhip(ModContent.ProjectileType<CogspringWhipProjectile>(), Damage, Knockback, ShootSpeed);
			Item.width = 48;
			Item.height = 42;
			Item.rare = ItemRarityID.Orange;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
		}

		public override bool MeleePrefix() => true;

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Cogwhip>()
				.AddIngredient<TarnishedBrassBar>(BrassCost)
				.AddIngredient(ItemID.Bone, BoneCost)
				.AddTile(TileID.Anvils)
				.AddCondition(Condition.DownedSkeletron)
				.Register();
		}
	}
}
