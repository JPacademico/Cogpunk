using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// Knowledge Lost in Time (0.102.0, user, 2026-12-31: "a secret node called "Knowledge lost in time" that costs 3 knowledge points and increases the chance for rare drops for enemies that the player kills (for example if a rare item has
	/// a 1% chance to drop it should now have an 1.2%. it should not affect normal drops that are not rare)"), the research node the Puzzling Altar reveals (<see cref="Secrets.PuzzlingAltar.PuzzlingAltarSystem"/>).
	/// <para><b>Rare</b> is whatever an enemy drops less than one time in ten (<see cref="RareUnder"/>, mine): what the game itself gives as its odds, its conditions and chains worked in (<c>IItemDropRule.ReportDroprates</c>, what the bestiary
	/// shows), of vanilla's enemies, ours and other mods' alike. The game's own roll stays as it is; when that is done the server rolls once more for each of the enemy's rare things, at a fifth of its odds, with the killer's luck: a drop of
	/// 1% comes to 1.2%, and no other drop is touched. An artifact, one to a world, isn't in those lists and stays out of it.</para>
	/// <para>The kill is whose it is for the game (<c>NPC.lastInteraction</c>, the last to strike), and the server knows every player's nodes (<see cref="ResearchPlayer.SyncPlayer"/>). What drops outside the game's lists asks <see
	/// cref="Chance"/>.</para>
	/// </summary>
	public sealed class RareFind : GlobalNPC
	{
		public const float More = 0.2f, RareUnder = 0.1f;

		private readonly record struct Rare(int Item, int Least, int Most, float Odds, List<IItemDropRuleCondition> Conditions);

		private static readonly Dictionary<int, Rare[]> known = new();        // by the enemy's net id, worked out at the first kill of its kind

		public override void Unload() => known.Clear();

		public static bool IsRare(float chance) => chance > 0f && chance < RareUnder - 0.0005f;

		/// <summary>Whoever killed it, if they have the node (the server, or a single player).</summary>
		public static bool Knows(NPC npc, out Player killer) {
			killer = npc.lastInteraction >= 0 && npc.lastInteraction < Main.maxPlayers ? Main.player[npc.lastInteraction] : null;
			return killer?.active == true && killer.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.KnowledgeLostInTime);
		}

		/// <summary>The odds (0..1) of something rolled outside the game's lists as <paramref name="npc"/> dies.</summary>
		public static float Chance(NPC npc, float chance) => IsRare(chance) && Knows(npc, out _) ? chance * (1f + More) : chance;

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || npc.SpawnedFromStatue || !Knows(npc, out Player killer)) {
				return;
			}
			DropAttemptInfo info = new() { player = killer, npc = npc, IsExpertMode = Main.expertMode, IsMasterMode = Main.masterMode, IsInSimulation = false, rng = Main.rand };
			foreach (Rare rare in Of(npc.netID)) {
				if (killer.RollLuck(Math.Max(1, (int)MathF.Round(1f / (rare.Odds * More)))) == 0 && May(rare, info)) {
					CommonCode.DropItem(info, rare.Item, Main.rand.Next(rare.Least, rare.Most + 1));
				}
			}
		}

		private static bool May(in Rare rare, DropAttemptInfo info) {
			if (rare.Conditions != null) {
				foreach (IItemDropRuleCondition condition in rare.Conditions) {
					if (!condition.CanDrop(info)) {
						return false;
					}
				}
			}
			return true;
		}

		/// <summary>The rare things of an enemy, by the game's own lists.</summary>
		private static Rare[] Of(int netId) {
			if (known.TryGetValue(netId, out Rare[] have)) {
				return have;
			}
			List<DropRateInfo> all = new();
			try {
				foreach (IItemDropRule rule in Main.ItemDropsDB.GetRulesForNPCID(netId)) {
					rule.ReportDroprates(all, new DropRateInfoChainFeed(1f));
				}
			}
			catch (Exception e) {                                     // another mod's rule that can't say its odds
				SafeLog.Warn("RareFind.Odds", "The odds of enemy {0}'s drops couldn't be read: {1}", netId, e.Message);
			}
			List<Rare> rare = new();
			foreach (DropRateInfo drop in all) {
				if (IsRare(drop.dropRate) && drop.itemId > ItemID.None && drop.itemId < ItemLoader.ItemCount) {
					rare.Add(new Rare(drop.itemId, Math.Max(1, drop.stackMin), Math.Max(1, Math.Max(drop.stackMin, drop.stackMax)), drop.dropRate, drop.conditions));
				}
			}
			return known[netId] = rare.ToArray();
		}
	}
}
