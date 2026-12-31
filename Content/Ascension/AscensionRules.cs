using System;
using System.Collections.Generic;
using Cogpunk.Content.Ascension.Items;
using Cogpunk.Content.Combinator.Combination;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ModLoader;
using Terraria.Utilities;

namespace Cogpunk.Content.Ascension
{
	/// <summary>Why a piece of equipment can't be worked on (the windows say it: <c>Mods.Cogpunk.Ascension.Refusal</c>).</summary>
	public enum Refusal : byte { None, Empty, NotEquipment, NoModifier, Unreadable, AllImproved, NothingImproved, NotAllImproved, AlreadyCorrupted, Full, Clean, Artifact, NoOrb, DoesNotFit }

	/// <summary>
	/// The Ascension Table's rules (0.101.0, user, 2026-12-31): what may be done to an item, what it costs, and the doing. They take the item alone and leave the paying and the showing to the windows (<see cref="UI.AscensionUI"/>,
	/// <see cref="UI.DisenchantUI"/>); the player's own client runs them, as it does a reforge at the Goblin Tinkerer's, and the item then goes to everybody else as every changed item does.
	/// <list type="bullet">
	/// <item><b>Improve</b>: "increasing one of his tier stats at randon by 10-40% of the value, the improved tier stat gets a different color and cant be improved again (next improvement affects another unexalted tier stat)". A stat
	/// that is a drawback gets so much smaller (mine): improving never makes an item worse. An Enchanted Cog Orb laid beside the price makes it 20 to 40%, an Exalted one 30 to 40% (0.102.0, user: "enchanted orbs can be used when improving to
	/// increase the minimal margin of the buff to 20%-40% and ealted to 30%-40%").</item>
	/// <item><b>Extract</b>: "a specific improved reforge tier stat ... is then removed (the equipment is destroied) from the original equipment and stored on the hollow orb".</item>
	/// <item><b>Imbue</b>: "the stat can then be put on another equipment (if compatible) ... if there was a previous version of that stat on the quipment it should be overwriten by the one that the hollow orb brings". Compatible: one
	/// of the modifiers it could be reforged to has that stat (<see cref="TierStats.Fits"/>).</item>
	/// <item><b>Corrupt</b>: "adds to the equipment another random single reforge stat (any tier negative or positive. can be one that the equipment already has aswell)"; "an item can only be corrupted once (after ascended it can be
	/// corrupted again)".</item>
	/// <item><b>Ascend</b>: "if all stats are improved ... using a divination orb ... adding all the improved reforge stats to the weapon permanently and liberanting to be reforged again, ascention can be performed up to 10 times". The
	/// modifier has become part of the item, so its place is empty and waits for the next one. The corruption stays with it (mine).</item>
	/// <item><b>Cleanse</b>: "removing his reforge tier, improvements, corruption, ascention. It can them be selled or reforged again".</item>
	/// <item><b>Disenchant</b> (the Banned Cultist's): "destroiyng the item giving the player a amount of cog-orbs based on item rarity and reforge tier"; "it still can be disentchanted, same cog orb value as unexalted one".</item>
	/// </list>
	/// </summary>
	public static class AscensionRules
	{
		public const int LeastRoll = 10, MostRoll = 40;                    // per cent of the stat's own value
		public const int EnchantedLeast = 20, ExaltedLeast = 30;
		/// <summary>Cog Orbs one Hollow Orb and one Cleansing Orb are made with.</summary>
		public const int HollowOrbCost = 10, CleansingOrbCost = 10;
		/// <summary>Copper a returned Cog Orb costs at the Banned Cultist's: 20 silver.</summary>
		public const int FeePerOrb = 20 * 100;

		// ---- what it is worth and what it costs -------------------------------------------------------------------------------------------------------------------

