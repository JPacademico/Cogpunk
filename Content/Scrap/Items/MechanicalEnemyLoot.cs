using Cogpunk.Core.Systems;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Items
{
	internal sealed class MechanicalEnemyLoot : GlobalNPC
	{
		public override void ModifyNPCLoot(NPC npc, NPCLoot npcLoot) {
			if (!npc.friendly && CogpunkSets.IsMechanical(npc)) {
				npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<RustedCog>(), 1, 1, 3));
			}
		}
	}
}
