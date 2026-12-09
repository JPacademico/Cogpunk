using Cogpunk.Core.Templates;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Items
{
	/// <summary>
	/// Mechactus's Expert/Master treasure bag: desert cactus plating, meteorite alloy bars, and its coin value.
	/// The <see cref="Manuals.Items.CactusSchematic"/> drops separately once per fighting player on the first world kill.
	/// </summary>
	public class MechactusBag : CogpunkItem
	{
		public const int MinCactus = 40, MaxCactus = 60;
		public const int MinMeteoriteBars = 15, MaxMeteoriteBars = 25;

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

		public override void ModifyItemLoot(ItemLoot itemLoot) {
			AddContents(itemLoot);
			itemLoot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<Mechactus>()));
		}

		public static void AddContents(ILoot loot) {
			loot.Add(ItemDropRule.Common(ItemID.Cactus, 1, MinCactus, MaxCactus));
			loot.Add(ItemDropRule.Common(ItemID.MeteoriteBar, 1, MinMeteoriteBars, MaxMeteoriteBars));
		}

		public static void AddContents(LeadingConditionRule classic) {
			classic.OnSuccess(ItemDropRule.Common(ItemID.Cactus, 1, MinCactus, MaxCactus));
			classic.OnSuccess(ItemDropRule.Common(ItemID.MeteoriteBar, 1, MinMeteoriteBars, MaxMeteoriteBars));
		}
	}

	// 0.29.1: the Meteor Cactus Pod (a Desert refight sold by the Last Ghedalari after Mechactus's defeat) is removed (user:
	// "mechactus should still only spawn after hitting the cactus with a meteorite axe"). Pods already owned load as
	// tModLoader's unloaded items.
}
