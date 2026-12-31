using System;
using Cogpunk.Content.Coghaven.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Generation
{
	/// <summary>
	/// What is in Coghaven's biome chest, the locked one at the top of the pagoda (0.99.0, user, 2026-12-30: "pagoda chest should be the biome chest of coghaven ... No specific weapon yet"): for whoever has beaten Plantera, and so not the
	/// sky island's loot it was filled with. An older world's gets it on top of what it has, once, as the world is loaded: nobody can have opened it, for its key had no source. Its own weapon is still to come: chests that are stocked by
	/// then will have to be given it.
	/// </summary>
	public sealed class PagodaTreasure : ModSystem
	{
		private static int flag = -1;

		public override void Load() => flag = WorldFlagSystem.Register("PagodaChestStocked");

		public override void Unload() => flag = -1;

		private static Chest Find() {
			int type = ModContent.TileType<CoghavenChestTile>();
			foreach (Chest chest in Main.chest) {
				if (chest != null && TileSafety.TryGetTile(chest.x, chest.y, out Tile t) && t.HasTile && t.TileType == type && CoghavenChestTile.StyleOf(t) == CoghavenChestTile.LockedPagodaStyle) {
					return chest;
				}
			}
			return null;
		}

		/// <summary>The world pass, once the island stands: the locked chest is emptied and filled anew.</summary>
		internal static void StockNew() {
			if (Find() is Chest chest) {
				foreach (Item item in chest.item) {
					item?.TurnToAir();
				}
				Stock(chest, WorldGen.genRand.Next);
			}
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient || WorldFlagSystem.Get(flag) || Find() is not Chest chest) {
				return;
			}
			Stock(chest, Main.rand.Next);
			SafeLog.Info("Coghaven.PagodaChest", "Coghaven: an older world's locked chest was stocked for whoever beats Plantera.");
		}

		private static void Stock(Chest chest, Func<int, int> next) {
			void Add(int type, int stack) {
				int slot = Array.FindIndex(chest.item, static i => i == null || i.IsAir);
				if (type > ItemID.None && slot >= 0) {
					chest.item[slot] = new Item(type);
					chest.item[slot].stack = Math.Clamp(stack, 1, chest.item[slot].maxStack);
				}
			}
			Add(ModContent.ItemType<Gems.Items.Jade>(), 20 + next(16));
			Add(ItemID.SoulofFlight, 15 + next(11));
			Add(ItemID.LifeFruit, 1 + next(2));
			Add(ItemID.GravitationPotion, 3 + next(3));
			Add(ItemID.GreaterHealingPotion, 5 + next(6));
			Add(ItemID.GoldCoin, 5 + next(6));
			WorldFlagSystem.Flag(flag) = true;
		}
	}
}
