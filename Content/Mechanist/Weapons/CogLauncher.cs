using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// The Cog-launcher. Redrawn -05b. It fires that Rusted Cog (<see cref="CogLauncherCog"/>, spinning like the
	/// Scrap armor's) straight ahead, which passes through <see cref="CogLauncherCog.Pierce"/> enemies, rebounds off
	/// <see cref="CogLauncherCog.MaxBounces"/> walls, and hits an enemy it already hit for <see
	/// cref="CogLauncherCog.RepeatBonus"/>x.
	/// <para>While it fires the game draws <see cref="CogLauncherLayer"/>'s frames instead of the item sprite
	/// (<c>noUseGraphic</c>): the ram punched forward through the empty cup, back with the next cog dropping in,
	/// loaded.</para>
	/// <para>0.44.0 (user: "add bone to the recipe of cog launcher and make it a bit stronger"): <see cref="Bones"/> Bones join
	/// its recipe (the Dungeon's after Skeletron, or the Tar Tyrant's: a T3 gun now) and it hits for 35 (was 31).</para>
	/// </summary>
	public class CogLauncher : MechanistWeapon
	{
		public const int Cost = 4, Damage = 35, UseTime = 24;
		public const int BrassBars = 8, PolishedMetals = 4, RustedCogs = 28, Bones = 15;
		public const float ShotSpeed = 13f;
		public const float MuzzleDistance = 34f;                   // the hand to the cog's hub in the cup

		/// <summary>The hand holds the grip 12 px in from the gun's back, its middle 2 px below the arm (vanilla's
		/// <c>HoldoutOffset</c>, read by <see cref="CogLauncherLayer"/> too).</summary>
		public static readonly Vector2 Holdout = new(-12f, 2f);

		public override decimal SteamCost => Cost;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(CogLauncherCog.Pierce, CogLauncherCog.MaxBounces,
			(int)System.Math.Round((CogLauncherCog.RepeatBonus - 1f) * 100f));

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 4f;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                              // CogLauncherLayer draws the piston's frames
			Item.UseSound = SoundID.Item61 with { Pitch = 0.25f, Volume = 0.8f };
			Item.shoot = ModContent.ProjectileType<CogLauncherCog>();
			Item.shootSpeed = ShotSpeed;
			Item.width = 60;
			Item.height = 32;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
			Item.rare = ItemRarityID.Orange;
		}

		public override Vector2? HoldoutOffset() => Holdout;

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 muzzle = velocity.SafeNormalize(Vector2.UnitX * player.direction) * MuzzleDistance;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(VanillaRecipeGroups.Musket)
				.AddIngredient<TarnishedBrassBar>(BrassBars)
				.AddIngredient<PolishedMetal>(PolishedMetals)
				.AddIngredient<RustedCog>(RustedCogs)
				.AddIngredient(ItemID.Bone, Bones)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
