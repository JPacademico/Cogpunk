using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;
using Terraria.UI.Chat;

namespace Cogpunk.Content.Secrets.Umbuzeiro
{
	/// <summary>
	/// The umbuzeiro's menu (0.63.0, user: "a stylized menu with 4 slots and a main central slot"): a slice of umbu wood
	/// (UmbuzeiroPanel.png, art/secrets/umbuzeiro/make_umbuzeiro_art.py) with five sockets, drawn after vanilla's inventory where
	/// its crafting list stands (hidden while it is open: <c>Main.hidePlayerCraftingMenu</c>, which vanilla clears after each
	/// inventory draw, decompiled <c>Main.DrawInventory</c>). A click with a fitting item on the cursor sockets one of it at once
	/// (a shift-click on one in the inventory too, <see cref="UmbuzeiroShiftClick"/>): nothing is held by the menu, so nothing is
	/// lost when it closes. An empty socket shows what it wants, faded (the fruits' in turn). It closes with the inventory, at a
	/// chest or an NPC's talk, beyond <see cref="UmbuzeiroSystem.UseRange"/> tiles of the tree, or once the quest is done.
	/// </summary>
	public sealed class UmbuzeiroUISystem : ModSystem
	{
		public const int PanelSize = 240, ReplyTicks = 5 * 60, PendingTicks = 120;
		public const float GhostAlpha = 0.45f;                  // an empty socket's hint, faded over its dark hole
		// the sockets' centres and radii in the 2x panel (the generator's at 1x, doubled): the centre, then top, right, bottom, left
		private static readonly Vector2[] SocketCentres = { new(120, 120), new(120, 46), new(194, 120), new(120, 194), new(46, 120) };
		private static readonly float[] SocketRadii = { 30f, 24f, 24f, 24f, 24f };

		public static bool IsOpen { get; private set; }
		private static Asset<Texture2D> panel;
		private static GameInterfaceLayer layer;
		private static readonly int[] pending = new int[UmbuzeiroSystem.Sockets];
		private static readonly int[] pendingType = new int[UmbuzeiroSystem.Sockets];
		private static int[] fruits = Array.Empty<int>();
		private static string title, instructions, centreTip, fruitTip, sameFruit, centreOnly, fruitOnly, reply;
		private static int replyLeft;

		public override void Load() {
			if (!Main.dedServ) {
				panel = ModContent.Request<Texture2D>("Cogpunk/Content/Secrets/Umbuzeiro/UmbuzeiroPanel");
			}
		}

		public override void Unload() {
			panel = null;
			layer = null;
			IsOpen = false;
			fruits = Array.Empty<int>();
			title = instructions = centreTip = fruitTip = sameFruit = centreOnly = fruitOnly = reply = null;
		}

		public override void ClearWorld() {
			IsOpen = false;
			Array.Clear(pending);
		}

		/// <summary>The tree's right click, on the local client.</summary>
		public static void Open() {
			if (Main.dedServ) {
				return;
			}
			IsOpen = true;
			Main.playerInventory = true;
			reply = null;
			replyLeft = 0;
			const string key = "Mods.Cogpunk.Secrets.Umbuzeiro.";
			title = Language.GetTextValue(key + "Title");
			instructions = Language.GetTextValue(key + "Instructions");
			centreTip = Language.GetTextValue(key + "CentreTip");
			fruitTip = Language.GetTextValue(key + "FruitTip");
			sameFruit = Language.GetTextValue(key + "SameFruit");
			centreOnly = Language.GetTextValue(key + "CentreOnly");
			fruitOnly = Language.GetTextValue(key + "FruitOnly");
			if (fruits.Length == 0 && RecipeGroup.recipeGroups.TryGetValue(RecipeGroupID.Fruit, out RecipeGroup group)) {
				List<int> list = new(group.ValidItems);
				list.Sort();
				fruits = list.ToArray();
			}
			SoundEngine.PlaySound(SoundID.MenuOpen);
		}

		public static void Close() {
			if (!IsOpen) {
				return;
			}
			IsOpen = false;
			SoundEngine.PlaySound(SoundID.MenuClose);
		}

