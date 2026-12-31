using System;
using System.Collections.Generic;
using System.Globalization;
using Cogpunk.Content.Combinator.Combination;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Ascension
{
	/// <summary>What a modifier can change: a weapon's own stats, then what it gives whoever wears it. Saved by name (never rename one); its number is what is sent (new ones go at the end).</summary>
	public enum StatKind : byte { Damage, Speed, Crit, Size, Knockback, Velocity, Mana, Steam, Defense, MaxMana, AllCrit, AllDamage, MoveSpeed, MeleeSpeed }

	/// <summary>
	/// One stat as vanilla's tooltip shows it: 15 for "+15% damage", -10 for "-10% mana cost", 4 for "+4 defense". A speed is what the game calls one: so many per cent off the use time. <see cref="Roll"/>: by how many per cent it
	/// was improved (0: it wasn't).
	/// </summary>
	public readonly struct StatLine
	{
		public readonly StatKind Kind;
		public readonly float Value;
		public readonly byte Roll;

		public StatLine(StatKind kind, float value, byte roll = 0) {
			Kind = kind;
			Value = value;
			Roll = roll;
		}
	}

	/// <summary>
	/// What each modifier is made of ("reforge tier stats"; 0.101.0). Read once from the game itself, so that every mod's modifiers work and none of the numbers are written down twice: each weapon modifier is put on a sample weapon with
	/// huge round stats, and what it has made of them is what it does (decompiled <c>Item.Prefix</c>); an accessory's are vanilla's own list (<c>Player.GrantPrefixBenefits</c>). An accessory modifier of another mod does what its code
	/// says, which nobody can read: it has no stats here, and the Ascension Table says so.
	/// <para>Its tier is the game's as well: how many rarities it moves an item by, -2 to +2.</para>
	/// </summary>
	public sealed class TierStats : ModSystem
	{
		public const int Kinds = (int)StatKind.MeleeSpeed + 1;
		private const int Big = 200000;

		private static StatLine[][] table = Array.Empty<StatLine[]>();
		private static sbyte[] tiers = Array.Empty<sbyte>();

		/// <summary>The stats of a modifier (none: no modifier, or one nobody can read).</summary>
		public static StatLine[] Of(int prefix) => prefix > 0 && prefix < table.Length && table[prefix] != null ? table[prefix] : Array.Empty<StatLine>();

		public static bool TryGet(StatLine[] lines, StatKind kind, out StatLine line) {
			foreach (StatLine l in lines) {
				if (l.Kind == kind) {
					line = l;
					return true;
				}
			}
			line = default;
			return false;
		}

		/// <summary>-2 to +2 (0 without a modifier).</summary>
		public static int TierOf(int prefix) => prefix > 0 && prefix < tiers.Length ? tiers[prefix] : 0;

		public override void Load() => MechanistWeapon.MoreOnCost = AscendedItem.SteamOf;

		public override void Unload() {
			MechanistWeapon.MoreOnCost = null;
			table = Array.Empty<StatLine[]>();
			tiers = Array.Empty<sbyte>();
		}

		public override void PostSetupContent() {
			int count = Math.Max(PrefixID.Count, PrefixLoader.PrefixCount);
			var lines = new StatLine[count][];
			var steps = new sbyte[count];
			try {
				List<int> samples = Samples();
				for (int p = 1; p < count; p++) {
					Read(p, samples, out lines[p], out steps[p]);
				}
			}
			catch (Exception e) {
				SafeLog.Error("Ascension.TierStats", e);                 // what was read so far stands; the rest can't be worked on
			}
			table = lines;
			tiers = steps;
		}

		/// <summary>A weapon of each kind a modifier may ask for, and an accessory.</summary>
		private static List<int> Samples() {
			var types = new List<int> { ItemID.IronBroadsword, ItemID.Minishark, ItemID.WandofSparking, ItemID.BlandWhip, ItemID.Terrarian };
			var machines = new List<MechanistWeapon>(ModContent.GetContent<MechanistWeapon>());
			machines.Sort(static (a, b) => b.SteamCost.CompareTo(a.SteamCost));              // the dearest first: every modifier's step shows on its cost (a summon among them takes the magic ones instead)
			foreach (MechanistWeapon weapon in machines) {
				if (weapon.SteamCost > 0) {
					types.Add(weapon.Type);
				}
			}
			types.Add(ItemID.BandofRegeneration);
			return types;
		}

		private static void Read(int prefix, List<int> samples, out StatLine[] lines, out sbyte tier) {
			lines = Array.Empty<StatLine>();
			tier = 0;
			foreach (int type in samples) {
				Item probe = new(type);
				bool gear = probe.accessory;
				if (!gear) {
					probe.damage = probe.useAnimation = probe.useTime = probe.mana = Big;
					probe.knockBack = probe.shootSpeed = Big;
					probe.scale = 1f;
					probe.crit = 0;
				}
				probe.value = 1000000;
				if (!probe.Prefix(prefix) || probe.prefix != prefix) {
					continue;
				}
				double worth = Math.Sqrt(Math.Max(0, probe.value) / 1000000.0);           // vanilla squares what the stats come to
				tier = (sbyte)(worth >= 1.1995 ? 2 : worth >= 1.0495 ? 1 : worth <= 0.8005 ? -2 : worth <= 0.9505 ? -1 : 0);
				if (gear) {
					lines = Gear(prefix);
					return;
				}
				var found = new List<StatLine>(6);
				void Add(StatKind kind, double value) {
					float v = (float)Math.Round(value, 1);
					if (v != 0f && float.IsFinite(v)) {
						found.Add(new StatLine(kind, v));
					}
				}
				Add(StatKind.Damage, (probe.damage / (double)Big - 1) * 100);
				Add(StatKind.Speed, (1 - probe.useTime / (double)Big) * 100);
				Add(StatKind.Crit, probe.crit);
				Add(StatKind.Mana, (probe.mana / (double)Big - 1) * 100);
				if (probe.ModItem is MechanistWeapon steam) {
					Add(StatKind.Steam, (steam.PrefixSteamMultiplier - 1) * 100);
				}
				Add(StatKind.Size, (probe.scale - 1) * 100);
				Add(StatKind.Velocity, (probe.shootSpeed / (double)Big - 1) * 100);
				Add(StatKind.Knockback, (probe.knockBack / (double)Big - 1) * 100);
				lines = found.ToArray();
				return;
			}
		}

		/// <summary>Vanilla's accessory modifiers (decompiled <c>Player.GrantPrefixBenefits</c>).</summary>
		private static StatLine[] Gear(int prefix) => prefix switch {
			PrefixID.Hard => One(StatKind.Defense, 1),
			PrefixID.Guarding => One(StatKind.Defense, 2),
			PrefixID.Armored => One(StatKind.Defense, 3),
			PrefixID.Warding => One(StatKind.Defense, 4),
			PrefixID.Arcane => One(StatKind.MaxMana, 20),
			PrefixID.Precise => One(StatKind.AllCrit, 2),
			PrefixID.Lucky => One(StatKind.AllCrit, 4),
			PrefixID.Jagged => One(StatKind.AllDamage, 1),
			PrefixID.Spiked => One(StatKind.AllDamage, 2),
			PrefixID.Angry => One(StatKind.AllDamage, 3),
			PrefixID.Menacing => One(StatKind.AllDamage, 4),
			PrefixID.Brisk => One(StatKind.MoveSpeed, 1),
			PrefixID.Fleeting => One(StatKind.MoveSpeed, 2),
			PrefixID.Hasty2 => One(StatKind.MoveSpeed, 3),
			PrefixID.Quick2 => One(StatKind.MoveSpeed, 4),
			PrefixID.Wild => One(StatKind.MeleeSpeed, 1),
			PrefixID.Rash => One(StatKind.MeleeSpeed, 2),
			PrefixID.Intrepid => One(StatKind.MeleeSpeed, 3),
			PrefixID.Violent => One(StatKind.MeleeSpeed, 4),
			_ => Array.Empty<StatLine>(),
		};

		private static StatLine[] One(StatKind kind, float value) => new[] { new StatLine(kind, value) };

		// ---- what fits an item ----------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Every single stat of every modifier <paramref name="item"/> could be reforged to, good or bad, as often as there are modifiers with it. Made anew each time: for a click, not for a frame.</summary>
		public static List<StatLine> Pool(Item item) {
			var pool = new List<StatLine>(128);
			if (item == null || item.IsAir || !item.CanHavePrefixes()) {
				return pool;
			}
			for (int p = 1; p < table.Length; p++) {
				if (table[p] == null || table[p].Length == 0 || !item.CanRollPrefix(p)) {
					continue;
				}
				foreach (StatLine line in table[p]) {
					if (Works(item, line.Kind)) {
						pool.Add(line);
					}
				}
			}
			return pool;
		}

		/// <summary>Whether <paramref name="item"/> can carry the stat: one of the modifiers it could be reforged to has it, and it does something on this very item.</summary>
		public static bool Fits(Item item, StatKind kind) {
			if (item == null || item.IsAir || !item.CanHavePrefixes() || !Works(item, kind)) {
				return false;
			}
			for (int p = 1; p < table.Length; p++) {
				if (table[p] != null && TryGet(table[p], kind, out _) && item.CanRollPrefix(p)) {
					return true;
				}
			}
			return false;
		}

		private static bool Works(Item item, StatKind kind) => kind switch {
			StatKind.Damage => item.damage > 0,
			StatKind.Speed => item.useTime > 1,
			StatKind.Crit => item.damage > 0 && item.DamageType.UseStandardCritCalcs,
			StatKind.Knockback => item.knockBack > 0f,
			StatKind.Velocity => item.shootSpeed > 0f,
			StatKind.Mana => item.mana > 0,
			StatKind.Steam => item.ModItem is MechanistWeapon weapon && (weapon.CombinedSteamCost > 0 || weapon.SteamCost > 0),
			_ => true,
		};

		/// <summary>The rarity it is made with, 0 (white) to 11 (purple): the higher one of a combination's two; what is outside the scale (expert, master, artifacts, other mods' own) counts as yellow.</summary>
		public static int RankOf(Item item) {
			int rare = item.OriginalRarity;
			if (CombinedWeapon.TryGet(item, out CombinedWeapon made) && made.IsProduct) {
				rare = Math.Max(made.Base.OriginalRarity, made.Augment.OriginalRarity);
			}
			return rare is ItemRarityID.Expert or ItemRarityID.Master or > ItemRarityID.Purple ? ItemRarityID.Yellow : Math.Clamp(rare, 0, ItemRarityID.Purple);
		}

		// ---- in words -------------------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Vanilla's name of the tooltip line that shows it.</summary>
		public static string LineName(StatKind kind) => kind switch {
			StatKind.Damage => "PrefixDamage",
			StatKind.Speed => "PrefixSpeed",
			StatKind.Crit => "PrefixCritChance",
			StatKind.Size => "PrefixSize",
			StatKind.Knockback => "PrefixKnockback",
			StatKind.Velocity => "PrefixShootSpeed",
			StatKind.Mana => "PrefixUseMana",
			StatKind.Steam => "PrefixSteamCost",
			StatKind.Defense => "PrefixAccDefense",
			StatKind.MaxMana => "PrefixAccMaxMana",
			StatKind.AllCrit => "PrefixAccCritChance",
			StatKind.AllDamage => "PrefixAccDamage",
			StatKind.MoveSpeed => "PrefixAccMoveSpeed",
			_ => "PrefixAccMeleeSpeed",
		};

		/// <summary>"+19.1% damage": vanilla's own words, in every language it speaks.</summary>
		public static string Text(StatKind kind, float value) {
			string number = (value > 0f ? "+" : "") + value.ToString("0.#", Language.ActiveCulture?.CultureInfo ?? CultureInfo.InvariantCulture);
			return kind switch {
				StatKind.Damage or StatKind.AllDamage => number + Lang.tip[39].Value,
				StatKind.Speed => number + Lang.tip[40].Value,
				StatKind.Crit => number + Lang.tip[41].Value,
				StatKind.Mana => number + Lang.tip[42].Value,
				StatKind.Size => number + Lang.tip[43].Value,
				StatKind.Velocity => number + Lang.tip[44].Value,
				StatKind.Knockback => number + Lang.tip[45].Value,
				StatKind.Steam => Language.GetTextValue("Mods.Cogpunk.Prefixes.SteamCostLine", number),
				StatKind.Defense => number + Lang.tip[25].Value,
				StatKind.MaxMana => number + " " + Lang.tip[31].Value,
				StatKind.AllCrit => number + Lang.tip[5].Value,
				StatKind.MoveSpeed => number + Lang.tip[46].Value,
				_ => number + Lang.tip[47].Value,
			};
		}

		/// <summary>Whether more of it is better (a cost is better the lower it is).</summary>
		public static bool IsGood(StatKind kind, float value) => kind is StatKind.Mana or StatKind.Steam ? value < 0f : value > 0f;

		/// <summary>Given out in whole numbers.</summary>
		public static bool IsWhole(StatKind kind) => kind is StatKind.Crit or StatKind.Defense or StatKind.MaxMana or StatKind.AllCrit;
	}
}
