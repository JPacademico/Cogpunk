using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Combinator.Combination;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;

namespace Cogpunk.Content.Ascension
{
	/// <summary>
	/// What the Ascension Table has done to a piece of equipment (0.101.0, user, 2026-12-31): the stats of its modifier that were improved (or brought from another by a Hollow Orb), its corruption, and what earlier ascensions have
	/// made its own for good.
	/// <para><b>The item itself is never touched.</b> Its fields hold what its type and its modifier make of them, as the game expects; all of this comes on top through hooks (AscendedItem.Stats.cs), worked out from these few lines
	/// each time they or the modifier change. So nothing can add up twice however often tModLoader takes an item apart and puts it together again (it does for a load, a sync, a reforge: decompiled <c>ItemIO.Load</c>, <c>Receive</c>,
	/// <c>Item.Refresh</c>), and nothing is lost: the lines travel with the item everywhere.</para>
	/// <para><b>An improved line stands for itself</b>: it holds the whole new value, not what was added, and takes the place of the modifier's own line of that kind. A line from a Hollow Orb is the same thing, whether the modifier has
	/// one of the kind or not.</para>
	/// <para>The arrays are never written to, every change makes new ones: copies of an item may share them.</para>
	/// </summary>
	public sealed partial class AscendedItem : GlobalItem
	{
		public const int MostAscensions = 10;
		private const int Version = 1;
		private const float Wildest = 100000f;                      // what no sum of honest stats comes near

		private static readonly StatLine[] None = Array.Empty<StatLine>();

		private StatLine[] improved = None, permanent = None;
		private StatLine corruption;
		private bool corrupted;
		private byte ascensions;
		private TagCompound kept;                                   // saved by a version that knows more than this one: goes back into the save as it came

		public override bool InstancePerEntity => true;

		/// <summary>Whatever can carry a modifier: weapons and tools, accessories, and what the research lets one reforge (armor, pets).</summary>
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => lateInstantiation && entity.maxStack == 1
			&& (entity.damage > 0 || entity.accessory || entity.headSlot >= 0 || entity.bodySlot >= 0 || entity.legSlot >= 0 || entity.buffType > 0);

		public override GlobalItem Clone(Item from, Item to) => base.Clone(from, to);

		public static bool TryGet(Item item, out AscendedItem data) {
			data = null;
			return item != null && !item.IsAir && item.TryGetGlobalItem(out data);
		}

		/// <summary>The improved stats, one of a kind.</summary>
		public StatLine[] Improved => improved;
		/// <summary>What its ascensions have left it, added up, one of a kind.</summary>
		public StatLine[] Permanent => permanent;
		public int Ascensions => ascensions;
		public bool Corrupted => corrupted;
		public StatLine Corruption => corruption;

		/// <summary>Nothing has been done to it.</summary>
		public bool Blank => improved.Length == 0 && !corrupted && ascensions == 0 && permanent.Length == 0;
		/// <summary>"making it unreforgeable and unsellable": until it is ascended or cleansed.</summary>
		public bool Locked => improved.Length > 0 || corrupted;

		public static bool IsLocked(Item item) => TryGet(item, out AscendedItem data) && data.Locked;
		public static bool IsBlank(Item item) => !TryGet(item, out AscendedItem data) || data.Blank;

		// ---- what the table does (AscensionRules asks first whether it may) ---------------------------------------------------------------------------------------

		/// <summary>An improved stat, in place of the one of its kind it may have.</summary>
		internal void Put(Item item, StatLine line) {
			improved = With(improved, line, static (_, now) => now);
			Changed(item);
		}

		internal void Corrupt(Item item, StatLine line) {
			corruption = line;
			corrupted = true;
			Changed(item);
		}

		/// <summary>Improved stats and corruption become its own for good; the modifier has gone into them and goes itself (the caller's <c>ResetPrefix</c>).</summary>
		internal void Settle(Item item) {
			foreach (StatLine line in improved) {
				permanent = With(permanent, new StatLine(line.Kind, line.Value), Added);
			}
			if (corrupted) {
				permanent = With(permanent, new StatLine(corruption.Kind, corruption.Value), Added);
			}
			improved = None;
			corrupted = false;
			corruption = default;
			ascensions = (byte)Math.Min(MostAscensions, ascensions + 1);
			Changed(item);
		}

