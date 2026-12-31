using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using Cogpunk.Content.Research;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.ItemDropRules;
using Terraria.GameContent.Tile_Entities;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.Default;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Artifacts
{
	public sealed class ArtifactSystem : ModSystem
	{
		/// <summary>The artifacts' item class names, in a fixed order (saved by name: never rename one; a new one goes at the end).</summary>
		public static readonly string[] Names = { "JadeCursedGlaives", "StarOfHonor", "JadeCoin", "MechactusCore", "AncientGhedalarGoldBar", "AmberHammer",
			"MudaDoUmbuzeiro", "ElderWand", "TheShitgun", "RhinoHelmet", "EternalFruit", "IrradiatedScales", "Orbullom", "TheReassemblers", "TeslaCoil" };

		private static int[] flags = Array.Empty<int>();
		private static int[] types = Array.Empty<int>();
		private static bool[] dropped = Array.Empty<bool>();
		private static ulong[] ownerIds = Array.Empty<ulong>();
		private static string[] taskKeys = Array.Empty<string>();
		private static bool[] seenThisSweep = Array.Empty<bool>();

		private static FieldInfo dollItemsField;
		private static FieldInfo hatRackItemsField;

		public static IReadOnlyList<int> Types {
			get {
				EnsureTypes();
				return types;
			}
		}

		private static void EnsureTypes() {
			if (types.Length == Names.Length) {
				return;
			}
			int[] found = new int[Names.Length];
			for (int k = 0; k < Names.Length; k++) {
				found[k] = ModContent.TryFind("Cogpunk/" + Names[k], out ModItem item) ? item.Type : 0;
				if (found[k] <= 0) {
					SafeLog.Warn("ArtifactSystem.Missing", "Artifact {0} has no item; it is skipped.", Names[k]);
				}
			}
			types = found;
		}

		public override void Load() {
			flags = new int[Names.Length];
			dropped = new bool[Names.Length];
			ownerIds = new ulong[Names.Length];
			taskKeys = new string[Names.Length];
			seenThisSweep = new bool[Names.Length];
			for (int k = 0; k < Names.Length; k++) {
				flags[k] = WorldFlagSystem.Register("Artifact." + Names[k]);
				taskKeys[k] = "Artifact:" + Names[k];
			}
			dollItemsField = typeof(TEDisplayDoll).GetField("_items", BindingFlags.Instance | BindingFlags.NonPublic);
			hatRackItemsField = typeof(TEHatRack).GetField("_items", BindingFlags.Instance | BindingFlags.NonPublic);
		}

		/// <summary>The types found, and every artifact floats where it falls (vanilla's <c>ItemNoGravity</c>, as souls and the
		/// crafting manuals do; 0.16.0, user: "artifact itens should drop floaty (like the manuals)").</summary>
		public override void PostSetupContent() {
			EnsureTypes();
			for (int k = 0; k < types.Length; k++) {
				if (types[k] > 0 && types[k] < ItemID.Sets.ItemNoGravity.Length) {
					ItemID.Sets.ItemNoGravity[types[k]] = true;
				}
			}
		}

		public override void Unload() {
			flags = Array.Empty<int>();
			types = Array.Empty<int>();
			dropped = Array.Empty<bool>();
			ownerIds = Array.Empty<ulong>();
			taskKeys = Array.Empty<string>();
			seenThisSweep = Array.Empty<bool>();
			Array.Clear(stowed);
			dollItemsField = hatRackItemsField = null;
		}

		public override void ClearWorld() {
			Array.Clear(dropped);
			Array.Clear(ownerIds);
			Array.Clear(seenThisSweep);
		}

		public override void SaveWorldData(TagCompound tag) {
			TagCompound owners = new();
			for (int k = 0; k < Names.Length && k < ownerIds.Length; k++) {
				if (ownerIds[k] != 0UL) {
					owners[Names[k]] = unchecked((long)ownerIds[k]);
				}
			}
			if (owners.Count > 0) {
				tag["ArtifactOwners"] = owners;
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			Array.Clear(ownerIds);
			if (!tag.ContainsKey("ArtifactOwners")) {
				return;
			}
			TagCompound owners = tag.GetCompound("ArtifactOwners");
			for (int k = 0; k < Names.Length && k < ownerIds.Length; k++) {
				if (owners.ContainsKey(Names[k])) {
					ownerIds[k] = unchecked((ulong)owners.GetLong(Names[k]));
				}
			}
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((byte)Names.Length);
			for (int k = 0; k < Names.Length; k++) {
				writer.Write(k < ownerIds.Length ? ownerIds[k] : 0UL);
			}
		}

		public override void NetReceive(BinaryReader reader) {
			int count = reader.ReadByte();
			for (int k = 0; k < count; k++) {
				ulong id = reader.ReadUInt64();
				if (k < ownerIds.Length) {
					ownerIds[k] = id;
				}
			}
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			// Audit world containers & ground items first so any artifact already placed in the world keeps priority
			AuditWorldAndPlayers(enteringPlayerWhoAmI: -1);
		}

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Main.GameUpdateCount % 60 != 0) {
				return;
			}
			AuditWorldAndPlayers(enteringPlayerWhoAmI: -1);
		}

		internal static ulong NextInstanceId() {
			Span<byte> buf = stackalloc byte[8];
			RandomNumberGenerator.Fill(buf);
			ulong val = BitConverter.ToUInt64(buf);
			return val == 0UL ? 1UL : val;
		}

		internal static ulong EnsureInstanceId(Item item) {
			if (!IsArtifact(item)) {
				return 0UL;
			}
			if (item.stack > 1) {
				item.stack = 1;
			}
			if (!item.TryGetGlobalItem(out ArtifactGlobalItem g)) {
				return 0UL;
			}
			if (g.InstanceId == 0UL) {
				g.InstanceId = NextInstanceId();
			}
			return g.InstanceId;
		}

		internal static ulong GetOwnerId(int artifactIdx) =>
			artifactIdx >= 0 && artifactIdx < ownerIds.Length ? ownerIds[artifactIdx] : 0UL;

		internal static void ClaimCanonicalOwner(int artifactIdx, int itemType, ulong instanceId) {
			if (artifactIdx < 0 || artifactIdx >= ownerIds.Length || instanceId == 0UL || Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			bool changed = ownerIds[artifactIdx] != instanceId;
			ownerIds[artifactIdx] = instanceId;
			MarkObtained(itemType);
			if (changed && Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>
		/// Sweeps world storage (chests, racks/frames/mannequins, ground items) BEFORE player slots so the oldest existing world
		/// copy always stays, and any second copy or mismatched <c>InstanceId</c> vanishes.
		/// </summary>
		internal static void AuditWorldAndPlayers(int enteringPlayerWhoAmI) {
			EnsureTypes();
			if (seenThisSweep.Length != Names.Length) {
				seenThisSweep = new bool[Names.Length];
			}
			Array.Clear(seenThisSweep);

			// 1. Chests in the world
			for (int c = 0; c < Main.maxChests; c++) {
				Chest chest = Main.chest[c];
				if (chest?.item == null) {
					continue;
				}
				for (int s = 0; s < chest.item.Length; s++) {
					CheckAndPurgeWorldSlot(chest.item[s], notifyLocalPlayer: false);
				}
			}

			// 2. TileEntities (Item Frames, Weapon Racks, Food Platters, Mannequins, Hat Racks)
			foreach (KeyValuePair<int, TileEntity> kv in TileEntity.ByID) {
				TileEntity te = kv.Value;
				if (te is TEItemFrame frame) {
					CheckAndPurgeWorldSlot(frame.item, notifyLocalPlayer: false);
				}
				else if (te is TEWeaponsRack rack) {
					CheckAndPurgeWorldSlot(rack.item, notifyLocalPlayer: false);
				}
				else if (te is TEFoodPlatter platter) {
					CheckAndPurgeWorldSlot(platter.item, notifyLocalPlayer: false);
				}
				else if (te is TEDisplayDoll && dollItemsField?.GetValue(te) is Item[] dollItems) {
					for (int i = 0; i < dollItems.Length; i++) {
						CheckAndPurgeWorldSlot(dollItems[i], notifyLocalPlayer: false);
					}
				}
				else if (te is TEHatRack && hatRackItemsField?.GetValue(te) is Item[] hatItems) {
					for (int i = 0; i < hatItems.Length; i++) {
						CheckAndPurgeWorldSlot(hatItems[i], notifyLocalPlayer: false);
					}
				}
				else if (StandsAsTile(te, out int standing)) {
					seenThisSweep[standing] = true;                         // set down, it is the world's one all the same
				}
			}

			// 3. World ground items (Main.item)
			for (int i = 0; i < Main.maxItems; i++) {
				Item ground = Main.item[i];
				if (ground == null || !ground.active || ground.IsAir) {
					continue;
				}
				if (CheckShouldVanish(ground)) {
					ground.TurnToAir();
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.SyncItem, -1, -1, null, i);
					}
				}
			}

			// 4. Existing active players first, then the newly entering player last (so existing holders always beat newcomers!)
			for (int pass = 0; pass < 2; pass++) {
				for (int p = 0; p < Main.maxPlayers; p++) {
					bool isEntering = (p == enteringPlayerWhoAmI);
					if ((pass == 0 && isEntering) || (pass == 1 && !isEntering)) {
						continue;
					}
					Player plr = Main.player[p];
					if (plr == null || !plr.active) {
						continue;
					}
					SweepPlayerContainers(plr, includeCursorAndBanks: Main.netMode == NetmodeID.SinglePlayer && p == Main.myPlayer,
						notifyPlayer: Main.netMode == NetmodeID.SinglePlayer && p == Main.myPlayer);
				}
			}
		}

		/// <summary>0.102.0: an artifact that is furniture (the Tesla Coil) and stands somewhere, set down by a player.</summary>
		private static bool StandsAsTile(TileEntity te, out int artifact) {
			artifact = te is HellDataCenter.Coils.TeslaCoilEntity coil && !HellDataCenter.CenterSystem.OwnCoil(coil.Position.X, coil.Position.Y) ? IndexOf(ModContent.ItemType<HellDataCenter.Coils.TeslaCoil>()) : -1;
			return artifact >= 0;
		}

		private static void CheckAndPurgeWorldSlot(Item item, bool notifyLocalPlayer) {
			if (item == null || item.IsAir || !IsArtifact(item)) {
				return;
			}
			if (CheckShouldVanish(item)) {
				int vanishedType = item.type;
				item.TurnToAir();
				if (notifyLocalPlayer && !Main.dedServ) {
					NotifyVanished(vanishedType);
				}
			}
		}

		private static bool CheckShouldVanish(Item item) {
			int k = IndexOf(item.type);
			if (k < 0) {
				return false;
			}
			ulong id = EnsureInstanceId(item);

			// Already saw the world's single allowed instance during this sweep -> duplicate (even with cloned InstanceId!)
			if (seenThisSweep[k]) {
				return true;
			}

			// World already has a canonical owner InstanceId from earlier, and this item is a different copy (e.g. from another world)
			if (ownerIds[k] != 0UL && id != ownerIds[k]) {
				return true;
			}

			if (ownerIds[k] == 0UL) {
				ClaimCanonicalOwner(k, item.type, id);
			}

			seenThisSweep[k] = true;
			return false;
		}

		/// <summary>
		/// One player's slots in the sweep. 0.17.0 (user: the Star of Honor "vanished when i tried to equip, with a duplicated
		/// message"): vanilla copies the cursor item into inventory slot 58 every tick for the local player (decompiled
		/// <c>Player.Update</c>: <c>inventory[58] = Main.mouseItem.Clone()</c>, the clone keeping our InstanceId), so a sweep of
		/// the whole inventory plus the cursor counted an artifact held on the cursor twice and purged the cursor's. When the
		/// cursor is scanned, slot 58 is skipped (<see cref="CursorMirrorSlot"/>); a remote player's slot 58 (no cursor of
		/// theirs here) is still scanned.
		/// </summary>
		internal static void SweepPlayerContainers(Player plr, bool includeCursorAndBanks, bool notifyPlayer) {
			ScanItemArray(plr.inventory, notifyPlayer, includeCursorAndBanks ? CursorMirrorSlot : -1);
			ScanItemArray(plr.armor, notifyPlayer);
			ScanItemArray(plr.miscEquips, notifyPlayer);
			int more = StowedItems.Of(plr, stowed);                     // 0.89.0: the other loadouts and the modded accessory slots, the artifacts' own among them
			for (int k = 0; k < more; k++) {
				ScanItemArray(stowed[k], notifyPlayer);
			}
			CheckAndPurgeWorldSlot(plr.trashItem, notifyPlayer);
			if (includeCursorAndBanks) {
				CheckAndPurgeWorldSlot(Main.mouseItem, notifyPlayer);
				ScanItemArray(plr.bank?.item, notifyPlayer);
				ScanItemArray(plr.bank2?.item, notifyPlayer);
				ScanItemArray(plr.bank3?.item, notifyPlayer);
				ScanItemArray(plr.bank4?.item, notifyPlayer);
			}
		}

		/// <summary>Main thread only: what <see cref="StowedItems.Of"/> filled in last.</summary>
		internal static readonly Item[][] stowed = new Item[StowedItems.Most][];

		/// <summary>The inventory slot vanilla mirrors the local player's cursor item into (decompiled <c>Player.Update</c>).</summary>
		public const int CursorMirrorSlot = 58;

		private static void ScanItemArray(Item[] arr, bool notifyPlayer, int skip = -1) {
			if (arr == null) {
				return;
			}
			for (int i = 0; i < arr.Length; i++) {
				if (i != skip) {
					CheckAndPurgeWorldSlot(arr[i], notifyPlayer);
				}
			}
		}

		/// <summary>Checks whether any copy of <paramref name="artifactIdx"/> currently exists in world containers, on the ground,
		/// or on another online player (<c>!= excludePlayer</c>).</summary>
		internal static bool ExistsInWorldOutsidePlayer(int artifactIdx, int excludePlayer) {
			EnsureTypes();
			if (artifactIdx < 0 || artifactIdx >= types.Length) {
				return false;
			}
			int targetType = types[artifactIdx];
			if (targetType <= 0) {
				return false;
			}

			for (int c = 0; c < Main.maxChests; c++) {
				Item[] items = Main.chest[c]?.item;
				if (items != null && ArrayHasType(items, targetType)) {
					return true;
				}
			}
			foreach (KeyValuePair<int, TileEntity> kv in TileEntity.ByID) {
				TileEntity te = kv.Value;
				if (te is TEItemFrame f && f.item != null && !f.item.IsAir && f.item.type == targetType) {
					return true;
				}
				if (te is TEWeaponsRack r && r.item != null && !r.item.IsAir && r.item.type == targetType) {
					return true;
				}
				if (te is TEFoodPlatter pl && pl.item != null && !pl.item.IsAir && pl.item.type == targetType) {
					return true;
				}
				if (te is TEDisplayDoll && dollItemsField?.GetValue(te) is Item[] di && ArrayHasType(di, targetType)) {
					return true;
				}
				if (te is TEHatRack && hatRackItemsField?.GetValue(te) is Item[] hi && ArrayHasType(hi, targetType)) {
					return true;
				}
				if (StandsAsTile(te, out int standing) && standing == artifactIdx) {
					return true;
				}
			}
			for (int i = 0; i < Main.maxItems; i++) {
				Item ground = Main.item[i];
				if (ground != null && ground.active && !ground.IsAir && ground.type == targetType) {
					return true;
				}
			}
			for (int p = 0; p < Main.maxPlayers; p++) {
				if (p == excludePlayer) {
					continue;
				}
				Player plr = Main.player[p];
				if (plr == null || !plr.active) {
					continue;
				}
				if (ArrayHasType(plr.inventory, targetType) || ArrayHasType(plr.armor, targetType)
					|| ArrayHasType(plr.miscEquips, targetType)
					|| (plr.trashItem != null && !plr.trashItem.IsAir && plr.trashItem.type == targetType)) {
					return true;
				}
				int more = StowedItems.Of(plr, stowed);
				for (int k = 0; k < more; k++) {
					if (ArrayHasType(stowed[k], targetType)) {
						return true;
					}
				}
			}
			return false;
		}

		private static bool ArrayHasType(Item[] arr, int type) {
			if (arr == null) {
				return false;
			}
			for (int i = 0; i < arr.Length; i++) {
				if (arr[i] != null && !arr[i].IsAir && arr[i].type == type) {
					return true;
				}
			}
			return false;
		}

		internal static void PurgeAllOfKindOnLocalClient(Player localPlayer, int artifactIdx) {
			EnsureTypes();
			if (localPlayer == null || artifactIdx < 0 || artifactIdx >= types.Length) {
				return;
			}
			int targetType = types[artifactIdx];
			bool removedAny = false;

			void PurgeArr(Item[] arr) {
				if (arr == null) {
					return;
				}
				for (int i = 0; i < arr.Length; i++) {
					if (arr[i] != null && !arr[i].IsAir && arr[i].type == targetType) {
						arr[i].TurnToAir();
						removedAny = true;
					}
				}
			}

			PurgeArr(localPlayer.inventory);
			PurgeArr(localPlayer.armor);
			PurgeArr(localPlayer.miscEquips);
			int more = StowedItems.Of(localPlayer, stowed);
			for (int k = 0; k < more; k++) {
				PurgeArr(stowed[k]);
			}
			if (localPlayer.trashItem != null && !localPlayer.trashItem.IsAir && localPlayer.trashItem.type == targetType) {
				localPlayer.trashItem.TurnToAir();
				removedAny = true;
			}
			if (Main.mouseItem != null && !Main.mouseItem.IsAir && Main.mouseItem.type == targetType) {
				Main.mouseItem.TurnToAir();
				removedAny = true;
			}
			PurgeArr(localPlayer.bank?.item);
			PurgeArr(localPlayer.bank2?.item);
			PurgeArr(localPlayer.bank3?.item);
			PurgeArr(localPlayer.bank4?.item);

			if (removedAny && !Main.dedServ) {
				NotifyVanished(targetType);
			}
		}

		internal static void NotifyVanished(int itemType) {
			if (Main.dedServ) {
				return;
			}
			Main.NewText(Language.GetTextValue("Mods.Cogpunk.Artifacts.DuplicateVanished", Lang.GetItemNameValue(itemType)),
				new Color(223, 185, 78));
		}

		public static int IndexOf(int type) {
			if (type <= ItemID.None) {
				return -1;
			}
			EnsureTypes();
			for (int k = 0; k < types.Length; k++) {
				if (types[k] == type) {
					return k;
				}
			}
			return -1;
		}

		public static bool IsArtifact(int type) => CogpunkSets.IsArtifactType(type);

		public static bool IsArtifact(Item item) => item != null && !item.IsAir && IsArtifact(item.type);

		public static string TaskKey(int type) {
			int k = IndexOf(type);
			return k >= 0 ? taskKeys[k] : null;
		}

		public static bool Obtained(int type) {
			int k = IndexOf(type);
			return k >= 0 && WorldFlagSystem.Get(flags[k]);
		}

		public static bool Dropped(int type) {
			int k = IndexOf(type);
			return k >= 0 && dropped[k];
		}

		public static bool Available(int type) {
			int k = IndexOf(type);
			return k >= 0 && !WorldFlagSystem.Get(flags[k]) && !dropped[k] && ownerIds[k] == 0UL;
		}

		public static void MarkDropped(int type) {
			int k = IndexOf(type);
			if (k >= 0) {
				dropped[k] = true;
			}
		}

		public static void MarkObtained(int type) {
			int k = IndexOf(type);
			if (k < 0 || Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			dropped[k] = false;
			if (WorldFlagSystem.Get(flags[k])) {
				return;
			}
			WorldFlagSystem.Flag(flags[k]) = true;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		public static void OnPickedUp(Player player, Item item) {
			if (player == null || player.whoAmI != Main.myPlayer || !IsArtifact(item)) {
				return;
			}
			ulong id = EnsureInstanceId(item);
			int k = IndexOf(item.type);
			if (Main.netMode == NetmodeID.SinglePlayer) {
				if (k >= 0 && ownerIds[k] == 0UL) {
					ClaimCanonicalOwner(k, item.type, id);
				}
				else {
					MarkObtained(item.type);
				}
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient && (!Obtained(item.type) || (k >= 0 && ownerIds[k] == 0UL))) {
				ModContent.GetInstance<ArtifactPickupPacket>().Send(item.type, id);
			}
			player.GetModPlayer<ResearchPlayer>().FoundArtifact(item.type);
		}
	}

	/// <summary>
	/// Enforces the one-per-world Artifact anti-duplication security check immediately when a player enters a world
	/// (<see cref="OnEnterWorld"/>) and once a second on client-private banks/cursor in multiplayer.
	/// </summary>
	public sealed class ArtifactPlayer : ModPlayer
	{
		public override void OnEnterWorld() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				ArtifactSystem.AuditWorldAndPlayers(enteringPlayerWhoAmI: Player.whoAmI);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				EnforceAndReportMultiplayerEntry();
			}
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || Main.netMode != NetmodeID.MultiplayerClient || Main.GameUpdateCount % 60 != 0) {
				return;
			}
			EnforceLocalDuplicatesAndMismatches();
		}

		private void EnforceAndReportMultiplayerEntry() {
			int n = ArtifactSystem.Names.Length;
			Span<ulong> heldIds = stackalloc ulong[n];
			DeduplicateLocalSlots(heldIds);

			for (int k = 0; k < n; k++) {
				if (heldIds[k] == 0UL) {
					continue;
				}
				ulong worldOwner = ArtifactSystem.GetOwnerId(k);
				if (worldOwner != 0UL && heldIds[k] != worldOwner) {
					ArtifactSystem.PurgeAllOfKindOnLocalClient(Player, k);
					continue;
				}
				ModContent.GetInstance<ArtifactEnterAuditPacket>().Send((byte)k, heldIds[k]);
			}
		}

		private void EnforceLocalDuplicatesAndMismatches() {
			int n = ArtifactSystem.Names.Length;
			Span<ulong> heldIds = stackalloc ulong[n];
			DeduplicateLocalSlots(heldIds);
			for (int k = 0; k < n; k++) {
				ulong worldOwner = ArtifactSystem.GetOwnerId(k);
				if (heldIds[k] != 0UL && worldOwner != 0UL && heldIds[k] != worldOwner) {
					ArtifactSystem.PurgeAllOfKindOnLocalClient(Player, k);
				}
			}
		}

		private void DeduplicateLocalSlots(Span<ulong> firstSeenIds) {
			ScanArrLocal(Player.inventory, firstSeenIds, ArtifactSystem.CursorMirrorSlot);   // the cursor is scanned below
			ScanArrLocal(Player.armor, firstSeenIds);
			ScanArrLocal(Player.miscEquips, firstSeenIds);
			int more = StowedItems.Of(Player, ArtifactSystem.stowed);
			for (int k = 0; k < more; k++) {
				ScanArrLocal(ArtifactSystem.stowed[k], firstSeenIds);
			}
			ScanSlotLocal(Player.trashItem, firstSeenIds);
			ScanSlotLocal(Main.mouseItem, firstSeenIds);
			ScanArrLocal(Player.bank?.item, firstSeenIds);
			ScanArrLocal(Player.bank2?.item, firstSeenIds);
			ScanArrLocal(Player.bank3?.item, firstSeenIds);
			ScanArrLocal(Player.bank4?.item, firstSeenIds);
		}

		private static void ScanArrLocal(Item[] arr, Span<ulong> firstSeenIds, int skip = -1) {
			if (arr == null) {
				return;
			}
			for (int i = 0; i < arr.Length; i++) {
				if (i != skip) {
					ScanSlotLocal(arr[i], firstSeenIds);
				}
			}
		}

		private static void ScanSlotLocal(Item it, Span<ulong> firstSeenIds) {
			if (it == null || it.IsAir || !ArtifactSystem.IsArtifact(it)) {
				return;
			}
			int k = ArtifactSystem.IndexOf(it.type);
			if (k < 0 || k >= firstSeenIds.Length) {
				return;
			}
			ulong id = ArtifactSystem.EnsureInstanceId(it);
			if (firstSeenIds[k] != 0UL) {
				int t = it.type;
				it.TurnToAir();
				ArtifactSystem.NotifyVanished(t);
				return;
			}
			firstSeenIds[k] = id;
		}
	}

	/// <summary>The artifacts' rarity: a slow shimmer between jade and gold (allocation-free: two colours and a sine).</summary>
	public sealed class ArtifactRarity : ModRarity
	{
		private static readonly Color Jade = new(126, 230, 160), Gold = new(255, 211, 92);

		public override Color RarityColor => Color.Lerp(Jade, Gold, (MathF.Sin(Main.GlobalTimeWrappedHourly * 2.4f) + 1f) * 0.5f);

		public static Color Tint => Color.Lerp(Jade, Gold, (MathF.Sin(Main.GlobalTimeWrappedHourly * 2.4f) + 1f) * 0.5f);
	}

	/// <summary>Per-entity Artifact item metadata (<see cref="InstanceId"/>), tooltip tag, single-accessory rule, and pickup hook.</summary>
	public sealed class ArtifactGlobalItem : GlobalItem
	{
		public ulong InstanceId;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => ArtifactSystem.IsArtifact(entity.type);

		public override GlobalItem Clone(Item from, Item to) {
			ArtifactGlobalItem copy = (ArtifactGlobalItem)base.Clone(from, to);
			copy.InstanceId = InstanceId;
			return copy;
		}

		public override void OnCreated(Item item, ItemCreationContext context) {
			ArtifactSystem.EnsureInstanceId(item);
		}

		public override void SaveData(Item item, TagCompound tag) {
			if (InstanceId != 0UL) {
				tag["InstanceId"] = unchecked((long)InstanceId);
			}
		}

		public override void LoadData(Item item, TagCompound tag) {
			if (tag.ContainsKey("InstanceId")) {
				InstanceId = unchecked((ulong)tag.GetLong("InstanceId"));
			}
			if (InstanceId == 0UL) {
				InstanceId = ArtifactSystem.NextInstanceId();
			}
		}

		public override void NetSend(Item item, BinaryWriter writer) {
			writer.Write(InstanceId);
		}

		public override void NetReceive(Item item, BinaryReader reader) {
			InstanceId = reader.ReadUInt64();
		}

		public override void ModifyTooltips(Item item, List<TooltipLine> tooltips) {
			int at = tooltips.FindIndex(static l => l.Mod == "Terraria" && l.Name == "ItemName");
			TooltipLine tag = new(Mod, "ArtifactTag", Language.GetTextValue("Mods.Cogpunk.Artifacts.Tag")) { OverrideColor = ArtifactRarity.Tint };
			tooltips.Insert(at >= 0 ? at + 1 : 0, tag);
			if (item.accessory) {
				tooltips.Add(new TooltipLine(Mod, "ArtifactOneWorn", Language.GetTextValue("Mods.Cogpunk.Artifacts.OneAccessory")) {
					OverrideColor = new Color(190, 190, 200),
				});
			}
			if (item.ModItem is IArtifactArmor) {
				tooltips.Add(new TooltipLine(Mod, "ArtifactAnySet", Language.GetTextValue("Mods.Cogpunk.Artifacts.AnySet")) {
					OverrideColor = new Color(190, 190, 200),
				});
			}
		}

		public override bool CanEquipAccessory(Item item, Player player, int slot, bool modded) {
			if (!item.accessory) {
				return true;
			}
			for (int i = 3; i < 10 && i < player.armor.Length; i++) {
				if (!modded && i == slot) {
					continue;
				}
				if (WornElsewhere(player.armor[i], item)) {
					return false;
				}
			}
			if (Main.CurrentPlayer != player) {
				return true;
			}
			ModAccessorySlotPlayer slots = player.GetModPlayer<ModAccessorySlotPlayer>();
			AccessorySlotLoader loader = LoaderManager.Get<AccessorySlotLoader>();
			for (int k = 0; k < slots.SlotCount; k++) {
				if (modded && k == slot) {
					continue;
				}
				if (WornElsewhere(loader.Get(k, player).FunctionalItem, item)) {
					return false;
				}
			}
			return true;
		}

		private static bool WornElsewhere(Item other, Item item) =>
			other != null && !other.IsAir && !ReferenceEquals(other, item) && ArtifactSystem.IsArtifact(other);

		public override bool OnPickup(Item item, Player player) {
			ArtifactSystem.OnPickedUp(player, item);
			return true;
		}

		// On the ground (0.16.0): it floats (ItemNoGravity, ArtifactSystem.PostSetupContent), bobbing a whole art pixel, at
		// full brightness, lighting its spot and shedding sparks of the artifacts' jade and gold, inside its aura (ArtifactAura:
		// the bloom under it and the scene filter that bends the light round it).

		public const int SparkOneIn = 6;

		public override Color? GetAlpha(Item item, Color lightColor) => Color.White;

		public override void Update(Item item, ref float gravity, ref float maxFallSpeed) {
			Lighting.AddLight(item.Center, 0.55f, 0.62f, 0.36f);
			if (Main.dedServ || !Main.rand.NextBool(SparkOneIn) || !Core.Configs.CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 at = item.Center + new Vector2(Main.rand.NextFloat(-16f, 16f), Main.rand.NextFloat(-10f, 12f));
			if (SafeSpawn.TryNewDust(at, 0, 0, Main.rand.NextBool() ? DustID.GemEmerald : DustID.GoldFlame, out Dust d)) {
				d.velocity = new Vector2(0f, -Main.rand.NextFloat(0.4f, 1.2f));
				d.noGravity = true;
				d.scale = Main.rand.NextFloat(0.7f, 1.1f);
			}
		}

		public override bool PreDrawInWorld(Item item, Microsoft.Xna.Framework.Graphics.SpriteBatch spriteBatch, Color lightColor, Color alphaColor,
			ref float rotation, ref float scale, int whoAmI) {
			Vector2 centre = item.Center - Main.screenPosition;
			centre = new Vector2(MathF.Round(centre.X), MathF.Round(centre.Y) + ArtifactAura.Bob(whoAmI));
			Main.instance.LoadItem(item.type);
			Microsoft.Xna.Framework.Graphics.Texture2D look = (item.ModItem as IArtifactLook)?.LookTexture();
			Microsoft.Xna.Framework.Graphics.Texture2D t = look ?? Terraria.GameContent.TextureAssets.Item[item.type].Value;
			Rectangle frame = look == null && Main.itemAnimations[item.type] != null ? Main.itemAnimations[item.type].GetFrame(t, Main.itemFrameCounter[whoAmI]) : t.Frame();
			spriteBatch.Draw(t, centre, frame, Color.White, 0f, frame.Size() * 0.5f, 1f, Microsoft.Xna.Framework.Graphics.SpriteEffects.None, 0f);
			return false;
		}
	}

	public sealed class ArtifactDropRule : IItemDropRule
	{
		public readonly int ItemType;
		public readonly int Denominator;
		private readonly Func<DropAttemptInfo, bool> test;

		public List<IItemDropRuleChainAttempt> ChainedRules { get; } = new();

		public ArtifactDropRule(int itemType, int denominator, Func<DropAttemptInfo, bool> test = null) {
			ItemType = itemType;
			Denominator = Math.Max(1, denominator);
			this.test = test;
		}

		public bool CanDrop(DropAttemptInfo info) => !info.IsInSimulation && ArtifactSystem.Available(ItemType) && (test == null || test(info));

		public ItemDropAttemptResult TryDroppingItem(DropAttemptInfo info) {
			int roll = info.player != null ? info.player.RollLuck(Denominator) : info.rng.Next(Denominator);
			if (roll != 0) {
				return new ItemDropAttemptResult { State = ItemDropAttemptResultState.FailedRandomRoll };
			}
			CommonCode.DropItem(info, ItemType, 1);
			ArtifactSystem.MarkDropped(ItemType);
			return new ItemDropAttemptResult { State = ItemDropAttemptResultState.Success };
		}

		public void ReportDroprates(List<DropRateInfo> drops, DropRateInfoChainFeed ratesInfo) {
			// secret: not listed
		}
	}

	/// <summary>Client -> Server: an artifact was picked up; claims canonical world ownership if unclaimed and sets the world flag.</summary>
	public sealed class ArtifactPickupPacket : CogpunkPacket
	{
		public void Send(int type, ulong instanceId) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(type);
			packet.Write(instanceId);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int type = reader.ReadInt32();
			ulong instanceId = reader.ReadUInt64();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			int k = ArtifactSystem.IndexOf(type);
			if (k >= 0) {
				if (ArtifactSystem.GetOwnerId(k) == 0UL && instanceId != 0UL) {
					ArtifactSystem.ClaimCanonicalOwner(k, type, instanceId);
				}
				else {
					ArtifactSystem.MarkObtained(type);
				}
			}
		}
	}

	/// <summary>Client -> Server on world entry: verifies whether an artifact carried onto the server collides with an older
	/// existing artifact in the world (chests, racks, ground, earlier players, or canonical <c>ownerIds</c>).</summary>
	public sealed class ArtifactEnterAuditPacket : CogpunkPacket
	{
		public void Send(byte artifactIdx, ulong instanceId) {
			if (Main.netMode != NetmodeID.MultiplayerClient || instanceId == 0UL) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(artifactIdx);
			packet.Write(instanceId);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			byte artifactIdx = reader.ReadByte();
			ulong instanceId = reader.ReadUInt64();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			if (artifactIdx >= ArtifactSystem.Types.Count || instanceId == 0UL) {
				return;
			}

			int itemType = ArtifactSystem.Types[artifactIdx];
			ulong worldOwner = ArtifactSystem.GetOwnerId(artifactIdx);
			bool existsElsewhere = ArtifactSystem.ExistsInWorldOutsidePlayer(artifactIdx, excludePlayer: sender);

			if (existsElsewhere || (worldOwner != 0UL && worldOwner != instanceId)) {
				ModContent.GetInstance<ArtifactPurgeClientPacket>().SendToClient(sender, artifactIdx);
				return;
			}

			if (worldOwner == 0UL && itemType > 0) {
				ArtifactSystem.ClaimCanonicalOwner(artifactIdx, itemType, instanceId);
			}
		}
	}

	/// <summary>Server -> Client: instructs a joining client to vanish a duplicate/foreign-world artifact copy immediately.</summary>
	public sealed class ArtifactPurgeClientPacket : CogpunkPacket
	{
		public void SendToClient(int toClient, byte artifactIdx) {
			if (Main.netMode != NetmodeID.Server || toClient < 0 || toClient >= Main.maxPlayers) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(artifactIdx);
			packet.Send(toClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			byte artifactIdx = reader.ReadByte();
			if (Main.netMode != NetmodeID.MultiplayerClient || Main.LocalPlayer == null) {
				return;
			}
			ArtifactSystem.PurgeAllOfKindOnLocalClient(Main.LocalPlayer, artifactIdx);
		}
	}

	public sealed class ArtifactGlobalNPC : GlobalNPC
	{
		public const int GlaiveOdds = 100;

		public override void ModifyGlobalLoot(GlobalLoot globalLoot) {
			int glaive = ModContent.ItemType<Bosses.Jadey.Weapons.JadeCursedGlaives>();
			globalLoot.Add(new ArtifactDropRule(glaive, GlaiveOdds, static info => PetrifiedEnemy(info.npc)));
		}

		private static bool PetrifiedEnemy(NPC npc) {
			return npc != null && !npc.SpawnedFromStatue && Core.Combat.CritKillSlowMotion.Counts(npc) && Gems.JadeCurseNPC.Petrified(npc);
		}
	}
}
