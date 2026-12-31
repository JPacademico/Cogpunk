using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Secrets.Generation;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using L = Cogpunk.Content.Secrets.Generation.FundamentalRuinsLayout;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>
	/// "The Puzzling Altar", the Fundamental Ruins' secret quest (0.102.0, user, 2026-12-31: "add a new secret quest to the fundamental ruins area. It should be unlocked when the player finds the "puzzling altar" a interactable that opens
	/// a menu were the player have to finish off a Jigsaw puzzle of a runic drawing, but theres only one piece on the table and the players have to find the other 4 pieces scattered arround the ruins. one has 1% chance to frop from ruins
	/// enemies (elites have more), one is floating underwater, one is teleporting arround inside the ruins every 5 seconds (4 possible places), and one is inside the ruin chest. Once completed the table turns into runic dust and rewards a
	/// secret node called "Knowledge lost in time"").
	/// <para><b>The world's, not a player's</b>: which pieces lie on the altar (<see cref="Laid"/>) and which are where they belong (<see cref="Placed"/>) are two bytes the server keeps, saves and sends; whoever opens the altar sees the
	/// same table. Where a loose piece lies on it, and how it is turned, is each player's own affair.</para>
	/// <para><b>The four that are missing</b> are items (<see cref="RunicPiece"/>) until somebody who carries them comes to the altar. None can be lost: as long as a piece isn't on the altar and nobody in the world carries it, it is where it
	/// was found, or can be found there again. The sleeping one floats in the drowned crypt, the sleepless one is at one of its four <see cref="haunts"/> and somewhere else every <see cref="HopTicks"/> ticks; neither is an item or an NPC
	/// before it is touched, so neither can despawn, be pulled in or fill a slot. The server sees who touches them, and tells everybody (<see cref="AltarStatePacket"/>, four bytes).</para>
	/// <para>The altar stands in every world with ruins: it is set down as a world is loaded, new or old (<see cref="PostWorldLoad"/>), on level ground nearest to its place on the map (<see cref="L"/>, the collapsed hall).</para>
	/// </summary>
	public sealed class PuzzlingAltarSystem : ModSystem
	{
		public const int Pieces = AltarArtData.Pieces, All = (1 << Pieces) - 1;
		/// <summary>The pieces by their place in the drawing: the one on the table; the ruins' enemies'; the one that sleeps in the water; the one that doesn't sleep; the one that was locked away.</summary>
		public const int Eye = 0, Night = 1, Sleep = 2, Stone = 3, Song = 4;
		/// <summary>The user's: "teleporting arround inside the ruins every 5 seconds (4 possible places)".</summary>
		public const int HopTicks = 5 * 60, Haunts = 4;
		public const int FindTiles = 14, LookEvery = 30, SyncEvery = 20 * 60;
		public const float NearTiles = 80f;                      // from the ruins' box: nobody nearer, and nothing in them moves
		public const string TextKey = "Mods.Cogpunk.Secrets.PuzzlingAltar.";
		public static readonly Color TextColour = new(198, 189, 255);

		private static int foundFlag = -1, doneFlag = -1;
		private static Point altar;                              // its upper left tile; default: none
		private static byte laid = 1, placed;
		private static Point drowned;                            // tiles
		private static readonly Point[] haunts = new Point[Haunts];
		private static byte haunt, shown;                        // shown: a bit for each of the two that are out there now
		// the server's
		private static int hopIn = HopTicks;
		private static uint toldAt;
		// each client's own
		private static int hopAge = 1000, caughtAge = 1000;
		private static Vector2 from, caughtAt;
		private static byte seenShown;
		private static Asset<Texture2D> halo;

		public static bool Found => foundFlag >= 0 && WorldFlagSystem.Get(foundFlag);
		public static bool Done => doneFlag >= 0 && WorldFlagSystem.Get(doneFlag);
		public static bool Stands => altar != default;
		public static Point Altar => altar;
		public static Vector2 Middle => new(altar.X * 16f + PuzzlingAltarTile.Wide * 8f, altar.Y * 16f + PuzzlingAltarTile.Tall * 8f);

		public static bool Laid(int piece) => piece >= 0 && piece < Pieces && (laid >> piece & 1) != 0;
		public static bool Placed(int piece) => piece >= 0 && piece < Pieces && (placed >> piece & 1) != 0;
		public static int LaidCount => System.Numerics.BitOperations.PopCount((uint)(laid & All));

		/// <summary>The quest log's line: how many pieces lie on the altar, and a word about each that is missing.</summary>
		public static string StatusText {
			get {
				if (Done) {
					return null;
				}
				string text = Language.GetTextValue(TextKey + "Status", LaidCount, Pieces);
				for (int k = 1; k < Pieces; k++) {
					text += Laid(k) ? "" : "\n" + Language.GetTextValue(TextKey + "Hint" + k);
				}
				return text;
			}
		}

		public override void Load() {
			foundFlag = WorldFlagSystem.Register("PuzzlingAltarFound");
			doneFlag = WorldFlagSystem.Register("PuzzlingAltarDone");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			foundFlag = doneFlag = -1;
			halo = null;
		}

		// ---- kept and sent ----------------------------------------------------------------------------------------------------------------------------------------

		public override void ClearWorld() {
			altar = drowned = default;
			(laid, placed, shown, seenShown, haunt) = (1, 0, 0, 0, 0);
			Array.Clear(haunts);
			hopIn = HopTicks;
			hopAge = caughtAge = 1000;
			AltarFinale.Clear();
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Stands) {
				tag["at"] = new[] { altar.X, altar.Y };
			}
			if (!Done && ((laid & ~1) != 0 || placed != 0)) {
				tag["laid"] = laid;
				tag["placed"] = placed;
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			int[] at = tag.ContainsKey("at") ? tag.GetIntArray("at") : null;
			altar = at != null && at.Length == 2 && TileSafety.InWorld(at[0], at[1], TileSafety.EditMargin) ? new Point(at[0], at[1]) : default;
			laid = (byte)((tag.ContainsKey("laid") ? tag.GetByte("laid") : 0) & All | 1);
			placed = (byte)((tag.ContainsKey("placed") ? tag.GetByte("placed") : 0) & laid);
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((short)altar.X);
			writer.Write((short)altar.Y);
			writer.Write((short)drowned.X);
			writer.Write((short)drowned.Y);
			for (int k = 0; k < Haunts; k++) {
				writer.Write((short)haunts[k].X);
				writer.Write((short)haunts[k].Y);
			}
			WriteState(writer);
		}

		public override void NetReceive(BinaryReader reader) {
			altar = ReadPoint(reader);
			drowned = ReadPoint(reader);
			for (int k = 0; k < Haunts; k++) {
				haunts[k] = ReadPoint(reader);
			}
			ReadState(reader);
		}

		private static Point ReadPoint(BinaryReader reader) {
			int x = reader.ReadInt16(), y = reader.ReadInt16();
			return TileSafety.InWorld(x, y) ? new Point(x, y) : default;
		}

		internal static void WriteState(BinaryWriter writer) {
			writer.Write(laid);
			writer.Write(placed);
			writer.Write(shown);
			writer.Write(haunt);
		}

		/// <summary>A client hears how things stand; what has changed since it last did is shown (<see cref="PostUpdateEverything"/>).</summary>
		internal static void ReadState(BinaryReader reader) {
			byte l = reader.ReadByte(), p = reader.ReadByte(), s = reader.ReadByte(), h = reader.ReadByte();
			if (Main.netMode == NetmodeID.Server) {
				return;
			}
			laid = (byte)(l & All | 1);
			placed = (byte)(p & laid);
			shown = s;
			Moved((byte)(h % Haunts));
		}

		/// <summary>Server (or a single player): whatever has changed goes to everybody at once.</summary>
		private static void Tell() {
			toldAt = Main.GameUpdateCount;
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<AltarStatePacket>().Send();
			}
		}

		private static void Say(string key, Color? colour = null) {
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(TextKey + key), colour ?? TextColour);
			}
			else {
				Main.NewText(Language.GetTextValue(TextKey + key), colour ?? TextColour);
			}
		}

		// ---- setting it down --------------------------------------------------------------------------------------------------------------------------------------

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Done || !FundamentalRuinsSystem.Exists) {
				return;
			}
			try {
				Arrange();
			}
			catch (Exception e) {
				SafeLog.Warn("PuzzlingAltar.Load", "The Puzzling Altar couldn't be set up in this world ({0}).", e.Message);
			}
		}

		/// <summary>The server or a single player: the altar stands (or is set down again), and each of the four has its place. Looked for from the map's own spots outward, so an older map's ruins do as well.</summary>
		internal static void Arrange() {
			Rectangle area = FundamentalRuinsSystem.Area;
			Point Cell(float column, float row) => new(area.X + (int)(column * L.Cell), area.Y + (int)(row * L.Cell));
			if (!Stands || !PuzzlingAltarTile.Whole(altar)) {
				Point want = Cell(91f, 38.5f);
				if (!Nearest(want, FitsAltar, out Point at)) {
					altar = default;
					SafeLog.Warn("PuzzlingAltar.NoRoom", "The Puzzling Altar found no level ground in the ruins at ({0}).", area.X + ", " + area.Y);
					return;
				}
				altar = at;
				PuzzlingAltarTile.SetDown(at);
			}
			Point pool = Cell(17.5f, 39.5f);
			drowned = Nearest(pool, InWater, out Point deep) ? deep : Nearest(pool, InAir, out deep) ? deep : altar;
			(float, float)[] halls = { (17f, 13f), (94f, 13f), (56f, 25f), (52f, 51f) };          // the two atria, the gate's hall, the catacombs: far enough apart that nobody can run from one to the next in time
			for (int k = 0; k < Haunts; k++) {
				Point want = Cell(halls[k].Item1, halls[k].Item2);
				haunts[k] = Nearest(want, InAir, out Point at) ? at : want;
			}
			EnsureChest();
			Look(tell: false);
		}

		/// <summary>The spot nearest to <paramref name="want"/> in the ruins' box, the arena apart, that <paramref name="fits"/> likes: ring by ring outward, so it stops as soon as it has one.</summary>
		private static bool Nearest(Point want, Func<int, int, bool> fits, out Point found) {
			Rectangle area = FundamentalRuinsSystem.Area;
			for (int r = 0; r <= Math.Max(area.Width, area.Height); r++) {
				for (int x = want.X - r; x <= want.X + r; x++) {
					bool side = x == want.X - r || x == want.X + r;
					for (int y = want.Y - r; y <= want.Y + r; y += side || r == 0 ? 1 : 2 * r) {
						if (area.Contains(x, y) && !FundamentalRuinsSystem.Arena.Contains(x, y) && fits(x, y)) {
							found = new Point(x, y);
							return true;
						}
					}
				}
			}
			found = default;
			return false;
		}

		private static bool Open(int x, int y, bool wet) =>
			TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) && !(t.HasTile && (Main.tileSolid[t.TileType] || !Main.tileCut[t.TileType])) && (wet ? t.LiquidAmount > 200 && t.LiquidType == LiquidID.Water : t.LiquidAmount == 0);

		private static bool Ground(int x, int y) =>
			TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) && t.HasUnactuatedTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType] && !t.IsHalfBlock && t.Slope == SlopeType.Solid && !Main.tileFrameImportant[t.TileType];

		private static bool Walled(int x, int y) => TileSafety.TryGetTile(x, y, out Tile t) && WallLoader.GetWall(t.WallType) is Ruins.Walls.RuinWall;

		/// <summary>Level ground under all of it, a clear tile on each side and over it, the ruins' own wall behind.</summary>
		private static bool FitsAltar(int x, int y) {
			for (int i = -1; i <= PuzzlingAltarTile.Wide; i++) {
				for (int j = -1; j < PuzzlingAltarTile.Tall; j++) {
					if (!Open(x + i, y + j, wet: false)) {
						return false;
					}
				}
				if (!Ground(x + i, y + PuzzlingAltarTile.Tall)) {
					return false;
				}
			}
			return Walled(x + 2, y + 1);
		}

		/// <summary>Water all round it, five tiles wide and high, and still water over its head.</summary>
		private static bool InWater(int x, int y) {
			for (int i = -2; i <= 2; i++) {
				for (int j = -3; j <= 2; j++) {
					if (!Open(x + i, y + j, wet: true)) {
						return false;
					}
				}
			}
			return true;
		}

		/// <summary>In one of the rooms, clear all round, with something to stand on not far under it.</summary>
		private static bool InAir(int x, int y) {
			for (int i = -1; i <= 1; i++) {
				for (int j = -1; j <= 1; j++) {
					if (!Open(x + i, y + j, wet: false)) {
						return false;
					}
				}
			}
			if (!Walled(x, y)) {
				return false;
			}
			for (int j = 2; j <= 5; j++) {
				if (TileSafety.TryGetTile(x, y + j, out Tile t) && t.HasUnactuatedTile && (Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType])) {
					return t.TileType != TileID.Spikes;
				}
			}
			return false;
		}

		// ---- the one that was locked away -------------------------------------------------------------------------------------------------------------------------

		/// <summary>The ruins' own chest: a Water Chest in their box, the one nearest to the treasury. If somebody has taken it away, it is set down again.</summary>
		private static Chest RuinsChest(out int index) {
			Rectangle area = FundamentalRuinsSystem.Area;
			Point want = new(area.X + 6 * L.Cell, area.Y + 47 * L.Cell);
			index = -1;
			float best = float.MaxValue;
			for (int c = 0; c < Main.maxChests; c++) {
				Chest chest = Main.chest[c];
				if (chest == null || !area.Contains(chest.x, chest.y) || !TileSafety.TryGetTile(chest.x, chest.y, out Tile t) || !t.HasTile || t.TileType != TileID.Containers) {
					continue;
				}
				float far = Vector2.DistanceSquared(want.ToVector2(), new Vector2(chest.x, chest.y)) + (t.TileFrameX / 36 == FundamentalRuinsPass.WaterChestStyle ? 0f : 1e7f);
				if (far < best) {
					(best, index) = (far, c);
				}
			}
			return index >= 0 ? Main.chest[index] : null;
		}

		/// <summary>The server or a single player: the song's piece lies in the chest, unless it is on the altar, somebody has it, or somebody is looking into the chest right now.</summary>
		private static void EnsureChest() {
			if (Laid(Song) || Carried(Song)) {
				return;
			}
			int type = RunicPiece.TypeOf(Song);
			Chest chest = RuinsChest(out int index);
			if (chest == null) {
				Rectangle area = FundamentalRuinsSystem.Area;
				if (Nearest(new Point(area.X + 6 * L.Cell, area.Y + 47 * L.Cell + 1), static (x, y) => Open(x, y, false) && Open(x + 1, y, false) && Open(x, y - 1, false) && Open(x + 1, y - 1, false) && Ground(x, y + 1) && Ground(x + 1, y + 1) && Walled(x, y), out Point at)) {
					index = WorldGen.PlaceChest(at.X, at.Y, TileID.Containers, false, FundamentalRuinsPass.WaterChestStyle);
				}
				if (index < 0 || index >= Main.maxChests || Main.chest[index] == null) {
					laid |= 1 << Song;                                          // no chest, and no room for one: the altar has it, or nobody could ever finish
					SafeLog.Warn("PuzzlingAltar.NoChest", "The ruins have no chest and no room for one at ({0}): its piece lies on the altar.", at.X + ", " + at.Y);
					return;
				}
				chest = Main.chest[index];
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendTileSquare(-1, chest.x, chest.y, 2, 2);
				}
			}
			int free = -1;
			for (int k = 0; k < chest.item.Length; k++) {
				if (chest.item[k] != null && chest.item[k].type == type) {
					return;                                                     // it is where it should be
				}
				free = free < 0 && (chest.item[k] == null || chest.item[k].IsAir) ? k : free;
			}
			if (free < 0 || Chest.UsingChest(index) >= 0) {
				return;
			}
			chest.item[free] = new Item(type);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncChestItem, -1, -1, null, index, free);
			}
		}

		// ---- the server's (or a single player's) round ----------------------------------------------------------------------------------------------------------------

		/// <summary>Somebody in the world has it in their bags or on their cursor, or it lies on the ground somewhere.</summary>
		internal static bool Carried(int piece) {
			int type = RunicPiece.TypeOf(piece);
			foreach (Player player in Main.ActivePlayers) {
				for (int k = 0; k < player.inventory.Length; k++) {
					if (player.inventory[k].type == type) {
						return true;
					}
				}
				if (player.trashItem.type == type) {
					return true;
				}
			}
			foreach (Item item in Main.ActiveItems) {
				if (item.type == type) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Where the two that nobody has caught are, world px; false when it isn't out there.</summary>
		public static bool TryWhere(int piece, out Vector2 at) {
			Point tile = piece == Sleep ? drowned : piece == Stone ? haunts[haunt % Haunts] : default;
			at = new Vector2(tile.X * 16f + 8f, tile.Y * 16f + 8f);
			return tile != default && !Done && !Laid(piece) && (shown >> piece & 1) != 0;
		}

		private static bool AnyoneNear() {
			Rectangle box = FundamentalRuinsSystem.Area;
			box.Inflate((int)NearTiles, (int)NearTiles);
			foreach (Player player in Main.ActivePlayers) {
				if (box.Contains(player.Center.ToTileCoordinates())) {
					return true;
				}
			}
			return false;
		}

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Done || !Stands || !FundamentalRuinsSystem.Exists) {
				return;
			}
			bool look = Main.GameUpdateCount % LookEvery == 0;
			if (!AnyoneNear()) {
				return;
			}
			if (look) {
				Look(tell: true);
				if ((placed & All) == All) {
					Complete();                                                  // all in place, and yet not done: a world saved in between
					return;
				}
			}
			if (Laid(Stone) || (shown >> Stone & 1) == 0) {
				hopIn = HopTicks;
			}
			else if (--hopIn <= 0) {
				hopIn = HopTicks;
				Moved((byte)((haunt + 1 + Main.rand.Next(Haunts - 1)) % Haunts));       // anywhere but where it is
				Tell();
			}
			for (int piece = Sleep; piece <= Stone; piece++) {
				if (!TryWhere(piece, out Vector2 at)) {
					continue;
				}
				Rectangle box = new((int)at.X - 18, (int)at.Y - 18, 36, 36);
				foreach (Player player in Main.ActivePlayers) {
					if (!player.dead && !player.ghost && player.Hitbox.Intersects(box)) {
						Catch(player, piece);
						break;
					}
				}
			}
		}

		/// <summary>Twice a second: who has found the altar, which pieces are out there, whether the chest has its own.</summary>
		private static void Look(bool tell) {
			byte was = shown, now = 0;
			for (int piece = Sleep; piece <= Stone; piece++) {
				now |= (byte)(!Laid(piece) && !Carried(piece) ? 1 << piece : 0);
			}
			shown = now;
			if (Main.GameUpdateCount % (LookEvery * 10) == 0) {
				EnsureChest();
			}
			if (!Found && tell) {
				foreach (Player player in Main.ActivePlayers) {
					if (!player.dead && Vector2.DistanceSquared(player.Center, Middle) < FindTiles * 16f * FindTiles * 16f) {
						WorldFlagSystem.Flag(foundFlag) = true;
						Say("Found");
						if (Main.netMode == NetmodeID.Server) {
							NetMessage.SendData(MessageID.WorldData);
						}
						break;
					}
				}
			}
			if (tell && (was != now || Main.GameUpdateCount - toldAt > SyncEvery)) {
				Tell();                                                          // and once in a while anyway: whoever missed a packet has the next
			}
		}

		/// <summary>Somebody has touched one of the two: it is an item now, at their feet, and theirs before the next tick.</summary>
		private static void Catch(Player player, int piece) {
			if (!SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), player.Hitbox, RunicPiece.TypeOf(piece), 1, out _)) {
				return;                                                          // no room for another item in the world: it stays where it is
			}
			shown &= (byte)~(1 << piece);
			Tell();
		}

		private static bool Reaches(Player player) => player != null && player.active && !player.dead && Stands && Vector2.DistanceSquared(player.Center, Middle) < 20f * 16f * 20f * 16f;

		/// <summary>The server or a single player: whatever <paramref name="player"/> carries of the drawing goes on the altar. The items crumble in their bags once their own client hears that (<see cref="RunicPiece.UpdateInventory"/>).</summary>
		internal static void Lay(Player player) {
			if (Done || !Reaches(player)) {
				return;
			}
			byte before = laid;
			for (int piece = 1; piece < Pieces; piece++) {
				int type = RunicPiece.TypeOf(piece);
				for (int k = 0; k < player.inventory.Length && !Laid(piece); k++) {
					laid |= (byte)(player.inventory[k].type == type ? 1 << piece : 0);
				}
			}
			if (laid != before) {
				Tell();
			}
		}

		/// <summary>The server or a single player: <paramref name="player"/> has put a piece where it belongs. The last one ends the quest.</summary>
		internal static void Place(Player player, int piece) {
			if (Done || !Reaches(player) || !Laid(piece) || Placed(piece)) {
				return;
			}
			placed |= (byte)(1 << piece);
			Tell();
			if ((placed & All) == All) {
				Complete();
			}
		}

		/// <summary>The drawing is whole: the altar goes to dust, and what was lost in time can be learned by everybody in this world.</summary>
		private static void Complete() {
			WorldFlagSystem.Flag(foundFlag) = true;
			WorldFlagSystem.Flag(doneFlag) = true;
			Vector2 at = Middle;
			PuzzlingAltarTile.TakeAway(altar);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, altar.X, altar.Y, PuzzlingAltarTile.Wide, PuzzlingAltarTile.Tall);
				ModContent.GetInstance<AltarDustPacket>().Send(at);
			}
			else {
				AltarFinale.Begin(at);
			}
			altar = default;
			shown = 0;
			Say("Complete");
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		// ---- seen -------------------------------------------------------------------------------------------------------------------------------------------------------

		private static Vector2 HauntAt(byte k) => new(haunts[k % Haunts].X * 16f + 8f, haunts[k % Haunts].Y * 16f + 8f);

		private static void Moved(byte to) {
			if (to == haunt) {
				return;
			}
			from = HauntAt(haunt);
			haunt = to;
			hopAge = 0;
		}

		/// <summary>Clients: the light of the two, the sparks as one goes and comes, or is caught.</summary>
		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gameMenu) {
				return;
			}
			AltarFinale.Tick();
			hopAge = Math.Min(1000, hopAge + 1);
			caughtAge = Math.Min(1000, caughtAge + 1);
			for (int piece = Sleep; piece <= Stone; piece++) {
				bool now = (shown >> piece & 1) != 0, was = (seenShown >> piece & 1) != 0;
				if (was && !now && !Done) {
					caughtAt = piece == Sleep ? new Vector2(drowned.X * 16f + 8f, drowned.Y * 16f + 8f) : HauntAt(haunt);
					caughtAge = 0;
					Burst(caughtAt, 26, SoundID.Item29 with { Pitch = 0.2f, Volume = 0.7f });
				}
				if (!TryWhere(piece, out Vector2 at) || !OnScreen(at, 200f)) {
					continue;
				}
				Lighting.AddLight(at, 0.42f, 0.36f, 0.74f);
				if (Main.rand.NextBool(12) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(12f), 24, 24, ModContent.DustType<RunicDust>(), out Dust d)) {
					d.velocity = new Vector2(0f, -Main.rand.NextFloat(0.2f, 0.7f));
				}
			}
			seenShown = shown;
			if (hopAge == 1 && (shown >> Stone & 1) != 0) {
				Burst(from, 14, SoundID.Item8 with { Pitch = 0.4f, Volume = 0.5f });
				Burst(HauntAt(haunt), 14, SoundID.Item8 with { Pitch = 0.7f, Volume = 0.5f });
			}
		}

		private static bool OnScreen(Vector2 at, float more) {
			Vector2 p = at - Main.screenPosition;
			return p.X > -more && p.Y > -more && p.X < Main.screenWidth + more && p.Y < Main.screenHeight + more;
		}

		private static void Burst(Vector2 at, int count, SoundStyle sound) {
			if (!OnScreen(at, 400f)) {
				return;
			}
			SoundEngine.PlaySound(sound, at);
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, ModContent.DustType<RunicDust>(), out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3.2f, 3.2f);
				}
			}
		}

		/// <summary>The two that are out there, over the tiles (the water lies over the sleeping one). The sleepless one flickers as its five seconds run out.</summary>
		public override void PostDrawTiles() {
			if (Main.dedServ) {
				return;
			}
			AltarFinale.Draw(Main.spriteBatch);
			if (Done) {
				return;
			}
			bool sleep = TryWhere(Sleep, out Vector2 a) && OnScreen(a, 80f), stone = TryWhere(Stone, out Vector2 b) && OnScreen(b, 80f);
			if (!sleep && !stone) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				float clock = Main.GlobalTimeWrappedHourly;
				if (sleep) {
					Draw(sb, Sleep, a + new Vector2(0f, MathF.Round(MathF.Sin(clock * 1.3f) * 2f) * 2f), 0.85f, 1f);
				}
				if (stone) {
					float come = Math.Min(1f, hopAge / 10f), left = HopTicks - hopAge;
					bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
					float there = left is > 0 and < 50 && !calm && (int)(left / 4f) % 2 == 0 ? 0.35f : 1f;
					Draw(sb, Stone, b + new Vector2(0f, MathF.Round(MathF.Sin(clock * 3.1f)) * 2f), come * there, 1f + (1f - come) * 0.8f);
				}
			}
			finally {
				sb.End();
			}
		}

		private static void Draw(SpriteBatch sb, int piece, Vector2 at, float strength, float wide) {
			int type = RunicPiece.TypeOf(piece);
			Main.instance.LoadItem(type);
			Texture2D art = TextureAssets.Item[type].Value;
			Vector2 p = at - Main.screenPosition;
			p = new Vector2(MathF.Round(p.X), MathF.Round(p.Y));
			if (halo?.IsLoaded == true) {
				float size = (96f + 10f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.2f + piece)) * wide;
				sb.Draw(halo.Value, p, null, new Color(124, 107, 224, 0) * (0.55f * strength), 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None, 0f);
			}
			sb.Draw(art, p, null, Color.White * strength, 0f, new Vector2(art.Width / 2, art.Height / 2), 1f, SpriteEffects.None, 0f);
		}
	}
}