		internal void Wipe(Item item) {
			improved = permanent = None;
			corrupted = false;
			corruption = default;
			ascensions = 0;
			Changed(item);
		}

		/// <summary>Takes over all that was done to <paramref name="other"/> (a combination's part comes out as it went in).</summary>
		internal void TakeFrom(Item item, AscendedItem other) {
			(improved, permanent, corruption, corrupted, ascensions, kept) = (other.improved, other.permanent, other.corruption, other.corrupted, other.ascensions, other.kept);
			reckoned = -1;
			item.NetStateChanged();
		}

		private void Changed(Item item) {
			kept = null;                                                // what is here now is newer
			reckoned = -1;
			item.NetStateChanged();                                     // vanilla sends an item anew only when it is told that something else about it has changed
		}

		private static StatLine Added(StatLine a, StatLine b) => new(a.Kind, Join(a.Kind, a.Value, b.Value));

		private static StatLine[] With(StatLine[] lines, StatLine line, Func<StatLine, StatLine, StatLine> meet) {
			for (int k = 0; k < lines.Length; k++) {
				if (lines[k].Kind == line.Kind) {
					StatLine[] same = (StatLine[])lines.Clone();
					same[k] = meet(lines[k], line);
					return same;
				}
			}
			StatLine[] more = new StatLine[lines.Length + 1];
			lines.CopyTo(more, 0);
			more[^1] = line;
			Array.Sort(more, static (a, b) => a.Kind.CompareTo(b.Kind));
			return more;
		}

		// ---- what it can't any more -------------------------------------------------------------------------------------------------------------------------------

		public override bool CanReforge(Item item) => !Locked;

		/// <summary>Not even into the Goblin Tinkerer's slot (-3), and no new roll (-2). A modifier it has already loads and syncs as ever.</summary>
		public override bool? PrefixChance(Item item, int pre, UnifiedRandom rand) => Locked && pre is -2 or -3 ? false : null;

		public override bool CanResearch(Item item) => Blank;

		/// <summary>In the world: the Shimmer never turns it into something else, or takes it apart.</summary>
		public override void Update(Item item, ref float gravity, ref float maxFallSpeed) {
			if (!Blank) {
				item.shimmerTime = 0f;
			}
		}

		// ---- kept -------------------------------------------------------------------------------------------------------------------------------------------------

		public override void SaveData(Item item, TagCompound tag) {
			if (kept != null) {
				foreach (KeyValuePair<string, object> part in kept) {
					tag[part.Key] = part.Value;
				}
				return;
			}
			if (Blank) {
				return;
			}
			tag["version"] = Version;
			if (improved.Length > 0) {
				tag["improved"] = Pack(improved);
			}
			if (corrupted) {
				tag["corruption"] = Pack(corruption);
			}
			if (ascensions > 0) {
				tag["ascensions"] = (int)ascensions;
			}
			if (permanent.Length > 0) {
				tag["permanent"] = Pack(permanent);
			}
		}

		/// <summary>Never throws: a character with one unreadable item in their bag wouldn't load at all. What can't be read is kept and saved again as it is.</summary>
		public override void LoadData(Item item, TagCompound tag) {
			reckoned = -1;
			bool whole;
			try {
				whole = tag.GetInt("version") <= Version;
				improved = Unpack(tag, "improved", ref whole);
				permanent = Unpack(tag, "permanent", ref whole);
				corrupted = tag.ContainsKey("corruption") && Unpack(tag.GetCompound("corruption"), out corruption);
				whole &= corrupted || !tag.ContainsKey("corruption");
				ascensions = (byte)Math.Clamp(tag.GetInt("ascensions"), 0, MostAscensions);
			}
			catch (Exception e) {
				SafeLog.Warn("Ascension.Load", "Ascension: an item's data could not be read ({0}); it is kept as it is.", e.Message);
				improved = permanent = None;
				corrupted = false;
				ascensions = 0;
				whole = false;
			}
			kept = whole ? null : tag;
		}

