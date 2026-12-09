using System;
using System.Collections.Generic;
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
	/// The Bag of Cogs in the Dungeon's chests (0.17.0, user: "It should have a chance to spawn on dungeon chests (not on the
	/// biome key hardmode ones)"): 1 in <see cref="BagOfCogs.ChestOneIn"/> Locked Gold Chests (<c>TileID.Containers</c> style
	/// 2, the Dungeon's own: vanilla's biome chests are other styles and generated separately) get one in their first empty
	/// slot, as an extra item. New worlds get it from a pass after "Final Cleanup"; a world made before this update gets the
	/// same roll once, on its first tick, in the gold chests nobody has unlocked yet (an unlocked one turns into an ordinary
	/// Gold Chest, so a locked one is unopened), the world flag <see cref="DoneFlagName"/> keeping it to once.
	/// </summary>
	public sealed class BagOfCogsChests : ModSystem
	{
		public const string DoneFlagName = "BagOfCogsChests";
		public const int LockedGoldStyle = 2;
		private static int doneFlag = -1;

		public override void Load() {
			doneFlag = WorldFlagSystem.Register(DoneFlagName);
		}

		public override void Unload() {
			doneFlag = -1;
		}

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new BagOfCogsChestPass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			WorldFlagSystem.Flag(doneFlag) = true;                         // the pass has rolled every chest
		}

		/// <summary>Server or singleplayer, a world from before the Bag of Cogs: its unopened Dungeon chests get the roll once.</summary>
		public override void PostUpdateWorld() {
			if (WorldFlagSystem.Get(doneFlag)) {
				return;
			}
			WorldFlagSystem.Flag(doneFlag) = true;
			int placed = Roll(Main.rand.Next);
			SafeLog.Info("Dungeon.BagOfCogsRetrofit", $"Bag of Cogs: {placed} added to an older world's locked Dungeon chests.");
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>One roll per Locked Gold Chest (<paramref name="next"/>: the generator's or the game's random); how many got one.</summary>
		internal static int Roll(Func<int, int> next) {
			int type = ModContent.ItemType<BagOfCogs>();
			int placed = 0;
			for (int i = 0; i < Main.maxChests; i++) {
				Chest chest = Main.chest[i];
				if (chest?.item == null || !IsLockedGold(chest.x, chest.y) || Secrets.RatThief.RatQuestSystem.HoldsNote(chest)
					|| next(BagOfCogs.ChestOneIn) != 0) {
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

	internal sealed class BagOfCogsChestPass : SafeGenPass
	{
		public BagOfCogsChestPass() : base("Cogpunk: Bags of Cogs", 0.2) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.BagsOfCogs");
			int placed = BagOfCogsChests.Roll(WorldGen.genRand.Next);
			SafeLog.Info("WorldGen.BagsOfCogs", $"Bags of Cogs: {placed} in the Dungeon's Locked Gold Chests.");
		}
	}
}
