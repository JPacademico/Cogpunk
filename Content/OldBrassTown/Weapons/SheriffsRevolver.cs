using System.Collections.Generic;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Weapons
{
	/// <summary>
	/// The Sheriff's Revolver, found in Old Brass Town's locked Brass Strongbox: 33 damage with a Musket Ball (<see
	/// cref="Damage"/> + the bullet's 7), <see cref="UseTime"/> use time, 6% crit (vanilla's 4% + <c>Item.crit</c>
	/// 2). A polished brass magnum; the left click is precise, within <see cref="AimSpread"/> degree of the aim. It
	/// fires a fast brass bullet (<see cref="SheriffsBullet"/>) that bounces once off a wall, and always bounces
	/// towards an enemy when one is in sight. <b>Bullets</b>: every shot takes a bullet (<c>useAmmo =
	/// AmmoID.Bullet</c>, vanilla's ammo rules), and whatever the bullet it fires the magnum's own ricocheting round
	/// with the bullet's damage and knockback added (a special bullet's own effects don't carry over). The weapon's
	/// damage was the user's 33 with no ammo; it is <see cref="Damage"/> now, so a Musket Ball (+7, the anchor's
	/// own) gives the same 33 and better bullets more, as vanilla's guns.
	/// </summary>
	public class SheriffsRevolver : CogpunkItem, ISteamSkill
	{
		public const int Damage = 26, UseTime = 23;
		public const int BurstSteamCost = 15;                        // 0.17.0 (user: 'the spray skill from sheriff revolver should cost 15 steam now'; 20 before)
		public const int BurstInterval = 4;
		public const float AimSpread = 1f;
		public const float ShotSpeed = 16f;                         // px per update: 32 px/tick (the bullet updates twice a tick)
		public const float BurstSpread = 0.05f;                     // radians each way: a fanned hammer isn't a rifle
		public const float MuzzleDistance = 34f;

		public int SkillSteamCost => BurstSteamCost;

		/// <summary>The alt use is the burst: its shots count its steam for the Spring Gloves.</summary>
		public int SteamForUse(Player player) => player.altFunctionUse != 0 ? player.GetModPlayer<SteamPlayer>().GetCost(BurstSteamCost) : 0;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(GunCylinderPlayer.Chambers, GunCylinderPlayer.ReloadTicks / 60f,
			BurstSteamCost, GunCylinderPlayer.AutoReloadDelay / 60f);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			GunCylinderPlayer.Register(Type);                       // its own cylinder (0.10.0)
			Core.Visuals.GunRecoil.Register(Type, kickBackPx: 4f, kickUpRadians: 0.18f, durationTicks: 12);   // 0.17.0: a gentler kick (user: 'too exagerated')
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 3.5f;
			Item.DamageType = DamageClass.Ranged;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.shoot = ModContent.ProjectileType<SheriffsBullet>();
			Item.shootSpeed = ShotSpeed;
			Item.useAmmo = AmmoID.Bullet;
			Item.UseSound = SoundID.Item41 with { Pitch = -0.15f };
			Item.width = 44;
			Item.height = 24;
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ItemRarityID.Orange;
		}

		public override bool AltFunctionUse(Player player) => true;

		public override bool CanUseItem(Player player) {
			if (!player.GetModPlayer<GunCylinderPlayer>().CanFire(Type)) {
				return false;
			}
			if (player.altFunctionUse == 2 && player.whoAmI == Main.myPlayer) {
				return player.GetModPlayer<SteamPlayer>().CanPayAttack(BurstSteamCost);   // the hint or the overheat when it can't
			}
			return true;
		}

		// The burst: every round left, one every BurstInterval ticks, in one use (vanilla fires a use's shots each time its
		// useTime runs out within its useAnimation, decompiled Player.ItemCheck_OwnerOnlyCode).
		public override float UseTimeMultiplier(Player player) => player.altFunctionUse == 2 ? BurstInterval / (float)UseTime : 1f;

		public override float UseAnimationMultiplier(Player player) {
			if (player.altFunctionUse != 2) {
				return 1f;
			}
			int rounds = System.Math.Max(1, player.GetModPlayer<GunCylinderPlayer>().Rounds(Type));
			return BurstInterval * rounds / (float)UseTime;
		}

		public override Vector2? HoldoutOffset() => new Vector2(-4f, 0f);

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			GunCylinderPlayer cylinder = player.GetModPlayer<GunCylinderPlayer>();
			if (cylinder.Rounds(Type) <= 0) {
				return false;                                       // the cylinder ran dry mid-burst
			}
			bool burst = player.altFunctionUse == 2;
			type = ModContent.ProjectileType<SheriffsBullet>();     // any bullet: the magnum's own round, the bullet's damage added
			if (burst && player.ItemUsesThisAnimation == 1) {
				player.GetModPlayer<SteamPlayer>().Spend(BurstSteamCost);   // CanUseItem checked it as the burst began
			}
			Vector2 direction = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 muzzle = direction * MuzzleDistance;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
			if (!burst) {
				velocity = velocity.RotatedBy(Main.rand.NextFloat(-1f, 1f) * MathHelper.ToRadians(AimSpread));   // owner-only: synced with the shot
			}
			if (burst) {
				velocity = velocity.RotatedByRandom(BurstSpread);
				if (player.ItemUsesThisAnimation > 1) {
					Terraria.Audio.SoundEngine.PlaySound(SoundID.Item41 with { Pitch = 0.1f, MaxInstances = 4 }, position);
				}
			}
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			cylinder.Fired(Type);
			return false;
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			SteamSkillTooltip.AddNoTankLine(Mod, tooltips, BurstSteamCost);
			GunCylinderPlayer cylinder = Main.LocalPlayer.GetModPlayer<GunCylinderPlayer>();
			int index = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Knockback");
			TooltipLine rounds = new(Mod, "Rounds", Language.GetTextValue("Mods.Cogpunk.Items.SheriffsRevolver.Rounds", cylinder.Rounds(Type), GunCylinderPlayer.Chambers));
			if (index >= 0) {
				tooltips.Insert(index + 1, rounds);
			}
			else {
				tooltips.Add(rounds);
			}
		}
	}
}
