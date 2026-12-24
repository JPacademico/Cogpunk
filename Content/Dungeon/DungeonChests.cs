using System;
using System.Collections.Generic;
using Cogpunk.Content.Dungeon.Items;
using Cogpunk.Content.Dungeon.Weapons;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.WorldGeneration;
using Terraria;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Dungeon
{
	/// <summary>
	/// What Cogpunk hides in the Dungeon's chests, each an extra item in the first empty slot of 1 in so many Locked Gold Chests
	/// (<c>TileID.Containers</c> style 2, the Dungeon's own: vanilla's biome chests are other styles and generated separately):
	/// <list type="bullet">
	/// <item>the <see cref="BagOfCogs"/> (0.17.0, user: "It should have a chance to spawn on dungeon chests (not on the biome key hardmode
	/// ones)");</item>
	/// <item>the <see cref="AutoDrinker"/> (0.70.0, user: "add a new accessory that can be found on dungeon chests called "auto-drinker"").</item>
	/// </list>
	/// New worlds get them from a pass after "Final Cleanup"; a world made before an item existed gets that item's roll once, on its first
	/// tick, in the gold chests nobody has unlocked yet (an unlocked one turns into an ordinary Gold Chest, so a locked one is unopened): a
	/// world flag an item keeps it to once.
	/// </summary>
	public sealed class DungeonChests : ModSystem
	{
		public const int LockedGoldStyle = 2;

		private sealed record Find(string FlagName, int OneIn, Func<int> ItemType)
		{
			public int Flag = -1;
		}

		private static readonly Find[] Finds = {
			new("BagOfCogsChests", BagOfCogs.ChestOneIn, ModContent.ItemType<BagOfCogs>),
			new("AutoDrinkerChests", AutoDrinker.ChestOneIn, ModContent.ItemType<AutoDrinker>),
		};

		public override void Load() {
			foreach (Find find in Finds) {
				find.Flag = WorldFlagSystem.Register(find.FlagName);
			}
		}

		public override void Unload() {
			foreach (Find find in Finds) {
				find.Flag = -1;
			}
		}

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new DungeonChestPass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			foreach (Find find in Finds) {
				WorldFlagSystem.Flag(find.Flag) = true;                    // the pass has rolled every chest
			}
		}

		/// <summary>Server or singleplayer, a world from before one of the items: its unopened Dungeon chests get that roll once.</summary>
		public override void PostUpdateWorld() {
			bool changed = false;
			for (int k = 0; k < Finds.Length; k++) {
				Find find = Finds[k];
				if (WorldFlagSystem.Get(find.Flag)) {
					continue;
				}
				WorldFlagSystem.Flag(find.Flag) = true;
				int placed = Roll(find.ItemType(), find.OneIn, Main.rand.Next);
				SafeLog.Info("Dungeon.Retrofit." + find.FlagName, $"{find.FlagName}: {placed} added to an older world's locked Dungeon chests.");
				changed = true;
			}
			if (changed && Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>World generation: every item's roll.</summary>
		internal static void RollAll(Func<int, int> next) {
			foreach (Find find in Finds) {
				int placed = Roll(find.ItemType(), find.OneIn, next);
				SafeLog.Info("WorldGen." + find.FlagName, $"{find.FlagName}: {placed} in the Dungeon's Locked Gold Chests.");
			}
		}

		/// <summary>One roll per Locked Gold Chest (<paramref name="next"/>: the generator's or the game's random); how many got one.</summary>
		internal static int Roll(int type, int oneIn, Func<int, int> next) {
			int placed = 0;
			for (int i = 0; type > ItemID.None && i < Main.maxChests; i++) {
				Chest chest = Main.chest[i];
				if (chest?.item == null || !IsLockedGold(chest.x, chest.y) || Secrets.RatThief.RatQuestSystem.HoldsNote(chest)
					|| next(oneIn) != 0) {
					continue;                                              // 0.29.0: the Rat Note's chest holds the note alone
				}
				int count = Math.Min(chest.item.Length, Chest.maxItems);
				for (int s = 0; s < count; s++) {
					if (chest.item[s] == null || chest.item[s].IsAir) {
						chest.item[s] ??= new Item();
						chest.item[s].SetDefaults(type);
						placed++;
						break;
					}
				}
			}
			return placed;
		}

		/// <summary>The chest at (x, y) is a Locked Gold Chest (its top-left cell, bounds-checked).</summary>
		public static bool IsLockedGold(int x, int y) => TileSafety.TryGetTile(x, y, out Tile tile, TileSafety.EditMargin) && tile.HasTile
			&& tile.TileType == TileID.Containers && tile.TileFrameX / WoodenChests.ChestStyleWidth == LockedGoldStyle;
	}

	internal sealed class DungeonChestPass : SafeGenPass
	{
		public DungeonChestPass() : base("Cogpunk: Dungeon chests", 0.2) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.BagsOfCogs");
			DungeonChests.RollAll(WorldGen.genRand.Next);
		}
	}
}
