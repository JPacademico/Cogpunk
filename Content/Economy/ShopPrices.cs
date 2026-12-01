using System;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Economy
{
	/// <summary>
	/// Every shop costs more: as any NPC's shop opens, each coin price in it is raised by <see cref="Markup"/>
	/// (vanilla's vendors, the Travelling Merchant, Cogpunk's and other mods' alike), except the Tavernkeep's, and
	/// any price in another currency. the Goblin Tinkerer's reforge costs the same +60% (<see
	/// cref="ReforgePrices"/>) and selling pays 60% less (<see cref="Core.Hooks.SellPriceHooks"/>). The Nurse's
	/// healing is untouched.
	/// <para>How: tModLoader fills a shop from its entries (decompiled <c>Chest.SetupShop(string, NPC)</c>: each
	/// entry's item is cloned, <c>NPCShop.FillShop</c>) and then calls <c>ModifyActiveShop</c> on the shop's items,
	/// so the markup is applied to fresh copies every time a shop opens and never compounds. The price is vanilla's
	/// own (<c>Item.GetStoreValue</c>: the shop's custom price, else the item's value); vanilla then applies
	/// happiness and the Discount Card on top of it as usual (<c>Player.GetItemExpectedPrice</c>). Items sold to a
	/// shop come back later at their own value (vanilla adds them after this hook,
	/// <c>Chest.AddItemToShop</c>).</para>
	/// </summary>
	public sealed class ShopPrices : GlobalNPC
	{
		public const float Markup = 1.6f;

		/// <summary>Only NPCs that can keep a shop: town NPCs and the ones that act like them (the Skeleton Merchant).</summary>
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) =>
			lateInstantiation && entity.isLikeATownNPC;

		public override void ModifyActiveShop(NPC npc, string shopName, Item[] items) {
			if (items == null) {
				return;
			}
			bool applyMarkup = npc.type != NPCID.DD2Bartender;
			bool freeMarket = Main.myPlayer >= 0 && Main.myPlayer < Main.maxPlayers && Main.LocalPlayer != null
				&& Main.LocalPlayer.active && Main.LocalPlayer.GetModPlayer<Research.ResearchPlayer>().Has(Research.ResearchNodes.FreeMarket);
			double factor = (applyMarkup ? Markup : 1.0) * (freeMarket ? 1.0 - Research.ResearchNodes.FreeMarketShopDiscount : 1.0);

			if (npc.type == NPCID.Merchant) {
				Research.MerchantShopPages.BuildMerchantPages(items, factor);
				return;
			}
			if (!applyMarkup && !freeMarket) {
				return;
			}
			for (int i = 0; i < items.Length; i++) {
				Item item = items[i];
				if (item == null || item.IsAir || item.shopSpecialCurrency != -1) {
					continue;
				}
				int price = item.GetStoreValue();
				if (price <= 0) {
					continue;
				}
				item.shopCustomPrice = Math.Max(1, (int)Math.Min(int.MaxValue, Math.Round(price * factor)));
			}
		}

		/// <summary>A coin price with the markup, rounded to the copper and kept inside an int.</summary>
		public static int Raise(int price) => (int)Math.Min(int.MaxValue, Math.Round(price * (double)Markup));
	}

	/// <summary>
	/// Reforging costs <see cref="ShopPrices.Markup"/> times vanilla's price: the price after every other mod's
	/// change (tModLoader's <c>ReforgePrice</c> hook; the Discount Card and happiness still apply afterwards). The
	/// Goblin Tinkerer's client works it out;
	/// </summary>
	public sealed class ReforgePrices : GlobalItem
	{
		public override bool ReforgePrice(Item item, ref int reforgePrice, ref bool canApplyDiscount) {
			if (reforgePrice > 0) {
				reforgePrice = ShopPrices.Raise(reforgePrice);
			}
			return true;
		}
	}
}
