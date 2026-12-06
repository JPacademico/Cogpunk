using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Economy
{
	/// <summary>Halves the base coin value of hostile NPCs, including the value used by their treasure bags.</summary>
	internal sealed class EnemyCoinPayout : GlobalNPC
	{
		public const float Multiplier = 0.5f;
		private const int HalfGoldCopperValue = (int)(10000 * Multiplier);

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) =>
			lateInstantiation && !entity.friendly && !entity.townNPC && entity.type > NPCID.None
			&& entity.type < NPCID.Sets.CountsAsCritter.Length && !NPCID.Sets.CountsAsCritter[entity.type];

		public override void SetDefaults(NPC entity) => entity.value *= Multiplier;

		/// <summary>Halves the value of a fixed gold roll while preserving its original outcomes and probabilities.</summary>
		internal static IItemDropRule HalfGoldRoll(int minGold, int maxGold) {
			IItemDropRule[] rolls = new IItemDropRule[maxGold - minGold + 1];
			for (int i = 0; i < rolls.Length; i++) {
				rolls[i] = new CoinsRule((long)(minGold + i) * HalfGoldCopperValue);
			}
			return new OneFromRulesRule(1, rolls);
		}
	}
}