		/// <summary>
		/// The Cog Orbs in an item: one more for each rarity it is above white, times what its modifier is: half for the worst tier (-2), 0.75, 1, 1.5, and 2 for the best (+2). Nothing done at the table changes it.
		/// </summary>
		public static int Worth(Item item) {
			float tier = TierStats.TierOf(item.prefix) switch { <= -2 => 0.5f, -1 => 0.75f, 0 => 1f, 1 => 1.5f, _ => 2f };
			return Math.Max(1, (int)MathF.Round((1 + TierStats.RankOf(item)) * tier, MidpointRounding.AwayFromZero));
		}

		/// <summary>An improved stat, rolled or brought by a Hollow Orb: as many Cog Orbs as there are in the item, once more for each improved stat it has already.</summary>
		public static int ImproveCost(Item item) => Worth(item) * (1 + (AscendedItem.TryGet(item, out AscendedItem data) ? data.Improved.Length : 0));

		/// <summary>Copper, before the shopkeeper's mood and the Discount Card.</summary>
		public static long DisenchantFee(Item item) => (long)Worth(item) * FeePerOrb;

		// ---- may it? ----------------------------------------------------------------------------------------------------------------------------------------------

		public static Refusal Check(Item item) {
			if (item == null || item.IsAir) {
				return Refusal.Empty;
			}
			return !AscendedItem.TryGet(item, out _) || CombinedWeapon.IsProxy(item) || !item.CanHavePrefixes() ? Refusal.NotEquipment : Refusal.None;
		}

		private static Refusal WithModifier(Item item) {
			Refusal r = Check(item);
			return r == Refusal.None && item.prefix <= 0 ? Refusal.NoModifier : r;
		}

		public static Refusal CanImprove(Item item) {
			Refusal r = WithModifier(item);
			if (r != Refusal.None) {
				return r;
			}
			return TierStats.Of(item.prefix).Length == 0 ? Refusal.Unreadable : Plain(item) == 0 ? Refusal.AllImproved : Refusal.None;
		}

		public static Refusal CanCorrupt(Item item) {
			Refusal r = Check(item);
			if (r != Refusal.None) {
				return r;
			}
			AscendedItem.TryGet(item, out AscendedItem data);
			return data.Corrupted ? Refusal.AlreadyCorrupted : item.prefix <= 0 && data.Ascensions == 0 ? Refusal.NoModifier : Refusal.None;
		}

		public static Refusal CanAscend(Item item) {
			Refusal r = Check(item);
			if (r != Refusal.None) {
				return r;
			}
			AscendedItem.TryGet(item, out AscendedItem data);
			return data.Ascensions >= AscendedItem.MostAscensions ? Refusal.Full : data.Improved.Length == 0 ? item.prefix > 0 ? Refusal.NotAllImproved : Refusal.NoModifier
				: Plain(item) > 0 ? Refusal.NotAllImproved : Refusal.None;
		}

		public static Refusal CanCleanse(Item item) {
			Refusal r = Check(item);
			return r == Refusal.None && item.prefix <= 0 && AscendedItem.IsBlank(item) ? Refusal.Clean : r;
		}

		/// <summary>Artifacts are one to a world: nothing here takes one apart.</summary>
		public static Refusal CanExtract(Item item) {
			Refusal r = Check(item);
			if (r != Refusal.None) {
				return r;
			}
			AscendedItem.TryGet(item, out AscendedItem data);
			return data.Improved.Length == 0 ? Refusal.NothingImproved : CogpunkSets.IsArtifactType(item.type) ? Refusal.Artifact : Refusal.None;
		}

		public static Refusal CanImbue(Item item, Item orb) {
			Refusal r = WithModifier(item);
			if (r != Refusal.None) {
				return r;
			}
			return orb?.ModItem is not FilledHollowOrb filled ? Refusal.NoOrb : !filled.Holds || !TierStats.Fits(item, filled.Line.Kind) ? Refusal.DoesNotFit : Refusal.None;
		}

