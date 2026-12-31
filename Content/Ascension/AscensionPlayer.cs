using System;
using System.Collections.Generic;
using Cogpunk.Content.Ascension.Items;
using Cogpunk.Content.Ascension.UI;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.UI;

namespace Cogpunk.Content.Ascension
{
	/// <summary>
	/// The player's side of it. <see cref="Gear"/> and <see cref="Orb"/> are what lies on the Ascension Table (or, the first, before the Banned Cultist): the player's own, as the Goblin Tinkerer's slot is. They go back into the bag as
	/// the window closes and are saved with the character meanwhile, so whatever happens nothing in them is lost (as the Combinator's are).
	/// <para>And what an item worked on can't: be sold ("making it unreforgeable and unsellable"; an ascended one either, until it is cleansed). Armor and pets with a modifier (the Armor+ research) carry their lines as accessories do.</para>
	/// </summary>
	public sealed class AscensionPlayer : ModPlayer
	{
		public Item Gear = new(), Orb = new();

		public override void Initialize() {
			Gear = new Item();
			Orb = new Item();
		}

		// ---- the slots --------------------------------------------------------------------------------------------------------------------------------------------

		public void ReturnAll() {
			Return(ref Gear);
			Return(ref Orb);
		}

		private void Return(ref Item slot) {
			if (slot != null && !slot.IsAir) {
				SafeSpawn.TryGiveToLocalPlayer(Player, slot, "AscensionReturn");
			}
			slot = new Item();
		}

		public override void OnEnterWorld() {
			if (Player.whoAmI == Main.myPlayer) {
				ReturnAll();
			}
		}

		public override void SaveData(TagCompound tag) {
			if (Gear != null && !Gear.IsAir) {
				tag["gear"] = ItemIO.Save(Gear);
			}
			if (Orb != null && !Orb.IsAir) {
				tag["orb"] = ItemIO.Save(Orb);
			}
		}

		public override void LoadData(TagCompound tag) {
			Gear = tag.ContainsKey("gear") ? ItemIO.Load(tag.GetCompound("gear")) : new Item();
			Orb = tag.ContainsKey("orb") ? ItemIO.Load(tag.GetCompound("orb")) : new Item();
		}

		/// <summary>Which of the two an item belongs in now, if any.</summary>
		private bool Takes(Item item, out bool orb) {
			orb = item?.ModItem is FilledHollowOrb;
			if (item == null || item.IsAir || item.favorited || Player.whoAmI != Main.myPlayer) {
				return false;
			}
			return orb ? AscensionUISystem.IsOpen && Orb.IsAir : (AscensionUISystem.IsOpen || DisenchantUISystem.IsOpen) && Gear.IsAir && AscensionRules.Check(item) == Refusal.None;
		}

		/// <summary>A shift-click on something in the bag, with one of the windows open: onto the table.</summary>
		public override bool ShiftClickSlot(Item[] inventory, int context, int slot) {
			if (context != ItemSlot.Context.InventoryItem || inventory == null || slot < 0 || slot >= inventory.Length || Player.itemAnimation > 0 || Player.itemTime > 0 || !Takes(inventory[slot], out bool orb)) {
				return false;
			}
			if (orb) {
				Orb = inventory[slot];
			}
			else {
				Gear = inventory[slot];
			}
			inventory[slot] = new Item();
			SoundEngine.PlaySound(SoundID.Grab);
			return true;
		}

		public override bool HoverSlot(Item[] inventory, int context, int slot) {
			if (!ItemSlot.ShiftInUse || context != ItemSlot.Context.InventoryItem || inventory == null || slot < 0 || slot >= inventory.Length || !Takes(inventory[slot], out _)) {
				return false;
			}
			Main.cursorOverride = CursorOverrideID.InventoryToChest;
			return true;
		}

		// ---- orbs in the bag --------------------------------------------------------------------------------------------------------------------------------------

		private const int BagSlots = 58;                             // the last of the inventory is the cursor's mirror

		/// <summary>How many of an orb they carry (the open Void Bag's among them).</summary>
		public int Count(int type) {
			long count = 0;
			for (int k = 0; k < BagSlots; k++) {
				count += Player.inventory[k].type == type ? Player.inventory[k].stack : 0;
			}
			if (Player.useVoidBag()) {
				foreach (Item item in Player.bank4.item) {
					count += item.type == type ? item.stack : 0;
				}
			}
			return (int)Math.Min(int.MaxValue, count);
		}

		/// <summary>Takes so many of them, or none if there aren't enough.</summary>
		public bool Take(int type, int many) {
			if (many <= 0) {
				return true;
			}
			if (Count(type) < many) {
				return false;
			}
			for (int k = 0; k < BagSlots && many > 0; k++) {
				many -= From(Player.inventory[k], type, many);
			}
			for (int k = 0; k < Player.bank4.item.Length && many > 0 && Player.useVoidBag(); k++) {
				many -= From(Player.bank4.item[k], type, many);
			}
			return true;
		}

		private static int From(Item item, int type, int many) {
			if (item.type != type || item.stack <= 0) {
				return 0;
			}
			int taken = Math.Min(item.stack, many);
			item.stack -= taken;
			if (item.stack <= 0) {
				item.TurnToAir();
			}
			return taken;
		}

		// ---- what is worn, what can't be sold ---------------------------------------------------------------------------------------------------------------------

		/// <summary>Pets (their modifiers come with the Usefull Pets research); accessories and armor have hooks of their own.</summary>
		public override void UpdateEquips() {
			for (int slot = 0; slot < 2; slot++) {
				Item pet = Player.miscEquips[slot];
				if (!pet.accessory && AscendedItem.TryGet(pet, out AscendedItem data)) {
					data.Wear(pet, Player);
				}
			}
		}

		public override bool CanSellItem(NPC vendor, Item[] shopInventory, Item item) => AscendedItem.IsBlank(item);
	}
}
