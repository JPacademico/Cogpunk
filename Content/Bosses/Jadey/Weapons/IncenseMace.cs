using Cogpunk.Content.Bosses.Jadey.Buffs;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// Incense Mace, one of Jadey's four weapons.
	/// <list type="bullet">
	/// <item><b>Left click</b>: a flail (<see cref="IncenseMaceHead"/>, vanilla's flail AI as ExampleMod 1.4.4's
	/// <c>ExampleFlail</c>: hold to spin it, release to throw it; thrown into an enemy it hits for double, as
	/// vanilla's flails, <c>ItemID.Sets.ToolTipDamageMultiplier</c> 2). <see cref="SwingSteam"/> steam a use.</item>
	/// <item><b>Right click</b>: <see cref="IncenseAura"/> rolls out from the wielder: every ally within <see
	/// cref="AuraRadiusTiles"/> tiles of it as it reaches them (the wielder too) is blessed (<see
	/// cref="IncenseBlessing"/>: +<see cref="DamageBonus"/> damage and attack speed for <see cref="BlessingTicks"/>
	/// ticks); then the censer needs <see cref="CooldownTicks"/> ticks to rekindle (<see cref="IncenseBurntOut"/>),
	/// and the right click waits for it. <see cref="AuraSteam"/> steam.</item>
	/// </list>
	/// </summary>
	public class IncenseMace : MechanistWeapon
	{
		public const int Damage = 38;
		public const int UseTime = 45;
		public const float Knockback = 7f;
		public const float ShootSpeed = 12f;
		public const int SwingSteam = 5, AuraSteam = 20;
		public const int BlessingTicks = 35 * 60;
		public const int CooldownTicks = 30 * 60;
		public const float AuraRadiusTiles = 25f;
		public const float AuraRadius = AuraRadiusTiles * 16f;
		public const float DamageBonus = 0.10f, SpeedBonus = 0.10f;

		public override int SteamCost => SwingSteam;
		public override bool IsMelee => true;

		public override int SteamCostFor(Player player) => player.altFunctionUse == 2 ? AuraSteam : SwingSteam;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs((int)AuraRadiusTiles, (int)System.Math.Round(DamageBonus * 100f),
			BlessingTicks / 60, CooldownTicks / 60, AuraSteam);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			ItemID.Sets.ToolTipDamageMultiplier[Type] = 2f;
		}

		public override void SetDefaults() {
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.damage = Damage;
			Item.crit = 0;
			Item.knockBack = Knockback;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.channel = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;
			Item.shoot = ModContent.ProjectileType<IncenseMaceHead>();
			Item.shootSpeed = ShootSpeed;
			Item.UseSound = SoundID.Item1;
			Item.width = 30;
			Item.height = 30;
			Item.rare = ItemRarityID.Orange;
			Item.value = Item.sellPrice(gold: 2, silver: 50);
		}

		public override bool AltFunctionUse(Player player) => true;

		/// <summary>The right click: only once the censer has rekindled. The left: one head out at a time.</summary>
		protected override bool CanUseMechanist(Player player) {
			if (player.altFunctionUse == 2) {
				return !player.HasBuff<IncenseBurntOut>();
			}
			return player.ownedProjectileCounts[Item.shoot] < 1;
		}

		/// <summary>The owner: the right click rolls out the aura (and puts out the censer); the left throws the head.</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			if (player.altFunctionUse == 2) {
				player.AddBuff(ModContent.BuffType<IncenseBurntOut>(), CooldownTicks);
				if (!SafeSpawn.TryNewProjectile(source, player.Center, Vector2.Zero, ModContent.ProjectileType<IncenseAura>(), 0, 0f, out _, player.whoAmI)) {
					IncenseAura.Bless(player);                   // no room for the aura: the wielder still gets theirs
				}
				SoundEngine.PlaySound(SoundID.Item44 with { Pitch = -0.2f, Volume = 0.7f }, player.Center);
				return false;
			}
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}
	}
}
