using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;
using Terraria.UI.Chat;

namespace Cogpunk.Content.Town
{
	/// <summary>
	/// The Broker's window (0.61.0): his first button opens it the way the Goblin Tinkerer's opens the reforge slot (decompiled
	/// <c>Main.GUIChatDrawInner</c>: the inventory opened, the dialogue text cleared so its box hides, the talk kept), drawn as an
	/// interface layer right after vanilla's inventory, in UI scale, in vanilla's own panel (<c>Utils.DrawInvBG</c>). It shows the
	/// character's fund (<see cref="BrokerPlayer"/>), takes coins in its slot (a click with coins on the cursor; a shift-click on
	/// coins in the inventory, <see cref="BrokerShiftClick"/>), and has the withdraw button (two presses). It closes when the
	/// inventory closes, the talk ends (walking away, another NPC, a chest) or he is gone. Its text is made again only when the
	/// numbers change (no allocation a frame).
	/// </summary>
	public sealed class BrokerUISystem : ModSystem
	{
		public const int Width = 340, Height = 150, SlotSize = 52;
		public const int ReplyTicks = 6 * 60;

		public static bool IsOpen { get; private set; }
		private static int npcIndex = -1;
		private static GameInterfaceLayer layer;

		// the cached text and the numbers it was made from
		private static long shownInvested = -1, shownPending = -1;
		private static int shownHours = -1;
		private static string investedLine, dividendLine, nextLine, pendingLine;
		private static string reply;
		private static int replyLeft;

		public override void Unload() {
			layer = null;
			IsOpen = false;
			investedLine = dividendLine = nextLine = pendingLine = reply = null;
		}

		public override void ClearWorld() {
			IsOpen = false;
			npcIndex = -1;
		}

		/// <summary>His first chat button, on the local client.</summary>
		public static void Open(int npc) {
			if (npc < 0 || npc >= Main.maxNPCs) {
				return;
			}
			npcIndex = npc;
			IsOpen = true;
			Main.playerInventory = true;
			Main.npcChatText = "";
			reply = null;
			replyLeft = 0;
			shownInvested = -1;                                          // make the text again
			SoundEngine.PlaySound(SoundID.MenuOpen);
		}

		public static void Close() {
			if (!IsOpen) {
				return;
			}
			IsOpen = false;
			npcIndex = -1;
			SoundEngine.PlaySound(SoundID.MenuClose);
		}

