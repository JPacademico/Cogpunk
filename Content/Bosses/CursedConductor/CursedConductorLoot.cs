using Cogpunk.Content.Bosses.CursedConductor.Items;
using Cogpunk.Content.Bosses.CursedConductor.Weapons;
using Terraria.GameContent.ItemDropRules;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.CursedConductor
{
	/// <summary>
	/// The Cursed Conductor's loot, shared by the boss (<see cref="CursedConductor.ModifyNPCLoot"/>) and its <see
	/// cref="CursedConductorBag"/>: one of his weapons; the bag always holds the <see cref="BottleOfLostSouls"/> and
	/// adds the coins of his value, as vanilla bags do. Lesser loot goes through <see
	/// cref="CursedConductor.BossLoot"/> (Healing Potions). Refights: The Friendo-bot sells the <see
	/// cref="CursedWhistle"/> once he is beaten (the rule for every boss's summon).
	/// </summary>
	public static class CursedConductorLoot
	{
		/// <summary>One of his weapons, every kill (each player gets their own from their bag).</summary>
		private static IItemDropRule Weapon() {
			return ItemDropRule.OneFromOptions(1, ModContent.ItemType<CursedLantern>(), ModContent.ItemType<CursedTrainWhistle>());
		}

		public static void AddClassic(LeadingConditionRule classic) {
			classic.OnSuccess(Weapon());
		}

		public static void AddBagContents(ILoot loot) {
			loot.Add(Weapon());
			loot.Add(ItemDropRule.Common(ModContent.ItemType<BottleOfLostSouls>()));
			loot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<CursedConductor>()));
		}
	}
}
