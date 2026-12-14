using Cogpunk.Content.Desert.Items;
using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// Stingspear (0.38.0, user, 2026-12-14: ""stingspear" melee spear that aply poison and when hitting with the tip it deals 50%
	/// more damage, same moveset as "tetanus" spear (also the charged attack)"): a lance of tarnished brass tipped with the
	/// Deathsting. The Tetanus's moveset (<see cref="ChargedLanceProjectile"/>: quick thrusts out and back at the cursor, a
	/// right-click charge of +<see cref="ChargeStepPercent"/>% a <see cref="ChargeStepTicks"/>-tick step up to <see
	/// cref="MaxChargeSteps"/>), reaching <see cref="ReachTiles"/> tiles; every hit poisons for <see cref="PoisonTicks"/>, and a
	/// hit with its point (<see cref="StingspearProjectile"/>: the last 24 px) deals <see cref="TipBonusPercent"/>% more.
	/// </summary>
	public class Stingspear : CogpunkItem
	{
		public const int Damage = 27;                        // "same moveset as tetanus": the Tetanus's damage too (my call; docs/balance/weapons.csv)
		public const int UseTime = 24;                       // the Tetanus's
		public const float ReachTiles = 8.5f;
		public const int ChargeStepTicks = 15, ChargeStepPercent = 80, MaxChargeSteps = 5;   // the Tetanus's charge
		public const int MaxChargePercent = ChargeStepPercent * MaxChargeSteps;
		public const int TipBonusPercent = 50;              // "when hitting with the tip it deals 50% more damage"
		public const int PoisonTicks = 240;                  // my call: 4 s
		public const int BarCost = 12, JadeCost = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(TipBonusPercent, ChargeStepPercent, MaxChargePercent);

		public override void SetStaticDefaults() {
			ItemID.Sets.Spears[Type] = true;
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 5.5f;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;                       // hold to keep thrusting, re-aimed every time
			Item.noMelee = true;                         // the lance does the hitting
			Item.noUseGraphic = true;
			Item.shoot = ModContent.ProjectileType<StingspearProjectile>();
			Item.shootSpeed = 1f;                        // only the direction is used
			Item.width = 56;
			Item.height = 56;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.Orange;
		}

		public override bool AltFunctionUse(Player player) => true;

		// One lance at a time, like every vanilla spear.
		public override bool CanUseItem(Player player) {
			return player.ownedProjectileCounts[Item.shoot] < 1;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			float mode = player.altFunctionUse == 2 ? ChargedLanceProjectile.Charging : ChargedLanceProjectile.Quick;
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI, ai0: mode);
			return false;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Deathsting>()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient<Gems.Items.Jade>(JadeCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