		public override void UpdateUI(GameTime gameTime) {
			if (!IsOpen) {
				return;
			}
			Player player = Main.LocalPlayer;
			if (Main.gameMenu || !Main.playerInventory || player.dead || player.chest != -1 || player.talkNPC != -1 || UmbuzeiroSystem.Done
				|| !UmbuzeiroSystem.Near(player, UmbuzeiroSystem.UseRange)) {
				Close();
				return;
			}
			for (int k = 0; k < pending.Length; k++) {
				if (pending[k] > 0 && (--pending[k] == 0 || UmbuzeiroSystem.SocketType(k) != 0)) {
					pending[k] = 0;
				}
			}
			if (replyLeft > 0 && --replyLeft == 0) {
				reply = null;
			}
		}

		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			int inventory = layers.FindIndex(static l => l.Name == "Vanilla: Inventory");
			if (inventory < 0) {
				return;
			}
			if (IsOpen && Main.playerInventory) {
				Main.hidePlayerCraftingMenu = true;
			}
			layer ??= new LegacyGameInterfaceLayer("Cogpunk: Umbuzeiro", static () => {
				if (IsOpen && Main.playerInventory && panel != null) {
					Draw(Main.spriteBatch);
				}
				return true;
			}, InterfaceScaleType.UI);
			layers.Insert(inventory + 1, layer);
		}

		private static Vector2 Origin => new(73f, Main.instance.invBottom + 10f);

		private static void Draw(SpriteBatch sb) {
			Player player = Main.LocalPlayer;
			Vector2 o = Origin;
			Rectangle area = new((int)o.X, (int)o.Y, PanelSize, PanelSize);
			if (area.Contains(Main.mouseX, Main.mouseY)) {
				player.mouseInterface = true;
			}
			sb.Draw(panel.Value, o, Color.White);
			Text(sb, title, new Vector2(o.X + PanelSize + 14f, o.Y + 16f), UmbuzeiroSystem.TextColour, 1f);
			Text(sb, instructions, new Vector2(o.X + PanelSize + 14f, o.Y + 44f), Color.White, 0.8f);
			if (reply != null) {
				Text(sb, reply, new Vector2(o.X + PanelSize + 14f, o.Y + 96f), new Color(255, 190, 120), 0.8f);
			}
			Vector2 mouse = new(Main.mouseX, Main.mouseY);
			for (int k = 0; k < UmbuzeiroSystem.Sockets; k++) {
				Socket(sb, player, k, o + SocketCentres[k], SocketRadii[k], mouse);
			}
		}

		private static void Socket(SpriteBatch sb, Player player, int k, Vector2 centre, float radius, Vector2 mouse) {
			int held = UmbuzeiroSystem.SocketType(k);
			if (held > 0) {
				Icon(sb, held, centre, Color.White);
			}
			else if (pending[k] > 0) {
				Icon(sb, pendingType[k], centre, Color.White * 0.7f);
			}
			else {
				int ghost = k == UmbuzeiroSystem.Centre ? ItemID.PurificationPowder
					: fruits.Length > 0 ? fruits[(int)((Main.GameUpdateCount / 60 + (uint)k * 5) % (uint)fruits.Length)] : 0;
				Icon(sb, ghost, centre, Color.White * GhostAlpha);
			}
			if (Vector2.DistanceSquared(mouse, centre) > radius * radius) {
				return;
			}
			player.mouseInterface = true;
			if (held > 0) {
				Main.instance.MouseText(Lang.GetItemNameValue(held));
				return;
			}
			if (pending[k] == 0 && Main.mouseLeft && Main.mouseLeftRelease && !Main.mouseItem.IsAir) {
				Main.mouseLeftRelease = false;
				if (TryPut(player, k, Main.mouseItem)) {
					return;
				}
			}
			Main.instance.MouseText(k == UmbuzeiroSystem.Centre ? centreTip : fruitTip);
		}

