using System;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.Utilities;

namespace Cogpunk.Content.HellDataCenter.Generation
{
	/// <summary>What the data center's lockers hold, for a world that has beaten the Golem: beetle husks or ectoplasm, hellstone, potions, healing and coins; the last one, on the core's balcony, twice as much. Vanilla's own
	/// things only: its treasure comes with whoever will guard it. But the highest one, in the room over the lift, has a Tesla coil in it, the only one a world has for a player's own use (0.99.0, user, 2026-12-30: "the top chest
	/// should contain one for the player to place were he wants").</summary>
	internal static class CenterLoot
	{
		private static readonly int[] Potions = {
			ItemID.InfernoPotion, ItemID.EndurancePotion, ItemID.LifeforcePotion, ItemID.WrathPotion, ItemID.RagePotion, ItemID.IronskinPotion, ItemID.RegenerationPotion, ItemID.ObsidianSkinPotion,
		};

		public static void Fill(Chest chest, UnifiedRandom rand, bool best, bool coil) {
			for (int k = 0; k < chest.item.Length; k++) {
				chest.item[k] ??= new Item();
				chest.item[k].TurnToAir();
			}
			int slot = 0, twice = best ? 2 : 1;
			if (coil) {
				Add(chest, ref slot, ModContent.ItemType<Coils.TeslaCoil>(), 1);
			}
			Add(chest, ref slot, rand.NextBool() ? ItemID.BeetleHusk : ItemID.Ectoplasm, rand.Next(4, 9) * twice);
			Add(chest, ref slot, ItemID.HellstoneBar, rand.Next(8, 17) * twice);
			Add(chest, ref slot, ItemID.GreaterHealingPotion, rand.Next(5, 11) * twice);
			int first = rand.Next(Potions.Length);
			for (int k = 0; k < 2 * twice; k++) {
				Add(chest, ref slot, Potions[(first + k * 3) % Potions.Length], rand.Next(1, 4));
			}
			Add(chest, ref slot, ItemID.GoldCoin, rand.Next(4, 10) * twice);
		}

		/// <summary>A data center from 0.98.0, as its world is loaded: the coil goes into the highest locker, or, where somebody has taken that away or filled it, into any other of them. False: none has room.</summary>
		public static bool GiveCoil(Rectangle area) {
			Chest into = null;
			for (int c = 0; c < Main.maxChests; c++) {
				Chest chest = Main.chest[c];
				if (chest != null && area.Contains(chest.x, chest.y) && Array.Exists(chest.item, static i => i == null || i.IsAir) && (into == null || chest.y < into.y)) {
					into = chest;
				}
			}
			int free = into == null ? -1 : Array.FindIndex(into.item, static i => i == null || i.IsAir);
			if (free < 0) {
				return false;
			}
			into.item[free] = new Item(ModContent.ItemType<Coils.TeslaCoil>());
			return true;
		}

		private static void Add(Chest chest, ref int slot, int type, int stack) {
			if (slot < chest.item.Length) {
				chest.item[slot].SetDefaults(type);
				chest.item[slot++].stack = stack;
			}
		}
	}
}
