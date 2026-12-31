using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Items
{
	/// <summary>
	/// Pagoda Key: Coghaven's biome key (0.99.0, user, 2026-12-30: "pagoda chest should be the biome chest of coghaven (add a post plantera biome key like the other biome chests)"; until then a boss that never came was to drop it).
	/// Vanilla's biome keys in every way (decompiled 1.4.4), as the Junkyard's is: any enemy worth something that falls in Coghaven in Hardmode leaves one in <see cref="DropsOneIn"/>, and it opens the Locked Pagoda Chest at the top of
	/// the pagoda (<see cref="Tiles.CoghavenChestTile"/>) only once Plantera has fallen, as its tooltip says until then. Its light is in its bow (<see cref="IHeldGlow"/>).
	/// </summary>
	public class PagodaKey : CogpunkItem, IHeldGlow
	{
		public const int DropsOneIn = 2500;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			ItemID.Sets.UsesCursedByPlanteraTooltip[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 50;
			Item.maxStack = Item.CommonMaxStack;
			Item.rare = ItemRarityID.Yellow;
		}
	}

	/// <summary>Who drops it, and when.</summary>
	public sealed class PagodaKeyDrop : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => false;                 // the rule is everybody's; no NPC needs anything of its own

		public override void ModifyGlobalLoot(GlobalLoot globalLoot) => globalLoot.Add(new ItemDropWithConditionRule(ModContent.ItemType<PagodaKey>(), PagodaKey.DropsOneIn, 1, 1, new InCoghaven()));

		private sealed class InCoghaven : IItemDropRuleCondition
		{
			private static LocalizedText text;

			public bool CanDrop(DropAttemptInfo info) => info.npc.value > 0f && Main.hardMode && !info.IsInSimulation && CoghavenSystem.Contains(info.player.Center);

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() => (text ??= Language.GetOrRegister("Mods.Cogpunk.DropConditions.PagodaKey")).Value;
		}
	}
}
