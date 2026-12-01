using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Weapons
{
	/// <summary>
	/// Tetanus (Trash-Tr0m drop, melee): a long, thin, rusted needle of a lance reaching <see cref="ReachTiles"/>
	/// tiles. Every attack goes where the player aims, in any direction: the lance follows the cursor while it is
	/// out, and holding the button keeps thrusting. Every hit gives the target <see cref="TetanusDebuff"/> (+<see
	/// cref="TetanusDebuff.DamageTakenPercent"/>% damage taken) for <see cref="DebuffTicks"/> ticks.
	/// </summary>
	public class Tetanus : CogpunkItem
	{
		public const int UseTime = 24;
		public const float ReachTiles = 8.5f;
		public const int ChargeStepTicks = 15;
		public const int ChargeStepPercent = 80;
		public const int MaxChargeSteps = 5;
		public const int MaxChargePercent = ChargeStepPercent * MaxChargeSteps;
		public const int DebuffTicks = 120;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(ChargeStepPercent, MaxChargePercent, TetanusDebuff.DamageTakenPercent);

		public override void SetStaticDefaults() {
			ItemID.Sets.Spears[Type] = true;
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = 27;
			Item.crit = 0;                               // + the player's base 4% = 4%
			Item.knockBack = 5.5f;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;                       // hold to keep thrusting, re-aimed every time
			Item.noMelee = true;                         // the lance does the hitting and plays the sounds (every client sees it)
			Item.noUseGraphic = true;
			Item.shoot = ModContent.ProjectileType<TetanusProjectile>();
			Item.shootSpeed = 1f;                        // only the direction is used
			Item.width = 56;
			Item.height = 56;
			Item.value = Item.sellPrice(gold: 1);
			Item.rare = ItemRarityID.Blue;
		}

		public override bool AltFunctionUse(Player player) => true;

		// One lance at a time, like every vanilla spear.
		public override bool CanUseItem(Player player) {
			return player.ownedProjectileCounts[Item.shoot] < 1;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			float mode = player.altFunctionUse == 2 ? TetanusProjectile.Charging : TetanusProjectile.Quick;
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI, ai0: mode);
			return false;
		}
	}
}
