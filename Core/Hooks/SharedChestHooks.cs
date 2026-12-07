using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Core.Hooks
{
	/// <summary>Blocks vanilla client mutations before they can change a chest, the cursor, or the inventory.</summary>
	public sealed class SharedChestHooks : ModSystem
	{
		public static Func<byte, bool, bool> Gate;
		public static Action Finish;
		public static Func<int, bool> Hidden;
		public static Func<int, bool> HasViewers;
		public static bool Applied { get; private set; }
		private static Item[] empty;

		public override void Load() {
			try {
				On_ItemSlot.LeftClick_ItemArray_int_int += GateLeftClick;
				On_ItemSlot.RightClick_ItemArray_int_int += GateRightClick;
				On_ChestUI.LootAll += GateLootAll;
				On_ChestUI.DepositAll += GateDepositAll;
				On_ChestUI.QuickStack += GateQuickStack;
				On_ChestUI.Restock += GateRestock;
				On_ChestUI.TryPlacingInChest += GateTryPlacingInChest;
				On_ItemSorting.SortChest += GateSortChest;
				On_Main.CraftItem += GateCraft;
				On_Player.PurgeDD2EnergyCrystals += GateCrystalPurge;
				On_ItemSlot.Draw_SpriteBatch_ItemArray_int_int_Vector2_Color += DrawSlot;
				On_ItemSlot.Handle_ItemArray_int_int += HandleSlot;
				On_Chest.CanDestroyChest += GateDestroy;
				Applied = true;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.SharedChests", e);
			}
		}

		public override void Unload() {
			Gate = null;
			Finish = null;
			Hidden = null;
			HasViewers = null;
			Applied = false;
			empty = null;
		}

		private static bool OpenChest => Applied && Main.netMode == NetmodeID.MultiplayerClient && Main.LocalPlayer?.chest >= 0;
		private static bool ChestSlot(int context) => context == ItemSlot.Context.ChestItem && OpenChest;
		private static bool Allowed(int slot = Chest.maxItems, bool attempt = true) => !OpenChest || Gate == null || Gate((byte)slot, attempt);

		private static void GateLeftClick(On_ItemSlot.orig_LeftClick_ItemArray_int_int orig, Item[] inv, int context, int slot) {
			bool chest = ChestSlot(context);
			if (chest && !Allowed(slot, Main.mouseLeft && Main.mouseLeftRelease)) {
				return;
			}
			try { orig(inv, context, slot); }
			finally { if (chest) Finish?.Invoke(); }
		}

		private static void GateRightClick(On_ItemSlot.orig_RightClick_ItemArray_int_int orig, Item[] inv, int context, int slot) {
			bool chest = ChestSlot(context);
			if (chest && !Allowed(slot, Main.mouseRight && Main.stackSplit <= 1)) {
				return;
			}
			try { orig(inv, context, slot); }
			finally { if (chest) Finish?.Invoke(); }
		}

		private static void GateLootAll(On_ChestUI.orig_LootAll orig) {
			if (!Allowed()) return;
			try { orig(); }
			finally { Finish?.Invoke(); }
		}

		private static void GateDepositAll(On_ChestUI.orig_DepositAll orig, ContainerTransferContext context) {
			if (!Allowed()) return;
			try { orig(context); }
			finally { Finish?.Invoke(); }
		}

		private static void GateQuickStack(On_ChestUI.orig_QuickStack orig, ContainerTransferContext context, bool voidStack) {
			if (!Allowed()) return;
			try { orig(context, voidStack); }
			finally { Finish?.Invoke(); }
		}

		private static void GateRestock(On_ChestUI.orig_Restock orig) {
			if (!Allowed()) return;
			try { orig(); }
			finally { Finish?.Invoke(); }
		}

		private static bool GateTryPlacingInChest(On_ChestUI.orig_TryPlacingInChest orig, Item item, bool justCheck, int context) {
			if (justCheck) {
				return orig(item, true, context);
			}
			if (!Allowed()) return false;
			try { return orig(item, false, context); }
			finally { Finish?.Invoke(); }
		}

		private static void GateSortChest(On_ItemSorting.orig_SortChest orig) {
			if (!Allowed()) return;
			try { orig(); }
			finally { Finish?.Invoke(); }
		}

		private static void GateCraft(On_Main.orig_CraftItem orig, Recipe recipe) {
			if (!OpenChest) {
				orig(recipe);
				return;
			}
			if (!Allowed()) return;
			try {
				Recipe.FindRecipes();
				for (int i = 0; i < Main.numAvailableRecipes; i++) {
					if (Main.recipe[Main.availableRecipe[i]] == recipe) {
						orig(recipe);
						break;
					}
				}
			}
			finally { Finish?.Invoke(); }
		}

		private static void GateCrystalPurge(On_Player.orig_PurgeDD2EnergyCrystals orig, Player player) {
			if (!OpenChest || player.whoAmI != Main.myPlayer || Main.chest[player.chest] is not Chest chest
				|| Array.FindIndex(chest.item, static item => item is { stack: > 0, type: ItemID.DD2EnergyCrystal }) < 0) {
				orig(player);
				return;
			}
			if (Allowed()) {
				try { orig(player); }
				finally { Finish?.Invoke(); }
				return;
			}
			int index = player.chest;
			try {
				player.chest = -1;  // Vanilla can still purge the player's inventory and private banks.
				orig(player);
			}
			finally { player.chest = index; }
		}

		private static void DrawSlot(On_ItemSlot.orig_Draw_SpriteBatch_ItemArray_int_int_Vector2_Color orig, SpriteBatch batch,
			Item[] inv, int context, int slot, Vector2 position, Color color) {
			if (ChestSlot(context) && Hidden?.Invoke(slot) == true) {
				empty ??= new[] { new Item() };
				orig(batch, empty, context, 0, position, color);
				return;
			}
			orig(batch, inv, context, slot, position, color);
		}

		private static void HandleSlot(On_ItemSlot.orig_Handle_ItemArray_int_int orig, Item[] inv, int context, int slot) {
			if (!ChestSlot(context) || Hidden?.Invoke(slot) != true) {
				orig(inv, context, slot);
			}
		}

		private static bool GateDestroy(On_Chest.orig_CanDestroyChest orig, int x, int y) {
			if (!orig(x, y)) {
				return false;
			}
			if (!Applied || Main.netMode == NetmodeID.SinglePlayer) {
				return true;
			}
			int chest = Chest.FindChest(x, y);
			return chest < 0 || (Main.netMode == NetmodeID.Server
				? HasViewers?.Invoke(chest) != true
				: !CogpunkServerConfig.SharedChestsOn || Chest.UsingChest(chest) == -1);
		}
	}
}