		public static Refusal CanDisenchant(Item item) {
			Refusal r = WithModifier(item);
			return r == Refusal.None && CogpunkSets.IsArtifactType(item.type) ? Refusal.Artifact : r;
		}

		/// <summary>How many of the modifier's own stats aren't improved yet.</summary>
		public static int Plain(Item item) {
			AscendedItem.TryGet(item, out AscendedItem data);
			int count = 0;
			foreach (StatLine line in TierStats.Of(item.prefix)) {
				count += data == null || !TierStats.TryGet(data.Improved, line.Kind, out _) ? 1 : 0;
			}
			return count;
		}

		// ---- the doing --------------------------------------------------------------------------------------------------------------------------------------------

		/// <summary>A stat so many per cent better: a drawback gets smaller. What is given out in whole numbers gains one at the least.</summary>
		public static StatLine Better(StatLine own, int roll) {
			float raw = own.Value * (TierStats.IsGood(own.Kind, own.Value) ? 1f + roll / 100f : 1f - roll / 100f);
			float value = TierStats.IsWhole(own.Kind) ? Math.Max(MathF.Round(raw, MidpointRounding.AwayFromZero), own.Value + 1f) : MathF.Round(raw, 1);
			return new StatLine(own.Kind, value, (byte)roll);
		}

		public static bool Improve(Item item, UnifiedRandom rand, out StatLine now, int least = LeastRoll) {
			now = default;
			if (CanImprove(item) != Refusal.None) {
				return false;
			}
			AscendedItem.TryGet(item, out AscendedItem data);
			int pick = rand.Next(Plain(item));
			foreach (StatLine line in TierStats.Of(item.prefix)) {
				if (!TierStats.TryGet(data.Improved, line.Kind, out _) && pick-- == 0) {
					now = Better(line, rand.Next(Math.Clamp(least, LeastRoll, MostRoll), MostRoll + 1));
					data.Put(item, now);
					return true;
				}
			}
			return false;
		}

		public static bool Corrupt(Item item, UnifiedRandom rand, out StatLine added) {
			added = default;
			if (CanCorrupt(item) != Refusal.None) {
				return false;
			}
			List<StatLine> pool = TierStats.Pool(item);
			if (pool.Count == 0) {
				return false;
			}
			added = pool[rand.Next(pool.Count)];
			AscendedItem.TryGet(item, out AscendedItem data);
			data.Corrupt(item, added);
			return true;
		}

		public static bool Ascend(Item item) {
			if (CanAscend(item) != Refusal.None) {
				return false;
			}
			AscendedItem.TryGet(item, out AscendedItem data);
			data.Settle(item);
			item.ResetPrefix();                                           // the item is made anew without it, and keeps its lines
			item.NetStateChanged();
			return true;
		}

		public static bool Cleanse(Item item) {
			if (CanCleanse(item) != Refusal.None) {
				return false;
			}
			AscendedItem.TryGet(item, out AscendedItem data);
			data.Wipe(item);
			item.ResetPrefix();
			item.NetStateChanged();
			return true;
		}

		/// <summary>The Hollow Orb with one of its improved stats; the caller destroys the item.</summary>
		public static bool Extract(Item item, StatKind kind, out Item orb) {
			orb = null;
			if (CanExtract(item) != Refusal.None || !AscendedItem.TryGet(item, out AscendedItem data) || !TierStats.TryGet(data.Improved, kind, out StatLine line)) {
				return false;
			}
			orb = FilledHollowOrb.With(line);
			return !orb.IsAir;
		}

		/// <summary>The caller uses the orb up.</summary>
		public static bool Imbue(Item item, Item orb, out StatLine now) {
			now = default;
			if (CanImbue(item, orb) != Refusal.None) {
				return false;
			}
			now = ((FilledHollowOrb)orb.ModItem).Line;
			AscendedItem.TryGet(item, out AscendedItem data);
			data.Put(item, now);
			return true;
		}
	}
}
