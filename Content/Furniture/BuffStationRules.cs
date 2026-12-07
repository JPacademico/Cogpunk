using System.Collections.Generic;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Furniture
{
	/// <summary>
	/// Buff stations last until death. Vanilla's stations (decompiled <c>Player.TileInteractionsUse</c>): the
	/// Crystal Ball (Clairvoyance), Bewitching Table (Bewitched), Sharpening Station (Sharpened), Ammo Box (Ammo
	/// Box) and War Table (War Table) give 108000 ticks (30 minutes, not 10), the Slice of Cake Sugar Rush for 7200
	/// (2 minutes); Cogpunk's <see cref="Mechanist.Stations.SteamInjection"/> joins them.
	/// <para>How: vanilla's own <c>BuffID.Sets.TimeLeftDoesNotDecrease</c> (decompiled <c>Player.UpdateBuffs</c>:
	/// the local player's buff time only counts down when it is false), plus <c>Main.buffNoTimeDisplay</c> so the
	/// icon shows no clock. Death ends them: vanilla clears every buff that isn't <c>Main.persistentBuff</c> when a
	/// player dies (decompiled <c>Player.UpdateDead</c>), and none of these is. A station clicked again just
	/// refreshes the buff (vanilla <c>AddBuff</c>). Saved with the player as before, so a buff still running when
	/// they log out is there when they come back, until they die. Right-clicking the icon still cancels it, as for
	/// any buff.</para>
	/// </summary>
	public sealed class BuffStationRules : ModSystem
	{
		/// <summary>Vanilla's station buffs (BuffID 29, 150, 159, 93, 348, 192).</summary>
		public static readonly int[] VanillaStationBuffs = {
			BuffID.Clairvoyance, BuffID.Bewitched, BuffID.Sharpened, BuffID.AmmoBox, BuffID.WarTable, BuffID.SugarRush,
		};

		/// <summary>Vanilla's station tiles and the items that place them, in <see cref="VanillaStationBuffs"/>' order.</summary>
		private static readonly int[] VanillaStationTiles = {
			TileID.CrystalBall, TileID.BewitchingTable, TileID.SharpeningStation, TileID.AmmoBox, TileID.WarTable, TileID.SliceOfCake,
		};
		private static readonly int[] VanillaStationItems = {
			ItemID.CrystalBall, ItemID.BewitchingTable, ItemID.SharpeningStation, ItemID.AmmoBox, ItemID.WarTable, ItemID.SliceOfCake,
		};

		/// <summary>Every station buff, vanilla's and modded ones (<see cref="MakeUntilDeath"/>): what Buffet keeps through death (0.22.0).</summary>
		public static readonly List<int> StationBuffs = new();
		/// <summary>Every buff station's tile and its item, vanilla's six and modded ones (<see cref="RegisterStation"/>):
		/// what Buffet's reveal looks for around the player (0.22.0).</summary>
		public static readonly List<(int Tile, int Item)> Stations = new();

		private static readonly bool[] savedNoDecrease = new bool[VanillaStationBuffs.Length];
		private static readonly bool[] savedNoTime = new bool[VanillaStationBuffs.Length];
		private static bool applied;

		public override void PostSetupContent() {
			for (int k = 0; k < VanillaStationBuffs.Length; k++) {
				int type = VanillaStationBuffs[k];
				savedNoDecrease[k] = BuffID.Sets.TimeLeftDoesNotDecrease[type];
				savedNoTime[k] = Main.buffNoTimeDisplay[type];
				MakeUntilDeath(type);
			}
			for (int k = VanillaStationTiles.Length - 1; k >= 0; k--) {
				if (!Stations.Contains((VanillaStationTiles[k], VanillaStationItems[k]))) {
					Stations.Insert(0, (VanillaStationTiles[k], VanillaStationItems[k]));   // vanilla's first, then modded ones
				}
			}
			applied = true;
		}

		public override void Unload() {
			StationBuffs.Clear();
			Stations.Clear();
			if (!applied) {
				return;
			}
			for (int k = 0; k < VanillaStationBuffs.Length; k++) {
				int type = VanillaStationBuffs[k];
				if (type < BuffID.Sets.TimeLeftDoesNotDecrease.Length) {
					BuffID.Sets.TimeLeftDoesNotDecrease[type] = savedNoDecrease[k];
				}
				if (type < Main.buffNoTimeDisplay.Length) {
					Main.buffNoTimeDisplay[type] = savedNoTime[k];
				}
			}
			applied = false;
		}

		/// <summary>A buff that never counts down and shows no clock: it lasts until the player dies. It counts as a
		/// station buff (<see cref="StationBuffs"/>).</summary>
		public static void MakeUntilDeath(int type) {
			if (type <= 0 || type >= BuffID.Sets.TimeLeftDoesNotDecrease.Length || type >= Main.buffNoTimeDisplay.Length) {
				return;
			}
			BuffID.Sets.TimeLeftDoesNotDecrease[type] = true;
			Main.buffNoTimeDisplay[type] = true;
			if (!StationBuffs.Contains(type)) {
				StationBuffs.Add(type);
			}
		}

		/// <summary>A modded buff station: its tile (placed) and its item (named in Buffet's progress line).</summary>
		public static void RegisterStation(int tileType, int itemType) {
			if (tileType > 0 && itemType > 0 && !Stations.Contains((tileType, itemType))) {
				Stations.Add((tileType, itemType));
			}
		}

		/// <summary>Whether <paramref name="type"/> is a station buff.</summary>
		public static bool IsStationBuff(int type) => type > 0 && StationBuffs.Contains(type);
	}
}
