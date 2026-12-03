using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	/// <summary>Increases the quantities of successful loot rolls, preserving the original drop rules.</summary>
	internal sealed class EliteLoot : ModSystem
	{
		private static NPC rollingLootFor;

		public override void Load() {
			try {
				On_NPC.NPCLoot_DropItems += DuringLootRoll;
				On_Item.NewItem_Inner += IncreaseItemDrop;
			}
			catch (Exception error) {
				SafeLog.Error("Elites.ItemLootHook", error);
			}
			try {
				On_NPC.NPCLoot_DropMoney += IncreaseCoinPayout;
			}
			catch (Exception error) {
				SafeLog.Error("Elites.CoinLootHook", error);
			}
		}

		public override void Unload() => rollingLootFor = null;

		private static void DuringLootRoll(On_NPC.orig_NPCLoot_DropItems orig, NPC npc, Player closestPlayer) {
			NPC previous = rollingLootFor;
			rollingLootFor = Main.netMode != NetmodeID.MultiplayerClient && EliteNPC.GetTier(npc) != EliteTier.None ? npc : null;
			try {
				orig(npc, closestPlayer);
			}
			finally {
				rollingLootFor = previous;
			}
		}

		private static int IncreaseItemDrop(On_Item.orig_NewItem_Inner orig, IEntitySource source, int x, int y, int width, int height,
			Item itemToClone, int type, int stack, bool noBroadcast, int prefix, bool noGrabDelay, bool reverseLookup) {
			NPC npc = rollingLootFor;
			if (npc == null || itemToClone != null || source is not EntitySource_Loot loot || loot.Entity != npc || stack <= 0
				|| type <= ItemID.None || type >= ItemLoader.ItemCount || !ContentSamples.ItemsByType.TryGetValue(type, out Item sample)
				|| sample.questItem || sample.rare == ItemRarityID.Quest || sample.master || ItemID.Sets.IsAPickup[type]
				|| ItemID.Sets.BossBag[type] || CogpunkSets.NeverStolen[type] || CogpunkSets.Artifact[type]) {
				return orig(source, x, y, width, height, itemToClone, type, stack, noBroadcast, prefix, noGrabDelay, reverseLookup);
			}

			// Add half of the original quantity per tier. Round odd half-stacks by a fair coin flip.
			long twiceBonus = (long)stack * (int)EliteNPC.GetTier(npc);
			long total = stack + twiceBonus / 2 + ((twiceBonus & 1) == 1 && Main.rand.NextBool() ? 1 : 0);
			int stackLimit = Math.Max(stack, Math.Min(sample.maxStack, short.MaxValue));
			int firstStack = (int)Math.Min(total, stackLimit);
			int index = orig(source, x, y, width, height, itemToClone, type, firstStack, noBroadcast, prefix, noGrabDelay, reverseLookup);
			long remaining = total - firstStack;
			// Instanced drops use the original rule's recipient list, so only their existing stack can be increased.
			if (remaining <= 0 || noBroadcast || (uint)index >= Main.maxItems || !Main.item[index].active || Main.item[index].type != type) {
				return index;
			}

			// Every tier adds at most two extra stacks. A full world keeps its existing items.
			Item extra = null;
			Rectangle area = new(x, y, width, height);
			for (int i = 0; i < 2 && remaining > 0 && HasFreeItemSlot(); i++) {
				extra ??= Main.item[index].Clone();
				extra.stack = (int)Math.Min(remaining, Math.Min(extra.maxStack, short.MaxValue));
				if (!SafeSpawn.TryNewItem(source, area, extra, out _)) {
					break;
				}
				remaining -= extra.stack;
			}
			return index;
		}

		private static bool HasFreeItemSlot() {
			for (int i = 0; i < Main.maxItems; i++) {
				if (!Main.item[i].active && Main.timeItemSlotCannotBeReusedFor[i] == 0) {
					return true;
				}
			}
			return false;
		}

		private static void IncreaseCoinPayout(On_NPC.orig_NPCLoot_DropMoney orig, NPC npc, Player closestPlayer) {
			float baseValue = npc.value;
			EliteTier tier = EliteNPC.GetTier(npc);
			float increasedValue = baseValue * (1f + (int)tier * 0.5f);
			// Vanilla's stacked luck, Midas and Blood Moon bonuses can raise the float by nearly 20 times before casting to int.
			float safeValueLimit = (int.MaxValue - Math.Max(0, npc.extraValue)) / 20f;
			if (tier == EliteTier.None || baseValue <= 0f || !float.IsFinite(increasedValue) || increasedValue >= safeValueLimit) {
				orig(npc, closestPlayer);
				return;
			}
			// Preserve the native luck roll, denomination splitting and money from effects such as Lucky Coin.
			npc.value = increasedValue;
			try {
				orig(npc, closestPlayer);
			}
			finally {
				npc.value = baseValue;
			}
		}
	}
}
