using Cogpunk.Content.Junkyard.Tiles;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Items
{
	/// <summary>
	/// The Junkyard Key (0.96.0, user, 2026-12-30: "the new junkyard biome chest that requires the hardmode key for it (like the other hardmode biome chests that require key)"): vanilla's biome keys in every way (decompiled
	/// 1.4.4): any enemy worth something that falls in the Junkyard in Hardmode leaves one in <see cref="DropsOneIn"/> (<c>ItemDropDatabase</c>, <c>Conditions.JungleKeyCondition</c>), and it opens nothing until Plantera has
	/// fallen (<c>Chest.Unlock</c>), as its tooltip says until then (<c>ItemID.Sets.UsesCursedByPlanteraTooltip</c>).
	/// </summary>
	public class JunkyardKey : CogpunkItem, IHeldGlow
	{
		public const int DropsOneIn = 2500;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			ItemID.Sets.UsesCursedByPlanteraTooltip[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 22;
			Item.height = 38;
			Item.maxStack = Item.CommonMaxStack;
			Item.rare = ItemRarityID.Yellow;
		}
	}

	/// <summary>Who drops it, and when.</summary>
	public sealed class JunkyardKeyDrop : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => false;                 // the rule is everybody's; no NPC needs anything of its own

		public override void ModifyGlobalLoot(GlobalLoot globalLoot) {
			globalLoot.Add(new ItemDropWithConditionRule(ModContent.ItemType<JunkyardKey>(), JunkyardKey.DropsOneIn, 1, 1, new InTheJunkyard()));
		}

		private sealed class InTheJunkyard : IItemDropRuleCondition
		{
			private static LocalizedText text;

			public bool CanDrop(DropAttemptInfo info) => info.npc.value > 0f && Main.hardMode && !info.IsInSimulation && JunkyardSystem.Contains(info.player.Center);

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() => (text ??= Language.GetOrRegister("Mods.Cogpunk.DropConditions.JunkyardKey")).Value;
		}
	}

	/// <summary>The chest as an item: what is left of it once it has been opened and emptied, to be set down again as an ordinary one.</summary>
	public class JunkyardChest : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<JunkyardChestTile>());
			Item.width = 32;
			Item.height = 32;
			Item.value = Item.sellPrice(gold: 1);
		}
	}
}
