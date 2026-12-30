using System;
using System.Collections.Generic;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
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
	/// every 2 hits) since it attacks fast"): no bonus on petrified enemies; slashes and throws both curse, a stack every second
	/// hit on an enemy (<see cref="JadeCurseNPC.HalfHit"/>).</para>
	/// <para>0.36.0 (user, 2026-12-10): "the initial base damage of the weapon should be 36 and it should increase in 4 points every
	/// unlocked node" (<see cref="ModifyWeaponDamage"/>); "remove the steam cost for every weapon that isnt a mechanist class
	/// weapon" (the throw was 10 steam); the last research nodes transform it for good (<see cref="GlaiveForm"/>): its name,
	/// sprites and skill follow the wielder's research. The Fellflame Glaive's right click is a jade beam (<see
	/// cref="JadeFellBeam"/>) instead of the throw, only while infused.</para>
	/// </summary>
	public class JadeCursedGlaives : CogpunkItem, IArtifactLook
	{
		public const int Damage = 36;                                    // 0.36.0 (user): 41 -> 36, then +4 a research node
		public const int UseTime = 16;
		public const float Knockback = 3.5f;
		public const float ThrowTimeMultiplier = 1.75f;
		public const float BeamTimeMultiplier = 1.25f;                   // the Fellflame's beam: "quick", 20 ticks a use

		public static LocalizedText DemonName { get; private set; }
		public static LocalizedText FellflameName { get; private set; }
		public static LocalizedText DemonTooltip { get; private set; }
		public static LocalizedText FellflameTooltip { get; private set; }
		public static LocalizedText BeamLine { get; private set; }
		public static LocalizedText OmenLine { get; private set; }

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(JadeGlaiveThrown.RangeTiles);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                       // an artifact: never duplicated in Journey mode
			ItemID.Sets.ItemsThatAllowRepeatedRightClick[Type] = true;
			CogpunkSets.Artifact[Type] = true;
			DemonName = this.GetLocalization(nameof(DemonName));
			FellflameName = this.GetLocalization(nameof(FellflameName));
			DemonTooltip = this.GetLocalization(nameof(DemonTooltip)).WithFormatArgs(JadeGlaiveResearch.DemonHeal,
				(int)(JadeGlaiveResearch.DemonShare * 100f));
			FellflameTooltip = this.GetLocalization(nameof(FellflameTooltip)).WithFormatArgs(
				JadeGlaiveResearch.FellflameInfusionBonusTicks / 60f);
			BeamLine = this.GetLocalization(nameof(BeamLine)).WithFormatArgs((int)(JadeFellBeam.Range / 16f), (int)JadeFellBeam.PetrifiedMultiplier);
			OmenLine = this.GetLocalization(nameof(OmenLine)).WithFormatArgs((int)(JadeGlaiveResearch.OmenHeal * 100f), (int)MathF.Round(JadeGlaiveResearch.OmenShare * 100f));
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
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public override bool AltFunctionUse(Player player) => true;

		/// <summary>The Fellflame Glaive's right click is the beam while infused (0.36.1, user: "should only shoot the beam when
		/// infused, without infusion it should throw like the others"); every other right click is the throw.</summary>
		internal static bool Beams(Player player) =>
			JadeGlaiveResearch.FormOf(player) == GlaiveForm.Fellflame && JadeGlaiveResearch.IsInfused(player);

		/// <summary>The right click: one glaive thrown at a time; the Fellflame Glaive's beam when recharged (the recharge is the
		/// owner's: other clients take the owner's synced use as it comes).</summary>
		public override bool CanUseItem(Player player) {
			if (player.altFunctionUse != 2) {
				return true;
			}
			if (Beams(player)) {
				return player.whoAmI != Main.myPlayer || player.GetModPlayer<JadeGlavePlayer>().BeamRecharge <= 0;
			}
			return player.ownedProjectileCounts[ModContent.ProjectileType<JadeGlaiveThrown>()] < 1;
		}

		/// <summary>Every unlocked node of the chain adds base damage (<see cref="JadeGlaiveResearch.NodeBonusDamage"/>).</summary>
		public override void ModifyWeaponDamage(Player player, ref StatModifier damage) {
			damage.Base += JadeGlaiveResearch.NodeBonusDamage(player);
		}

		public override float UseSpeedMultiplier(Player player) =>
			JadeGlaiveResearch.IsInfused(player) ? JadeGlaiveResearch.InfusionMultiplier : 1f;

		public override float UseTimeMultiplier(Player player) => AltMultiplier(player);

		public override float UseAnimationMultiplier(Player player) => AltMultiplier(player);

		private static float AltMultiplier(Player player) {
			if (player.altFunctionUse != 2) {
				return 1f;
			}
			return Beams(player) ? BeamTimeMultiplier : ThrowTimeMultiplier;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			if (player.altFunctionUse == 2) {
				Vector2 aim = velocity.SafeNormalize(new Vector2(player.direction, 0f));
				player.ChangeDir(aim.X < 0f ? -1 : 1);             // thrown from the side it flies to (the owner; synced with the player)
				if (Beams(player)) {
					JadeFellBeam.Fire(player, source, aim, damage, knockback);
					return false;
				}
				if (SafeSpawn.TryNewProjectile(source, player.MountedCenter, aim * JadeGlaiveThrown.ThrowSpeed, ModContent.ProjectileType<JadeGlaiveThrown>(),
						damage, knockback, out _, player.whoAmI)) {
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

		// the transformation's look (0.36.0): the wielder's (the local player's) research names and draws it

		/// <summary>The held glaive's name follows the owner's form (the hotbar, the tooltip, the ground item it is dropped as).</summary>
		public override void UpdateInventory(Player player) {
			if (player.whoAmI != Main.myPlayer) {
				return;
			}
			switch (JadeGlaiveResearch.FormOf(player)) {
				case GlaiveForm.Demon:
					Item.SetNameOverride(DemonName.Value);
					break;
				case GlaiveForm.Fellflame:
					Item.SetNameOverride(FellflameName.Value);
					break;
				default:
					Item.ClearNameOverride();
					break;
			}
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			GlaiveForm form = JadeGlaiveResearch.FormOf(Main.LocalPlayer);
			if (form == GlaiveForm.Jade) {
				return;
			}
			int name = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "ItemName");
			if (name >= 0) {
				tooltips[name].Text = form == GlaiveForm.Demon ? DemonName.Value : FellflameName.Value;
			}
			int throwLine = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Tooltip1");
			if (form == GlaiveForm.Fellflame) {
				tooltips.Insert(throwLine >= 0 ? throwLine + 1 : tooltips.Count, new TooltipLine(Mod, "FellBeam", BeamLine.Value));
			}
			int last = tooltips.FindLastIndex(static line => line.Mod == "Terraria" && line.Name.StartsWith("Tooltip"));
			int at = last >= 0 ? last + 1 : tooltips.Count;
			tooltips.Insert(at, new TooltipLine(Mod, "GlaiveForm", form == GlaiveForm.Demon ? DemonTooltip.Value : FellflameTooltip.Value) {
				OverrideColor = form == GlaiveForm.Demon ? new Color(178, 240, 0) : new Color(228, 242, 10),
			});
			if (JadeGlaiveResearch.Has(Main.LocalPlayer, JadeGlaiveResearch.OmenNode)) {
				tooltips.Insert(at + 1, new TooltipLine(Mod, "FellOmen", OmenLine.Value) { OverrideColor = new Color(196, 246, 48) });
			}
		}

		/// <summary>The inventory icon: the form's sprite, fitted to the slot the way vanilla fits the base one (its scale was
		/// worked out for this item's own texture).</summary>
		public override bool PreDrawInInventory(SpriteBatch spriteBatch, Vector2 position, Rectangle frame, Color drawColor, Color itemColor,
			Vector2 origin, float scale) {
			Texture2D look = JadeGlaiveArt.Icon(JadeGlaiveResearch.FormOf(Main.LocalPlayer));
			if (look == null) {
				return true;
			}
			float fit = scale * System.Math.Max(frame.Width, frame.Height) / System.Math.Max(look.Width, look.Height);
			spriteBatch.Draw(look, position, null, drawColor, 0f, look.Size() * 0.5f, fit, SpriteEffects.None, 0f);
			return false;
		}

		/// <summary>On the ground (<see cref="ArtifactGlobalItem"/> draws artifacts): the form of whoever looks at it.</summary>
		public Texture2D LookTexture() => JadeGlaiveArt.Icon(JadeGlaiveResearch.FormOf(Main.LocalPlayer));
	}

	/// <summary>Which glaive slashes next (the owner's; the choice rides the slash's synced <c>ai[0]</c>), and the Fellflame
	/// Glaive's beam recharge (the owner's).</summary>
	public sealed class JadeGlavePlayer : ModPlayer
	{
		private int next;

		/// <summary>Owner: ticks until the Fellflame Glaive's beam can fire again (<see cref="JadeFellBeam.RechargeTicks"/>).</summary>
		internal int BeamRecharge;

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

		public override void PostUpdate() {
			if (BeamRecharge > 0) {
				BeamRecharge--;
			}
		}

		public override void UpdateDead() => BeamRecharge = 0;
	}
}
