using System;
using System.Collections.Generic;
using System.Text;
using Cogpunk.Content.Furniture;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// Buffet (0.22.0, user: "add a hidden node that requires all buff stations to be arround the player, and makes so
	/// all buff stattions buff are permanent (keep even after the player dies). it should cost 3 research points").
	/// <para><b>Hidden</b> until every buff station stands within <see cref="ScanHalfWidth"/> x <see cref="ScanHalfHeight"/>
	/// tiles of the player (vanilla's six, <see cref="BuffStationRules.Stations"/>: Crystal Ball, Bewitching Table,
	/// Sharpening Station, Ammo Box, War Table, Slice of Cake, and Cogpunk's Steam Injector); unlocking it wants the same
	/// (its progress line names each station, found or missing) and 3 knowledge points. The owner's client looks at most
	/// once every <see cref="ScanInterval"/> ticks, a bounded box of tile reads (51 x 31) that stops when all are found.</para>
	/// <para><b>Effect:</b> station buffs survive death. Vanilla clears every buff that isn't <c>Main.persistentBuff</c>
	/// each tick a player is dead (decompiled <c>Player.UpdateDead</c>, right after <c>PlayerLoader.UpdateDead</c>), and
	/// <c>persistentBuff</c> is one flag per buff type for everyone, so it can't be set for one player: instead the
	/// owner's client notes the station buffs it had as it dies (<see cref="Kill"/>: <c>Player.KillMe</c> calls it before
	/// any of that) and gives them back with their time on respawn (<see cref="OnRespawn"/>); vanilla sends the owner's
	/// buffs to the others itself. A death the player quits during keeps the note in the save (by buff name) and pays
	/// it back on the next entry. Saves from death (the Jade-shaper Pendant) never reach <c>Kill</c>.</para>
	/// </summary>
	public sealed class ResearchBuffet : ModPlayer
	{
		public const int ScanHalfWidth = 25, ScanHalfHeight = 15;
		public const int ScanInterval = 30;
		private const int MaxKept = 16;

		private int stationMask;
		private uint scannedAt;
		private bool scanned;
		private int[] keptType;
		private int[] keptTime;
		private int keptCount;

		public override void Initialize() {
			stationMask = 0;
			scanned = false;
			keptType = new int[MaxKept];
			keptTime = new int[MaxKept];
			keptCount = 0;
		}

		private static int AllMask => (1 << Math.Clamp(BuffStationRules.Stations.Count, 0, 30)) - 1;

		/// <summary>Every buff station is around the player (the owner's view, refreshed at most every <see cref="ScanInterval"/> ticks).</summary>
		public static bool AllStationsNearby(Player player) {
			ResearchBuffet buffet = player.GetModPlayer<ResearchBuffet>();
			buffet.ScanIfStale();
			int all = AllMask;
			return all != 0 && (buffet.stationMask & all) == all;
		}

		private void ScanIfStale() {
			if (Player.whoAmI != Main.myPlayer || (scanned && Main.GameUpdateCount - scannedAt < ScanInterval)) {
				return;
			}
			scanned = true;
			scannedAt = Main.GameUpdateCount;
			List<(int Tile, int Item)> stations = BuffStationRules.Stations;
			int count = Math.Min(stations.Count, 30);
			int all = (1 << count) - 1;
			int mask = 0;
			int cx = (int)(Player.Center.X / 16f), cy = (int)(Player.Center.Y / 16f);
			for (int x = cx - ScanHalfWidth; x <= cx + ScanHalfWidth && mask != all; x++) {
				for (int y = cy - ScanHalfHeight; y <= cy + ScanHalfHeight; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile tile) || !tile.HasTile) {
						continue;
					}
					int type = tile.TileType;
					for (int k = 0; k < count; k++) {
						if (stations[k].Tile == type) {
							mask |= 1 << k;
							break;
						}
					}
				}
			}
			stationMask = mask;
		}

		/// <summary>The progress line: each station by its item's name, found or missing.</summary>
		public static string StationsText(Player player) {
			ResearchBuffet buffet = player.GetModPlayer<ResearchBuffet>();
			buffet.ScanIfStale();
			List<(int Tile, int Item)> stations = BuffStationRules.Stations;
			StringBuilder list = new();
			for (int k = 0; k < stations.Count && k < 30; k++) {
				if (k > 0) {
					list.Append(", ");
				}
				bool found = (buffet.stationMask & (1 << k)) != 0;
				list.Append(Lang.GetItemNameValue(stations[k].Item)).Append(" (")
					.Append(Language.GetTextValue(found ? "Mods.Cogpunk.Research.Found" : "Mods.Cogpunk.Research.Missing")).Append(')');
			}
			return Language.GetTextValue("Mods.Cogpunk.Research.Conditions.Buffet", list.ToString());
		}

		// --- through death -----------------------------------------------------------------------------------

		public override void Kill(double damage, int hitDirection, bool pvp, PlayerDeathReason damageSource) {
			if (Player.whoAmI != Main.myPlayer || !Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Buffet)) {
				return;
			}
			keptCount = 0;
			for (int i = 0; i < Player.MaxBuffs && keptCount < MaxKept; i++) {
				int type = Player.buffType[i];
				if (type > 0 && Player.buffTime[i] > 0 && BuffStationRules.IsStationBuff(type)) {
					keptType[keptCount] = type;
					keptTime[keptCount] = Player.buffTime[i];
					keptCount++;
				}
			}
		}

		public override void OnRespawn() {
			if (Player.whoAmI == Main.myPlayer) {
				GiveBack();
			}
		}

		public override void OnEnterWorld() {
			if (Player.whoAmI == Main.myPlayer && !Player.dead) {
				GiveBack();                                      // a death the player quit during
			}
		}

		private void GiveBack() {
			for (int k = 0; k < keptCount; k++) {
				int type = keptType[k];
				if (type > 0 && type < BuffLoader.BuffCount) {
					Player.AddBuff(type, Math.Max(2, keptTime[k]));
				}
			}
			keptCount = 0;
		}

		public override void SaveData(TagCompound tag) {
			if (keptCount <= 0) {
				return;
			}
			var names = new List<string>(keptCount);
			var times = new List<int>(keptCount);
			for (int k = 0; k < keptCount; k++) {
				string name = keptType[k] < BuffID.Count ? BuffID.Search.GetName(keptType[k]) : BuffLoader.GetBuff(keptType[k])?.FullName;
				if (!string.IsNullOrEmpty(name)) {
					names.Add(name);
					times.Add(keptTime[k]);
				}
			}
			tag["BuffetKept"] = names;
			tag["BuffetKeptTimes"] = times;
		}

		public override void LoadData(TagCompound tag) {
			keptCount = 0;
			if (!tag.ContainsKey("BuffetKept") || !tag.ContainsKey("BuffetKeptTimes")) {
				return;
			}
			IList<string> names = tag.GetList<string>("BuffetKept");
			IList<int> times = tag.GetList<int>("BuffetKeptTimes");
			for (int k = 0; k < names.Count && k < times.Count && keptCount < MaxKept; k++) {
				int type = -1;
				string name = names[k];
				if (string.IsNullOrEmpty(name)) {
					continue;
				}
				if (name.Contains('/')) {
					if (ModContent.TryFind(name, out ModBuff buff)) {
						type = buff.Type;
					}
				}
				else if (BuffID.Search.TryGetId(name, out int id)) {
					type = id;
				}
				if (type > 0) {
					keptType[keptCount] = type;
					keptTime[keptCount] = Math.Max(2, times[k]);
					keptCount++;
				}
			}
		}
	}
}
