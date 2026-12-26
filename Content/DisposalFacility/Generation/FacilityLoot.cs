using Terraria;
using Terraria.ID;
using Terraria.Utilities;

namespace Cogpunk.Content.DisposalFacility.Generation
{
	/// <summary>
	/// What the facility's lockers hold, for a world that has beaten Plantera: chlorophyte or ectoplasm, potions for the hall, healing, and coins; the one
	/// on the cooling basin's bottom twice as much of it. Vanilla's own things only.
	/// </summary>
	public static class FacilityLoot
	{
		private static readonly int[] Potions = {
			ItemID.IronskinPotion, ItemID.RegenerationPotion, ItemID.EndurancePotion, ItemID.LifeforcePotion, ItemID.WrathPotion, ItemID.RagePotion, ItemID.SwiftnessPotion,
		};

		public static void Fill(Chest chest, UnifiedRandom rand, bool sunk) {
			for (int k = 0; k < chest.item.Length; k++) {
				chest.item[k] ??= new Item();
				chest.item[k].TurnToAir();
			}
			int slot = 0, twice = sunk ? 2 : 1;
			Add(chest, ref slot, rand.NextBool() ? ItemID.ChlorophyteBar : ItemID.Ectoplasm, rand.Next(6, 13) * twice);
			if (sunk) {
				Add(chest, ref slot, ItemID.LifeFruit, 2);
				Add(chest, ref slot, ItemID.Ectoplasm, rand.Next(6, 11));
			}
			Add(chest, ref slot, ItemID.GreaterHealingPotion, rand.Next(5, 9) * twice);
			int first = rand.Next(Potions.Length);
			for (int k = 0; k < 2 * twice; k++) {
				Add(chest, ref slot, Potions[(first + k * 2) % Potions.Length], rand.Next(1, 4));
			}
			Add(chest, ref slot, ItemID.GoldCoin, rand.Next(3, 8) * twice);
		}

		private static void Add(Chest chest, ref int slot, int type, int stack) {
			if (slot < chest.item.Length) {
				chest.item[slot].SetDefaults(type);
				chest.item[slot++].stack = stack;
			}
		}
	}
}
