using Cogpunk.Content.Gems;
using Cogpunk.Content.Research;
using Terraria;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// The Jade Cursed Glaives' research chain, its first artifact chain (0.18.0, user: "Now artifact weapons should have their
	/// on chain of nodes ... first artifact node chain should be for the jade cursed blade (should only affect this weapon, like an
	/// updgrade): 1 - "lapidate" costs 1 knowledge point and makes so the weapon deals 20% more damage to petrified enemies. 2 -
	/// "throw proficiency" costs a full set of ninja armor and increases damage for the right mouse click throw attack by 20%. 3 -
	/// "jade treatment" costs a knowledge point and makes so it heals 5 health per hit on petrified enemies, and heals 10 if it
	/// kills a petrified enemy"). The nodes are in the Artifacts tab under the glaives' record (<see cref="ResearchNodes"/>); their
	/// effects only touch the glaives' own slash and throw (<see cref="JadeGlaiveSlash"/>, <see cref="JadeGlaiveThrown"/>), read
	/// on the owner's client, where vanilla works out a player's hit.
	/// </summary>
	internal static class JadeGlaiveResearch
	{
		/// <summary>Lapidate (on an enemy turned to jade) and Throw Proficiency (the throw), before the hit.</summary>
		public static void Modify(Player owner, NPC target, bool thrown, ref NPC.HitModifiers modifiers) {
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			if (research.Has(ResearchNodes.Lapidate) && JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.LapidateBonus;
			}
			if (thrown && research.Has(ResearchNodes.ThrowProficiency)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.ThrowProficiencyBonus;
			}
		}

		/// <summary>Jade Treatment, after the hit: <paramref name="wasPetrified"/> read before this hit's own curse stack. The kill's
		/// heal replaces the hit's (10, not 15). Vanilla's <c>Player.Heal</c>: the green number, capped at full life.</summary>
		public static void Treat(Player owner, NPC target, bool wasPetrified) {
			if (!wasPetrified || owner.whoAmI != Main.myPlayer || owner.dead || !owner.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.JadeTreatment)) {
				return;
			}
			owner.Heal(target.life <= 0 || !target.active ? ResearchNodes.JadeTreatmentKillHeal : ResearchNodes.JadeTreatmentHeal);
		}
	}
}
