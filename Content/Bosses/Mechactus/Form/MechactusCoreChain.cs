using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Research;
using Terraria;
using N = Cogpunk.Content.Research.ResearchNodes;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// What the Mechactus Core's research gives the mech (0.65.0; the chain and its numbers are the user's, 2026-12-23). "all the
	/// core node effects should be aplyed to the transformation and are not for the player to keep after it is out of the mech":
	/// nothing here is ever added to the player; the form's own code asks for a value when it needs one. A null research (no
	/// player) gives the plain Core. Every lookup is allocation-free and the unlocked nodes are known on every side (D2).
	/// </summary>
	public static class MechactusCoreChain
	{
		private static readonly string[] Chain = {
			N.CoreDuration, N.CorePlates, N.CoreHoming, N.CorePointy, N.CoreUpgraded, N.CoreSpiked, N.CoreSelfDestruct,
		};

		public static ResearchPlayer Of(Player player) => player.GetModPlayer<ResearchPlayer>();

		public static bool Has(ResearchPlayer research, string node) => research != null && research.Has(node);

		/// <summary>How many of the chain's nodes are unlocked.</summary>
		public static int Nodes(ResearchPlayer research) {
			int count = 0;
			foreach (string node in Chain) {
				if (Has(research, node)) {
					count++;
				}
			}
			return count;
		}

		public static int FormSeconds(ResearchPlayer research) =>
			MechactusCore.FormSeconds + (Has(research, N.CoreDuration) ? N.CoreDurationSeconds : 0);

		public static int MaxLife(ResearchPlayer research) => MechactusCore.MechLife
			+ (Has(research, N.CorePlates) ? N.CorePlatesLife : 0)
			+ (Has(research, N.CoreUpgraded) ? N.CoreUpgradedLife : 0)
			+ (Has(research, N.CoreSelfDestruct) ? N.CoreSelfDestructLife : 0);

		public static int Armor(ResearchPlayer research) => MechactusCore.MechArmor
			+ (Has(research, N.CorePlates) ? N.CorePlatesArmor : 0)
			+ (Has(research, N.CoreUpgraded) ? N.CoreUpgradedArmor : 0)
			+ (Has(research, N.CoreSelfDestruct) ? N.CoreSelfDestructArmor : 0);

		/// <summary>Every unlocked node adds 1 to the spikes' damage.</summary>
		public static int SpikeDamage(ResearchPlayer research) => MechactusCore.SpikeDamage + Nodes(research) * N.CoreSpikeDamagePerNode;

		public static int NukeDamage(ResearchPlayer research) => Has(research, N.CoreHoming) ? N.CoreHomingNukeDamage : MechactusCore.NukeDamage;

		/// <summary>The missile's blast radius in pixels.</summary>
		public static float NukeRadius(ResearchPlayer research) =>
			(Has(research, N.CoreHoming) ? N.CoreHomingNukeRadiusTiles : MechactusCore.NukeRadiusTiles) * 16f;

		public static int NeedlesToBurst(ResearchPlayer research) =>
			Has(research, N.CoreSpiked) ? N.CoreSpikedNeedles : MechactusCore.NeedlesToBurst;

		public static double BurstMultiplier(ResearchPlayer research) =>
			MechactusCore.BurstMultiplier * (Has(research, N.CoreSpiked) ? N.CoreSpikedBurst : 1d);

		/// <summary>Extra rocket time in vanilla's units (Lightning Boots have 7, ten ticks of thrust each).</summary>
		public static int ExtraRocketTime(ResearchPlayer research) => Has(research, N.CoreUpgraded) ? N.CoreUpgradedRocketTime : 0;
	}
}
