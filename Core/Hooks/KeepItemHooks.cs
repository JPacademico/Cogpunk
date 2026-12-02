using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.Default;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Items that must never leave their owner by accident: the artifacts (<see cref="CogpunkSets.Artifact"/>), one per world
	/// with no way to get a copy. They can't be thrown out, dropped off the cursor, trashed or sold; to give one to another
	/// player, put it in a chest. A mediumcore death keeps them on the character (a hardcore death still drops them: the
	/// character is gone, and on the ground another player can take them).
	/// <para>Why this lives in Core/Hooks: tModLoader 1.4.4 has no hook that can stop a player dropping an item, so this
	/// detours two vanilla methods (decompiled): <c>Player.DropSelectedItem(int, ref Item)</c>, which every throw (the throw
	/// key, a right click outside the inventory with an item on the cursor) goes through, and <c>Player.DropItems</c>, the
	/// mediumcore death drop. A kept item goes back into the inventory the way vanilla keeps a favorited one
	/// (<c>GetItemSettings.GetItemInDropItemCheck</c>). The rest is ordinary hooks in <see cref="KeepItemPlayer"/>. If the
	/// detours can't be applied, one error is logged and the items simply drop as vanilla drops them.</para>
	/// <para>All of it runs for the local player on its own client (vanilla drops and dies there too); arrays are
	/// walked within their lengths, the held items are put back in a finally block, nothing allocates outside a death.</para>
	/// </summary>
	public sealed class KeepItemHooks : ModSystem
	{
		public static bool Loaded { get; private set; }

		public override void Load() {
			try {
				On_Player.DropSelectedItem_int_refItem += KeepOnThrow;
				On_Player.DropItems += KeepOnDeath;
				Loaded = true;
			}
			catch (Exception e) {
				Loaded = false;
				SafeLog.Error("Hooks.KeepItems", e);
			}
		}

		public override void Unload() {
			Loaded = false;
		}

		public static bool Kept(Item item) => item != null && !item.IsAir && CogpunkSets.IsArtifactType(item.type);

		/// <summary>The throw: vanilla drops the cursor's item instead of the slot's on a right click outside the inventory or
		/// with the inventory closed (decompiled, the same test). A kept item goes back into the inventory (or stays where it
		/// is when there is no room) and the player is told why.</summary>
		private static void KeepOnThrow(On_Player.orig_DropSelectedItem_int_refItem orig, Player self, int slot, ref Item theItemWeDrop) {
			bool cursor = ((Main.mouseRight && !self.mouseInterface && Main.mouseRightRelease) || !Main.playerInventory)
				&& Main.mouseItem != null && Main.mouseItem.type > ItemID.None && Main.mouseItem.stack > 0;
			Item dropping = cursor ? Main.mouseItem : theItemWeDrop;
			if (self.whoAmI != Main.myPlayer || !Kept(dropping)) {
				orig(self, slot, ref theItemWeDrop);
				return;
			}
			if (cursor) {
				Main.mouseItem = KeepItemPlayer.Stow(self, Main.mouseItem);
				if (Main.mouseItem.IsAir && slot == 58) {
					theItemWeDrop = new Item();
				}
			}
			self.GetModPlayer<KeepItemPlayer>().Warn();
			Recipe.FindRecipes();
		}

		/// <summary>The mediumcore death drop: the kept items are lifted out of every slot vanilla empties, the drop runs, and
		/// they go back into the emptied inventory.</summary>
		private static void KeepOnDeath(On_Player.orig_DropItems orig, Player self) {
			if (self.difficulty != PlayerDifficultyID.MediumCore) {
				orig(self);                                          // hardcore: dropped, or lost with the character
				return;
			}
			List<Item> held = null;
			try {
				Lift(self.inventory, ref held);
				Lift(self.armor, ref held);
				Lift(self.miscEquips, ref held);
				EquipmentLoadout[] loadouts = self.Loadouts;
				for (int k = 0; loadouts != null && k < loadouts.Length; k++) {
					Lift(loadouts[k].Armor, ref held);
				}
				LiftModSlots(self, ref held);
				if (Main.mouseItem != null && Kept(Main.mouseItem)) {
					(held ??= new List<Item>()).Add(Main.mouseItem);
					Main.mouseItem = new Item();
				}
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.KeepItems.Lift", e);
			}
			try {
				orig(self);
			}
			finally {
				for (int i = 0; held != null && i < held.Count; i++) {
					Item rest = self.GetItem(self.whoAmI, held[i], GetItemSettings.GetItemInDropItemCheck);
					if (!rest.IsAir) {
						PutInEmptySlot(self, rest);
					}
				}
			}
		}

		private static void Lift(Item[] slots, ref List<Item> held) {
			for (int i = 0; slots != null && i < slots.Length; i++) {
				if (Kept(slots[i])) {
					(held ??= new List<Item>()).Add(slots[i]);
					slots[i] = new Item();
				}
			}
		}

		/// <summary>Modded accessory slots (Cogpunk's own among them): vanilla's death drop empties them too
		/// (<c>AccessorySlotLoader.ModSlotPlayer(player).DropItems</c>). Read only in the player's own context, as
		/// <c>ArtifactGlobalItem.CanEquipAccessory</c> does.</summary>
		private static void LiftModSlots(Player self, ref List<Item> held) {
			if (Main.CurrentPlayer != self) {
				return;
			}
			ModAccessorySlotPlayer slots = self.GetModPlayer<ModAccessorySlotPlayer>();
			AccessorySlotLoader loader = LoaderManager.Get<AccessorySlotLoader>();
			for (int k = 0; k < slots.SlotCount; k++) {
				ModAccessorySlot slot = loader.Get(k, self);
				if (Kept(slot.FunctionalItem)) {
					(held ??= new List<Item>()).Add(slot.FunctionalItem);
					slot.FunctionalItem = new Item();
				}
				if (Kept(slot.VanityItem)) {
					(held ??= new List<Item>()).Add(slot.VanityItem);
					slot.VanityItem = new Item();
				}
			}
		}

		/// <summary>An empty main-inventory slot for <paramref name="item"/> (after a death drop there always is one); the
		/// last resort is the ground at the player's feet, through vanilla's own drop.</summary>
		private static void PutInEmptySlot(Player self, Item item) {
			for (int i = 0; i < 50 && i < self.inventory.Length; i++) {
				if (self.inventory[i] == null || self.inventory[i].IsAir) {
					self.inventory[i] = item;
					return;
				}
			}
			self.QuickSpawnItem(self.GetSource_Misc("Cogpunk:KeptItem"), item, item.stack);
		}
	}

	/// <summary>
	/// The ordinary-hook half of <see cref="KeepItemHooks"/>, for the local player: a kept item left on the cursor with the
	/// inventory closed is stowed before vanilla's drop check would throw it to the ground (vanilla puts a cursor item back
	/// into the inventory and throws what doesn't fit, decompiled <c>Player.dropItemCheck</c>, which runs after
	/// <c>PreUpdate</c>); one put in the trash slot comes back out; it can't be sold (<see cref="CanSellItem"/>). Stowing a
	/// kept item into a full inventory moves the last ordinary item of the main rows to the ground instead (vanilla's own
	/// drop), so the kept one is never the one that falls.
	/// </summary>
	public sealed class KeepItemPlayer : ModPlayer
	{
		public const int WarnTicks = 90;
		private int warnIn;

		public override void PreUpdate() {
			if (warnIn > 0) {
				warnIn--;
			}
			if (Player.whoAmI != Main.myPlayer || Main.dedServ) {
				return;
			}
			if (!Main.playerInventory && KeepItemHooks.Kept(Main.mouseItem)) {
				Main.mouseItem = Stow(Player, Main.mouseItem);
			}
			if (KeepItemHooks.Kept(Player.trashItem)) {
				Player.trashItem = Stow(Player, Player.trashItem);
				Warn();
			}
		}

		public override bool CanSellItem(NPC vendor, Item[] shopInventory, Item item) {
			if (KeepItemHooks.Kept(item)) {
				Warn();
				return false;
			}
			return true;
		}

		/// <summary>The local player: "artifacts can't be dropped, trashed or sold", at most once every <see cref="WarnTicks"/>.</summary>
		public void Warn() {
			if (warnIn > 0 || Main.dedServ || Player.whoAmI != Main.myPlayer) {
				return;
			}
			warnIn = WarnTicks;
			CombatText.NewText(Player.getRect(), new Color(223, 185, 78), Language.GetTextValue("Mods.Cogpunk.Artifacts.CantDrop"));
		}

		/// <summary>Puts <paramref name="item"/> into <paramref name="player"/>'s inventory; returns what is left (air when it
		/// went in). With no room, the last ordinary item of the main rows (not favorited, not coins or ammo, not kept) is
		/// dropped by vanilla's own throw and the kept item takes its slot.</summary>
		public static Item Stow(Player player, Item item) {
			Item rest = player.GetItem(player.whoAmI, item, GetItemSettings.GetItemInDropItemCheck);
			if (rest.IsAir) {
				return rest;
			}
			for (int i = 49; i >= 10; i--) {
				Item other = player.inventory[i];
				if (other == null || other.IsAir || other.favorited || KeepItemHooks.Kept(other)) {
					continue;
				}
				Item mouse = Main.mouseItem;
				Main.mouseItem = new Item();                     // vanilla's throw would take the cursor's item first
				player.DropSelectedItem(i, ref player.inventory[i]);
				Main.mouseItem = ReferenceEquals(mouse, rest) ? new Item() : mouse;
				if (player.inventory[i] == null || player.inventory[i].IsAir) {
					player.inventory[i] = rest;
					return new Item();
				}
			}
			return rest;                                         // nothing could move: it stays where it was
		}
	}
}