		public override void UpdateUI(GameTime gameTime) {
			if (!IsOpen || Main.gameMenu) {
				return;
			}
			Player player = Main.LocalPlayer;
			bool here = npcIndex >= 0 && npcIndex < Main.maxNPCs && Main.npc[npcIndex].active && Main.npc[npcIndex].type == ModContent.NPCType<Broker>();
			if (!Main.playerInventory || player.dead || player.talkNPC != npcIndex || player.chest != -1 || !here) {
				Close();
				return;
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
			layer ??= new LegacyGameInterfaceLayer("Cogpunk: Broker", static () => {
				if (IsOpen && Main.playerInventory) {
					Draw(Main.spriteBatch);
				}
				return true;
			}, InterfaceScaleType.UI);
			layers.Insert(inventory + 1, layer);
		}

		private static Vector2 Origin => new(73f, Main.instance.invBottom + 10f);

		/// <summary>The fund's lines, made again when a number they show changed.</summary>
		private static void Refresh(BrokerPlayer fund) {
			int hours = (int)Math.Ceiling((BrokerPlayer.PayoutTicks - fund.Progress) / 3600.0);
			if (fund.Invested == shownInvested && fund.Pending == shownPending && hours == shownHours) {
				return;
			}
			shownInvested = fund.Invested;
			shownPending = fund.Pending;
			shownHours = hours;
			string key = "Mods.Cogpunk.Town.Broker.";
			investedLine = Language.GetTextValue(key + "Invested", BrokerBank.CoinText(fund.Invested));
			dividendLine = fund.Invested > 0
				? Language.GetTextValue(key + "Dividend", BrokerBank.CoinText(fund.Dividend))
				: Language.GetTextValue(key + "NoFund");
			nextLine = fund.Invested > 0 ? Language.GetTextValue(key + "NextDividend", hours / 24, hours % 24) : "";
			pendingLine = fund.Pending > 0 ? Language.GetTextValue(key + "Waiting", BrokerBank.CoinText(fund.Pending)) : "";
		}

		private static void Draw(SpriteBatch sb) {
			Player player = Main.LocalPlayer;
			BrokerPlayer fund = player.GetModPlayer<BrokerPlayer>();
			Refresh(fund);
			Vector2 o = Origin;
			Rectangle area = new((int)o.X, (int)o.Y, Width, Height);
			if (area.Contains(Main.mouseX, Main.mouseY)) {
				player.mouseInterface = true;
			}
			Utils.DrawInvBG(sb, area, new Color(63, 65, 151, 255) * 0.785f);
			Text(sb, Language.GetTextValue("Mods.Cogpunk.Town.Broker.Title"), new Vector2(o.X + 12f, o.Y + 8f), BrokerBank.TextColour, 0.95f);
			Text(sb, investedLine, new Vector2(o.X + 12f, o.Y + 34f), Color.White, 0.85f);
			Text(sb, dividendLine, new Vector2(o.X + 12f, o.Y + 58f), Color.White, 0.85f);
			Text(sb, nextLine, new Vector2(o.X + 12f, o.Y + 82f), new Color(190, 200, 215), 0.8f);
			if (reply != null) {
				Text(sb, reply, new Vector2(o.X + 12f, o.Y + 122f), BrokerBank.TextColour, 0.75f);
			}
			else if (pendingLine.Length > 0) {
				Text(sb, pendingLine, new Vector2(o.X + 12f, o.Y + 122f), new Color(255, 190, 120), 0.75f);
			}
			Slot(sb, new Rectangle((int)o.X + Width - SlotSize - 14, (int)o.Y + 14, SlotSize, SlotSize), player, fund);
			if (Button(sb, new Rectangle((int)o.X + Width - 120, (int)o.Y + 88, 106, 26), Language.GetTextValue("Mods.Cogpunk.Town.Broker.WithdrawButton"))) {
				reply = fund.WithdrawPressed();
				replyLeft = ReplyTicks;
				shownInvested = -1;
			}
		}

		/// <summary>The deposit slot: coins on the cursor go in at a click; its tip says how.</summary>
		private static void Slot(SpriteBatch sb, Rectangle rect, Player player, BrokerPlayer fund) {
			sb.Draw(TextureAssets.InventoryBack.Value, rect, Color.White);
			Main.instance.LoadItem(ItemID.GoldCoin);
			ItemSlot.DrawItemIcon(ContentSamples.ItemsByType[ItemID.GoldCoin], ItemSlot.Context.InventoryCoin, sb, rect.Center.ToVector2(), 1f, 32f,
				Color.White * 0.35f);
			if (!rect.Contains(Main.mouseX, Main.mouseY)) {
				return;
			}
			player.mouseInterface = true;
			if (Main.mouseLeft && Main.mouseLeftRelease && BrokerBank.IsCoin(Main.mouseItem)) {
				long value = BrokerBank.ValueOf(Main.mouseItem);
				fund.Deposit(value);
				Main.mouseItem.TurnToAir();
				Main.mouseLeftRelease = false;
				reply = Language.GetTextValue("Mods.Cogpunk.Town.Broker.Deposited", BrokerBank.CoinText(value));
				replyLeft = ReplyTicks;
			}
			Main.instance.MouseText(Language.GetTextValue("Mods.Cogpunk.Town.Broker.SlotTip"));
		}

		private static bool Button(SpriteBatch sb, Rectangle r, string label) {
			bool hover = r.Contains(Main.mouseX, Main.mouseY);
			Utils.DrawInvBG(sb, r, hover ? new Color(110, 120, 200, 255) : new Color(73, 80, 160, 255) * 0.9f);
			DynamicSpriteFont font = FontAssets.MouseText.Value;
			Vector2 size = font.MeasureString(label) * 0.8f;
			Text(sb, label, new Vector2(r.Center.X - size.X / 2f, r.Y + (r.Height - size.Y) / 2f + 2f), hover ? Color.White : new Color(220, 220, 230), 0.8f);
			if (!hover) {
				return false;
			}
			Main.LocalPlayer.mouseInterface = true;
			if (Main.mouseLeft && Main.mouseLeftRelease) {
				Main.mouseLeftRelease = false;
				SoundEngine.PlaySound(SoundID.MenuTick);
				return true;
			}
			return false;
		}

		private static void Text(SpriteBatch sb, string text, Vector2 at, Color colour, float scale) {
			if (string.IsNullOrEmpty(text)) {
				return;
			}
			ChatManager.DrawColorCodedStringWithShadow(sb, FontAssets.MouseText.Value, text, new Vector2(MathF.Round(at.X), MathF.Round(at.Y)), colour, 0f,
				Vector2.Zero, new Vector2(scale));
		}
	}

	/// <summary>A shift-click on coins in the inventory while the Broker's window is open invests them (vanilla's inventory-to-chest
	/// cursor shows over them).</summary>
	public sealed class BrokerShiftClick : ModPlayer
	{
		public override bool ShiftClickSlot(Item[] inventory, int context, int slot) {
			if (!BrokerUISystem.IsOpen || Player.whoAmI != Main.myPlayer || inventory != Player.inventory || slot < 0 || slot >= inventory.Length
				|| (context != ItemSlot.Context.InventoryItem && context != ItemSlot.Context.InventoryCoin)) {
				return false;
			}
			Item item = inventory[slot];
			if (!BrokerBank.IsCoin(item) || item.favorited) {
				return false;
			}
			Player.GetModPlayer<BrokerPlayer>().Deposit(BrokerBank.ValueOf(item));
			inventory[slot] = new Item();
			return true;
		}

		public override bool HoverSlot(Item[] inventory, int context, int slot) {
			if (BrokerUISystem.IsOpen && ItemSlot.ShiftInUse && inventory == Player.inventory && slot >= 0 && slot < inventory.Length
				&& (context == ItemSlot.Context.InventoryItem || context == ItemSlot.Context.InventoryCoin)
				&& BrokerBank.IsCoin(inventory[slot]) && !inventory[slot].favorited) {
				Main.cursorOverride = CursorOverrideID.InventoryToChest;
				return true;
			}
			return false;
		}
	}
}
