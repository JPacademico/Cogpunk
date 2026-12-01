using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Content.OldBrassTown.NPCs;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown
{
	internal sealed class OldBrassTownEnemyLoot : GlobalNPC
	{
		public override void ModifyNPCLoot(NPC npc, NPCLoot npcLoot) {
			if (npc.ModNPC is BrassBandit or Dinamitrom or MechanicalBull or Sheriff) {
				npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<TarnishedBrassOre>(), 1, 1, 4));
			}
		}
	}
}
