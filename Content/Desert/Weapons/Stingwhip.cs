using Cogpunk.Content.Desert.Items;
using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// Stingwhip (0.38.0, user, 2026-12-14: ""stingwhip" that should be as strong as tar whip and cause poison, it should also deal
	/// 50% more damage when hitting with the tip"): a Cogscorpion's tail on a tarnished brass grip, the Deathsting for its tip.
	/// The Tar Whip's numbers (<see cref="Junkyard.Weapons.TarWhip"/>: <see cref="Damage"/> damage, its knockback, speed and range,
	/// a <see cref="StingwhipDebuff.TagDamage"/> tag, -10% a further enemy); every lash poisons for <see
	/// cref="StingwhipProjectile.PoisonTicks"/>, and a lash whose tip strikes (<see cref="Core.Combat.WhipTip"/>: the last control
	/// points) deals <see cref="TipBonusPercent"/>% more. Set up like ExampleMod 1.4.4's <c>ExampleWhip</c>.
	/// </summary>
	public class Stingwhip : CogpunkItem
	{
		public const int Damage = Junkyard.Weapons.TarWhip.Damage;     // "as strong as tar whip": 35
		public const float Knockback = Junkyard.Weapons.TarWhip.Knockback;
		public const float ShootSpeed = Junkyard.Weapons.TarWhip.ShootSpeed;
		public const int TipBonusPercent = 50;                         // "deal 50% more damage when hitting with the tip"
		public const int BarCost = 8, JadeCost = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(StingwhipDebuff.TagDamage, TipBonusPercent,
			StingwhipProjectile.PoisonTicks / 60);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToWhip(ModContent.ProjectileType<StingwhipProjectile>(), Damage, Knockback, ShootSpeed);
			Item.width = 32;
			Item.height = 32;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.Orange;
		}

		// Whips take melee prefixes (ExampleMod 1.4.4 ExampleWhip).
		public override bool MeleePrefix() => true;

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Deathsting>()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient<Gems.Items.Jade>(JadeCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}

	/// <summary>The Stingwhip's tag (vanilla's tag rules: <see cref="DesertWhipTags"/>): minions and sentries deal <see
	/// cref="TagDamage"/> more to a tagged enemy, the Tar Whip's and the Spinal Tap's.</summary>
	public class StingwhipDebuff : CogpunkBuff
	{
		public const int TagDamage = 7;
		public const int TagTicks = 240;

		public override void SetStaticDefaults() {
			BuffID.Sets.IsATagBuff[Type] = true;
		}
	}
}
