using System;
using System.Collections.Generic;
using System.IO;
using System.Numerics;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.QualityOfLife.SharedChests
{
	/// <summary>Server-owned reservations for a single slot, or an entire chest for a multi-slot operation.</summary>
	public sealed class SharedChestSystem : ModSystem
	{
		internal const byte WholeChest = Chest.maxItems;
		internal const byte Solo = WholeChest + 1;
		internal const byte None = byte.MaxValue;
		internal const ulong AllSlots = (1UL << Chest.maxItems) - 1;

		private sealed class OpenChest(int index, Chest storage)
		{
			internal readonly int Index = index;
			internal readonly Chest Storage = storage;
			internal readonly List<Viewer> Viewers = new(2);
			internal ulong Reserved;
			internal bool SoloAccess;
		}

		private sealed class Viewer(int player, uint session, OpenChest chest)
		{
			internal readonly int Player = player;
			internal readonly uint Session = session;
			internal readonly OpenChest Chest = chest;
			internal byte Scope = None, Wanted = None;
			internal ulong Dirty, SentMask;
			internal ulong RequestedAt;
			internal Point? PendingOpen;
		}

		private static readonly Dictionary<int, OpenChest> chests = new();
		private static readonly Viewer[] viewers = new Viewer[Main.maxPlayers];
		private static uint nextSession;
		private static ulong nextRequest;

		public override void Load() {
			SharedChestHooks.Gate = SharedChestClient.Allow;
			SharedChestHooks.Finish = SharedChestClient.Finish;
			SharedChestHooks.Hidden = SharedChestClient.Hidden;
			SharedChestHooks.HasViewers = HasViewers;
		}

		public override void ModifyInterfaceLayers(List<Terraria.UI.GameInterfaceLayer> layers) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				SharedChestClient.AddNoteLayer(layers);
			}
		}

		public override void ClearWorld() {
			chests.Clear();
			Array.Clear(viewers);
			nextSession = 0;
			nextRequest = 0;
			SharedChestClient.Reset();
		}

		public override void Unload() {
			ClearWorld();
			SharedChestClient.Unload();
			SharedChestHooks.Gate = null;
			SharedChestHooks.Finish = null;
			SharedChestHooks.Hidden = null;
			SharedChestHooks.HasViewers = null;
		}

		internal static ulong Mask(byte scope) => scope < Chest.maxItems ? 1UL << scope
			: scope is WholeChest or Solo ? AllSlots : 0;

		private static SharedChestPacket Packet => ModContent.GetInstance<SharedChestPacket>();

		public override bool HijackGetData(ref byte messageType, ref BinaryReader reader, int playerNumber) {
			if (Main.netMode != NetmodeID.Server || playerNumber < 0 || playerNumber >= viewers.Length
				|| messageType is not (MessageID.RequestChestOpen or MessageID.SyncChestItem)) {
				return false;
			}

			long start = reader.BaseStream.Position;
			try {
				if (messageType == MessageID.SyncChestItem) {
					return ReceiveItem(reader, playerNumber, start);
				}
				if (!SharedChestHooks.Applied || (!CogpunkServerConfig.SharedChestsOn && viewers[playerNumber] == null)) {
					return false;
				}
				int x = reader.ReadInt16(), y = reader.ReadInt16();
				reader.BaseStream.Position = start;
				return Open(playerNumber, x, y);
			}
			catch (Exception e) {
				SafeLog.Error("SharedChests.Receive", e);
				return true;    // Never hand a partially read write back to vanilla.
			}
		}

		private static bool Open(int who, int x, int y) {
			if (!TileSafety.InWorld(x, y)) {
				return true;
			}
			int index = Chest.FindChest(x, y);
			if (index < 0 || Main.chest[index] is not Chest storage) {
				return true;
			}
			Player player = Main.player[who];
			if (!player.active || player.dead || !player.IsInInteractionRangeToMultiTileHitbox(x, y) || Chest.IsLocked(x, y)) {
				return true;
			}
			Viewer previous = viewers[who];
			if (previous?.Chest.Storage == storage && player.chest == index) {
				return true;
			}
			if (!CogpunkServerConfig.SharedChestsOn && Chest.UsingChest(index) != -1) {
				return true;
			}
			if (previous != null && IsViewing(previous) && previous.Scope != None) {
				// A switch request can reach the server before a final edit from the old window.
				previous.PendingOpen = new Point(x, y);
				Packet.Send(SharedChestPacket.Op.ReturnGrant, previous.Chest.Index, previous.Session, previous.Scope, who);
				return true;
			}
			if (!chests.TryGetValue(index, out OpenChest chest)) {
				// Turning the setting on does not take over an already-open vanilla session.
				if (Chest.UsingChest(index) != -1) {
					return true;
				}
				chest = new OpenChest(index, storage);
				chests.Add(index, chest);
			}
			if (chest.Storage != storage) {
				return true;
			}
			if (previous != null) {
				Close(previous);
			}

			FlushChanges(chest);
			uint id = ++nextSession;
			if (id == 0) {
				id = ++nextSession;
			}
			Viewer viewer = new(who, id, chest);
			if (chest.Viewers.Count == 0) {
				viewer.Scope = Solo;
				chest.Reserved = AllSlots;
				chest.SoloAccess = true;
			}
			else if (chest.SoloAccess) {
				// The first viewer must stop editing and return their lease before new slot grants.
				Viewer solo = chest.Viewers[0];
				Packet.Send(SharedChestPacket.Op.ReturnGrant, index, solo.Session, Solo, solo.Player);
			}
			chest.Viewers.Add(viewer);
			viewers[who] = viewer;
			player.chest = index;
			player.chestX = x;
			player.chestY = y;
			SendSlots(viewer, AllSlots);
			Packet.Send(SharedChestPacket.Op.Open, index, id, viewer.Scope, who);
			NetMessage.TrySendData(MessageID.SyncPlayerChest, who, -1, null, index);
			NetMessage.TrySendData(MessageID.SyncPlayerChestIndex, -1, who, null, who, index);
			PublishReservations(chest);
			if (WorldGen.IsChestRigged(x, y)) {
				Wiring.SetCurrentUser(who);
				try {
					Wiring.HitSwitch(x, y);
				}
				finally {
					Wiring.SetCurrentUser();
				}
				NetMessage.TrySendData(MessageID.HitSwitch, -1, who, null, x, y);
			}
			return true;
		}

		private static bool ReceiveItem(BinaryReader reader, int who, long start) {
			int index = reader.ReadInt16(), slot = reader.ReadByte();
			if ((uint)index >= (uint)Main.maxChests || Main.chest[index] is not Chest storage
				|| slot >= Chest.maxItems || slot >= storage.item.Length) {
				return true;
			}
			if (!chests.TryGetValue(index, out OpenChest chest)) {
				reader.BaseStream.Position = start;
				return CogpunkServerConfig.SharedChestsOn && SharedChestHooks.Applied
					&& (Main.player[who].chest != index || Chest.UsingChest(index) != who);
			}
			Viewer viewer = viewers[who];
			ulong bit = 1UL << slot;
			if (viewer?.Chest != chest || !IsViewing(viewer) || (Mask(viewer.Scope) & bit) == 0) {
				if (viewer?.Chest == chest && IsViewing(viewer)) {
					SendSlots(viewer, bit);
				}
				return true;
			}

			Item updated = new();
			ItemIO.Receive(updated, reader, readStack: true);
			storage.item[slot] = updated;
			viewer.Dirty |= bit;
			return true;
		}

		internal static void Request(int who, int index, uint id, byte scope) {
			Viewer viewer = viewers[who];
			if (!Matches(viewer, index, id) || viewer.Scope != None || scope > WholeChest) {
				return;
			}
			if (viewer.Wanted != scope) {
				viewer.Wanted = scope;
				viewer.RequestedAt = ++nextRequest;
			}
			GrantAvailable(viewer.Chest);
		}

		internal static void Release(int who, int index, uint id, byte scope) {
			Viewer viewer = viewers[who];
			if (!Matches(viewer, index, id) || viewer.Scope != scope || scope == None) {
				return;
			}
			OpenChest chest = viewer.Chest;
			// The connection delivers its slot writes before this release. Publish them before regranting the slot.
			FlushChanges(chest);
			chest.Reserved &= ~Mask(scope);
			if (scope == Solo) {
				chest.SoloAccess = false;
			}
			viewer.Scope = None;
			if (viewer.PendingOpen is Point target) {
				viewer.PendingOpen = null;
				Open(who, target.X, target.Y);
				if (viewers[who] != viewer) {
					return;
				}
			}
			GrantAvailable(chest);
		}

		private static bool Matches(Viewer viewer, int index, uint id) =>
			viewer != null && viewer.Chest.Index == index && viewer.Session == id && IsViewing(viewer);

		private static bool HasViewers(int index) {
			if (chests.TryGetValue(index, out OpenChest chest)) {
				foreach (Viewer viewer in chest.Viewers) {
					if (IsViewing(viewer)) {
						return true;
					}
				}
			}
			return false;
		}

		private static bool IsViewing(Viewer viewer) =>
			Main.player[viewer.Player].active && Main.player[viewer.Player].chest == viewer.Chest.Index
			&& Main.chest[viewer.Chest.Index] == viewer.Chest.Storage;

		public override void PostUpdateEverything() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				SharedChestClient.Update();
				return;
			}
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			for (int who = 0; who < viewers.Length; who++) {
				if (viewers[who] is Viewer viewer && !IsViewing(viewer)) {
					Close(viewer);
				}
			}
			foreach (OpenChest chest in chests.Values) {
				FlushChanges(chest);
			}
		}

		private static void Close(Viewer viewer) {
			OpenChest chest = viewer.Chest;
			chest.Viewers.Remove(viewer);
			viewers[viewer.Player] = null;
			chest.Reserved &= ~Mask(viewer.Scope);
			if (viewer.Scope == Solo) {
				chest.SoloAccess = false;
			}
			if (chest.Viewers.Count == 0) {
				chests.Remove(chest.Index);
				return;
			}
			foreach (Viewer other in chest.Viewers) {
				if (IsViewing(other)) {
					SendSlots(other, viewer.Dirty);
				}
			}
			GrantAvailable(chest);
		}

		private static void GrantAvailable(OpenChest chest) {
			if (Main.chest[chest.Index] != chest.Storage) {
				return;
			}

			FlushChanges(chest);
			if (chest.Viewers.Count == 1 && chest.Reserved == 0 && IsViewing(chest.Viewers[0])) {
				Viewer only = chest.Viewers[0];
				only.Scope = Solo;
				only.Wanted = None;
				chest.Reserved = AllSlots;
				chest.SoloAccess = true;
				SendSlots(only, AllSlots);
				Packet.Send(SharedChestPacket.Op.Grant, chest.Index, only.Session, Solo, only.Player);
				PublishReservations(chest);
				return;
			}
			ulong firstBulk = ulong.MaxValue;
			foreach (Viewer viewer in chest.Viewers) {
				if (viewer.Wanted == WholeChest && IsViewing(viewer)) {
					firstBulk = Math.Min(firstBulk, viewer.RequestedAt);
				}
			}
			for (int i = 0; i < chest.Viewers.Count; i++) {
				Viewer next = null;
				foreach (Viewer viewer in chest.Viewers) {
					if (viewer.Wanted != None && IsViewing(viewer) && viewer.RequestedAt <= firstBulk
						&& (chest.Reserved & Mask(viewer.Wanted)) == 0
						&& (next == null || viewer.RequestedAt < next.RequestedAt)) {
						next = viewer;
					}
				}
				if (next == null) {
					break;
				}
				next.Scope = next.Wanted;
				next.Wanted = None;
				ulong mask = Mask(next.Scope);
				chest.Reserved |= mask;
				SendSlots(next, mask);
				Packet.Send(SharedChestPacket.Op.Grant, chest.Index, next.Session, next.Scope, next.Player);
			}
			PublishReservations(chest);
		}

		private static void FlushChanges(OpenChest chest) {
			if (Main.chest[chest.Index] != chest.Storage) {
				return;
			}
			foreach (Viewer writer in chest.Viewers) {
				if (writer.Dirty == 0) {
					continue;
				}
				foreach (Viewer reader in chest.Viewers) {
					if (reader != writer && IsViewing(reader)) {
						SendSlots(reader, writer.Dirty);
					}
				}
				writer.Dirty = 0;
			}
		}

		private static void PublishReservations(OpenChest chest) {
			foreach (Viewer viewer in chest.Viewers) {
				if (!IsViewing(viewer)) {
					continue;
				}
				ulong mask = chest.SoloAccess ? 0 : chest.Reserved & ~Mask(viewer.Scope);
				if (mask != viewer.SentMask) {
					viewer.SentMask = mask;
					Packet.Send(SharedChestPacket.Op.Reservations, chest.Index, viewer.Session, None, viewer.Player, mask);
				}
			}
		}

		private static void SendSlots(Viewer viewer, ulong slots) {
			while (slots != 0) {
				int slot = BitOperations.TrailingZeroCount(slots);
				slots &= slots - 1;
				NetMessage.TrySendData(MessageID.SyncChestItem, viewer.Player, -1, null, viewer.Chest.Index, slot);
			}
		}
	}
}
