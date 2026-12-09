using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Accessories
{
	/// <summary>
	/// The <see cref="MechanistEmblem"/> in the Wall of Flesh's emblem roll, "just like all other classes" (user, 2026-12-09).
	/// Vanilla rolls one emblem out of four with the same rule object in two places (decompiled 1.4.4
	/// <c>ItemDropDatabase.RegisterBoss_WOF</c>: <c>new LeadingConditionRule(new Conditions.NotExpert()).OnSuccess(
	/// ItemDropRule.OneFromOptionsNotScalingWithLuck(1, 490, 491, 489, 2998))</c> on the boss for Classic, and the same roll in its
	/// Treasure Bag, item 3324, for Expert and Master); its class (<c>OneFromOptionsNotScaledWithLuckDropRule</c>) keeps the
	/// options in a public <c>dropIds</c> array that both the roll and the bestiary read. So the emblem is added to that array:
	/// one emblem still drops, each of the five 1 time in 5, and the bestiary says so. Another mod's emblem added the same way
	/// stays (the array is extended, never replaced). If no such roll is found (a mod rebuilt the Wall's loot), the emblem drops
	/// on its own 1 time in 5 instead, Classic from the boss and from the bag in Expert and Master, and a warning is logged once.
	/// Load-time only (the drop database is built once), so no hot path.
	/// </summary>
	public static class MechanistEmblemDrop
	{
		public const int FallbackDenominator = 5;
		private const int MaxDepth = 8;

		/// <summary>True if a vanilla emblem roll was found in <paramref name="rules"/> (searched through chained, expert-mode and
		/// master-mode rules, <see cref="MaxDepth"/> deep) and now holds the emblem.</summary>
		public static bool AddToEmblemRoll(List<IItemDropRule> rules) {
			if (rules == null) {
				return false;
			}
			bool found = false;
			for (int i = 0; i < rules.Count; i++) {
				found |= Visit(rules[i], 0);
			}
			return found;
		}

		private static bool Visit(IItemDropRule rule, int depth) {
			if (rule == null || depth > MaxDepth) {
				return false;
			}
			bool found = false;
			switch (rule) {
				case OneFromOptionsNotScaledWithLuckDropRule roll:
					found |= Extend(ref roll.dropIds);
					break;
				case OneFromOptionsDropRule luckRoll:
					found |= Extend(ref luckRoll.dropIds);
					break;
				case DropBasedOnExpertMode byMode:
					found |= Visit(byMode.ruleForNormalMode, depth + 1);
					found |= Visit(byMode.ruleForExpertMode, depth + 1);
					break;
				case DropBasedOnMasterMode byMaster:
					found |= Visit(byMaster.ruleForDefault, depth + 1);
					found |= Visit(byMaster.ruleForMasterMode, depth + 1);
					break;
			}
			List<IItemDropRuleChainAttempt> chained = rule.ChainedRules;
			if (chained != null) {
				for (int i = 0; i < chained.Count; i++) {
					found |= Visit(chained[i]?.RuleToChain, depth + 1);
				}
			}
			return found;
		}

		/// <summary>An emblem roll (it holds the Warrior Emblem) gets the Mechanist Emblem once; anything else is left alone.</summary>
		private static bool Extend(ref int[] options) {
			if (options == null || Array.IndexOf(options, (int)ItemID.WarriorEmblem) < 0) {
				return false;
			}
			int emblem = ModContent.ItemType<MechanistEmblem>();
			if (Array.IndexOf(options, emblem) >= 0) {
				return true;
			}
			int[] grown = new int[options.Length + 1];
			Array.Copy(options, grown, options.Length);
			grown[^1] = emblem;
			options = grown;
			return true;
		}
	}

	/// <summary>The Wall of Flesh's own drops (Classic): <see cref="MechanistEmblemDrop"/>.</summary>
	public sealed class MechanistEmblemWallDrop : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => entity.type == NPCID.WallofFlesh;

		public override void ModifyNPCLoot(NPC npc, NPCLoot npcLoot) {
			if (MechanistEmblemDrop.AddToEmblemRoll(npcLoot.Get(false))) {
				return;
			}
			SafeLog.Warn("MechanistEmblem.NoWallRoll", "No Wall of Flesh emblem roll found; the Mechanist Emblem drops on its own (1 in {0}).",
				MechanistEmblemDrop.FallbackDenominator);
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			classic.OnSuccess(ItemDropRule.Common(ModContent.ItemType<MechanistEmblem>(), MechanistEmblemDrop.FallbackDenominator));
			npcLoot.Add(classic);
		}
	}

	/// <summary>The Wall of Flesh's Treasure Bag (Expert and Master): <see cref="MechanistEmblemDrop"/>.</summary>
	public sealed class MechanistEmblemBagDrop : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => entity.type == ItemID.WallOfFleshBossBag;

		public override void ModifyItemLoot(Item item, ItemLoot itemLoot) {
			if (MechanistEmblemDrop.AddToEmblemRoll(itemLoot.Get(false))) {
				return;
			}
			SafeLog.Warn("MechanistEmblem.NoBagRoll", "No Wall of Flesh Treasure Bag emblem roll found; the Mechanist Emblem drops on its own (1 in {0}).",
				MechanistEmblemDrop.FallbackDenominator);
			itemLoot.Add(ItemDropRule.Common(ModContent.ItemType<MechanistEmblem>(), MechanistEmblemDrop.FallbackDenominator));
		}
	}
}
