using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;
using Terraria.UI.Chat;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// Multi-tab pagination with navigation arrows for the Merchant NPC's shop.
	/// <para>How it works: when the Merchant's shop opens (<see cref="BuildMerchantPages"/>, called from <see
	/// cref="Economy.ShopPrices.ModifyActiveShop"/>), all base Merchant stock and all unlocked <see
	/// cref="ResearchConsumerism"/> items are priced once and distributed across at least <see
	/// cref="MinTabs"/> 36-item tabs (leaving 4 free slots on every tab so the player can always sell items and buy
	/// them back). Player-sold buyback items on any tab are preserved across tab switches.</para>
	/// <para>Verified UI placement (decompiled <c>Main.DrawInventory</c>): Shop 10x4 grid occupies <c>x = 73.493, y
	/// = invBottom (258).424</c>; Trash sits at <c>x = 453.492, y = 426.465</c>; Savings sits at <c>x = 504, y =
	/// 258.350</c>; Bestiary/Emotes sit at <c>x = 503.568, y = 446.476</c>; Crafting sits at <c>y = 582+</c>.
	/// Centring the compact <c>[ &lt; ] [ 1 ] [ 2 ] [ 3 ] [ &gt; ]</c> bar at <c>x = 264, y = invBottom + 172
	/// (430)</c> gives 68+ px clearance left of Trash, 120+ px clearance above Crafting, and zero overlap with any
	/// vanilla or modded icon.</para>
	/// </summary>
	public sealed class MerchantShopPages : ModSystem
	{
		public const int SlotsPerShop = Chest.maxItems;     // 40
		public const int StockPerPage = 36;                 // leaves 4 empty slots per tab for player sellback!
		public const int MinTabs = 3;                       // always provides at least 3 Merchant shop tabs
		public const int MaxTabs = 6;

		private const int ArrowW = 24, ArrowH = 26;
		private const int TabW = 32, TabH = 26;
		private const int Gap = 6;
		private static readonly int MirrorPrice = Item.buyPrice(gold: 26);

		private static Asset<Texture2D> arrowsTex, tabTex;
		private static readonly List<Item[]> pages = new();
		private static readonly List<int> pylonScratch = new();
		private static int currentPage;
		private static bool merchantShopActive;
		private static bool mirrorInStock;
		private static int lastHoverControl = -1;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			arrowsTex = ModContent.Request<Texture2D>("Cogpunk/Content/Research/MerchantShopArrows");
			tabTex = ModContent.Request<Texture2D>("Cogpunk/Content/Research/MerchantShopTab");
			try {
				On_Player.GetItemExpectedPrice += ApplyMirrorPrice;
			}
			catch (Exception e) {
				SafeLog.Error("MerchantShopPages.MirrorPrice", e);
			}
		}

		public override void Unload() {
			arrowsTex = tabTex = null;
			pages.Clear();
			pylonScratch.Clear();
			currentPage = 0;
			merchantShopActive = false;
			mirrorInStock = false;
			lastHoverControl = -1;
		}

		public override void ClearWorld() {
			pages.Clear();
			currentPage = 0;
			merchantShopActive = false;
			mirrorInStock = false;
		}

		/// <summary>Populates the Merchant's multi-tab pages when his shop opens and loads Tab 0 into <paramref name="shopItems"/>.</summary>
		public static void BuildMerchantPages(Item[] shopItems, double priceFactor) {
			pages.Clear();
			currentPage = 0;
			merchantShopActive = true;
			uint mask = ResearchConsumerism.GetActiveMask();
			mirrorInStock = (mask & ResearchConsumerism.BitsForItem(ItemID.MagicMirror)) != 0u;

			List<Item> allStock = new(80);
			HashSet<int> presentTypes = new();

			// 1. Collect base Merchant items and apply Cogpunk's shop price factor once
			for (int i = 0; i < shopItems.Length; i++) {
				Item it = shopItems[i];
				if (it == null || it.IsAir) {
					continue;
				}
				ApplyPriceFactor(it, priceFactor);
				allStock.Add(it.Clone());
				if (!mirrorInStock || it.type != ItemID.MagicMirror || UsesFixedMirrorPrice(it)) {
					presentTypes.Add(it.type);
				}
			}

			// 1b. Unrestricted pylons (0.22.0): every pylon townsfolk can sell, always (QualityOfLife.UnrestrictedPylonStock);
			//     a pylon vanilla already put in (a happy Merchant's biome pylon) isn't doubled.
			if (QualityOfLife.UnrestrictedPylonStock.Active) {
				QualityOfLife.UnrestrictedPylonStock.MerchantPylons(pylonScratch);
				for (int i = 0; i < pylonScratch.Count; i++) {
					int pylonType = pylonScratch[i];
					if (presentTypes.Contains(pylonType)) {
						continue;
					}
					Item pylon = new();
					pylon.SetDefaults(pylonType);
					if (pylon.IsAir) {
						continue;
					}
					pylon.isAShopItem = true;
					ApplyPriceFactor(pylon, priceFactor);
					allStock.Add(pylon);
					presentTypes.Add(pylonType);
				}
			}

			// 2. Append every Consumerism item unlocked in this world.
			if (mask != 0u) {
				for (int i = 0; i < ResearchConsumerism.StockItems.Length; i++) {
					if ((mask & (1u << i)) == 0) {
						continue;
					}
					int stockType = ResearchConsumerism.StockItems[i];
					if (presentTypes.Contains(stockType)) {
						continue;
					}
					Item stock = new();
					stock.SetDefaults(stockType);
					if (stock.value <= 0) {
						stock.value = Item.buyPrice(gold: 5);
					}
					stock.isAShopItem = true;
					ApplyPriceFactor(stock, priceFactor);
					allStock.Add(stock);
					presentTypes.Add(stockType);
				}
			}

			int neededTabs = Math.Clamp((allStock.Count + StockPerPage - 1) / StockPerPage, MinTabs, MaxTabs);
			for (int p = 0; p < neededTabs; p++) {
				Item[] page = new Item[SlotsPerShop];
				int start = p * StockPerPage;
				for (int s = 0; s < SlotsPerShop; s++) {
					int srcIdx = start + s;
					if (s < StockPerPage && srcIdx < allStock.Count) {
						page[s] = allStock[srcIdx];
					}
					else {
						page[s] = new Item();
					}
				}
				pages.Add(page);
			}

			CopyPageInto(0, shopItems);
		}

		private static bool UsesFixedMirrorPrice(Item item) =>
			mirrorInStock && item.type == ItemID.MagicMirror && !item.buyOnce && item.shopSpecialCurrency == -1;

		private static void ApplyMirrorPrice(On_Player.orig_GetItemExpectedPrice orig, Player player, Item item,
			out long calcForSelling, out long calcForBuying) {
			orig(player, item, out calcForSelling, out calcForBuying);
			// Terraria also uses calcForBuying for immediate refunds, including mirrors already in the player's inventory.
			if (UsesFixedMirrorPrice(item) && IsMerchantShopOpen()) {
				calcForBuying = MirrorPrice;
			}
		}

		private static void ApplyPriceFactor(Item item, double factor) {
			if (UsesFixedMirrorPrice(item)) {
				return;
			}
			if (Math.Abs(factor - 1.0) < 1e-6 || item.shopSpecialCurrency != -1) {
				return;
			}
			int price = item.GetStoreValue();
			if (price > 0) {
				item.shopCustomPrice = Math.Max(1, (int)Math.Min(int.MaxValue, Math.Round(price * factor)));
			}
		}

		private static void CopyPageInto(int pageIndex, Item[] target) {
			if (pageIndex < 0 || pageIndex >= pages.Count || target == null) {
				return;
			}
			Item[] src = pages[pageIndex];
			int n = Math.Min(src.Length, target.Length);
			for (int i = 0; i < n; i++) {
				target[i] = src[i]?.Clone() ?? new Item();
			}
		}

		private static void SaveActiveShopIntoCurrentPage() {
			if (Main.npcShop <= 0 || Main.npcShop >= Main.instance.shop.Length || currentPage < 0 || currentPage >= pages.Count) {
				return;
			}
			Item[] live = Main.instance.shop[Main.npcShop].item;
			Item[] dst = pages[currentPage];
			for (int i = 0; i < SlotsPerShop && i < live.Length; i++) {
				dst[i] = live[i]?.Clone() ?? new Item();
			}
		}

		private static void SwitchToPage(int next) {
			if (pages.Count == 0 || Main.npcShop <= 0 || Main.npcShop >= Main.instance.shop.Length) {
				return;
			}
			int wrapped = ((next % pages.Count) + pages.Count) % pages.Count;
			if (wrapped == currentPage) {
				return;
			}
			SaveActiveShopIntoCurrentPage();
			currentPage = wrapped;
			CopyPageInto(currentPage, Main.instance.shop[Main.npcShop].item);
			SoundEngine.PlaySound(SoundID.MenuTick);
		}

		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			if (Main.dedServ) {
				return;
			}
			int invIdx = layers.FindIndex(static l => l.Name == "Vanilla: Inventory");
			if (invIdx < 0) {
				return;
			}
			layers.Insert(invIdx + 1, new LegacyGameInterfaceLayer(
				"Cogpunk: Merchant Shop Tabs",
				DrawMerchantTabs,
				InterfaceScaleType.UI));
		}

		private static bool IsMerchantShopOpen() {
			if (!Main.playerInventory || Main.npcShop <= 0 || Main.recBigList) {
				return false;
			}
			Player me = Main.LocalPlayer;
			if (me == null || !me.active || me.talkNPC < 0 || me.talkNPC >= Main.maxNPCs) {
				return false;
			}
			NPC vendor = Main.npc[me.talkNPC];
			return vendor != null && vendor.active && vendor.type == NPCID.Merchant;
		}

		private static bool DrawMerchantTabs() {
			if (!IsMerchantShopOpen()) {
				merchantShopActive = false;
				lastHoverControl = -1;
				return true;
			}
			if (!merchantShopActive || pages.Count == 0) {
				return true;
			}
			if (arrowsTex == null || !arrowsTex.IsLoaded || tabTex == null || !tabTex.IsLoaded) {
				return true;
			}

			SpriteBatch sb = Main.spriteBatch;
			int tabCount = pages.Count;
			int totalW = ArrowW * 2 + tabCount * TabW + (tabCount + 1) * Gap;
			// Centered cleanly under shop columns 1..7 (x ~ 166..362), well left of Trash (x = 453)
			int startX = 264 - totalW / 2;
			int topY = Main.instance.invBottom + 172;

			int hoverControl = -1;
			bool ignoreMouse = PlayerInput.IgnoreMouseInterface;
			Point mouse = new(Main.mouseX, Main.mouseY);

			// Left Arrow (<)
			Rectangle leftRect = new(startX, topY, ArrowW, ArrowH);
			bool hovLeft = !ignoreMouse && leftRect.Contains(mouse);
			if (hovLeft) {
				hoverControl = 100;
				Main.LocalPlayer.mouseInterface = true;
				Main.instance.MouseText(Language.GetTextValue("Mods.Cogpunk.Research.ShopPrevTab"));
				if (Main.mouseLeft && Main.mouseLeftRelease) {
					Main.mouseLeftRelease = false;
					SwitchToPage(currentPage - 1);
				}
			}
			sb.Draw(arrowsTex.Value, leftRect, new Rectangle(0, hovLeft ? ArrowH : 0, ArrowW, ArrowH), Color.White);

			// Numbered Tab Pills (1..N)
			int x = startX + ArrowW + Gap;
			for (int t = 0; t < tabCount; t++) {
				Rectangle tabRect = new(x, topY, TabW, TabH);
				bool hovTab = !ignoreMouse && tabRect.Contains(mouse);
				bool selected = t == currentPage;
				if (hovTab) {
					hoverControl = t;
					Main.LocalPlayer.mouseInterface = true;
					Main.instance.MouseText(Language.GetTextValue("Mods.Cogpunk.Research.ShopTabTooltip", t + 1, tabCount));
					if (Main.mouseLeft && Main.mouseLeftRelease) {
						Main.mouseLeftRelease = false;
						SwitchToPage(t);
					}
				}
				sb.Draw(tabTex.Value, tabRect, new Rectangle(0, (selected || hovTab) ? TabH : 0, TabW, TabH), Color.White);

				string label = (t + 1).ToString();
				Vector2 textSize = FontAssets.MouseText.Value.MeasureString(label) * 0.82f;
				Vector2 textPos = new(
					MathF.Round(tabRect.X + (TabW - textSize.X) * 0.5f),
					MathF.Round(tabRect.Y + (TabH - textSize.Y) * 0.5f + 2f));
				Color textCol = selected ? new Color(255, 240, 175) : (hovTab ? Color.White : new Color(195, 200, 210));
				ChatManager.DrawColorCodedStringWithShadow(sb, FontAssets.MouseText.Value, label, textPos, textCol, 0f, Vector2.Zero, new Vector2(0.82f));
				x += TabW + Gap;
			}

			// Right Arrow (>)
			Rectangle rightRect = new(x, topY, ArrowW, ArrowH);
			bool hovRight = !ignoreMouse && rightRect.Contains(mouse);
			if (hovRight) {
				hoverControl = 101;
				Main.LocalPlayer.mouseInterface = true;
				Main.instance.MouseText(Language.GetTextValue("Mods.Cogpunk.Research.ShopNextTab"));
				if (Main.mouseLeft && Main.mouseLeftRelease) {
					Main.mouseLeftRelease = false;
					SwitchToPage(currentPage + 1);
				}
			}
			sb.Draw(arrowsTex.Value, rightRect, new Rectangle(ArrowW, hovRight ? ArrowH : 0, ArrowW, ArrowH), Color.White);

			if (hoverControl != lastHoverControl) {
				if (hoverControl >= 0) {
					SoundEngine.PlaySound(SoundID.MenuTick);
				}
				lastHoverControl = hoverControl;
			}
			return true;
		}
	}
}
