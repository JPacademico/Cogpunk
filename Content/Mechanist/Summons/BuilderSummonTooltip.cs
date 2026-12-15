using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Summons
{
	/// <summary>
	/// A summoning item in a Builder's hands tells what its summon will do (0.41.0): the damage line in Mechanist damage (the number
	/// vanilla gives the summon every tick: the Mechanist bonus applied to the item's damage), a crit line (Mechanist damage crits;
	/// vanilla shows none for summon damage, decompiled <c>Main.MouseText_DrawItemTooltip_GetLinesInfo</c>), and the steam an
	/// attack costs. Tooltips only (no hot path).
	/// </summary>
	public sealed class BuilderSummonTooltip : GlobalItem
	{
		private static LocalizedText steamLine;

		public override bool AppliesToEntity(Item entity, bool lateInstantiation) {
			return lateInstantiation && entity.damage > 0 && entity.shoot > ProjectileID.None && entity.DamageType != null
				&& entity.DamageType.CountsAsClass(DamageClass.Summon)
				&& !(entity.shoot < ProjectileID.Sets.IsAWhip.Length && ProjectileID.Sets.IsAWhip[entity.shoot]);
		}

		public override void SetStaticDefaults() {
			steamLine = Mod.GetLocalization("Mechanist.BuilderSummon");
		}

		public override void Unload() {
			steamLine = null;
		}

		public override void ModifyTooltips(Item item, List<TooltipLine> tooltips) {
			Player player = Main.LocalPlayer;
			if (player == null || !player.GetModPlayer<BuilderPlayer>().Builder || !SummonsMinionOrSentry(item)) {
				return;
			}
			DamageClass mechanist = ModContent.GetInstance<MechanistDamage>();
			int damageIndex = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Damage");
			if (damageIndex >= 0) {
				int damage = (int)player.GetTotalDamage(mechanist).ApplyTo(item.damage);
				tooltips[damageIndex].Text = damage + " " + mechanist.DisplayName.Value;
				int crit = (int)(item.crit + player.GetTotalCritChance(mechanist) + 5E-06f);
				string critText = crit + Lang.tip[5].Value;
				int critIndex = tooltips.FindIndex(static line => line.Name == "CritChance");
				if (critIndex >= 0) {
					tooltips[critIndex].Text = critText;
				}
				else {
					tooltips.Insert(damageIndex + 1, new TooltipLine(Mod, "CritChance", critText));
				}
			}
			if (steamLine == null) {
				return;
			}
			int after = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Knockback");
			if (after < 0) {
				after = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Damage");
			}
			TooltipLine steam = new(Mod, "BuilderSteam", steamLine.Format(SteamPlayer.SummonAttackSteam)) { OverrideColor = new Color(195, 200, 205) };
			if (after >= 0) {
				tooltips.Insert(after + 1, steam);
			}
			else {
				tooltips.Add(steam);
			}
		}

		/// <summary>The item's shot is a minion or a sentry (vanilla's sample of it).</summary>
		private static bool SummonsMinionOrSentry(Item item) {
			return ContentSamples.ProjectilesByType.TryGetValue(item.shoot, out Projectile sample) && (sample.minion || sample.sentry);
		}
	}
}
