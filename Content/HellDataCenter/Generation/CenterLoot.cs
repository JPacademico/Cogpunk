using Terraria;
using Terraria.ID;
using Terraria.Utilities;

namespace Cogpunk.Content.HellDataCenter.Generation
{
	/// <summary>What the data center's lockers hold, for a world that has beaten the Golem: beetle husks or ectoplasm, hellstone, potions, healing and coins; the last one, on the core's balcony, twice as much. Vanilla's own
	/// things only: its treasure comes with whoever will guard it.</summary>
	internal static class CenterLoot
	{
		private static readonly int[] Potions = {
			ItemID.InfernoPotion, ItemID.EndurancePotion, ItemID.LifeforcePotion, ItemID.WrathPotion, ItemID.RagePotion, ItemID.IronskinPotion, ItemID.RegenerationPotion, ItemID.ObsidianSkinPotion,
		};

		public static void Fill(Chest chest, UnifiedRandom rand, bool best) {
			for (int k = 0; k < chest.item.Length; k++) {
				chest.item[k] ??= new Item();
				chest.item[k].TurnToAir();
			}
			int slot = 0, twice = best ? 2 : 1;
			Add(chest, ref slot, rand.NextBool() ? ItemID.BeetleHusk : ItemID.Ectoplasm, rand.Next(4, 9) * twice);
			Add(chest, ref slot, ItemID.HellstoneBar, rand.Next(8, 17) * twice);
			Add(chest, ref slot, ItemID.GreaterHealingPotion, rand.Next(5, 11) * twice);
			int first = rand.Next(Potions.Length);
			for (int k = 0; k < 2 * twice; k++) {
				Add(chest, ref slot, Potions[(first + k * 3) % Potions.Length], rand.Next(1, 4));
			}
			Add(chest, ref slot, ItemID.GoldCoin, rand.Next(4, 10) * twice);
		}

		private static void Add(Chest chest, ref int slot, int type, int stack) {
			if (slot < chest.item.Length) {
				chest.item[slot].SetDefaults(type);
				chest.item[slot++].stack = stack;
			}
		}
	}
}
