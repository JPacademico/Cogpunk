using Cogpunk.Content.Bosses.TrashTr0m.Items;
using Cogpunk.Content.Bosses.TrashTr0m.Weapons;
using Cogpunk.Content.Scrap.Items;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m
{
	/// <summary>
	/// Trash-Tr0m's loot, shared by the boss (<see cref="TrashTr0m.ModifyNPCLoot"/>) and its <see
	/// cref="TrashTr0mBag"/>:
	/// </summary>
	public static class TrashTr0mLoot
	{
		public const int MinScrap = 10, MaxScrap = 30;
		public const int MinGold = 1, MaxGold = 5;

		/// <summary>One of the four Trash-Tr0m weapons, one per vanilla class.</summary>
		public static int[] WeaponPool() => new[] {
			ModContent.ItemType<Tetanus>(),
			ModContent.ItemType<ScrapLauncher>(),
			ModContent.ItemType<Scrapmancer>(),
			ModContent.ItemType<Tr0mheadStaff>(),
		};

		/// <summary>The bag's rules (built once at load: allocation is fine here).</summary>
		public static void AddBagContents(ILoot loot) {
			loot.Add(ItemDropRule.OneFromOptionsNotScalingWithLuck(1, WeaponPool()));
			loot.Add(ItemDropRule.Common(ModContent.ItemType<OldPlating>()));
			loot.Add(ItemDropRule.Common(ModContent.ItemType<RustedScrap>(), 1, MinScrap, MaxScrap));
			loot.Add(Cogpunk.Content.Economy.EnemyCoinPayout.HalfGoldRoll(MinGold, MaxGold));
		}
	}

	/// <summary>
	/// True until Trash-Tr0m has been defeated once in this world. Decompiled <c>NPC.NPCLoot</c>: the drop rules run
	/// (<c>NPCLoot_DropItems</c>) before <c>NPCLoader.OnKill</c>, where <see cref="TrashTr0m.OnKill"/> sets the downed flag,
	/// so the first kill still sees it clear. Read on the server (or singleplayer), where loot is rolled.
	/// </summary>
	public sealed class FirstKillCondition : IItemDropRuleCondition
	{
		public bool CanDrop(DropAttemptInfo info) => !TrashTr0mSystem.Downed;

		public bool CanShowItemDropInUI() => true;

		public string GetConditionDescription() => Language.GetTextValue("Mods.Cogpunk.DropConditions.TrashTr0mFirstKill");
	}
}
