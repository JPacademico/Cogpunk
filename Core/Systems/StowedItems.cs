using System;
using System.Reflection;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ModLoader;
using Terraria.ModLoader.Default;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// What a player has on besides <c>Player.armor</c> (0.89.0): the loadouts not in use, the modded accessory slots (Cogpunk's own, <c>CogpunkAccessorySlot</c>, and other mods'), and the modded slots of the
	/// loadouts not in use. For whoever has to look through all of it: the artifacts' audit, the mediumcore death. An item nobody looks at is an item that can be there twice, or be lost.
	/// <para>tModLoader keeps the modded slots in arrays of its own (decompiled <c>ModAccessorySlotPlayer</c>: <c>exAccessorySlot</c>, the functional ones and then the vanity ones; <c>exLoadouts</c>, one
	/// <c>ExAccessorySlot</c> each). Its public way in (<c>ModAccessorySlot.FunctionalItem</c>) knows only the player being updated, so they are read by reflection, looked up once as the mod loads. Should a later
	/// version call them something else, one warning is logged and the worn ones are read the public way.</para>
	/// </summary>
	public sealed class StowedItems : ModSystem
	{
		/// <summary>More than there can be: three loadouts, the worn modded slots, the modded slots of three loadouts.</summary>
		public const int Most = 16;

		private static FieldInfo worn, loadouts;
		private static PropertyInfo stored;

		public override void Load() {
			const BindingFlags any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
			worn = typeof(ModAccessorySlotPlayer).GetField("exAccessorySlot", any);
			loadouts = typeof(ModAccessorySlotPlayer).GetField("exLoadouts", any);
			stored = loadouts?.FieldType.GetElementType()?.GetProperty("ExAccessorySlot", any);
			if (worn?.FieldType != typeof(Item[]) || stored?.PropertyType != typeof(Item[])) {
				SafeLog.Warn("StowedItems.Fields", "tModLoader's modded accessory slots are kept under other names now ({0}); artifacts in them are only half looked after.", worn == null ? "exAccessorySlot" : "exLoadouts");
			}
		}

		public override void Unload() {
			worn = loadouts = null;
			stored = null;
		}

		/// <summary>The arrays themselves, not copies: at most <see cref="Most"/> of them into <paramref name="into"/>; how many there are.</summary>
		public static int Of(Player player, Item[][] into) {
			int n = 0;
			EquipmentLoadout[] others = player.Loadouts;
			for (int k = 0; others != null && k < others.Length; k++) {
				Add(others[k]?.Armor);
			}
			if (player.TryGetModPlayer(out ModAccessorySlotPlayer slots)) {
				Add(worn?.GetValue(slots) as Item[]);
				if (stored != null && loadouts.GetValue(slots) is Array kept) {
					for (int k = 0; k < kept.Length; k++) {
						Add(kept.GetValue(k) is object one ? stored.GetValue(one) as Item[] : null);
					}
				}
			}
			return n;

			void Add(Item[] items) {
				if (items != null && items.Length > 0 && n < into.Length) {
					into[n++] = items;
				}
			}
		}
	}
}
