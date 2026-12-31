using System;
using System.Collections.Generic;
using Cogpunk.Content.Ascension.Items;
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
	/// <summary>The window's tabs, from top to bottom.</summary>
	public enum AscensionTab : byte { Improve, Extract, Imbue, Corrupt, Ascend, Cleanse }

	/// <summary>
	/// The Ascension Table's window (user, 2026-12-31: "ensure cool ascention table menu and tabs"): the item lies in the middle of a basin, the orb the open tab works with in a socket on its rim, a cog ring turns round both and the
	/// tab's own light wells up between them. A rune is lit for each improved stat, a small socket for each ascension. On the slate: what the tab does, the item's stats and how they stand, what it costs.
	/// <para>A press of the button sets the table to work for <see cref="WorkTicks"/>: the ring spins up, the orbs go into the item. <b>Only then is anything paid and done, all at once in one tick</b>, after asking the rules again: a
	/// window that closes on the way costs nothing and changes nothing. What can't be taken back asks once more first.</para>
	/// <para>What the rules, the bag and the languages say is asked again only when something about it has changed (<see cref="Look"/>), not each frame.</para>
	/// </summary>
	internal static class AscensionUI
	{
		public const int Width = 520, Height = 336, WorkTicks = 42;
		private const int FlashTicks = 44, SureTicks = 240, NewsTicks = 200, RowTall = 17, LineTall = 17;
		private const float Small = 0.76f;
		private static readonly Point Middle = new(172, 158);                                    // the basin's, from the window's corner

		private static readonly Color[] Colors = { new(255, 176, 52), new(168, 92, 236), new(64, 208, 196), new(112, 224, 30), new(104, 166, 255), new(255, 164, 204) };
		private static readonly Color[] Hots = { new(255, 246, 206), new(238, 210, 255), new(214, 255, 246), new(236, 255, 120), new(255, 255, 255), new(255, 255, 255) };
		private static readonly Color[] Words = { new(255, 200, 84), new(206, 150, 255), new(116, 232, 218), new(150, 236, 52), new(150, 208, 255), new(255, 190, 218) };

		private readonly record struct Row(string Text, Color Color, StatKind Kind, byte State);           // 0 a plain stat, 1 an improved one, 2 the corruption, 3 what is its own for good

		private static readonly List<Row> rows = new(16);
		private static readonly Sparks sparks = new();
		private static AscensionTab tab;
		private static int work, flash, sure, news;
		private static float turn, speed, glow;
		private static StatKind? chosen;                              // the stat to extract
		private static int helper;                                    // 0 none, 1 an Enchanted Cog Orb beside the price, 2 an Exalted one
		private static StatKind newsKind;
		private static string newsText = "";
		private static string[] about = Array.Empty<string>(), hint = Array.Empty<string>();
		private static Refusal refusal;
		private static int cost;
		// the words, looked up as the window opens or as what they speak of changes: nothing is put together each frame (D1)
		private static readonly string[] names = { "", "", "", "", "", "" };
		private static string title = "", act = "", surely = "", slotTip = "", orbTip = "", help = "", more = "", price = "", fuelTip = "";
		private static readonly string[] helperTips = { "", "", "" };
		private static readonly int[] helperOf = { -1, -1, -1 };
		private static int moreOf, priceOf, tipOf;
		// what all of that was worked out for
		private static Item seen, full;
		private static int seenPrefix, seenVersion, seenOrb;
		private static bool stale = true;

		private static AscensionPlayer Mine => Main.LocalPlayer.GetModPlayer<AscensionPlayer>();
		private static string Say(string key, params object[] with) => Language.GetTextValue("Mods.Cogpunk.Ascension." + key, with);

		public static void Unload() {
			seen = full = null;
			rows.Clear();
			sparks.Clear();
		}

		public static void OnOpen() {
			work = flash = sure = news = 0;
			stale = true;
			chosen = null;
			helper = 0;
			Array.Fill(helperOf, -1);
			sparks.Clear();
			(title, surely, slotTip, orbTip, help) = (Say("Title"), Say("Sure"), Say("SlotTip"), Say("OrbTip"), Say("Help"));
			for (int k = 0; k < names.Length; k++) {
				names[k] = Say("Tab." + (AscensionTab)k);
			}
		}

		public static void OnClose() {
			work = 0;                                                   // nothing has been paid yet
			seen = null;
		}

		private static Vector2 Corner => new(73f, Math.Max(8f, Math.Min(Main.instance.invBottom + 10f, Main.screenHeight - Height - 6f)));

		// ---- once a tick ------------------------------------------------------------------------------------------------------------------------------------------

		public static void Tick() {
			AscensionPlayer mine = Mine;
			Look(mine);
			flash = flash > 0 && ++flash > FlashTicks ? 0 : flash;
			sure = Math.Max(0, sure - 1);
			news = Math.Max(0, news - 1);
			float want = work > 0 ? 0.16f : flash > 0 ? 0.10f : mine.Gear.IsAir ? 0.010f : 0.022f;        // teeth a tick
			speed += (want - speed) * 0.08f;
			turn = (turn + speed) % 2400f;
			glow += ((work > 0 ? Math.Min(1f, work / 26f) : mine.Gear.IsAir ? 0f : 0.16f) - glow) * 0.12f;
			sparks.Tick();
			if (work <= 0) {
				return;
			}
			if (refusal != Refusal.None || !Paid(mine, take: false) || !Helped(mine, take: false)) {
				work = 0;                                                 // something about it has changed meanwhile
				return;
			}
			if (work % 3 == 0) {
				float a = Main.rand.NextFloat(MathHelper.TwoPi);
				sparks.Draw(Middle.ToVector2() + (tab == AscensionTab.Extract ? Vector2.Zero : new Vector2(0f, 96f)) + a.ToRotationVector2() * 14f, Middle.ToVector2() + (tab == AscensionTab.Extract ? new Vector2(0f, 96f) : Vector2.Zero), Colors[(int)tab], 26f);
			}
			if (++work > WorkTicks) {
				work = 0;
				Do(mine);
			}
		}

		// ---- what there is to say ---------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Works out anew what is on the slate if the item, the orb or the tab is another than before.</summary>
		private static void Look(AscensionPlayer mine) {
			Item gear = mine.Gear;
			if (!stale && ReferenceEquals(gear, seen) && gear.prefix == seenPrefix && gear.NetStateVersion == seenVersion && mine.Orb.type == seenOrb) {
				return;
			}
			if (!ReferenceEquals(gear, seen)) {
				sure = 0;
			}
			(seen, seenPrefix, seenVersion, seenOrb, stale) = (gear, gear.prefix, gear.NetStateVersion, mine.Orb.type, false);
			about = AscensionArt.Wrapped(tab == AscensionTab.Improve ? Say("About.Improve", Least(helper), AscensionRules.MostRoll) : Say("About." + tab), 206f, Small);
			act = Say("Do." + tab);
			moreOf = priceOf = tipOf = -1;
			refusal = tab switch {
				AscensionTab.Improve => AscensionRules.CanImprove(gear),
				AscensionTab.Extract => AscensionRules.CanExtract(gear),
				AscensionTab.Imbue => AscensionRules.CanImbue(gear, mine.Orb),
				AscensionTab.Corrupt => AscensionRules.CanCorrupt(gear),
				AscensionTab.Ascend => AscensionRules.CanAscend(gear),
				_ => AscensionRules.CanCleanse(gear),
			};
			cost = refusal == Refusal.None && tab is AscensionTab.Improve or AscensionTab.Imbue ? AscensionRules.ImproveCost(gear) : 1;
			rows.Clear();
			if (AscendedItem.TryGet(gear, out AscendedItem data)) {
				foreach (StatLine line in TierStats.Of(gear.prefix)) {
					if (!TierStats.TryGet(data.Improved, line.Kind, out _)) {
						rows.Add(new Row(TierStats.Text(line.Kind, line.Value), TierStats.IsGood(line.Kind, line.Value) ? new Color(150, 200, 150) : new Color(206, 140, 134), line.Kind, 0));
					}
				}
				foreach (StatLine line in data.Improved) {
					rows.Add(new Row(TierStats.Text(line.Kind, line.Value), AscendedItem.ImprovedColor, line.Kind, 1));            // by how much is in the item's own tooltip
				}
				if (data.Corrupted) {
					rows.Add(new Row(Say("CorruptedLine", TierStats.Text(data.Corruption.Kind, data.Corruption.Value)), AscendedItem.CorruptedColor, data.Corruption.Kind, 2));
				}
				foreach (StatLine line in data.Permanent) {
					rows.Add(new Row(TierStats.Text(line.Kind, line.Value), AscendedItem.AscendedColor, line.Kind, 3));
				}
				if (chosen is StatKind kind && !TierStats.TryGet(data.Improved, kind, out _)) {
					chosen = null;
				}
				chosen ??= data.Improved.Length > 0 ? data.Improved[0].Kind : null;
			}
			hint = AscensionArt.Wrapped(refusal == Refusal.None ? Say("Ready." + tab, AscensionRules.Plain(gear)) : gear.ModItem is FilledHollowOrb ? Say("TakeOrb") : Say("Refusal." + refusal), 206f, Small);
		}

		private static int Fuel => tab switch {
			AscensionTab.Improve or AscensionTab.Imbue => ModContent.ItemType<CogOrb>(),
			AscensionTab.Extract => ModContent.ItemType<HollowOrb>(),
			AscensionTab.Corrupt => ModContent.ItemType<FelOrb>(),
			AscensionTab.Ascend => ModContent.ItemType<DivinationOrb>(),
			_ => ModContent.ItemType<CleansingOrb>(),
		};

		// ---- what helps an improvement along (0.102.0) --------------------------------------------------------------------------------------------------------------

		private static int HelperType(int which) => which switch { 1 => ModContent.ItemType<EnchantedCogOrb>(), 2 => ModContent.ItemType<ExaltedCogOrb>(), _ => ItemID.None };

		private static int Least(int which) => which switch { 1 => AscensionRules.EnchantedLeast, 2 => AscensionRules.ExaltedLeast, _ => AscensionRules.LeastRoll };

		/// <summary>The better orb that lies beside the price is there (and is used up): nothing to ask when none does, or on another tab.</summary>
		private static bool Helped(AscensionPlayer mine, bool take) => tab != AscensionTab.Improve || helper == 0 || (take ? mine.Take(HelperType(helper), 1) : mine.Count(HelperType(helper)) >= 1);

		private static bool Paid(AscensionPlayer mine, bool take) => take ? mine.Take(Fuel, cost) : mine.Count(Fuel) >= cost;

		// ---- what is done -----------------------------------------------------------------------------------------------------------------------------------------

		/// <summary>The button: at once, but for what destroys or strips an item, which asks again.</summary>
		private static void Press(AscensionPlayer mine) {
			bool grave = tab == AscensionTab.Extract || tab == AscensionTab.Cleanse && !AscendedItem.IsBlank(mine.Gear);
			if (grave && sure <= 0) {
				sure = SureTicks;
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.4f });
				return;
			}
			sure = 0;
			work = 1;
			SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.5f, Volume = 0.7f });
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = tab == AscensionTab.Corrupt ? -0.8f : -0.2f, Volume = 0.35f });
		}

		/// <summary>The rules are asked once more, the price is taken and the thing done, in this very tick.</summary>
		private static void Do(AscensionPlayer mine) {
			Item gear = mine.Gear;
			bool done = false;
			string said = "";
			if (!Paid(mine, take: false) || !Helped(mine, take: false)) {
				return;
			}
			switch (tab) {
				case AscensionTab.Improve:
					if (AscensionRules.Improve(gear, Main.rand, out StatLine better, Least(helper))) {
						(done, said, newsKind) = (true, TierStats.Text(better.Kind, better.Value), better.Kind);
					}
					break;
				case AscensionTab.Extract:
					if (chosen is StatKind kind && AscensionRules.Extract(gear, kind, out Item orb)) {
						mine.Gear = orb;                                        // the item is gone; the orb lies where it lay
						(done, said, chosen) = (true, Say("Done.Extract"), null);
					}
					break;
				case AscensionTab.Imbue:
					if (AscensionRules.Imbue(gear, mine.Orb, out StatLine brought)) {
						mine.Orb = new Item();
						(done, said, newsKind) = (true, TierStats.Text(brought.Kind, brought.Value), brought.Kind);
					}
					break;
				case AscensionTab.Corrupt:
					if (AscensionRules.Corrupt(gear, Main.rand, out StatLine added)) {
						(done, said, newsKind) = (true, TierStats.Text(added.Kind, added.Value), added.Kind);
					}
					break;
				case AscensionTab.Ascend:
					(done, said) = (AscensionRules.Ascend(gear), Say("Done.Ascend"));
					break;
				default:
					(done, said) = (AscensionRules.Cleanse(gear), Say("Done.Cleanse"));
					break;
			}
			if (!done) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f });
				return;
			}
			Paid(mine, take: true);
			Helped(mine, take: true);
			if (helper > 0 && mine.Count(HelperType(helper)) < 1) {
				helper = 0;                                                                      // that was the last one
			}
			(flash, news, newsText, stale) = (1, NewsTicks, said, true);
			sparks.Burst(Middle.ToVector2(), 34, Colors[(int)tab], 5.2f, 40f);
			sparks.Burst(Middle.ToVector2(), 12, Hots[(int)tab], 7.5f, 28f, tab == AscensionTab.Ascend ? 2.5f : 0f);
			Heard(tab);
			Recipe.FindRecipes();
		}

		private static void Heard(AscensionTab what) {
			switch (what) {
				case AscensionTab.Improve:
				case AscensionTab.Imbue:
					SoundEngine.PlaySound(SoundID.Item37);
					SoundEngine.PlaySound(SoundID.Item4 with { Pitch = 0.3f, Volume = 0.45f });
					break;
				case AscensionTab.Extract:
					SoundEngine.PlaySound(SoundID.Item107 with { Volume = 0.8f });
					SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.2f, Volume = 0.5f });
					break;
				case AscensionTab.Corrupt:
					SoundEngine.PlaySound(SoundID.Item103 with { Pitch = -0.2f, Volume = 0.8f });
					SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.4f, Volume = 0.6f });
					break;
				case AscensionTab.Ascend:
					SoundEngine.PlaySound(SoundID.Item119 with { Volume = 0.8f });
					SoundEngine.PlaySound(SoundID.Item4);
					break;
				default:
					SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.4f });
					SoundEngine.PlaySound(SoundID.Item85 with { Pitch = 0.2f, Volume = 0.7f });
					break;
			}
		}

		private static void Turn(AscensionTab to, AscensionPlayer mine) {
			if (to == tab) {
				return;
			}
			tab = to;
			sure = news = 0;
			stale = true;
			bool full = mine.Gear.ModItem is FilledHollowOrb;
			if (to == AscensionTab.Imbue && full && mine.Orb.IsAir) {
				(mine.Orb, mine.Gear) = (mine.Gear, new Item());                 // straight from the one tab to the next
			}
			else if (to != AscensionTab.Imbue && !mine.Orb.IsAir) {
				Item back = mine.Orb;
				mine.Orb = new Item();
				Core.Safety.SafeSpawn.TryGiveToLocalPlayer(Main.LocalPlayer, back, "AscensionReturn");
			}
			SoundEngine.PlaySound(SoundID.MenuTick);
		}

		// ---- drawn, and clicked on, in UI scale -------------------------------------------------------------------------------------------------------------------

		public static void Draw(SpriteBatch sb) {
			AscensionPlayer mine = Mine;
			Look(mine);
			Vector2 o = Corner;
			int x = (int)o.X, y = (int)o.Y, t = (int)tab;
			Rectangle all = new(x, y, Width, Height);
			if (AscensionArt.Over(all)) {
				Main.LocalPlayer.mouseInterface = true;
			}
			AscensionArt.Slab(sb, AscensionArt.Window, all);
			AscensionArt.Text(sb, title, new Vector2(x + 260, y + 5), AscensionArt.Title, 0.95f, centred: true);

			Vector2 middle = new(x + Middle.X, y + Middle.Y);
			AscensionArt.Circle(sb, middle, 160, Colors[t], Hots[t], turn / 24f, glow, flash > 0 ? flash / (float)FlashTicks : 0f);
			Lights(sb, mine, middle, t);
			AscensionArt.DrawRing(sb, AscensionArt.Ring, new Point(x + 68, y + 54), 208, turn);
			Slots(sb, mine, x, y);
			AscensionArt.Glowing(sb);
			sparks.Show(sb, o);
			AscensionArt.GlowDone(sb);
			Tabs(sb, mine, x, y);
			Slate(sb, mine, x, y, t);

			bool ready = work <= 0 && refusal == Refusal.None && Paid(mine, take: false) && Helped(mine, take: false) && (tab != AscensionTab.Extract || chosen != null);
			if (AscensionArt.Button(sb, new Rectangle(x + 88, y + 292, 168, 32), sure > 0 ? surely : act, ready, sure > 0 ? AscensionArt.Error : null)) {
				Press(mine);
			}
			Help(sb, new Rectangle(x + Width - 54, y + 8, 26, 26));
		}

		/// <summary>The runes and the small sockets, lit for what the item has.</summary>
		private static void Lights(SpriteBatch sb, AscensionPlayer mine, Vector2 middle, int t) {
			AscendedItem.TryGet(mine.Gear, out AscendedItem data);
			int runes = data?.Improved.Length ?? 0, sockets = data?.Ascensions ?? 0;
			float breath = 0.82f + 0.18f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.4f);
			AscensionArt.Glowing(sb);
			for (int k = 0; k < 8; k++) {
				float a = -MathHelper.PiOver2 + (k + 0.5f) * MathHelper.TwoPi / 8f;
				Vector2 at = middle + a.ToRotationVector2() * 68f;
				float strong = k < runes ? breath : 0.10f + 0.5f * glow * (0.5f + 0.5f * MathF.Sin(Main.GlobalTimeWrappedHourly * 9f + k * 0.8f));
				AscensionArt.Picture(sb, AscensionArt.Runes, new Rectangle((int)at.X / 2 * 2 - 10, (int)at.Y / 2 * 2 - 10, 22, 22), new Rectangle(0, k * 24, 22, 22), AscensionArt.Lit(k < runes ? AscendedItem.ImprovedColor : Colors[t], strong));
			}
			for (int k = 0; k < sockets && k < AscendedItem.MostAscensions; k++) {
				float a = -MathHelper.PiOver2 + (k + 0.5f) * MathHelper.TwoPi / 10f;
				Vector2 at = middle + a.ToRotationVector2() * 54f;
				AscensionArt.Picture(sb, AscensionArt.Pip, new Rectangle((int)at.X / 2 * 2 - 6, (int)at.Y / 2 * 2 - 6, 14, 14), null, AscensionArt.Lit(AscendedItem.AscendedColor, breath));
			}
			AscensionArt.GlowDone(sb);
		}

		private static bool MayTouch(Player player) => work <= 0 && player.itemAnimation == 0 && player.itemTime == 0;

		private static void Slots(SpriteBatch sb, AscensionPlayer mine, int x, int y) {
			Player player = Main.LocalPlayer;
			Rectangle gear = new(x + 140, y + 126, 64, 64), socket = new(x + 148, y + 230, 48, 48);
			AscensionArt.Picture(sb, AscensionArt.Slot, gear);
			AscensionArt.Picture(sb, AscensionArt.Socket, socket);
			bool over = AscensionArt.Over(gear);
			Rectangle shown = gear;
			if (work > 0 && !AscensionArt.Calm) {
				shown.Offset(Main.rand.Next(-1, 2), Main.rand.Next(-1, 2));                     // it trembles
			}
			if (over) {
				player.mouseInterface = true;
				if (MayTouch(player) && Main.mouseLeft && Main.mouseLeftRelease) {
					Item held = Main.mouseItem;
					bool fits = held.IsAir ? !mine.Gear.IsAir : !held.favorited && AscensionRules.Check(held) == Refusal.None;
					if (ItemSlot.ShiftInUse && !mine.Gear.IsAir) {
						Give(ref mine.Gear);
					}
					else if (fits) {
						Utils.Swap(ref mine.Gear, ref Main.mouseItem);
						Taken();
					}
				}
			}
			AscensionArt.Icon(sb, ref mine.Gear, shown, 40f, over);
			if (over && mine.Gear.IsAir) {
				Main.instance.MouseText(slotTip);
			}

			// the orb it works with; on the Imbue tab the Hollow Orb itself, which is put there
			over = AscensionArt.Over(socket);
			if (over) {
				player.mouseInterface = true;
			}
			if (tab == AscensionTab.Imbue) {
				if (over && MayTouch(player) && Main.mouseLeft && Main.mouseLeftRelease) {
					Item held = Main.mouseItem;
					if (ItemSlot.ShiftInUse && !mine.Orb.IsAir) {
						Give(ref mine.Orb);
					}
					else if (held.IsAir ? !mine.Orb.IsAir : held.ModItem is FilledHollowOrb && !held.favorited) {
						Utils.Swap(ref mine.Orb, ref Main.mouseItem);
						Taken();
					}
				}
				if (mine.Orb.IsAir) {
					AscensionArt.Shade(sb, ModContent.ItemType<HollowOrb>(), socket.Center.ToVector2(), 28f, 0.22f);
					if (over) {
						Main.instance.MouseText(orbTip);
					}
				}
				else {
					AscensionArt.Icon(sb, ref mine.Orb, socket, 28f, over);
				}
				return;
			}
			int fuel = Fuel, have = mine.Count(fuel);
			AscensionArt.Shade(sb, fuel, socket.Center.ToVector2(), 28f, have >= cost ? 1f : 0.30f);
			if (over) {
				if (tipOf != have) {
					fuelTip = Say("FuelTip", Lang.GetItemNameValue(fuel), tipOf = have);
				}
				Main.instance.MouseText(fuelTip);
			}
			if (tab == AscensionTab.Improve) {
				Helpers(sb, mine, x, y);
			}
		}

		/// <summary>The two small beds on the ring's rim, left the Enchanted Cog Orb's, right the Exalted one's: a click lays one beside the price or takes it back; never both.</summary>
		private static void Helpers(SpriteBatch sb, AscensionPlayer mine, int x, int y) {
			for (int which = 1; which <= 2; which++) {
				Rectangle at = new(x + (which == 1 ? 88 : 216), y + 218, 40, 40);
				int type = HelperType(which), have = mine.Count(type);
				bool on = helper == which, over = AscensionArt.Over(at);
				if (on && have < 1 && work <= 0) {
					helper = 0;                                                                  // gone from the bag meanwhile
					stale = true;
					on = false;
				}
				AscensionArt.Picture(sb, AscensionArt.Helper, at, new Rectangle(0, on ? 42 : 0, 40, 40), over && have > 0 || on ? Color.White : new Color(214, 214, 220));
				AscensionArt.Shade(sb, type, at.Center.ToVector2(), 26f, have > 0 ? 1f : 0.24f);
				if (!over) {
					continue;
				}
				Main.LocalPlayer.mouseInterface = true;
				if (helperOf[which] != have) {
					helperTips[which] = Say("HelperTip", Lang.GetItemNameValue(type), helperOf[which] = have, Least(which), AscensionRules.MostRoll);
				}
				Main.instance.MouseText(helperTips[which]);
				if (have > 0 && work <= 0 && AscensionArt.Click()) {
					helper = on ? 0 : which;
					stale = true;
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = on ? -0.2f : 0.2f });
				}
			}
		}

		private static void Give(ref Item slot) {
			Item back = slot;
			slot = new Item();
			Core.Safety.SafeSpawn.TryGiveToLocalPlayer(Main.LocalPlayer, back, "AscensionReturn");
			Taken();
		}

		private static void Taken() {
			SoundEngine.PlaySound(SoundID.Grab);
			Main.mouseLeftRelease = false;
			stale = true;
			news = 0;
		}

		private static void Tabs(SpriteBatch sb, AscensionPlayer mine, int x, int y) {
			for (int k = 0; k < Colors.Length; k++) {
				bool open = k == (int)tab;
				Rectangle at = new(x + 14, y + 38 + k * 48, open ? 52 : 44, 44);
				bool over = AscensionArt.Over(at);
				AscensionArt.Picture(sb, AscensionArt.Tab, new Rectangle(at.X, at.Y, 52, 44), new Rectangle(0, open ? 46 : 0, 52, 44), open || over ? Color.White : new Color(205, 205, 212));
				Vector2 icon = new(at.X + (open ? 26 : 22), at.Y + 22 - (over && !open ? 2 : 0));
				float strong = open || over ? 1f : 0.72f;
				if (k == (int)AscensionTab.Imbue) {
					full ??= FilledHollowOrb.With(new StatLine(StatKind.Damage, 1f));                       // one with a light in it
					Main.instance.LoadItem(full.type);
					ItemSlot.DrawItemIcon(full, ItemSlot.Context.PrefixItem, sb, icon, 1f, 26f, Color.White * strong);
				}
				else {
					AscensionArt.Shade(sb, IconOf((AscensionTab)k), icon, 26f, strong);
				}
				if (open) {
					AscensionArt.Glowing(sb);
					AscensionArt.Picture(sb, AscensionArt.TabLight, new Rectangle(at.X, at.Y, 52, 44), null, AscensionArt.Lit(Colors[k], 0.75f + 0.25f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)));
					AscensionArt.GlowDone(sb);
				}
				if (!over) {
					continue;
				}
				Main.LocalPlayer.mouseInterface = true;
				Main.instance.MouseText(names[k]);
				if (work <= 0 && AscensionArt.Click()) {
					Turn((AscensionTab)k, mine);
				}
			}
		}

		private static int IconOf(AscensionTab what) => what switch {
			AscensionTab.Improve => ModContent.ItemType<CogOrb>(),
			AscensionTab.Extract => ModContent.ItemType<HollowOrb>(),
			AscensionTab.Corrupt => ModContent.ItemType<FelOrb>(),
			AscensionTab.Ascend => ModContent.ItemType<DivinationOrb>(),
			_ => ModContent.ItemType<CleansingOrb>(),
		};

		/// <summary>The words: the tab, what it does, the item's stats, how it stands with it, and what it costs.</summary>
		private static void Slate(SpriteBatch sb, AscensionPlayer mine, int x, int y, int t) {
			int left = x + 296;
			AscensionArt.Text(sb, names[t], new Vector2(x + 397, y + 44), Words[t], 1f, centred: true);
			AscensionArt.Paragraph(sb, about, new Vector2(left, y + 78), AscensionArt.Dim, Small, LineTall);
			int top = y + 86 + about.Length * LineTall, foot = y + 296 - hint.Length * LineTall, shown = 0, room = (foot - 2 - top) / RowTall;
			for (int k = 0; k < rows.Count; k++) {
				if (shown == room - 1 && rows.Count - k > 1) {
					if (moreOf != rows.Count - k) {
						more = Say("More", moreOf = rows.Count - k);
					}
					AscensionArt.Text(sb, more, new Vector2(left + 13, top + shown * RowTall), AscensionArt.Dim, 0.74f);       // the item's own tooltip has them all
					break;
				}
				Stat(sb, rows[k], new Rectangle(left - 4, top + shown++ * RowTall, 210, RowTall));
			}
			// how it stands
			if (news > 0) {
				float pop = Math.Min(1f, (NewsTicks - news) / 10f);
				AscensionArt.Text(sb, newsText, new Vector2(x + 397, y + 274), Color.Lerp(Color.White, Words[t], pop), AscensionArt.Fit(newsText, 0.95f, 200f), centred: true);
			}
			else {
				AscensionArt.Paragraph(sb, hint, new Vector2(left, foot), refusal == Refusal.None || mine.Gear.ModItem is FilledHollowOrb ? Words[t] : refusal == Refusal.Empty ? AscensionArt.Dim : AscensionArt.Error, Small, LineTall);
			}
			if (refusal != Refusal.None) {
				return;                                                                          // nothing to pay for
			}
			int fuel = Fuel, have = mine.Count(fuel);
			AscensionArt.Shade(sb, fuel, new Vector2(left + 8, y + 306), 18f, 1f);
			if (priceOf != have) {
				price = Say("Cost", cost, priceOf = have);
			}
			float wide = tab == AscensionTab.Improve && helper > 0 ? 146f : 184f, size = AscensionArt.Fit(price, 0.8f, wide);
			AscensionArt.Text(sb, price, new Vector2(left + 22, y + 297), have >= cost ? AscensionArt.Steam : AscensionArt.Error, size);
			if (wide < 184f) {                                                                       // and the better orb beside them
				float end = left + 26 + AscensionArt.Wide(price, size);
				AscensionArt.Text(sb, "+", new Vector2(end, y + 297), AscensionArt.Steam, 0.8f);
				AscensionArt.Shade(sb, HelperType(helper), new Vector2(end + 18, y + 306), 18f, 1f);
			}
		}

		/// <summary>One stat: a bead for how it stands; on the Extract tab the improved ones are there to choose from.</summary>
		private static void Stat(SpriteBatch sb, in Row row, Rectangle at) {
			bool may = tab == AscensionTab.Extract && row.State == 1 && work <= 0, over = may && AscensionArt.Over(at), mark = may && chosen == row.Kind;
			Texture2D dot = Terraria.GameContent.TextureAssets.MagicPixel.Value;
			Rectangle one = new(0, 0, 1, 1);
			if (over || mark) {
				sb.Draw(dot, at, one, Colors[(int)AscensionTab.Extract] * (mark ? 0.34f : 0.16f));
			}
			if (over) {
				Main.LocalPlayer.mouseInterface = true;
				if (AscensionArt.Click()) {
					chosen = row.Kind;
					sure = 0;
					SoundEngine.PlaySound(SoundID.MenuTick);
				}
			}
			bool fresh = news > NewsTicks - 90 && row.Kind == newsKind && (row.State == 1 && tab is AscensionTab.Improve or AscensionTab.Imbue || row.State == 2 && tab == AscensionTab.Corrupt);
			Color color = fresh ? Color.Lerp(row.Color, Color.White, 0.5f + 0.5f * MathF.Sin(news * 0.35f)) : row.Color;
			Rectangle bead = new(at.X + 5, at.Y + 5, 6, 6);
			sb.Draw(dot, bead, one, color * (row.State == 0 ? 0.55f : 1f));
			if (row.State == 0) {
				bead.Inflate(-2, -2);
				sb.Draw(dot, bead, one, new Color(14, 12, 24));                                 // hollow: not improved yet
			}
			AscensionArt.Text(sb, row.Text, new Vector2(at.X + 17, at.Y - 1), color, AscensionArt.Fit(row.Text, 0.78f, at.Width - 20));
		}

		private static void Help(SpriteBatch sb, Rectangle at) {
			bool over = AscensionArt.Over(at);
			AscensionArt.Picture(sb, AscensionArt.HelpSheet, at, new Rectangle(0, over ? 28 : 0, 26, 26));
			if (over) {
				Main.LocalPlayer.mouseInterface = true;
				Main.instance.MouseText(help);
			}
		}
	}
}
