using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Town
{
	/// <summary>
	/// A character's investment with the Broker (0.61.0, user: "the player can give any amount of money (stacks) and after every 3
	/// in game days the player gets 10% of that value passively directly into his piggy bank, the player can also withdraw to get
	/// the money back but with a -10% penalty").
	/// <para><b>The fund is the character's</b> (saved with the player, by name): <see cref="Invested"/> copper, the world time
	/// counted towards the next dividend (<see cref="Progress"/>), and a dividend that found the piggy bank full (<see
	/// cref="Pending"/>). Everything runs on the owner's client: the money is the player's own (coins on the cursor or in the
	/// inventory go in; vanilla's own client sync carries the changed inventory and piggy bank slots, decompiled
	/// <c>Main.TrySyncingMyPlayer</c>: <c>TrySyncingItemArray(... bank.item ..., PlayerItemSlotID.Bank1_0)</c>), so nothing else
	/// needs a packet.</para>
	/// <para><b>Days</b> are the world's own clock: each tick the change in the time of day (<c>Main.time</c>, with night after
	/// day: 0 to 86 400 ticks a day) is added, wrapping at dawn; a small step back (a client's clock corrected by the server)
	/// counts as nothing, so a sync can't count a day twice. Sleeping, the Enchanted Sundial and Journey's time speed all pass
	/// days; time frozen passes none. Every <see cref="PayoutTicks"/> (3 in-game days) pays <see cref="DividendShare"/> of the
	/// fund into the piggy bank (<see cref="BrokerBank.TryAdd"/>; a full bank keeps it waiting in <see cref="Pending"/>, retried
	/// every second). The fund grows in any world the character plays in.</para>
	/// <para><b>Withdrawing</b> takes everything out at once for <see cref="WithdrawKeep"/> of it, after a second press within
	/// <see cref="ConfirmTicks"/> (the first press says what it would give); into the piggy bank, else the inventory.</para>
	/// </summary>
	public sealed class BrokerPlayer : ModPlayer
	{
		public const double DayTicks = 86400.0;                    // 54 000 of day and 32 400 of night (vanilla's Main.dayLength, nightLength)
		public const double PayoutTicks = 3.0 * DayTicks;          // "after every 3 in game days"
		public const long DividendDivisor = 10;                    // "10% of that value"
		public const double DividendShare = 1.0 / DividendDivisor;
		public const long WithdrawFeeDivisor = 10;                 // "with a -10% penalty"
		public const double WithdrawKeep = 1.0 - 1.0 / WithdrawFeeDivisor;
		public const int ConfirmTicks = 10 * 60;
		public const int RetryTicks = 60;
		public const int MaxPayoutsAtOnce = 10;                    // a jump of the clock pays at most this many dividends in one tick
		public const long MaxInvested = BrokerBank.MaxCopper;

		/// <summary>Copper invested.</summary>
		public long Invested { get; private set; }
		/// <summary>World ticks counted towards the next dividend (0 to <see cref="PayoutTicks"/>).</summary>
		public double Progress { get; private set; }
		/// <summary>Copper earned that the piggy bank had no room for yet.</summary>
		public long Pending { get; private set; }

		private double lastClock = -1.0;
		private int retry;
		private uint confirmUntil;
		private long confirmFor;

		/// <summary>The copper the next dividend pays.</summary>
		public long Dividend => Invested / DividendDivisor;
		/// <summary>The copper a withdrawal now would give back.</summary>
		public long WithdrawValue => Invested - Invested / WithdrawFeeDivisor;

		public override void Initialize() {
			Invested = 0;
			Progress = 0.0;
			Pending = 0;
			lastClock = -1.0;
		}

		public override void SaveData(TagCompound tag) {
			if (Invested > 0) {
				tag["BrokerInvested"] = Invested;
			}
			if (Progress > 0.0) {
				tag["BrokerProgress"] = Progress;
			}
			if (Pending > 0) {
				tag["BrokerPending"] = Pending;
			}
		}

		public override void LoadData(TagCompound tag) {
			Invested = Math.Clamp(tag.GetLong("BrokerInvested"), 0L, MaxInvested);
			double progress = tag.GetDouble("BrokerProgress");
			Progress = double.IsFinite(progress) ? Math.Clamp(progress, 0.0, PayoutTicks) : 0.0;
			Pending = Math.Clamp(tag.GetLong("BrokerPending"), 0L, MaxInvested);
		}

		public override void OnEnterWorld() {
			lastClock = -1.0;                                      // the time between worlds or sessions is not counted
			confirmUntil = 0;
		}

		/// <summary>The time of day as one clock, 0 at dawn to 86 400 at the next.</summary>
		private static double Clock() => Main.dayTime ? Main.time : Main.dayLength + Main.time;

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || Main.netMode == NetmodeID.Server) {
				return;
			}
			double now = Clock();
			if (lastClock >= 0.0 && Invested > 0) {
				double step = now - lastClock;
				if (step < -DayTicks / 2.0) {
					step += DayTicks;                                  // past dawn: the clock wrapped
				}
				else if (step < 0.0) {
					step = 0.0;                                         // a client's clock set back by the server
				}
				Progress += step;
				for (int k = 0; k < MaxPayoutsAtOnce && Progress >= PayoutTicks; k++) {
					Progress -= PayoutTicks;
					Pending = Math.Min(MaxInvested, Pending + Dividend);
					retry = 0;
				}
				if (Progress >= PayoutTicks) {
					Progress = PayoutTicks - 1.0;
				}
			}
			lastClock = now;
			if (Pending > 0 && --retry <= 0) {
				retry = RetryTicks;
				PayPending();
			}
		}

		/// <summary>The waiting dividend into the piggy bank, when it fits (a line in the chat says so).</summary>
		private void PayPending() {
			long amount = Pending;
			if (amount <= 0) {
				return;
			}
			if (!BrokerBank.TryAdd(Player.bank.item, amount)) {
				return;
			}
			Pending = 0;
			SoundEngine.PlaySound(SoundID.Coins);
			Main.NewText(Language.GetTextValue("Mods.Cogpunk.Town.Broker.Paid", BrokerBank.CoinText(amount)), BrokerBank.TextColour);
		}

		/// <summary>Coins worth <paramref name="copper"/> put in (the window's slot or a shift-click).</summary>
		public void Deposit(long copper) {
			if (copper <= 0 || Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Invested <= 0) {
				Progress = 0.0;                                         // a new fund starts its first three days now
			}
			Invested = Math.Min(MaxInvested, Invested + copper);
			confirmUntil = 0;
			SoundEngine.PlaySound(SoundID.Coins);
		}

		/// <summary>The withdraw button: the first press says what it gives and asks again; a second within <see
		/// cref="ConfirmTicks"/> (the fund unchanged) takes everything out for <see cref="WithdrawKeep"/>. Returns his line.</summary>
		public string WithdrawPressed() {
			string key = "Mods.Cogpunk.Town.Broker.";
			if (Invested <= 0) {
				return Language.GetTextValue(key + "WithdrawNothing");
			}
			long give = WithdrawValue;
			if (Main.GameUpdateCount > confirmUntil || confirmFor != Invested) {
				confirmUntil = (uint)(Main.GameUpdateCount + ConfirmTicks);
				confirmFor = Invested;
				return Language.GetTextValue(key + "WithdrawConfirm", BrokerBank.CoinText(Invested), BrokerBank.CoinText(give));
			}
			confirmUntil = 0;
			Invested = 0;
			Progress = 0.0;
			bool banked = BrokerBank.TryAdd(Player.bank.item, give);
			if (!banked) {
				BrokerBank.GiveToInventory(Player, give);
			}
			SoundEngine.PlaySound(SoundID.Coins);
			return Language.GetTextValue(key + (banked ? "WithdrawnBank" : "WithdrawnInventory"), BrokerBank.CoinText(give));
		}
	}

	/// <summary>Coins: their value, the piggy bank's coins laid out again, chat text of a sum.</summary>
	public static class BrokerBank
	{
		public const long Silver = 100, Gold = 10000, Platinum = 1000000;
		/// <summary>A sum the code ever holds: 40 slots of the biggest stack of platinum, and less than any int can overflow on.</summary>
		public const long MaxCopper = 40L * 9999L * Platinum;
		/// <summary>The colour of his messages in the chat (brass).</summary>
		public static readonly Color TextColour = new(223, 185, 78);

		private static readonly int[] CoinTypes = { ItemID.CopperCoin, ItemID.SilverCoin, ItemID.GoldCoin, ItemID.PlatinumCoin };
		private static readonly int[] slotsOfCoins = new int[64];
		private static readonly int[] split = new int[4];

		/// <summary>The copper a stack of coins is worth; 0 for anything else.</summary>
		public static long ValueOf(Item item) {
			if (item == null || item.IsAir || item.stack <= 0) {
				return 0;
			}
			return item.type switch {
				ItemID.CopperCoin => item.stack,
				ItemID.SilverCoin => item.stack * Silver,
				ItemID.GoldCoin => item.stack * Gold,
				ItemID.PlatinumCoin => item.stack * Platinum,
				_ => 0,
			};
		}

		public static bool IsCoin(Item item) => item != null && !item.IsAir && (item.type == ItemID.CopperCoin || item.type == ItemID.SilverCoin
			|| item.type == ItemID.GoldCoin || item.type == ItemID.PlatinumCoin);

		/// <summary>
		/// <paramref name="amount"/> copper added to the coins in <paramref name="slots"/> (the piggy bank), all of them laid out
		/// again as the fewest stacks (no stack of 100 lower coins: vanilla's own coin arithmetic), in the slots that held coins
		/// first, in order, then in empty ones. False, and nothing changed, when they don't fit.
		/// </summary>
		public static bool TryAdd(Item[] slots, long amount) {
			if (slots == null || amount <= 0) {
				return amount <= 0;
			}
			long total = amount;
			int coins = 0, empty = 0;
			for (int i = 0; i < slots.Length; i++) {
				Item item = slots[i];
				if (IsCoin(item)) {
					total += ValueOf(item);
					if (coins < slotsOfCoins.Length) {
						slotsOfCoins[coins] = i;
					}
					coins++;
				}
				else if (item == null || item.IsAir) {
					empty++;
				}
			}
			if (total > MaxCopper || coins > slotsOfCoins.Length) {
				return false;
			}
			int platinumStack = Math.Max(1, ContentSamples.ItemsByType[ItemID.PlatinumCoin].maxStack);
			Split(total);
			int need = (split[0] > 0 ? 1 : 0) + (split[1] > 0 ? 1 : 0) + (split[2] > 0 ? 1 : 0) + (split[3] + platinumStack - 1) / platinumStack;
			if (need > coins + empty) {
				return false;
			}
			for (int k = 0; k < coins; k++) {
				slots[slotsOfCoins[k]].TurnToAir();
			}
			int next = 0, scan = 0;
			for (int d = 3; d >= 0; d--) {
				int left = split[d];
				int max = d == 3 ? platinumStack : 99;
				while (left > 0) {
					int at = -1;
					if (next < coins) {
						at = slotsOfCoins[next++];
					}
					else {
						for (; scan < slots.Length; scan++) {
							if (slots[scan] == null || slots[scan].IsAir) {
								at = scan++;
								break;
							}
						}
					}
					if (at < 0) {
						return false;                              // can't happen: counted above
					}
					int stack = Math.Min(left, max);
					slots[at] = new Item(CoinTypes[d], stack);
					left -= stack;
				}
			}
			return true;
		}

		/// <summary>Coins worth <paramref name="copper"/> into the player's inventory (vanilla's pickup rules: the coin slots first;
		/// what doesn't fit drops at their feet, synced).</summary>
		public static void GiveToInventory(Player player, long copper) {
			Split(Math.Min(copper, MaxCopper));
			for (int d = 3; d >= 0; d--) {
				int left = split[d];
				int max = d == 3 ? Math.Max(1, ContentSamples.ItemsByType[ItemID.PlatinumCoin].maxStack) : 99;
				for (int guard = 0; left > 0 && guard < 64; guard++) {
					int stack = Math.Min(left, max);
					SafeSpawn.TryGiveToLocalPlayer(player, new Item(CoinTypes[d], stack), "BrokerWithdraw");
					left -= stack;
				}
			}
		}

		/// <summary>Copper, silver, gold and platinum counts of <paramref name="copper"/> into <see cref="split"/>.</summary>
		private static void Split(long copper) {
			long platinum = copper / Platinum;
			split[3] = (int)Math.Min(platinum, int.MaxValue);
			copper -= platinum * Platinum;
			split[2] = (int)(copper / Gold);
			copper -= split[2] * Gold;
			split[1] = (int)(copper / Silver);
			split[0] = (int)(copper - split[1] * Silver);
		}

		/// <summary>A sum as chat text: each coin's icon with its count (vanilla's item tags, which the dialogue box, the chat and
		/// the window all draw), or the copper coin's icon with 0.</summary>
		public static string CoinText(long copper) {
			if (copper <= 0) {
				return "[i:" + ItemID.CopperCoin + "]0";
			}
			Split(Math.Min(copper, MaxCopper));
			string text = "";
			for (int d = 3; d >= 0; d--) {
				if (split[d] > 0) {
					text += "[i/s" + split[d] + ":" + CoinTypes[d] + "]";
				}
			}
			return text;
		}
	}
}
