using System;
using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// <b>Pyromania</b> (0.86.0, user: "add a new node to the mais research tab called "pyromania" that costs a knowledge point and makes so fire burn effects last longer (+1.5 seconds)"): every burn its
	/// researcher puts on an enemy (<see cref="CogpunkSets.Burn"/>) lasts <see cref="ResearchNodes.PyromaniaTicks"/> longer, whatever it comes from: a weapon, an arrow, a flask, a summon, an aura,
	/// a combination's passive.
	/// <para>Vanilla has one door for all of them, <c>NPC.AddBuff</c>, and the player's own side is who goes through it first: with others about, their client, which sends the longer time on; the
	/// server only passes it on (quietly). What burns without them, lava, a town NPC's shot or a trap, is worked out by the server then, so in a single player's game it is left as it is too.</para>
	/// </summary>
	public sealed class Pyromania : ModSystem
	{
		public override void Load() {
			try {
				On_NPC.AddBuff += BurnLonger;
			}
			catch (Exception e) {
				SafeLog.Error("Research.Pyromania", e);                     // the node does nothing then, and nothing else breaks
			}
		}

		private static bool Theirs(NPC npc) {
			if ((uint)Main.myPlayer >= Main.maxPlayers || npc.friendly || npc.lavaWet || PoisonImmunityHooks.StruckByOthers) {
				return false;                                                   // a dedicated server is nobody (255)
			}
			Player player = Main.player[Main.myPlayer];
			return player.active && player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Pyromania);
		}

		private static void BurnLonger(On_NPC.orig_AddBuff orig, NPC npc, int type, int time, bool quiet) {
			if (!quiet && time > 0 && time < int.MaxValue - ResearchNodes.PyromaniaTicks && CogpunkSets.IsBurn(type) && Theirs(npc)) {
				time += ResearchNodes.PyromaniaTicks;
			}
			orig(npc, type, time, quiet);
		}
	}
}
