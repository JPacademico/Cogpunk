using System;
using System.Collections.Generic;
using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.Desert.Weapons;
using Cogpunk.Content.Research;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Items
{
	/// <summary>
	/// The Mechactus Core (0.24.0), Mechactus's artifact (user, 2026-12-07: "once it is killed it should drop the mechactus
	/// artifact accessory that transform the player into a mechactus for 30 seconds or until it breaks (150 health
	/// mechactus). The button to activate has to be defined by the player on config"). Worn, the player's own key (<see
	/// cref="MechactusFormSystem.Transform"/>, unbound until set in Settings &gt; Controls) turns them into a half-size
	/// Mechactus (<see cref="MechactusFormPlayer"/>) for <see cref="FormSeconds"/> s or until its <see cref="MechLife"/>
	/// plating breaks; then it recharges for <see cref="CooldownSeconds"/> s. Once per world (an artifact).
	/// <para>These are the plain Core's numbers; its research (<see cref="MechactusCoreChain"/>, 0.65.0) builds on them.</para>
	/// </summary>
	public class MechactusCore : CogpunkItem
	{
		public const int FormSeconds = 20;             // user, 2026-12-23: "lower mechactus tranformation base duration to 20 seconds" (30 before)
		public const int MechLife = 150;
		public const int MechArmor = 10;               // user, 2026-12-23: "nerf the base armor of the mech transformation to 10" (20 in 0.65.0)
		public const int CooldownSeconds = 180;        // user, 2026-12-23: "increase the cooldown to 3 minutes" (60 before)
		public const int CooldownTicks = CooldownSeconds * 60;
		/// <summary>The form's guns (D3 rule 11, docs/balance/accessories.csv): generic damage, both guns in turn.</summary>
		public const int SpikeDamage = 16;
		public const int SpikeInterval = 6;            // 10 spikes a second at full speed
		/// <summary>The miniguns wind up (user, 2026-12-23: "make it so the fire rate does not already start at full speed but instead
		/// increase at the course of 1.25 seconds (to give the spinning machine gun feel)"): from a quarter of the full rate, where
		/// vanilla's Laser Machinegun starts too (decompiled <c>Projectile.AI_075</c>: a shot every 24 ticks, down to one every 6), to all
		/// of it.</summary>
		public const int SpinUpTicks = 75, SlowestSpikeInterval = 24;
		public const float SpikeSpeed = 13f;
		/// <summary>The needles stick and burst as the Cak-ti's do (0.65.0).</summary>
		public const int NeedlesToBurst = CaktiSpike.BurstCount;
		public const double BurstMultiplier = CaktiSpike.BurstDamageMultiplier;
		public const int NukeDamage = 60;
		public const float NukeRadiusTiles = 4.5f;
		public const int NukeCooldownTicks = 240;      // 4 s
		/// <summary>Upgraded's pressurized spike (user: "dealing 250 damage and piercing up to 5 targets (5s colldown)").</summary>
		public const int RailDamage = 250, RailTargets = 5, RailCooldownTicks = 300;
		/// <summary>Self Destruction (user: "explodes dealing 500 damage on a 20 block area"): the area is a radius.</summary>
		public const int SelfDestructDamage = 500, SelfDestructRadiusTiles = 20;
		public const int ArtifactCritBonus = 4;        // Generic's 4% + 4 = the artifacts' 8% base

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(FormSeconds, MechLife, MechArmor, CooldownSeconds / 60);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                                  // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.accessory = true;
			Item.rare = ModContent.RarityType<Artifacts.ArtifactRarity>();
			Item.value = Item.sellPrice(gold: 8);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<MechactusFormPlayer>().Worn = true;
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			Player viewer = Main.LocalPlayer;
			ResearchPlayer research = viewer is { active: true } ? MechactusCoreChain.Of(viewer) : null;
			if (MechactusCoreChain.Nodes(research) > 0) {
				ShowResearched(tooltips, research);
			}
			AddKey(tooltips, "Transform", MechactusFormSystem.Transform);
			if (MechactusCoreChain.Has(research, ResearchNodes.CoreUpgraded)) {
				AddKey(tooltips, "Rail", MechactusFormSystem.Rail);
			}
			if (MechactusCoreChain.Has(research, ResearchNodes.CoreSelfDestruct)) {
				AddKey(tooltips, "SelfDestruct", MechactusFormSystem.SelfDestruct);
			}
		}

		/// <summary>The tooltip's numbers as the viewer's research makes them.</summary>
		private void ShowResearched(List<TooltipLine> tooltips, ResearchPlayer research) {
			string[] lines = base.Tooltip.Format(MechactusCoreChain.FormSeconds(research), MechactusCoreChain.MaxLife(research),
				MechactusCoreChain.Armor(research), CooldownSeconds / 60).Split('\n');
			foreach (TooltipLine line in tooltips) {
				if (line.Mod == "Terraria" && line.Name.StartsWith("Tooltip", StringComparison.Ordinal)
					&& int.TryParse(line.Name.AsSpan("Tooltip".Length), out int k) && k >= 0 && k < lines.Length) {
					line.Text = lines[k];
				}
			}
		}

		private void AddKey(List<TooltipLine> tooltips, string which, ModKeybind keybind) {
			string key = MechactusFormSystem.BoundKey(keybind);
			string text = Mod.GetLocalization("Items.MechactusCore." + which + (key == null ? "Unbound" : "Bound")).Format(key ?? "");
			tooltips.Add(new TooltipLine(Mod, "Mechactus" + which, text) { OverrideColor = key == null ? new Color(255, 120, 150) : new Color(250, 150, 178) });
		}
	}
}
