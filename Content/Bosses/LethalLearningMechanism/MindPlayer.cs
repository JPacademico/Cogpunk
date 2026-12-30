using System;
using Cogpunk.Content.Combinator.Combination;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.Utilities;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// What the Lethal Learning Mechanism does to a hand (0.87.0, user: "switches the player hand equiped item/weapon to another random item from his inventory and puts the previouly hand equiped
	/// item/weapon on another random slot of the player inventory (security measures for no item vanishing and artifact itens related bugs)").
	/// <para><b>Nothing can vanish</b>, because nothing is made, copied or thrown away: three slots of the bag change places (<see cref="Exchange"/>), the very same items in another order, in one go. Only
	/// the hotbar and the bag take part (<see cref="Slots"/>): no coins, no ammo, no armor, no accessory, never the item on the cursor. A favourite stays one: the mark is the item's own.</para>
	/// <para><b>When</b> (<see cref="Idle"/>): only between two uses, when neither vanilla nor a mod has anything in the hand it means to come back to: no swing, no channelled weapon, no stand-in the
	/// Combinator has lent for a right click (<see cref="CombinedAltPlayer"/>). The hands are kept still until such a moment comes; if none does, nothing happens.</para>
	/// <para><b>Others</b> are told by vanilla, slot by slot, whenever an item's type, stack, prefix or version differs from what it last sent there (decompiled <c>Main.TrySyncingMyPlayer</c>); two items
	/// alike in all four would keep the old one's data on the server (an artifact's number, a combined weapon's parts), so each gets a version of its own (<see cref="Mark"/>). The audit that lets no
	/// artifact exist twice (<c>ArtifactSystem</c>) looks at a whole bag at a time and sees the same bag.</para>
	/// </summary>
	public static class HandShuffle
	{
		/// <summary>The hotbar and the bag.</summary>
		public const int Slots = 50, Hotbar = 10;

		/// <summary>Is <paramref name="player"/>'s hand free to be shuffled this moment?</summary>
		public static bool Idle(Player player) => !player.dead && !player.ghost && player.selectedItem >= 0 && player.selectedItem < Hotbar
			&& !player.ItemAnimationActive && player.itemTime <= 0 && player.reuseDelay <= 0 && !player.channel && !player.HasLockedInventory()
			&& !player.GetModPlayer<CombinedAltPlayer>().Swapped;

		/// <summary>
		/// Another item into the hand, what was in it somewhere else. Of the other items one of another kind if there is any. False, and nothing touched, when the bag holds nothing else.
		/// </summary>
		public static bool TryShuffle(Item[] bag, int hand, UnifiedRandom dice, out int from, out int to) {
			from = to = -1;
			if (bag == null || bag.Length < Slots || hand < 0 || hand >= Slots) {
				return false;
			}
			int held = bag[hand]?.type ?? 0, any = -1, seen = 0, others = 0;
			for (int k = 0; k < Slots; k++) {
				Item item = bag[k];
				if (k == hand || item == null || item.IsAir) {
					continue;
				}
				if (dice.NextBool(++seen)) {
					any = k;
				}
				if (item.type != held && dice.NextBool(++others)) {
					from = k;
				}
			}
			if (from < 0) {
				from = any;
			}
			if (from < 0) {
				return false;
			}
			to = dice.Next(Slots - 1);
			if (to >= hand) {
				to++;                                                       // anywhere but the hand
			}
			Exchange(bag, hand, from, to);
			return true;
		}

		/// <summary>The hand takes what is at <paramref name="from"/>; what it held goes to <paramref name="to"/>; what was there fills the hole. The same three items, before and after.</summary>
		public static void Exchange(Item[] bag, int hand, int from, int to) {
			Item held = bag[hand] ??= new Item(), wanted = bag[from] ??= new Item(), there = bag[to] ??= new Item();
			int heldWas = held.NetStateVersion, wantedWas = wanted.NetStateVersion, thereWas = there.NetStateVersion;
			bag[hand] = wanted;
			bag[to] = held;
			if (to != from) {
				bag[from] = there;
				Mark(there, wantedWas);
			}
			Mark(wanted, heldWas);
			Mark(held, to == from ? wantedWas : thereWas);
		}

		/// <summary>So that vanilla sends the slot: never the version it last sent from there.</summary>
		private static void Mark(Item item, int last) {
			if (item.NetStateVersion == last) {
				item.NetStateChanged();
			}
		}
	}

	/// <summary>
	/// What the Lethal Learning Mechanism does to a player, on their own client (<see cref="HandShuffle"/>, and the moment's grace after a change of places). Each once a cast, whenever that client's copy of
	/// him gets there: nothing is sent.
	/// </summary>
	public sealed class MindPlayer : ModPlayer
	{
		/// <summary>How long a hand is waited for; how long it stays still with something new in it.</summary>
		public const int Patience = 75, Still = 18;

		private int waiting, still;
		private bool letGo;                                                    // it must let go of the button before it does anything with what it holds now
		private byte lastCast, lastTrade, lastGather;

		/// <summary>What was in the hand and what is, for the picture (<see cref="MindScreen"/>), and since when.</summary>
		public int WasHeld { get; private set; }
		public int HoldsNow { get; private set; }
		public int SinceShuffle { get; private set; } = 9999;

		private bool Mine => Player.whoAmI == Main.myPlayer;

		public override void Initialize() {
			waiting = still = 0;
			letGo = false;
			lastCast = lastTrade = lastGather = 0;
			WasHeld = HoldsNow = 0;
			SinceShuffle = 9999;
		}

		/// <summary>Their own client: the hand is to be shuffled, once for <paramref name="cast"/> (his count of his idle tricks).</summary>
		public void Inject(byte cast) {
			if (Mine && cast != lastCast && !Player.dead && !Player.ghost) {
				lastCast = cast;
				waiting = Patience;
			}
		}

		/// <summary>Their own client: they are somewhere else all of a sudden: nothing hurts them for a moment, once for <paramref name="key"/> (his count of his idle tricks, or, when an <paramref
		/// name="attack"/> brought them there, of his attacks).</summary>
		public void Arrive(byte key, bool attack) {
			if (Mine && key != (attack ? lastGather : lastTrade) && !Player.dead) {
				if (attack) {
					lastGather = key;
				}
				else {
					lastTrade = key;
				}
				Player.immune = true;
				Player.immuneNoBlink = false;
				Player.immuneTime = Math.Max(Player.immuneTime, LethalLearningMechanism.GraceTicks);
				Player.hurtCooldowns[ImmunityCooldownID.Bosses] = Math.Max(Player.hurtCooldowns[ImmunityCooldownID.Bosses], LethalLearningMechanism.GraceTicks);
			}
		}

		public override void SetControls() {
			if (!Mine) {
				return;
			}
			bool pressed = Player.controlUseItem || Player.controlUseTile;
			if (waiting > 0 || still > 0 || letGo && pressed) {
				Player.controlUseItem = Player.controlUseTile = false;                // a swing ends, the next doesn't begin; whatever is in the hand now isn't used by a finger that is still down
			}
			else if (letGo) {
				letGo = false;
			}
		}

		public override void PostUpdate() {
			if (!Mine) {
				return;
			}
			if (SinceShuffle < 9999) {
				SinceShuffle++;
			}
			if (still > 0) {
				still--;
			}
			if (waiting <= 0) {
				return;
			}
			waiting--;
			if (!HandShuffle.Idle(Player)) {
				return;
			}
			waiting = 0;
			int hand = Player.selectedItem, held = Player.inventory[hand]?.type ?? 0;
			if (HandShuffle.TryShuffle(Player.inventory, hand, Main.rand, out _, out _)) {
				still = Still;
				letGo = true;
				WasHeld = held;
				HoldsNow = Player.inventory[hand].type;
				SinceShuffle = 0;
				if (!Main.dedServ) {
					MindScreen.HandShuffled(Player);
				}
			}
		}

		public override void UpdateDead() {
			waiting = still = 0;
			letGo = false;
		}
	}
}
