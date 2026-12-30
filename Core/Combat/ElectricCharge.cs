using System;
using System.Collections.Generic;
using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// How charged somebody is with electricity (0.88.0, user: "Add a new debuff effect called "Shocked!" it should increase electric damage taken by 5% and can stack up to 3 times"): each stack is <see
	/// cref="PercentEach"/>% more from whatever is <see cref="HitElement.Electric"/>, for enemies and players alike, on top of a machine's own weakness (<see cref="Elements"/>). The debuffs that hold the
	/// stacks, what gives them and what the third does are content (<c>Content/Electric</c>), which says here which they are.
	/// </summary>
	public static class ElectricCharge
	{
		public const int PercentEach = 5;

		/// <summary>What the third stack takes from its victim as it lets go: this much of the blow that brought it, on top of it (0.91.0, user: "instead of a fixed 30 damage for the lightning proc make it
		/// 50% of the damage that caused the proc as bonus damage"; it was 30 for one version).</summary>
		public const int DischargePercent = 50;
		public const float DischargeShare = DischargePercent / 100f;

		/// <summary>The debuffs of one stack and of two (0: none registered).</summary>
		internal static int Once, Twice;

		private static readonly List<Func<NPC, bool>> live = new();

		/// <summary>Enemies whose touch is electric only at times (a jellyfish while it discharges, whoever a Naga Mage has shielded): from a system's or a set's loading.</summary>
		internal static void LiveWhile(Func<NPC, bool> when) => live.Add(when);

		internal static void Forget() {
			Once = Twice = 0;
			live.Clear();
		}

		/// <summary>Is <paramref name="npc"/>'s touch electric this moment?</summary>
		public static bool Touch(NPC npc) {
			if (npc.type > 0 && npc.type < Systems.CogpunkSets.ElectricTouch.Length && Systems.CogpunkSets.ElectricTouch[npc.type]) {
				return true;
			}
			foreach (Func<NPC, bool> when in live) {
				if (when(npc)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The stacks on an enemy: 0 to 2 (the third lets go of all). A part of something bigger carries none itself: they are on the whole (<see cref="Bearer"/>).</summary>
		public static int Of(NPC npc) {
			npc = Bearer(npc);
			return Twice > 0 && npc.HasBuff(Twice) ? 2 : Once > 0 && npc.HasBuff(Once) ? 1 : 0;
		}

		public static int Of(Player player) => Twice > 0 && player.HasBuff(Twice) ? 2 : Once > 0 && player.HasBuff(Once) ? 1 : 0;

		/// <summary>Who of a many-part enemy bears its charge: the one whose life they share.</summary>
		public static NPC Bearer(NPC npc) {
			int head = npc.realLife;
			return head >= 0 && head < Main.maxNPCs && head != npc.whoAmI && Main.npc[head].active ? Main.npc[head] : npc;
		}

		/// <summary>How many times over electricity hurts <paramref name="player"/>.</summary>
		public static float Factor(Player player) => 1f + Of(player) * PercentEach / 100f;
	}
}
