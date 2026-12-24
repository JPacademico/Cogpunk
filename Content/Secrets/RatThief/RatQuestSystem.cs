using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Dungeon;
using Cogpunk.Content.Dungeon.Weapons;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.RatThief
{
	/// <summary>
	/// Cogpunk's first secret quest chain (0.29.0, user, 2026-12-08: "add the first secret quest chain for our mod, one part on pre
	/// hardmode, and last part on hardmode"). Part one, <b>Loot Stolen</b>; part two, <b>The King</b> (0.67.0), is the Rat Fever's
	/// (<see cref="RatFever.RatFeverInvasion"/>): it is unlocked here, <see cref="RatKingUnlocked"/>, and its king gives back what is in
	/// the rat's <see cref="Stash"/>.
	/// <list type="bullet">
	/// <item><b>The note</b> ("the player has to find a rat note inside a dungeon chest and use it ... only one chest on the world
	/// can spawn a rat note and the chest that has it cant have any other item just the note, it also has to be a normal locked
	/// dungeon chest (not a biome keylocked chest)"): one Locked Gold Chest of the Dungeon (<c>TileID.Containers</c> style 2;
	/// the biome chests are other styles) still holding its world-generation loot (<see cref="IsNoteCandidate"/>) is emptied and
	/// gets the <see cref="RatNote"/> alone. New worlds: a pass after "Final Cleanup"; older worlds: once, on their first tick,
	/// among the chests nobody has unlocked yet (unlocking turns one into an ordinary Gold Chest). On the first tick after
	/// generation the chest is swept once more, so loot another pass slipped in after ours goes (<see cref="NoteSealedFlagName"/>).
	/// </item>
	/// <item><b>Unlocking</b>: reading the note (<see cref="RatNote"/>) unlocks the quest for the world (<see cref="Unlock"/>); every
	/// character finds it in the Secrets tab of their research.</item>
	/// <item><b>The lure</b> ("set up a chest with at least 1 pratinum of value inside it (in coin or in item value) and be invisible
	/// close to it ... every player on a 20 block area arround the chest must be"): every <see cref="CheckEvery"/> ticks the
	/// server looks for a chest worth <see cref="BaitValue"/> or more (<see cref="Worth"/>: each item at its sell price, which
	/// is a coin's face value) with at least one player within <see cref="LureRange"/> and every player there hidden (<see
	/// cref="IsHidden"/>: the Invisibility buff, or vanilla's stealth from Shroomite or Vortex armor or the Psycho Knife).
	/// Held for <see cref="LureTicks"/>, the lure brings the <see cref="RatThief"/> digging out of the floor beside the chest
	/// (<see cref="TrySendRat"/>), one at a time, <see cref="CooldownTicks"/> after the last one left.</item>
	/// <item><b>The end</b>: hit him and he swears, digs away and leaves 5 platinum coins: the quest is done (<see cref="Complete"/>),
	/// The Rat King unlocked. Leave him alone 8 s and he takes the chest's most valuable item into his <see cref="Stash"/> and
	/// digs away; the lure can be set again.</item>
	/// </list>
	/// Flags by name (<see cref="WorldFlagSystem"/>, sent with the world data); the note's chest and the stash saved by name.
	/// </summary>
	public sealed class RatQuestSystem : ModSystem
	{
		public const string UnlockedFlagName = "LootStolenUnlocked", DoneFlagName = "LootStolenDone", RatKingFlagName = "RatKingUnlocked";
		public const string NoteTriedFlagName = "RatNoteTried", NoteSealedFlagName = "RatNoteSealed";
		public const long BaitValue = 1_000_000;           // "at least 1 pratinum of value": copper
		public const float LureRange = 20f * 16f;          // "every player on a 20 block area arround the chest"
		public const int CheckEvery = 30;
		public const int LureTicks = 180;                  // the lure holds 3 s before he comes (my call)
		public const int CooldownTicks = 20 * 60;          // after a rat leaves, before the next (my call)
		public const int NoSpotCooldownTicks = 5 * 60;     // no floor to dig out of beside the chest: look again later
		public const float HiddenStealth = 0.25f;          // vanilla's stealth (1 seen .. 0 unseen): at or under this, hidden
		public const int StashMax = 40;
		public const int SpotMin = 4, SpotMax = 8;         // tiles from the chest's side to where he digs out (a short sneak)
		public const int SpotRows = 2;                     // rows over and under the chest's floor tried

		/// <summary>The Dungeon's Locked Gold Chest loot (decompiled <c>WorldGen.MakeDungeon</c>: Muramasa, Cobalt Shield, Aqua
		/// Scepter or the remix's Bubble Gun, Blue Moon, Magic Missile, Valor, Handgun): one of them marks a chest nobody opened.</summary>
		private static readonly int[] DungeonLoot = { ItemID.Muramasa, ItemID.CobaltShield, ItemID.AquaScepter, ItemID.BubbleGun,
			ItemID.BlueMoon, ItemID.MagicMissile, ItemID.Valor, ItemID.Handgun };

		private static int unlockedFlag = -1, doneFlag = -1, ratKingFlag = -1, noteTriedFlag = -1, noteSealedFlag = -1;
		private static Point noteChest;                    // the note chest's top-left tile; (0, 0): none recorded
		private static readonly List<Item> stash = new();
		private static readonly Vector2[] seen = new Vector2[Main.maxPlayers];
		private static readonly bool[] hidden = new bool[Main.maxPlayers];
		private static int baitChest = -1, lure, cooldown, ratIndex = -1;
		private static bool noteChecked;

		public static bool Unlocked => WorldFlagSystem.Get(unlockedFlag);
		public static bool Done => WorldFlagSystem.Get(doneFlag);
		public static bool RatKingUnlocked => WorldFlagSystem.Get(ratKingFlag);
		public static bool Active => Unlocked && !Done;
		/// <summary>What the rat has carried off (server; saved), for The Rat King.</summary>
		public static IReadOnlyList<Item> Stash => stash;

		public override void Load() {
			unlockedFlag = WorldFlagSystem.Register(UnlockedFlagName);
			doneFlag = WorldFlagSystem.Register(DoneFlagName);
			ratKingFlag = WorldFlagSystem.Register(RatKingFlagName);
			noteTriedFlag = WorldFlagSystem.Register(NoteTriedFlagName);
			noteSealedFlag = WorldFlagSystem.Register(NoteSealedFlagName);
		}

		public override void Unload() {
			unlockedFlag = doneFlag = ratKingFlag = noteTriedFlag = noteSealedFlag = -1;
			stash.Clear();
		}

		public override void ClearWorld() {
			noteChest = Point.Zero;
			stash.Clear();
			baitChest = ratIndex = -1;
			lure = cooldown = 0;
			noteChecked = false;
		}

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new RatNotePass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			WorldFlagSystem.Flag(noteTriedFlag) = true;    // the pass has had its go (a world with no candidate never retries)
		}

		public override void SaveWorldData(TagCompound tag) {
			if (noteChest != Point.Zero) {
				tag["ratNoteChestX"] = noteChest.X;
				tag["ratNoteChestY"] = noteChest.Y;
			}
			if (stash.Count > 0) {
				var list = new List<TagCompound>(stash.Count);
				foreach (Item item in stash) {
					if (item != null && !item.IsAir) {
						list.Add(ItemIO.Save(item));
					}
				}
				tag["ratStash"] = list;
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			noteChest = Point.Zero;
			if (tag.ContainsKey("ratNoteChestX")) {
				Point p = new(tag.GetInt("ratNoteChestX"), tag.GetInt("ratNoteChestY"));
				if (TileSafety.InWorld(p.X, p.Y, TileSafety.EditMargin)) {
					noteChest = p;
				}
			}
			stash.Clear();
			IList<TagCompound> saved = tag.GetList<TagCompound>("ratStash");
			if (saved != null) {
				for (int i = 0; i < saved.Count && stash.Count < StashMax; i++) {
					try {
						Item item = ItemIO.Load(saved[i]);
						if (item != null && !item.IsAir) {
							stash.Add(item);
						}
					}
					catch (Exception e) {
						SafeLog.Error("RatQuest.StashLoad", e);
					}
				}
			}
		}

		// The note

		/// <summary>An untouched Locked Gold Chest of the Dungeon: the style-2 chest (not a biome chest), Dungeon wall behind it, no
		/// name (worldgen chests have none), one of the Dungeon's chest items still in it, and nothing that must not be lost (the
		/// Shadow Key vanilla guarantees in one of these chests, another mod's items; Cogpunk's own Bag of Cogs may go).</summary>
		internal static bool IsNoteCandidate(Chest chest) {
			if (chest?.item == null || !string.IsNullOrEmpty(chest.name) || !DungeonChests.IsLockedGold(chest.x, chest.y)
				|| !TileSafety.TryGetTile(chest.x, chest.y, out Tile tile, TileSafety.EditMargin)
				|| tile.WallType >= Main.wallDungeon.Length || !Main.wallDungeon[tile.WallType]) {
				return false;
			}
			int bag = ModContent.ItemType<BagOfCogs>();
			bool loot = false;
			int count = Math.Min(chest.item.Length, Chest.maxItems);
			for (int s = 0; s < count; s++) {
				Item item = chest.item[s];
				if (item == null || item.IsAir) {
					continue;
				}
				if (item.type == ItemID.ShadowKey || (item.ModItem != null && item.type != bag)) {
					return false;
				}
				if (Array.IndexOf(DungeonLoot, item.type) >= 0) {
					loot = true;
				}
			}
			return loot;
		}

		/// <summary>Whether <paramref name="chest"/> holds the Rat Note (other chest passes leave it alone: <c>DungeonChests</c>).</summary>
		public static bool HoldsNote(Chest chest) {
			if (chest?.item == null) {
				return false;
			}
			int note = ModContent.ItemType<RatNote>();
			int count = Math.Min(chest.item.Length, Chest.maxItems);
			for (int s = 0; s < count; s++) {
				if (chest.item[s] != null && chest.item[s].type == note) {
					return true;
				}
			}
			return false;
		}

		/// <summary>World generation or the server: one candidate chest, picked fairly (<paramref name="next"/>: the generator's or
		/// the game's random), emptied and given the note. False when the world has no candidate.</summary>
		internal static bool PlaceNote(Func<int, int> next) {
			int pick = -1, candidates = 0;
			for (int i = 0; i < Main.maxChests; i++) {
				if (IsNoteCandidate(Main.chest[i]) && next(++candidates) == 0) {
					pick = i;
				}
			}
			if (pick < 0) {
				return false;
			}
			Chest chest = Main.chest[pick];
			int count = Math.Min(chest.item.Length, Chest.maxItems);
			for (int s = 0; s < count; s++) {
				chest.item[s] ??= new Item();
				chest.item[s].TurnToAir();
			}
			chest.item[0].SetDefaults(ModContent.ItemType<RatNote>());
			noteChest = new Point(chest.x, chest.y);
			SafeLog.Info("RatQuest.Note", $"Rat Note: in the Locked Gold Chest at ({chest.x}, {chest.y}), one of {candidates}.");
			return true;
		}

		/// <summary>Server, once a world session: an older world gets its note; a new one's note chest is swept of anything a later
		/// pass put in beside the note (once, before anyone can have opened it).</summary>
		private static void CheckNote() {
			noteChecked = true;
			bool changed = false;
			if (!WorldFlagSystem.Get(noteTriedFlag)) {
				WorldFlagSystem.Flag(noteTriedFlag) = true;
				WorldFlagSystem.Flag(noteSealedFlag) = true;     // placed just now: nothing else in it
				PlaceNote(Main.rand.Next);
				changed = true;
			}
			if (!WorldFlagSystem.Get(noteSealedFlag)) {
				WorldFlagSystem.Flag(noteSealedFlag) = true;
				changed = true;
				int index = noteChest == Point.Zero ? -1 : Chest.FindChest(noteChest.X, noteChest.Y);
				if (index >= 0 && index < Main.maxChests && HoldsNote(Main.chest[index])) {
					Chest chest = Main.chest[index];
					int note = ModContent.ItemType<RatNote>();
					int count = Math.Min(chest.item.Length, Chest.maxItems);
					for (int s = 0; s < count; s++) {
						if (chest.item[s] != null && !chest.item[s].IsAir && chest.item[s].type != note) {
							chest.item[s].TurnToAir();
						}
					}
				}
			}
			if (changed && Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		// The quest

		/// <summary>The reader's client: unlocks at once in singleplayer, else asks the server (<see cref="RatNotePacket"/>).</summary>
		public static void RequestUnlock(Player reader) {
			if (reader == null || reader.whoAmI != Main.myPlayer) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Unlock(reader);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<RatNotePacket>().Send();
			}
		}

		/// <summary>Server or singleplayer: the quest is the world's; the chat is told.</summary>
		public static void Unlock(Player reader) {
			if (Main.netMode == NetmodeID.MultiplayerClient || Unlocked) {
				return;
			}
			WorldFlagSystem.Flag(unlockedFlag) = true;
			SyncWorld();
			Announce("Mods.Cogpunk.Secrets.RatThief.Unlocked", reader?.name ?? "");
		}

		/// <summary>Server or singleplayer: the rat was caught; Loot Stolen is done and The Rat King unlocked.</summary>
		public static void Complete() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Done) {
				return;
			}
			WorldFlagSystem.Flag(doneFlag) = true;
			WorldFlagSystem.Flag(ratKingFlag) = true;
			SyncWorld();
			Announce("Mods.Cogpunk.Secrets.RatThief.Done", "");
			Announce("Mods.Cogpunk.Secrets.RatThief.RatKing", "");
		}

		/// <summary>Server: what the rat carried off, kept for The Rat King (the oldest goes past <see cref="StashMax"/>).</summary>
		internal static void AddToStash(Item item) {
			if (item == null || item.IsAir) {
				return;
			}
			if (stash.Count >= StashMax) {
				stash.RemoveAt(0);
			}
			stash.Add(item);
		}

		/// <summary>Server: the rat has gone; the lure may work again after <see cref="CooldownTicks"/>.</summary>
		internal static void RatLeft() {
			ratIndex = -1;
			cooldown = CooldownTicks;
			lure = 0;
			baitChest = -1;
		}

		/// <summary>Server or singleplayer (0.67.0): the Rat King is dead: everything the thief carried off drops where he fell, each stack as
		/// it was taken. What finds no free item slot stays in the stash.</summary>
		internal static void ReturnStash(NPC king) {
			if (Main.netMode == NetmodeID.MultiplayerClient || king == null || stash.Count == 0) {
				return;
			}
			bool any = false;
			for (int k = stash.Count - 1; k >= 0; k--) {
				if (stash[k] == null || stash[k].IsAir || SafeSpawn.TryNewItem(king.GetSource_Loot(), king.Hitbox, stash[k], out _)) {
					any |= stash[k] != null && !stash[k].IsAir;
					stash.RemoveAt(k);
				}
			}
			if (any) {
				Announce("Mods.Cogpunk.Secrets.RatThief.StashBack", "");
			}
		}

		private static void SyncWorld() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		internal static void Announce(string key, string arg) {
			Color colour = new(223, 185, 78);
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key, NetworkText.FromLiteral(arg)), colour);
			}
			else {
				Main.NewText(Language.GetTextValue(key, arg), colour);
			}
		}

		// The lure

		/// <summary>An item's worth in copper: its sell price (a fifth of its value, vanilla's), so a coin counts at its face value.</summary>
		public static long Worth(Item item) => item == null || item.IsAir || item.value <= 0 ? 0L : (long)item.value / 5L * Math.Max(1, item.stack);

		/// <summary>What a chest holds, in copper (capped once it passes <see cref="BaitValue"/>).</summary>
		public static long ChestWorth(Chest chest) {
			if (chest?.item == null) {
				return 0L;
			}
			long sum = 0L;
			int count = Math.Min(chest.item.Length, Chest.maxItems);
			for (int s = 0; s < count && sum < BaitValue; s++) {
				sum += Worth(chest.item[s]);
			}
			return sum;
		}

		/// <summary>Unseen: the Invisibility buff (<c>Player.invis</c>, set from the synced buffs on every side), or vanilla's
		/// stealth (Shroomite or Vortex armor, the Psycho Knife; <c>Player.stealth</c>, synced by the owner) nearly gone.</summary>
		public static bool IsHidden(Player player) => player.invis || player.stealth <= HiddenStealth;

		public static bool RatAlive() {
			if (ratIndex < 0 || ratIndex >= Main.maxNPCs) {
				return false;
			}
			NPC npc = Main.npc[ratIndex];
			if (npc.active && npc.type == ModContent.NPCType<RatThief>()) {
				return true;
			}
			ratIndex = -1;
			return false;
		}

		/// <summary>Server or singleplayer, every tick: the note's one-time checks, then the lure.</summary>
		public override void PostUpdateWorld() {
			if (!noteChecked) {
				CheckNote();
			}
			if (cooldown > 0) {
				cooldown--;
			}
			if (!Active) {
				baitChest = -1;
				lure = 0;
				return;
			}
			if (Main.GameUpdateCount % CheckEvery != 0) {
				return;
			}
			if (cooldown > 0 || RatAlive()) {
				baitChest = -1;
				lure = 0;
				return;
			}
			int chest = FindBait();
			if (chest < 0 || chest != baitChest) {
				baitChest = chest;
				lure = 0;
				return;
			}
			lure += CheckEvery;
			if (lure >= LureTicks) {
				lure = 0;
				if (!TrySendRat(chest)) {
					cooldown = NoSpotCooldownTicks;
				}
			}
		}

		/// <summary>The first chest worth the bait with someone hidden near it and nobody seen near it; -1: none. One pass over
		/// the players into fixed arrays, then one over the chests (a distance test each; the worth only for chests in range).</summary>
		private static int FindBait() {
			int players = 0;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost || players >= seen.Length) {
					continue;
				}
				seen[players] = player.Center;
				hidden[players] = IsHidden(player);
				players++;
			}
			if (players == 0) {
				return -1;
			}
			float range2 = LureRange * LureRange;
			for (int i = 0; i < Main.maxChests; i++) {
				Chest chest = Main.chest[i];
				if (chest == null) {
					continue;
				}
				Vector2 centre = new((chest.x + 1) * 16f, (chest.y + 1) * 16f);
				bool someone = false, spotted = false;
				for (int p = 0; p < players && !spotted; p++) {
					if (Vector2.DistanceSquared(seen[p], centre) <= range2) {
						someone = true;
						spotted = !hidden[p];
					}
				}
				if (someone && !spotted && ChestWorth(chest) >= BaitValue) {
					return i;
				}
			}
			return -1;
		}

		/// <summary>Server: the rat digs out of the floor <see cref="SpotMin"/>-<see cref="SpotMax"/> tiles beside chest
		/// <paramref name="index"/> (the nearest spot with a solid floor, two free tiles over it and a walkable floor back to the
		/// chest). False when there is no such spot.</summary>
		private static bool TrySendRat(int index) {
			if (index < 0 || index >= Main.maxChests || Main.chest[index] is not Chest chest) {
				return false;
			}
			if (!FindDigSpot(chest, out int column, out int floor)) {
				return false;
			}
			int type = ModContent.NPCType<RatThief>();
			// x: the centre; y: the bottom (vanilla's NewNPC), a whole body under the floor: he rises out of it (RatThief.OnSpawn)
			if (!SafeSpawn.TryNewNPC(Entity.GetSource_NaturalSpawn(), column * 16 + 8, floor * 16 + RatThief.Height, type, out NPC rat,
				ai2: index + 1, ai3: floor)) {
				return false;
			}
			ratIndex = rat.whoAmI;
			return true;
		}

		/// <summary>The floor row the chest stands on is <c>chest.y + 2</c>; columns out from either side, then a row up and down.</summary>
		internal static bool FindDigSpot(Chest chest, out int column, out int floor) {
			column = floor = 0;
			int baseFloor = chest.y + 2;
			for (int d = SpotMin; d <= SpotMax; d++) {
				for (int side = 0; side < 2; side++) {
					int x = side == 0 ? chest.x - d : chest.x + 1 + d;
					for (int r = 0; r <= SpotRows * 2; r++) {
						int y = baseFloor + (r % 2 == 0 ? r / 2 : -(r + 1) / 2);
						if (CanStand(x, y) && WalkableTo(x, y, side == 0 ? chest.x - 1 : chest.x + 2)) {
							column = x;
							floor = y;
							return true;
						}
					}
				}
			}
			return false;
		}

		/// <summary>A solid floor at (x, y) (not a platform: he digs out of it) and two free tiles over it.</summary>
		internal static bool CanStand(int x, int y) {
			if (!TileSafety.TryGetTile(x, y, out Tile floor, TileSafety.EditMargin) || !TileSafety.InWorld(x, y - 2, TileSafety.EditMargin)) {
				return false;
			}
			if (!floor.HasUnactuatedTile || !Main.tileSolid[floor.TileType] || Main.tileSolidTop[floor.TileType]) {
				return false;
			}
			for (int up = 1; up <= 2; up++) {
				Tile t = Main.tile[x, y - up];
				if ((t.HasUnactuatedTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) || t.LiquidAmount > 128) {
					return false;
				}
			}
			return true;
		}

		/// <summary>Every column from <paramref name="x"/> to <paramref name="to"/> has a floor within a step of row <paramref
		/// name="y"/> and room over it (a capped walk: at most <see cref="SpotMax"/> + 3 columns).</summary>
		private static bool WalkableTo(int x, int y, int to) {
			int step = to > x ? 1 : -1;
			int row = y;
			for (int cx = x, n = 0; cx != to + step && n <= SpotMax + 3; cx += step, n++) {
				if (CanStand(cx, row)) {
					continue;
				}
				if (CanStand(cx, row - 1)) {
					row--;
				}
				else if (CanStand(cx, row + 1)) {
					row++;
				}
				else {
					return false;
				}
			}
			return true;
		}
	}

	/// <summary>Puts the Rat Note in one of the Dungeon's untouched Locked Gold Chests (<see cref="RatQuestSystem.PlaceNote"/>).</summary>
	internal sealed class RatNotePass : SafeGenPass
	{
		public RatNotePass() : base("Cogpunk: Rat Note", 0.1) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.RatNote");
			if (!RatQuestSystem.PlaceNote(WorldGen.genRand.Next)) {
				SafeLog.Warn("RatQuest.NoChest", "Rat Note: no untouched Locked Gold Chest in the Dungeon.");
			}
		}
	}

	/// <summary>Client -> server: "I read the Rat Note." Checked: the sender alive and in the world.</summary>
	public sealed class RatNotePacket : CogpunkPacket
	{
		public void Send() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			Begin().Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			Player player = Main.player[sender];
			if (!player.active) {
				return;
			}
			RatQuestSystem.Unlock(player);
		}
	}
}
