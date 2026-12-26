using Cogpunk.Content.DisposalFacility.Boss;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Items
{
	/// <summary>
	/// The Salamancer's treasure bag (Expert and Master: <c>ItemDropRule.BossBag</c>, D3 rule 0): what its hall was built of, to build with, the metal of
	/// its tier, and the coins of its value. Classic gets the same directly.
	/// </summary>
	public class SalamancerBag : CogpunkItem
	{
		public const int MinBlocks = 40, MaxBlocks = 80, MinStripes = 20, MaxStripes = 40, MinBars = 18, MaxBars = 30, MinEctoplasm = 10, MaxEctoplasm = 18;

		public override void SetStaticDefaults() {
			ItemID.Sets.BossBag[Type] = true;
			Item.ResearchUnlockCount = 3;
		}

		public override void SetDefaults() {
			Item.maxStack = Item.CommonMaxStack;
			Item.consumable = true;
			Item.width = 32;
			Item.height = 32;
			Item.rare = ItemRarityID.Purple;
			Item.expert = true;
		}

		public override bool CanRightClick() => true;

		private static IItemDropRule[] Contents() => new[] {
			ItemDropRule.Common(ItemID.ChlorophyteBar, 1, MinBars, MaxBars),
			ItemDropRule.Common(ItemID.Ectoplasm, 1, MinEctoplasm, MaxEctoplasm),
			ItemDropRule.Common(ModContent.ItemType<RepositoryConcrete>(), 1, MinBlocks, MaxBlocks),
			ItemDropRule.Common(ModContent.ItemType<LeadPlating>(), 1, MinBlocks, MaxBlocks),
			ItemDropRule.Common(ModContent.ItemType<HazardStripe>(), 1, MinStripes, MaxStripes),
		};

		public override void ModifyItemLoot(ItemLoot itemLoot) {
			foreach (IItemDropRule rule in Contents()) {
				itemLoot.Add(rule);
			}
			itemLoot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<Salamancer>()));
		}

		public static void AddContents(LeadingConditionRule classic) {
			foreach (IItemDropRule rule in Contents()) {
				classic.OnSuccess(rule);
			}
		}
	}
}
