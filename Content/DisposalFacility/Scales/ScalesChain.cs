using System;
using System.Collections.Generic;
using Cogpunk.Content.DisposalFacility.Items;
using Cogpunk.Content.Research;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>
	/// The Irradiated Scales' artifact chain, the user's own since 0.100.0 (2026-12-30: "irradiated scales node chain adjustments: ..."; the one of 0.99.0 was mine). The nodes themselves are <see cref="ResearchNodes"/>'
	/// (<c>AddIrradiatedScalesChain</c>). All of it hangs on the scales' own round (<see cref="IrradiatedScalesPlayer"/>): ten seconds of fighting to light up, ten that they burn, cold for a moment.
	/// <list type="number">
	/// <item><b>Geiger Counter</b>: "should light up faster when the player takes damage, -1.5 seconds of charging time when takes damage".</item>
	/// <item><b>Decontamination</b>: "should cleanse a random debuff upon activation (except potion sickness), adds 5 seconds to the duration".</item>
	/// <item><b>Chain Reaction</b>: "All attacks while active aply irradiated (dot damage, explode when dies) and if they die with the debuff they explode dealing area damage (6 blocks) and spreading the debuff, debuff should last 2
	/// seconds" (<see cref="IrradiatedFoe"/>).</item>
	/// <item><b>Hot Zone</b>: "alies in a area arround you get the positive effects of the scales when it is active (except active skill and duration extending effects)" (<see cref="HotZone"/>).</item>
	/// <item>The fork. <b>Critical Mass</b>: "it lasts only 5 seconds but every kill and git taken while active increases duration by 2 seconds up to 1 minute, player gain increased regeneration while active". Or <b>Half-Life</b>: "a
	/// hit that would be fatal while the scales are active puts them out and heals 120 health instead, they cant charge again for 3 minutes after that, player gain increased regeneration while inactive".</item>
	/// <item><b>Omega Ray</b>: "gains a active skill that can be used while the scales are active and fires a high damage continuous beam ray for 2.5 seconds, the scales are depleted after the skill and need to charge again. the player
	/// suffes a bit os continuous knockback force while it fires and it has a brief slow motion effect before firing, it should have a 3 minute cooldown and should track the cursor slowly" (<see cref="OmegaRay"/>).</item>
	/// </list>
	/// <para>Mine to say, where the user gave no number: what being irradiated burns an enemy for and what it goes off with (<see cref="FoeBurn"/>, <see cref="BlastDamage"/>, the same whatever the weapon), how far the zone reaches, how
	/// much faster life comes back, what the ray does (<see cref="RayDamage"/>), and that "only 5 seconds" is five, Decontamination's five more or not.</para>
	/// <para>Balance (D3 rule 11, docs/balance/artifacts.csv): what they are worth is their share of a Destroyer Emblem (damage) and of a Worm Scarf (resistance), added up, and may come to 1.8 of one slot; measured with
	/// <c>tools/server-test --only batch100</c>, part <c>worth</c>.</para>
	/// <para>The research is the wearer's and synced, so every side knows it. Who burns and for how long is the wearer's own client's to say, what an enemy does with it the server's.</para>
	/// </summary>
	internal static class ScalesChain
	{
		/// <summary>Geiger Counter: what a hit taken is worth, in ticks of waiting.</summary>
		public const int HitTicks = 90;
		/// <summary>Decontamination: how much longer they burn.</summary>
		public const int LongerTicks = 5 * 60;
		/// <summary>Chain Reaction: how long an enemy stays irradiated and how far one goes off; what it loses a second and what it goes off with, for all it reaches together (neither asks for armor).</summary>
		public const int FoeTicks = 2 * 60, BlastTiles = 6, FoeBurn = 50, BlastDamage = 150;
		/// <summary>Hot Zone: how far from their wearer.</summary>
		public const int ZoneTiles = 50;
		/// <summary>Critical Mass: how long they burn at first, what a kill or a hit taken adds, and the most in all.</summary>
		public const int ShortTicks = 5 * 60, MoreTicks = 2 * 60, MostTicks = 60 * 60;
		/// <summary>Half-Life: the life it leaves, how long they stay cold, and how long nothing can hurt whoever they saved.</summary>
		public const int SavedLife = 120, ColdTicks = 3 * 60 * 60, SafeTicks = 90;
		/// <summary>Life a second, on either side of the fork.</summary>
		public const int Regeneration = 4;
		/// <summary>Omega Ray: how long until the next, and what one of its strikes does before its wearer's own bonuses.</summary>
		public const int RayRest = 3 * 60 * 60, RayDamage = 400;

		internal const int GeigerNode = 0, DeconNode = 1, ChainNode = 2, ZoneNode = 3, CriticalNode = 4, HalfLifeNode = 5, OmegaNode = 6;
		internal static readonly string[] Chain = { ResearchNodes.GeigerCounter, ResearchNodes.Decontamination, ResearchNodes.ChainReaction, ResearchNodes.HotZone, ResearchNodes.CriticalMass, ResearchNodes.HalfLife,
			ResearchNodes.OmegaRay };

		private static ResearchNode[] nodes;                       // found once: no lookup per hit or frame

		private static ResearchNode Node(int k) {
			if (nodes == null) {
				ResearchNode[] found = new ResearchNode[Chain.Length];
				for (int i = 0; i < found.Length; i++) {
					found[i] = ResearchNodes.Get(Chain[i]);
				}
				if (Array.IndexOf(found, null) >= 0) {
					return found[k];                                   // not registered yet: don't keep a partial table
				}
				nodes = found;
			}
			return nodes[k];
		}

		internal static void Unload() => nodes = null;

		/// <summary>What one of <paramref name="many"/> enemies takes of an explosion.</summary>
		public static int BlastShare(int many) => System.Math.Max(1, (int)System.MathF.Round(BlastDamage / (float)System.Math.Max(1, many)));

		public static bool Has(Player player, int node) => player.GetModPlayer<ResearchPlayer>().Has(Node(node));

		/// <summary>How long they burn, once lit.</summary>
		public static int BurnTicks(Player player) => Has(player, CriticalNode) ? ShortTicks : IrradiatedScales.PowerTicks + (Has(player, DeconNode) ? LongerTicks : 0);

		/// <summary>An enemy worth fighting: not a critter, not a statue's; a target dummy, too (how else to try the scales on).</summary>
		public static bool Counts(NPC npc) => npc != null && !npc.friendly && !npc.CountsAsACritter && !npc.SpawnedFromStatue && (npc.lifeMax > 5 || npc.immortal);

		/// <summary>Whose life a part of it takes from: a worm is one.</summary>
		public static int Body(NPC npc) => npc.realLife >= 0 && npc.realLife < Main.maxNPCs ? npc.realLife : npc.whoAmI;

		// --- what is said of it ---

		private static readonly Color Lit = new(178, 240, 0), Hot = new(250, 250, 196), Calm = new(140, 238, 128);

		private static string Line(string name, params object[] with) => Language.GetTextValue("Mods.Cogpunk.Items.IrradiatedScales.Lines." + name, with);

		/// <summary>The tooltip's lines for what the reader has researched, after the item's own.</summary>
		internal static void Tell(List<TooltipLine> tooltips, Mod mod, Player reader) {
			int last = tooltips.FindLastIndex(static line => line.Mod == "Terraria" && line.Name.StartsWith("Tooltip", StringComparison.Ordinal)), at = last >= 0 ? last : tooltips.Count;      // before what she would say
			void Add(int node, Color color, params object[] with) => Say(node, Chain[node], color, with);
			void Say(int node, string text, Color color, params object[] with) {
				if (!Has(reader, node)) {
					return;
				}
				int k = 0;
				foreach (string line in Line(text, with).Split('\n')) {
					tooltips.Insert(at++, new TooltipLine(mod, Chain[node] + k++, line) { OverrideColor = color });
				}
			}
			Add(GeigerNode, Lit, HitTicks / 60f);
			Say(DeconNode, Has(reader, CriticalNode) ? "Washed" : Chain[DeconNode], Lit, LongerTicks / 60);
			Add(ChainNode, Lit, FoeTicks / 60, FoeBurn, BlastDamage, BlastTiles);
			Add(ZoneNode, Lit, ZoneTiles);
			Add(CriticalNode, Hot, ShortTicks / 60, MoreTicks / 60, Regeneration);
			Add(HalfLifeNode, Calm, SavedLife, ColdTicks / 3600, Regeneration);
			Add(OmegaNode, Hot, OmegaRaySkill.BoundKey() ?? Line("NoKey"), OmegaRay.DamageASecond(reader), OmegaRay.Burn / 60f, RayRest / 3600);
		}
	}
}
