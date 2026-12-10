using System.Collections.Generic;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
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
	/// Jade Cursed Glaives, an artifact once one of Jadey's weapons. A pair of glaives, each one weapon: two long
	/// jade blades sweeping out from a gilt shield guard and curling up into points.
	/// <para>0.18.0 (user: "increase jade cursed blade weapon damage to 41 but remove the 50% increased damage to jade cursed
	/// enemies. make so the right click throw also aply jade curse. the weapon should aly jade curse at half efficiency (1 stack
	/// every 2 hits) since it attacks fast"): 41 damage, no bonus on petrified enemies; slashes and throws both curse, a stack
	/// every second hit on an enemy (<see cref="JadeCurseNPC.HalfHit"/>).</para>
	/// </summary>
	public class JadeCursedGlaives : CogpunkItem, ISteamSkill
	{
		public const int Damage = 41;                                    // 0.18.0: 35 -> 41 (user)
		public const int UseTime = 16;
		public const float Knockback = 3.5f;
		public const float ThrowTimeMultiplier = 1.75f;
		public const int ThrowSteamCost = 10;

		public int SkillSteamCost => ThrowSteamCost;

		/// <summary>The alt use is the throw: its hits count its steam for the Spring Gloves.</summary>
		public int SteamForUse(Player player) => player.altFunctionUse != 0 ? player.GetModPlayer<SteamPlayer>().GetCost(ThrowSteamCost) : 0;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(JadeGlaiveThrown.RangeTiles, ThrowSteamCost);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                       // an artifact: never duplicated in Journey mode
			ItemID.Sets.ItemsThatAllowRepeatedRightClick[Type] = true;
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 70;
			Item.height = 26;
			Item.DamageType = DamageClass.Melee;
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.noMelee = true;
			Item.noUseGraphic = true;
			Item.autoReuse = true;
			Item.shoot = ModContent.ProjectileType<JadeGlaiveSlash>();
			Item.shootSpeed = 1f;
			Item.UseSound = SoundID.Item1 with { Pitch = 0.25f, Volume = 0.8f };
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ModContent.RarityType<Artifacts.ArtifactRarity>();
		}

		public override bool AltFunctionUse(Player player) => true;

		/// <summary>One glaive thrown at a time, and the throw's steam in the tank (the owner asks; the hint or the overheat when
		/// it can't pay).</summary>
		public override bool CanUseItem(Player player) {
			if (player.altFunctionUse != 2) {
				return true;
			}
			if (player.ownedProjectileCounts[ModContent.ProjectileType<JadeGlaiveThrown>()] >= 1) {
				return false;
			}
			return player.whoAmI != Main.myPlayer || player.GetModPlayer<SteamPlayer>().CanPayAttack(ThrowSteamCost);
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			SteamSkillTooltip.AddNoTankLine(Mod, tooltips, ThrowSteamCost);
		}

		public override void ModifyWeaponDamage(Player player, ref StatModifier damage) {
			if (player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.FellEnergy)) {
				damage.Base += JadeGlaiveResearch.FellBaseDamage;
			}
		}

		public override float UseSpeedMultiplier(Player player) =>
			JadeGlaiveResearch.IsInfused(player) ? JadeGlaiveResearch.InfusionMultiplier : 1f;

		public override float UseTimeMultiplier(Player player) => player.altFunctionUse == 2 ? ThrowTimeMultiplier : 1f;

		public override float UseAnimationMultiplier(Player player) => player.altFunctionUse == 2 ? ThrowTimeMultiplier : 1f;

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			if (player.altFunctionUse == 2) {
				Vector2 aim = velocity.SafeNormalize(new Vector2(player.direction, 0f));
				player.ChangeDir(aim.X < 0f ? -1 : 1);             // thrown from the side it flies to (the owner; synced with the player)
				if (SafeSpawn.TryNewProjectile(source, player.MountedCenter, aim * JadeGlaiveThrown.ThrowSpeed, ModContent.ProjectileType<JadeGlaiveThrown>(),
						damage, knockback, out _, player.whoAmI)) {
					player.GetModPlayer<SteamPlayer>().Spend(ThrowSteamCost);   // CanUseItem checked it (Shoot runs on the owner)
					SoundEngine.PlaySound(SoundID.Item7 with { Pitch = 0.1f }, player.Center);
				}
				return false;
			}
			int kind = player.GetModPlayer<JadeGlavePlayer>().NextSlash(player.ownedProjectileCounts[ModContent.ProjectileType<JadeGlaiveThrown>()] > 0);
			// aimed at the cursor: vanilla's shot gives the direction to the mouse (Shoot use style); the slash keeps it
			// in its synced ai[2]
			int slashPose = kind | (JadeGlaiveResearch.IsInfused(player) ? JadeGlaiveSlash.InfusedPoseBit : 0);
			if (SafeSpawn.TryNewProjectile(source, player.MountedCenter, Vector2.Zero, type, damage, knockback, out _, player.whoAmI,
					slashPose, player.itemAnimationMax, JadeGlaiveSlash.PackAim(velocity)) && JadeGlaiveResearch.HasFellEnergy(player)) {
				Vector2 aim = velocity.SafeNormalize(new Vector2(player.direction, 0f));
				SafeSpawn.TryNewProjectile(source, player.MountedCenter, aim * JadeFellSlash.Speed, ModContent.ProjectileType<JadeFellSlash>(),
					JadeGlaiveResearch.ScaleDamage(damage, JadeFellSlash.DamageScale), knockback, out _, player.whoAmI, kind);
			}
			return false;
		}
	}

	/// <summary>Which glaive slashes next (the owner's; the choice rides the slash's synced <c>ai[0]</c>).</summary>
	public sealed class JadeGlavePlayer : ModPlayer
	{
		private int next;

		/// <summary>0: the front glaive ("\/"); only the front one while the back one is thrown.</summary>
		public int NextSlash(bool backThrown) {
			if (backThrown) {
				next = 1;
				return 0;
			}
			int kind = next;
			next = 1 - next;
			return kind;
		}
	}
}
