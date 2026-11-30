using Cogpunk.Content.Research.UI;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Research.Items
{
	/// <summary>
	/// Opens the character's research tree from the hotbar or inventory.
	/// </summary>
	public class AncientResearchBook : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 28;
			Item.maxStack = 1;
			Item.rare = ItemRarityID.Green;
			Item.value = 0;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.useTime = Item.useAnimation = 15;
			Item.noMelee = true;
		}

		public override bool? UseItem(Player player) {
			RightClick(player);
			return true;
		}

		public override bool CanRightClick() => true;

		public override bool ConsumeItem(Player player) => false;

		public override void RightClick(Player player) {
			if (player.whoAmI == Main.myPlayer && !player.dead) {
				ResearchUISystem.OpenBook();
			}
		}

		internal static bool IsBook(Item item) => item?.ModItem is AncientResearchBook && !item.IsAir;

		internal static Item CreateBook() => new(ModContent.ItemType<AncientResearchBook>()) { favorited = true };
	}

	internal sealed class ResearchBookProtection : ModSystem
	{
		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			On_Player.dropItemCheck += ProtectCursorOnInventoryClose;
			On_Player.DropSelectedItem_int_refItem += KeepDroppedBook;
			On_ItemSlot.LeftClick_ItemArray_int_int += ProtectTrashSlot;
			On_ItemSlot.SellOrTrash += ProtectQuickTrash;
		}

		private static void ProtectCursorOnInventoryClose(On_Player.orig_dropItemCheck orig, Player player) {
			if (!Main.playerInventory && AncientResearchBook.IsBook(Main.mouseItem) && player.whoAmI == Main.myPlayer) {
				ReturnCursorBook(player);
				if (AncientResearchBook.IsBook(Main.mouseItem)) {
					Main.playerInventory = true; // Every slot is full. Keep the book on the cursor.
				}
			}
			orig(player);
		}

		private static void KeepDroppedBook(On_Player.orig_DropSelectedItem_int_refItem orig, Player player, int slot, ref Item item) {
			if (player.whoAmI != Main.myPlayer || (!AncientResearchBook.IsBook(Main.mouseItem) && !AncientResearchBook.IsBook(item))) {
				orig(player, slot, ref item);
				return;
			}
			if (slot == 58 && AncientResearchBook.IsBook(Main.mouseItem)) {
				ReturnCursorBook(player);
				item = Main.mouseItem.Clone();
			}
		}

		private static void ReturnCursorBook(Player player) {
			Main.mouseItem = player.GetItem(player.whoAmI, Main.mouseItem, GetItemSettings.GetItemInDropItemCheck);
			Recipe.FindRecipes();
		}

		private static void ProtectTrashSlot(On_ItemSlot.orig_LeftClick_ItemArray_int_int orig, Item[] items, int context, int slot) {
			if (context != ItemSlot.Context.TrashItem || !AncientResearchBook.IsBook(Main.mouseItem)) {
				orig(items, context, slot);
			}
		}

		private static void ProtectQuickTrash(On_ItemSlot.orig_SellOrTrash orig, Item[] items, int context, int slot) {
			if (!AncientResearchBook.IsBook(items[slot])) {
				orig(items, context, slot);
			}
		}
	}
}
