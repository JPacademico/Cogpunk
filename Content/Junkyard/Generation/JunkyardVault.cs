using System;
using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.Junkyard.Tiles;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Content.Scrap.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Generation
{
	/// <summary>
	/// Where the Junkyard's biome chest stands (0.96.0, user, 2026-12-30: "at the botton of the tar pool should be the new junkyard biome chest"): on a small heap of scrap on the pool's floor, as near to its middle as there
	/// is room, locked (<see cref="JunkyardChestTile"/>), with what the Junkyard has to give in it. A new world gets it with its Junkyard (<see cref="JunkyardPass"/>); one from before gets it once, as it is loaded, and
	/// only where nothing has been built: a world flag keeps it to one.
	/// </summary>
	public sealed class JunkyardVault : ModSystem
	{
		public const string FlagName = "JunkyardChestPlaced";
		private const int Clear = 6, Above = 7, Beside = 8;            // tiles to each side of the heap's middle, over the floor, and to the pool's walls

		private static int flag = -1;

		public static bool Placed => WorldFlagSystem.Get(flag);

		public override void Load() => flag = WorldFlagSystem.Register(FlagName);

		public override void Unload() => flag = -1;

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient || !JunkyardSystem.Exists || Placed) {
				return;
			}
			try {
				if (Place(JunkyardSystem.PoolArea, Main.rand.Next)) {
					SafeLog.Info("Junkyard.ChestAdded", "Junkyard: an older world's tar pool got its chest.");
				}
				else {
					SafeLog.Warn("Junkyard.ChestNoRoom", "Junkyard: no room for the chest on the floor of the tar pool; it is tried again when the world is loaded.");
				}
			}
			catch (Exception e) {
				SafeLog.Warn("Junkyard.ChestFailed", "Junkyard: placing the chest failed ({0}).", e.Message);
			}
		}

		/// <summary>The world pass, or the load of a world without one: the heap and the chest on it. False if there is no room.</summary>
		internal static bool Place(Rectangle pool, Func<int, int> next) {
			if (pool.Width < 2 * Beside + 4 || pool.Height < Above + 4) {
				return false;
			}
			int middle = pool.Center.X, most = pool.Width / 2 - Beside;
			for (int k = 0; k <= 2 * most; k++) {
				int x = middle + (k % 2 == 0 ? k / 2 : -(k + 1) / 2);
				if (Fits(x, pool, out int floor)) {
					Heap(x, floor);
					int index = WorldGen.PlaceChest(x, floor - 3, (ushort)ModContent.TileType<JunkyardChestTile>(), false, JunkyardChestTile.LockedStyle);
					if (index < 0 || index >= Main.maxChests || Main.chest[index] == null) {
						return false;                                  // no chest slot left in the world
					}
					Fill(Main.chest[index], next);
					WorldFlagSystem.Flag(flag) = true;
					return true;
				}
			}
			return false;
		}

		/// <summary>What grows down there by itself and gives way to the heap.</summary>
		private static bool Weed(int type) => type == TileID.Seaweed || Main.tileCut[type];

		/// <summary>The pool's own floor under the heap, level, and nothing but tar and weeds over it.</summary>
		private static bool Fits(int x, Rectangle pool, out int floor) {
			floor = pool.Bottom;
			if (!TileSafety.InWorld(x - Beside, floor - Above, 12) || !TileSafety.InWorld(x + Beside, floor + 3, 12)) {
				return false;
			}
			for (int i = x - Clear; i <= x + Clear + 1; i++) {
				if (!WorldGen.SolidTile(i, floor) || Main.tile[i, floor].Slope != SlopeType.Solid || Main.tile[i, floor].IsHalfBlock) {
					return false;
				}
				for (int j = floor - Above; j < floor; j++) {
					if (Main.tile[i, j].HasTile && !Weed(Main.tile[i, j].TileType)) {
						return false;
					}
				}
			}
			return true;
		}

		private static void Heap(int x, int floor) {
			ushort scrap = (ushort)ModContent.TileType<RustedScrapTile>();
			for (int i = x - Clear; i <= x + Clear + 1; i++) {
				for (int j = floor - Above; j < floor; j++) {
					if (Main.tile[i, j].HasTile) {
						Main.tile[i, j].ClearTile();                       // the weeds; the tar stays
					}
				}
			}
			for (int up = 1; up <= 2; up++) {
				int wide = up == 1 ? 4 : 2;
				for (int i = x - wide; i <= x + 1 + wide; i++) {
					Tile tile = Main.tile[i, floor - up];
					tile.ClearEverything();
					tile.HasTile = true;
					tile.TileType = scrap;
				}
			}
			WorldGen.RangeFrame(x - Clear, floor - 4, x + Clear + 1, floor + 1);
		}

		/// <summary>What is in it. Its own weapon is still to come (0.97.0, user, 2026-12-30: "remove strange atracktor i will give a mechanist weapon idea for the junkyad biome chest on future updates"): chests that
		/// have been filled by then will have to be given it.</summary>
		private static void Fill(Chest chest, Func<int, int> next) {
			int slot = 0;
			void Add(int type, int stack) {
				if (type > ItemID.None && slot < chest.item.Length) {
					chest.item[slot] = new Item(type);
					chest.item[slot].stack = Math.Clamp(stack, 1, chest.item[slot].maxStack);
					slot++;
				}
			}
			Add(ModContent.ItemType<CondensedTar>(), 10 + next(11));
			Add(ModContent.ItemType<PolishedMetal>(), 25 + next(16));
			Add(ModContent.ItemType<RustedCog>(), 30 + next(31));
			Add(ModContent.ItemType<TarImmunityPotion>(), 3 + next(3));
			Add(ItemID.GreaterHealingPotion, 5 + next(6));
			Add(ItemID.GoldCoin, 5 + next(6));
		}
	}
}