		/// <summary>Sockets one of <paramref name="item"/> (taken from its stack at once) if it fits socket <paramref name="k"/>; says
		/// why not otherwise. Shared by the click and the shift-click.</summary>
		internal static bool TryPut(Player player, int k, Item item) {
			if (item == null || item.IsAir || k < 0 || k >= UmbuzeiroSystem.Sockets || UmbuzeiroSystem.SocketType(k) != 0 || pending[k] > 0) {
				return false;
			}
			int type = item.type;
			if (!UmbuzeiroSystem.Fits(k, type)) {
				Reply(k == UmbuzeiroSystem.Centre ? centreOnly
					: UmbuzeiroSystem.IsFruit(type) ? sameFruit : fruitOnly);
				return false;
			}
			if (--item.stack <= 0) {
				item.TurnToAir();
			}
			SoundEngine.PlaySound(SoundID.Grab);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				pending[k] = PendingTicks;
				pendingType[k] = type;
				ModContent.GetInstance<UmbuSocketPacket>().Send(k, type);
			}
			else if (!UmbuzeiroSystem.TrySocket(player, k, type)) {
				UmbuzeiroSystem.GiveBack(player, type);
			}
			return true;
		}

		/// <summary>The first empty socket <paramref name="item"/> fits, or -1.</summary>
		internal static int SocketFor(Item item) {
			if (item == null || item.IsAir) {
				return -1;
			}
			for (int k = 0; k < UmbuzeiroSystem.Sockets; k++) {
				if (UmbuzeiroSystem.SocketType(k) == 0 && pending[k] == 0 && UmbuzeiroSystem.Fits(k, item.type) && !PendingHolds(item.type)) {
					return k;
				}
			}
			return -1;
		}

		private static bool PendingHolds(int type) {
			for (int k = 1; k < UmbuzeiroSystem.Sockets; k++) {
				if (pending[k] > 0 && pendingType[k] == type) {
					return true;
				}
			}
			return false;
		}

		private static void Reply(string text) {
			reply = text;
			replyLeft = ReplyTicks;
			SoundEngine.PlaySound(SoundID.MenuTick);
		}

		private static void Icon(SpriteBatch sb, int type, Vector2 centre, Color colour) {
			if (type <= 0 || type >= ItemLoader.ItemCount || !ContentSamples.ItemsByType.TryGetValue(type, out Item sample)) {
				return;
			}
			Main.instance.LoadItem(type);
			ItemSlot.DrawItemIcon(sample, ItemSlot.Context.InventoryItem, sb, centre, 1f, 32f, colour);
		}

		private static void Text(SpriteBatch sb, string text, Vector2 at, Color colour, float scale) {
			if (string.IsNullOrEmpty(text)) {
				return;
			}
			ChatManager.DrawColorCodedStringWithShadow(sb, FontAssets.MouseText.Value, text, new Vector2(MathF.Round(at.X), MathF.Round(at.Y)), colour, 0f,
				Vector2.Zero, new Vector2(scale));
		}
	}

	/// <summary>A shift-click on a fitting item in the inventory while the menu is open sockets one of it (vanilla's
	/// inventory-to-chest cursor shows over it).</summary>
	public sealed class UmbuzeiroShiftClick : ModPlayer
	{
		public override bool ShiftClickSlot(Item[] inventory, int context, int slot) {
			if (!UmbuzeiroUISystem.IsOpen || Player.whoAmI != Main.myPlayer || inventory != Player.inventory || slot < 0 || slot >= inventory.Length
				|| context != ItemSlot.Context.InventoryItem) {
				return false;
			}
			Item item = inventory[slot];
			int k = UmbuzeiroUISystem.SocketFor(item);
			return k >= 0 && !item.favorited && UmbuzeiroUISystem.TryPut(Player, k, item);
		}

		public override bool HoverSlot(Item[] inventory, int context, int slot) {
			if (UmbuzeiroUISystem.IsOpen && ItemSlot.ShiftInUse && inventory == Player.inventory && slot >= 0 && slot < inventory.Length
				&& context == ItemSlot.Context.InventoryItem && !inventory[slot].favorited && UmbuzeiroUISystem.SocketFor(inventory[slot]) >= 0) {
				Main.cursorOverride = CursorOverrideID.InventoryToChest;
				return true;
			}
			return false;
		}
	}
}
