using System.Collections.Generic;
using Cogpunk.Content.Bosses.Mechactus.Form;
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
	/// </summary>
	public class MechactusCore : CogpunkItem
	{
		public const int FormSeconds = 30;
		public const int FormTicks = FormSeconds * 60;
		public const int MechLife = 150;
		public const int CooldownSeconds = 60;
		public const int CooldownTicks = CooldownSeconds * 60;
		/// <summary>The form's guns (D3 rule 11, docs/balance/accessories.csv): generic damage, both guns in turn.</summary>
		public const int SpikeDamage = 16;
		public const int SpikeInterval = 6;            // 10 spikes a second
		public const float SpikeSpeed = 13f;
		public const int NukeDamage = 60;
		public const int NukeCooldownTicks = 240;      // 4 s
		public const int ArtifactCritBonus = 4;        // Generic's 4% + 4 = the artifacts' 8% base

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(FormSeconds, MechLife, CooldownSeconds);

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
			string key = MechactusFormSystem.BoundKey();
			string text = key == null
				? Mod.GetLocalization("Items.MechactusCore.Unbound").Value
				: Mod.GetLocalization("Items.MechactusCore.Bound").Format(key);
			tooltips.Add(new TooltipLine(Mod, "MechactusKey", text) { OverrideColor = key == null ? new Color(255, 120, 150) : new Color(250, 150, 178) });
		}
	}
}
