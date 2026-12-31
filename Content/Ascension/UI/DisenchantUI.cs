using System;
using System.Collections.Generic;
using Cogpunk.Content.Ascension.Items;
using Cogpunk.Content.Town;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Ascension.UI
{
	/// <summary>
	/// The Banned Cultist's second button (user, 2026-12-31: "should also be able to disenchant reforge tiered equipment destroiyng the item giving the player a amount of cog-orbs based on item rarity and reforge tier", "disentchant
	/// should cost a bit of money depending on how much cog orbs it would return"): opened as the Goblin Tinkerer's reforge is (the bag open, the talk going on without its box), closed when either ends. The slot is the table's
	/// (<see cref="AscensionPlayer.Gear"/>), so it is given back and saved the same way.
	/// </summary>
	public sealed class DisenchantUISystem : ModSystem
	{
		public static bool IsOpen { get; private set; }
		private static int keeper = -1;
		private static GameInterfaceLayer layer;

		public override void Unload() {
			IsOpen = false;
			layer = null;
		}

		public override void ClearWorld() {
			IsOpen = false;
			keeper = -1;
		}

		/// <summary>On the local client, talking to him.</summary>
		public static void Open(int npc) {
			if (npc < 0 || npc >= Main.maxNPCs) {
				return;
			}
			keeper = npc;
			IsOpen = true;
			Main.playerInventory = true;
			Main.npcChatText = "";
			DisenchantUI.OnOpen();
			SoundEngine.PlaySound(SoundID.MenuOpen);
		}

		public static void Close() {
			if (!IsOpen) {
				return;
			}
			IsOpen = false;
			keeper = -1;
			DisenchantUI.OnClose();
			Main.LocalPlayer.GetModPlayer<AscensionPlayer>().ReturnAll();
			SoundEngine.PlaySound(SoundID.MenuClose);
		}

		public override void UpdateUI(GameTime gameTime) {
			if (!IsOpen || Main.gameMenu) {
				return;
			}
			Player player = Main.LocalPlayer;
			bool here = keeper >= 0 && Main.npc[keeper].active && Main.npc[keeper].type == ModContent.NPCType<BannedCultist>();
			if (!here || !Main.playerInventory || player.dead || player.talkNPC != keeper || player.chest != -1 || Main.npcShop != 0) {
				Close();
				return;
			}
			DisenchantUI.Tick();
		}

		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			int inventory = layers.FindIndex(static l => l.Name == "Vanilla: Inventory");
			if (inventory < 0) {
				return;
			}
			layer ??= new LegacyGameInterfaceLayer("Cogpunk: Disenchant", static () => {
				if (IsOpen && Main.playerInventory) {
					DisenchantUI.Draw(Main.spriteBatch);
				}
				return true;
			}, InterfaceScaleType.UI);
			layers.Insert(inventory + 1, layer);
		}
	}

	/// <summary>The window itself: a crucible with the item in it, what comes out, what he asks for it. As at the table, the money is taken, the item goes and the orbs come in one tick, once the crucible has done its work.</summary>
	internal static class DisenchantUI
	{
		public const int Width = 344, Height = 192, WorkTicks = 34;
		private const int SureTicks = 240;
		private static readonly Point Middle = new(68, 100);

		private static readonly Sparks sparks = new();
		private static readonly Color Glow = new(90, 216, 190), Hot = new(222, 255, 244);
		private static int work, sure, flash, news;
		private static float turn, speed, glow;
		private static Item seen;
		// the words, looked up as the window opens or as what they speak of changes: nothing is put together each frame (D1)
		private static string title = "", button = "", surely = "", slotTip = "", destroys = "", poor = "", gives = "", gaveText = "", price = "";
		private static readonly int[] coinTypes = { ItemID.PlatinumCoin, ItemID.GoldCoin, ItemID.SilverCoin, ItemID.CopperCoin };
		private static readonly string[] coins = { "", "", "", "" };
		private static long shownFee = -1;
		private static int givesOf;
		private static Refusal said = Refusal.None;
		private static string[] words = Array.Empty<string>();

		private static AscensionPlayer Mine => Main.LocalPlayer.GetModPlayer<AscensionPlayer>();
		private static string Say(string key, params object[] with) => Language.GetTextValue("Mods.Cogpunk.Ascension." + key, with);

		public static void OnOpen() {
			work = sure = flash = news = 0;
			shownFee = -1;
			said = Refusal.None;                                        // the words are looked up anew
			givesOf = -1;
			(title, button, surely, slotTip) = (Say("Disenchant.Title"), Say("Disenchant.Button"), Say("Sure"), Say("Disenchant.SlotTip"));
			(destroys, poor, price) = (Say("Disenchant.Destroys"), Say("Disenchant.Poor"), Say("Disenchant.Fee", "").TrimEnd());
			sparks.Clear();
		}

		public static void OnClose() {
			work = 0;                                                   // nothing has been paid yet
			seen = null;
		}

		/// <summary>In copper, whole silver coins of it, with his mood and the Discount Card, as the Goblin Tinkerer's reforge.</summary>
		private static long Fee(Item item) {
			Player player = Main.LocalPlayer;
			double fee = AscensionRules.DisenchantFee(item) * (player.discountAvailable ? 0.8 : 1.0) * player.currentShoppingSettings.PriceAdjustment;
			return Math.Max(1L, (long)Math.Round(fee / 100.0)) * 100L;
		}

		private static Refusal Now(Item item) => AscensionRules.CanDisenchant(item);

		public static void Tick() {
			AscensionPlayer mine = Mine;
			if (!ReferenceEquals(seen, mine.Gear)) {
				seen = mine.Gear;
				sure = 0;
			}
			sure = Math.Max(0, sure - 1);
			news = Math.Max(0, news - 1);
			flash = flash > 0 && ++flash > 40 ? 0 : flash;
			speed += ((work > 0 ? 0.20f : mine.Gear.IsAir ? 0.010f : 0.03f) - speed) * 0.08f;
			turn = (turn + speed) % 1600f;
			glow += ((work > 0 ? 1f : mine.Gear.IsAir ? 0f : 0.2f) - glow) * 0.12f;
			sparks.Tick();
			if (work <= 0) {
				return;
			}
			if (Now(mine.Gear) != Refusal.None || !Main.LocalPlayer.CanAfford(Fee(mine.Gear))) {
				work = 0;
				return;
			}
			if (work % 2 == 0) {
				sparks.Draw(Middle.ToVector2() + Main.rand.NextVector2Circular(18f, 18f), new Vector2(214f, 74f), Glow, 24f);
			}
			if (++work <= WorkTicks) {
				return;
			}
			work = 0;
			int orbs = AscensionRules.Worth(mine.Gear);
			if (!Main.LocalPlayer.BuyItem(Fee(mine.Gear))) {
				return;
			}
			mine.Gear = new Item();
			SafeSpawn.TryGiveToLocalPlayer(Main.LocalPlayer, new Item(ModContent.ItemType<CogOrb>(), orbs), "Disenchant");
			(gaveText, news, flash) = (Say("Disenchant.Gave", orbs), 200, 1);
			sparks.Burst(Middle.ToVector2(), 24, Glow, 4.6f, 34f);
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.2f, Volume = 0.8f });
			SoundEngine.PlaySound(SoundID.Coins);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.3f, Volume = 0.4f });
			Recipe.FindRecipes();
		}

		public static void Draw(SpriteBatch sb) {
			AscensionPlayer mine = Mine;
			Player player = Main.LocalPlayer;
			int x = 73, y = (int)Math.Max(8f, Math.Min(Main.instance.invBottom + 10f, Main.screenHeight - Height - 6f));
			Rectangle all = new(x, y, Width, Height);
			if (AscensionArt.Over(all)) {
				player.mouseInterface = true;
			}
			AscensionArt.Slab(sb, AscensionArt.DisenchantWindow, all);
			AscensionArt.Text(sb, title, new Vector2(x + 172, y + 5), AscensionArt.Title, 0.95f, centred: true);
			AscensionArt.Circle(sb, new Vector2(x + Middle.X, y + Middle.Y), 76, Glow, Hot, turn / 16f, glow, flash / 40f);
			AscensionArt.DrawRing(sb, AscensionArt.DisenchantRing, new Point(x + 16, y + 48), 104, turn);

			Rectangle slot = new(x + 44, y + 76, 48, 48);
			AscensionArt.Picture(sb, AscensionArt.Socket, slot);
			bool over = AscensionArt.Over(slot);
			if (over) {
				player.mouseInterface = true;
				if (work <= 0 && player.itemAnimation == 0 && player.itemTime == 0 && Main.mouseLeft && Main.mouseLeftRelease) {
					Item held = Main.mouseItem;
					if (ItemSlot.ShiftInUse && !mine.Gear.IsAir) {
						Item back = mine.Gear;
						mine.Gear = new Item();
						SafeSpawn.TryGiveToLocalPlayer(player, back, "AscensionReturn");
						Taken();
					}
					else if (held.IsAir ? !mine.Gear.IsAir : !held.favorited && AscensionRules.Check(held) == Refusal.None) {
						Utils.Swap(ref mine.Gear, ref Main.mouseItem);
						Taken();
					}
				}
			}
			AscensionArt.Icon(sb, ref mine.Gear, slot, 30f, over);
			if (over && mine.Gear.IsAir) {
				Main.instance.MouseText(slotTip);
			}
			AscensionArt.Glowing(sb);
			sparks.Show(sb, new Vector2(x, y));
			AscensionArt.GlowDone(sb);

			// what comes of it
			int left = x + 152;
			Refusal refusal = Now(mine.Gear);
			long fee = refusal == Refusal.None ? Fee(mine.Gear) : 0;
			bool rich = refusal == Refusal.None && player.CanAfford(fee);
			if (refusal == Refusal.None) {
				if (fee != shownFee) {
					shownFee = fee;
					long rest = fee, one = 1000000;
					for (int k = 0; k < coins.Length; k++, one /= 100) {
						coins[k] = rest >= one ? (rest / one).ToString() : "";
						rest %= one;
					}
				}
				int worth = AscensionRules.Worth(mine.Gear);
				if (worth != givesOf) {
					gives = Say("Disenchant.Gives", givesOf = worth);
				}
				AscensionArt.Shade(sb, ModContent.ItemType<CogOrb>(), new Vector2(left + 12, y + 68), 26f, 1f);
				AscensionArt.Text(sb, gives, new Vector2(left + 32, y + 57), AscensionArt.BrassPale, AscensionArt.Fit(gives, 0.95f, 132f));
				Price(sb, new Vector2(left, y + 84), rich ? AscensionArt.Steam : AscensionArt.Error);
				string note = rich ? destroys : poor;
				AscensionArt.Text(sb, note, new Vector2(left, y + 106), AscensionArt.Error, AscensionArt.Fit(note, 0.74f, 166f));
			}
			else if (news > 0) {
				AscensionArt.Text(sb, gaveText, new Vector2(left, y + 74), AscensionArt.BrassPale, AscensionArt.Fit(gaveText, 0.95f, 172f));
			}
			else {
				if (said != refusal) {
					said = refusal;
					words = AscensionArt.Wrapped(Say(refusal == Refusal.Empty ? "Disenchant.Empty" : "Refusal." + refusal), 170f, 0.72f);
				}
				AscensionArt.Paragraph(sb, words, new Vector2(left - 2, y + 52), refusal == Refusal.Empty ? AscensionArt.Dim : AscensionArt.Error, 0.72f, 16f);
			}
			if (AscensionArt.Button(sb, new Rectangle(x + 148, y + 146, 168, 32), sure > 0 ? surely : button, work <= 0 && rich, sure > 0 ? AscensionArt.Error : null)) {
				if (!AscendedItem.IsBlank(mine.Gear) && sure <= 0) {
					sure = SureTicks;                                       // somebody has put work into this one
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.4f });
				}
				else {
					(sure, work) = (0, 1);
					SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.3f, Volume = 0.7f });
				}
			}
		}

		/// <summary>What he asks for it, each number with its coin after it (the game's coin tags shrink with the words, to nothing one could read).</summary>
		private static void Price(SpriteBatch sb, Vector2 at, Color ink) {
			const float Scale = 0.78f;
			AscensionArt.Text(sb, price, at, ink, Scale);
			at.X += AscensionArt.Wide(price, Scale) + 9f;
			for (int k = 0; k < coins.Length; k++) {
				if (coins[k].Length == 0) {
					continue;
				}
				AscensionArt.Text(sb, coins[k], at, ink, Scale);
				at.X += AscensionArt.Wide(coins[k], Scale) + 10f;
				AscensionArt.Shade(sb, coinTypes[k], at + new Vector2(0f, 9f), 16f, 1f);
				at.X += 15f;
			}
		}

		private static void Taken() {
			SoundEngine.PlaySound(SoundID.Grab);
			Main.mouseLeftRelease = false;
			news = 0;
		}
	}
}