		internal static TagCompound Pack(StatLine line) {
			var tag = new TagCompound { ["stat"] = line.Kind.ToString(), ["value"] = line.Value };
			if (line.Roll > 0) {
				tag["roll"] = line.Roll;
			}
			return tag;
		}

		private static List<TagCompound> Pack(StatLine[] lines) {
			var list = new List<TagCompound>(lines.Length);
			foreach (StatLine line in lines) {
				list.Add(Pack(line));
			}
			return list;
		}

		internal static bool Unpack(TagCompound tag, out StatLine line) {
			line = default;
			string name = tag.GetString("stat");
			if (!Enum.TryParse(name, out StatKind kind) || !Enum.IsDefined(kind) || int.TryParse(name, out _)) {
				return false;
			}
			line = new StatLine(kind, Sane(tag.GetFloat("value")), tag.GetByte("roll"));
			return true;
		}

		private static StatLine[] Unpack(TagCompound tag, string key, ref bool whole) {
			StatLine[] lines = None;
			if (!tag.ContainsKey(key)) {
				return lines;
			}
			foreach (TagCompound one in tag.GetList<TagCompound>(key)) {
				if (Unpack(one, out StatLine line)) {
					lines = With(lines, line, static (_, now) => now);
				}
				else {
					whole = false;                                      // a stat this version doesn't know
				}
			}
			return lines;
		}

		private static float Sane(float value) => float.IsFinite(value) ? Math.Clamp(value, -Wildest, Wildest) : 0f;

		// ---- sent -------------------------------------------------------------------------------------------------------------------------------------------------

		public override void NetSend(Item item, BinaryWriter writer) {
			writer.Write((byte)((improved.Length > 0 ? 1 : 0) | (corrupted ? 2 : 0) | (permanent.Length > 0 ? 4 : 0) | (ascensions > 0 ? 8 : 0) | (kept != null ? 16 : 0)));
			if (improved.Length > 0) {
				Send(writer, improved);
			}
			if (corrupted) {
				Send(writer, corruption);
			}
			if (permanent.Length > 0) {
				Send(writer, permanent);
			}
			if (ascensions > 0) {
				writer.Write(ascensions);
			}
			if (kept != null) {
				TagIO.Write(kept, writer);                              // an item is taken apart and put together again this way at home, too
			}
		}

		public override void NetReceive(Item item, BinaryReader reader) {
			byte parts = reader.ReadByte();
			improved = (parts & 1) != 0 ? ReceiveLines(reader) : None;
			corrupted = (parts & 2) != 0;
			corruption = corrupted ? Receive(reader) : default;
			permanent = (parts & 4) != 0 ? ReceiveLines(reader) : None;
			ascensions = (parts & 8) != 0 ? Math.Min(reader.ReadByte(), (byte)MostAscensions) : (byte)0;
			kept = (parts & 16) != 0 ? TagIO.Read(reader) : null;
			reckoned = -1;
		}

		internal static void Send(BinaryWriter writer, StatLine line) {
			writer.Write((byte)line.Kind);
			writer.Write(line.Value);
			writer.Write(line.Roll);
		}

		internal static StatLine Receive(BinaryReader reader) {
			byte kind = reader.ReadByte();
			float value = Sane(reader.ReadSingle());
			byte roll = reader.ReadByte();
			return kind < TierStats.Kinds ? new StatLine((StatKind)kind, value, roll) : default;
		}

		private static void Send(BinaryWriter writer, StatLine[] lines) {
			writer.Write((byte)lines.Length);
			foreach (StatLine line in lines) {
				Send(writer, line);
			}
		}

		private static StatLine[] ReceiveLines(BinaryReader reader) {
			int count = reader.ReadByte();
			StatLine[] lines = None;
			for (int k = 0; k < count; k++) {
				StatLine line = Receive(reader);
				if (k < TierStats.Kinds) {
					lines = With(lines, line, static (_, now) => now);
				}
			}
			return lines;
		}
	}
}
