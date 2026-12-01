using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// Flings a chained bear trap towards the cursor (<see cref="TrapperChainProjectile"/>); snaps shut on the first
	/// enemy reached, biting overlapping enemies, and reels back in. The projectile holds the item use active until it
	/// returns, capped at <see cref="MinCycleTicks"/> minimum cycle time.
	/// </summary>
	public class TrapperChain : MechanistWeapon
	{
		public const int Cost = 5;
		public const int Damage = 35;
		/// <summary>The fastest a throw can follow the last one (a bite at point-blank range): the cycle is otherwise the
		/// trap's round trip.</summary>
		public const int MinCycleTicks = 20;
		public const float ThrowSpeed = 15f;

		public override int SteamCost => Cost;

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.crit = 0;                                 // + the player's base 4% = 4%
			Item.knockBack = 6f;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = MinCycleTicks;                  // the trap then holds the use until it's back (TrapperChainProjectile)
			Item.useAnimation = MinCycleTicks;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                      // the projectile draws the chain from the hand
			Item.UseSound = SoundID.Item1 with { Pitch = -0.3f };
			Item.shoot = ModContent.ProjectileType<TrapperChainProjectile>();
			Item.shootSpeed = ThrowSpeed;
			Item.width = 32;
			Item.height = 32;
			Item.value = Item.sellPrice(gold: 1);
			Item.rare = ItemRarityID.Green;
		}

		protected override bool CanUseMechanist(Player player) {
			return player.ownedProjectileCounts[Item.shoot] < 1;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			SafeSpawn.TryNewProjectile(source, player.MountedCenter, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}
	}
}
