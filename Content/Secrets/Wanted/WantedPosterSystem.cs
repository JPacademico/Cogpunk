using System;
using System.IO;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>Where a wanted target is last seen: one a day (saved by name). The places a player can reach after Skeletron,
	/// vanilla's and Cogpunk's (append only: the byte goes over the network).</summary>
	public enum WantedBiome : byte {
		Forest, Desert, Snow, Jungle, Ocean, Evil, Caverns, Mushroom, Coghaven, Junkyard, Westworld,
		UndergroundJungle, FundamentalRuins, UndergroundDesert, Surface,
	}

	/// <summary>
	/// The world's side of every "Wanted" quest (<see cref="WantedQuest"/>, the pattern since 0.38.0; first "Procurado: Trio Parada
	/// Dura", 0.16.0, user, 2026-12-03):
	/// <list type="bullet">
	/// <item><b>The poster</b> (<see cref="WantedPosterTile"/>, its portrait the quest's <see cref="WantedQuest.Style"/>): each dawn,
	/// for each quest whose poster isn't up and hasn't been taken, whose <see cref="WantedQuest.CanPost"/> holds, a 1 in <see
	/// cref="WantedQuest.PosterOdds"/> chance that it is nailed to the wall of a town NPC's house (a random housed townsperson; a 2x2
	/// spot of empty tiles over house walls, above the room's floor, near its home: <see cref="FindSpot"/>, a capped scan). It stays
	/// until someone right-clicks it, and never comes back once taken.</item>
	/// <item><b>Taking it</b> (the server, <see cref="Take"/>): the poster is gone (its tiles only: the wall stays), the quest is the
	/// world's (<see cref="WantedQuest.Taken"/>, a world flag sent with the world data), and every character in the world, now or
	/// joining later, finds it in the Secrets tab of their research (<c>ResearchPlayer</c>'s 30-tick check).</item>
	/// <item><b>The chase</b>: the target is seen in one of its quest's places a day (<see cref="WantedQuest.Biome"/>, rolled at each
	/// dawn while the quest runs, never the same twice in a row; sent with the world data); there it joins the spawns (<see
	/// cref="WantedQuest.TargetSpawnChance"/>), never two at once.</item>
	/// <item><b>The end</b> (<see cref="Complete"/>): the target's death finishes the quest for the world (<see
	/// cref="WantedQuest.Done"/>); it never spawns again, and the research node shows a green check.</item>
	/// </list>
	/// </summary>
	public sealed class WantedPosterSystem : ModSystem
	{
		public const int SearchHalfWidth = 14, SearchUp = 12, FloorBelowMax = 6;   // tiles round a townsperson's home
		public const int MaxHomesTried = 8;
		public const float TakeReach = 12f * 16f;                                   // the server's check on a taker (lag included)
		public const int BiomeCount = (int)WantedBiome.Surface + 1;

		/// <summary>Every Wanted quest, in poster-style order (append only: the style is saved in the placed tiles).</summary>
		public static readonly WantedQuest[] Quests = { new TrioParadaDuraQuest(), new EmperorScorpionQuest(), new WhiteFangQuest(), new DeadManWalkingQuest() };

		public static WantedQuest TrioParadaDura => Quests[0];
		public static WantedQuest EmperorScorpion => Quests[1];
		public static WantedQuest WhiteFang => Quests[2];
		public static WantedQuest DeadManWalking => Quests[3];

		private static bool wasDay, postersChecked;

		/// <summary>The quest whose poster has <paramref name="style"/>, or null.</summary>
		public static WantedQuest OfStyle(int style) => style >= 0 && style < Quests.Length ? Quests[style] : null;

		public override void Load() {
			foreach (WantedQuest quest in Quests) {
				quest.takenFlag = WorldFlagSystem.Register(quest.TakenFlagName);
				quest.doneFlag = WorldFlagSystem.Register(quest.DoneFlagName);
			}
		}

		public override void Unload() {
			foreach (WantedQuest quest in Quests) {
				quest.takenFlag = quest.doneFlag = -1;
			}
		}

		public override void ClearWorld() {
			foreach (WantedQuest quest in Quests) {
				quest.poster = Point.Zero;
				quest.place = 0;
			}
			wasDay = true;
			postersChecked = false;
		}

		public override void SaveWorldData(TagCompound tag) {
			foreach (WantedQuest quest in Quests) {
				if (quest.poster != Point.Zero) {
					tag[quest.SaveKey + "PosterX"] = quest.poster.X;
					tag[quest.SaveKey + "PosterY"] = quest.poster.Y;
				}
				tag[quest.SaveKey + "Biome"] = quest.Biome.ToString();
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			foreach (WantedQuest quest in Quests) {
				quest.poster = Point.Zero;
				string x = quest.SaveKey + "PosterX", y = quest.SaveKey + "PosterY", biome = quest.SaveKey + "Biome";
				if (tag.ContainsKey(x) && tag.ContainsKey(y)) {
					Point p = new(tag.GetInt(x), tag.GetInt(y));
					if (TileSafety.InWorld(p.X, p.Y) && TileSafety.InWorld(p.X + 1, p.Y + 1)) {
						quest.poster = p;
					}
				}
				quest.place = tag.ContainsKey(biome) && Enum.TryParse(tag.GetString(biome), out WantedBiome saved) ? (byte)saved : (byte)0;
			}
			wasDay = Main.dayTime;
		}

		public override void NetSend(BinaryWriter writer) {
			foreach (WantedQuest quest in Quests) {
				writer.Write(quest.place);
			}
		}

		public override void NetReceive(BinaryReader reader) {
			foreach (WantedQuest quest in Quests) {
				quest.place = (byte)Math.Min((int)reader.ReadByte(), BiomeCount - 1);
			}
		}

		/// <summary>Server or singleplayer, every tick: the saved posters checked once a world, and each dawn the day's rolls.</summary>
		public override void PostUpdateWorld() {
			if (!postersChecked) {
				postersChecked = true;
				foreach (WantedQuest quest in Quests) {
					if (quest.poster != Point.Zero && !WantedPosterTile.IsPosterAt(quest.poster.X, quest.poster.Y, quest.Style)) {
						quest.poster = Point.Zero;                       // gone some other way (another mod): it may come again
					}
				}
			}
			bool day = Main.dayTime;
			if (day && !wasDay) {
				Dawn();
			}
			wasDay = day;
		}

		private static void Dawn() {
			bool sync = false;
			foreach (WantedQuest quest in Quests) {
				if (quest.Active) {
					quest.RollPlace();
					sync = true;
				}
				if (!quest.Taken && quest.poster == Point.Zero && quest.CanPost && Main.rand.NextBool(Math.Max(1, quest.PosterOdds))) {
					TryPlacePoster(quest);
				}
			}
			if (sync) {
				SyncWorld();
			}
		}

		private static void SyncWorld() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>
		/// Server: <paramref name="quest"/>'s poster on a random housed townsperson's wall (up to <see cref="MaxHomesTried"/> homes
		/// tried); false when no home has room for it (the next dawn tries again).
		/// </summary>
		public static bool TryPlacePoster(WantedQuest quest) {
			if (Main.netMode == NetmodeID.MultiplayerClient || quest == null || quest.Taken || quest.poster != Point.Zero || !quest.CanPost) {
				return false;
			}
			int homes = 0;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (IsHoused(npc)) {
					homes++;
				}
			}
			if (homes == 0) {
				return false;
			}
			for (int attempt = 0; attempt < MaxHomesTried; attempt++) {
				int pick = Main.rand.Next(homes);
				foreach (NPC npc in Main.ActiveNPCs) {
					if (!IsHoused(npc) || pick-- != 0) {
						continue;
					}
					if (FindSpot(npc.homeTileX, npc.homeTileY, out Point at)) {
						Place(at, quest);
						return true;
					}
					break;
				}
			}
			return false;
		}

		private static bool IsHoused(NPC npc) => npc.townNPC && !npc.homeless && npc.homeTileX > 0 && npc.homeTileY > 0
			&& TileSafety.InWorld(npc.homeTileX, npc.homeTileY, SearchHalfWidth + SearchUp);

		/// <summary>
		/// A random 2x2 spot round a home tile (vanilla's: the floor tile the townsperson stands on): every cell empty (no tile,
		/// no liquid) and backed by a house wall (<c>Main.wallHouse</c>: a wall a player built), with a floor (a solid block or
		/// a platform) 2 to <see cref="FloorBelowMax"/> tiles under it, so it hangs on the room's wall at a reader's height. One
		/// pass over a fixed box (reservoir pick), at most about 300 spots.
		/// </summary>
		public static bool FindSpot(int homeX, int homeY, out Point at) {
			at = Point.Zero;
			int found = 0;
			for (int y = homeY - SearchUp; y <= homeY - 2; y++) {
				for (int x = homeX - SearchHalfWidth; x < homeX + SearchHalfWidth; x++) {
					if (!Fits(x, y)) {
						continue;
					}
					if (Main.rand.Next(++found) == 0) {
						at = new Point(x, y);
					}
				}
			}
			return found > 0;
		}

		private static bool Fits(int x, int y) {
			if (!TileSafety.InWorld(x, y) || !TileSafety.InWorld(x + 1, y + 1 + FloorBelowMax)) {
				return false;
			}
			for (int dy = 0; dy < 2; dy++) {
				for (int dx = 0; dx < 2; dx++) {
					Tile t = Main.tile[x + dx, y + dy];
					if (t.HasTile || t.LiquidAmount > 0 || t.WallType == WallID.None || t.WallType >= Main.wallHouse.Length || !Main.wallHouse[t.WallType]) {
						return false;
					}
				}
			}
			for (int below = 1; below <= FloorBelowMax; below++) {
				Tile f = Main.tile[x, y + 1 + below];
				if (f.HasTile && (Main.tileSolid[f.TileType] || Main.tileSolidTop[f.TileType])) {
					return below >= 2;                                           // a tile of wall at least between it and the floor
				}
			}
			return false;
		}

		/// <summary>Server: writes the poster's four tiles in <paramref name="quest"/>'s style (nothing was there: <see cref="Fits"/>)
		/// and sends them.</summary>
		private static void Place(Point at, WantedQuest quest) {
			ushort type = (ushort)ModContent.TileType<WantedPosterTile>();
			for (int dy = 0; dy < 2; dy++) {
				for (int dx = 0; dx < 2; dx++) {
					Tile t = Main.tile[at.X + dx, at.Y + dy];
					t.HasTile = true;
					t.TileType = type;
					t.TileFrameX = (short)(quest.Style * WantedPosterTile.StyleWidth + dx * 18);
					t.TileFrameY = (short)(dy * 18);
				}
			}
			quest.poster = at;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, at.X, at.Y, 2, 2);
			}
		}

		/// <summary>The clicker's client: takes the poster at once in singleplayer, else asks the server (<see cref="WantedPosterPacket"/>);
		/// the tear is heard at once either way.</summary>
		public static void RequestTake(int i, int j) {
			if (!WantedPosterTile.TopLeft(i, j, out int left, out int top)) {
				return;
			}
			if (!Main.dedServ) {
				Vector2 centre = new(left * 16f + 16f, top * 16f + 16f);
				SoundEngine.PlaySound(SoundID.Grab with { Pitch = -0.3f }, centre);
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = 0.6f, Volume = 0.4f }, centre);
				for (int k = 0; k < 10; k++) {
					if (SafeSpawn.TryNewDust(new Vector2(left * 16f, top * 16f), 32, 32, DustID.Sand, out Dust d)) {
						d.velocity = new Vector2(Main.rand.NextFloat(-1.5f, 1.5f), Main.rand.NextFloat(-2f, 0.5f));
					}
				}
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Take(left, top, Main.LocalPlayer);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<WantedPosterPacket>().Send(left, top);
			}
		}

		/// <summary>
		/// Server or singleplayer: the poster whose top-left is (<paramref name="left"/>, <paramref name="top"/>) is taken down by
		/// <paramref name="taker"/>: its tiles cleared (the wall stays), its quest the world's, the day's place rolled, the world
		/// data sent, the chat told.
		/// </summary>
		public static void Take(int left, int top, Player taker) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !WantedPosterTile.StyleAt(left, top, out int style)) {
				return;
			}
			WantedQuest quest = OfStyle(style);
			if (quest == null || quest.Taken) {
				return;
			}
			for (int dy = 0; dy < 2; dy++) {
				for (int dx = 0; dx < 2; dx++) {
					Main.tile[left + dx, top + dy].ClearTile();
				}
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, left, top, 2, 2);
			}
			if (quest.poster == new Point(left, top)) {
				quest.poster = Point.Zero;
			}
			WorldFlagSystem.Flag(quest.takenFlag) = true;
			quest.RollPlace();
			SyncWorld();
			Announce("Mods.Cogpunk.Secrets.Wanted." + quest.Key + ".Taken", taker?.name ?? "");
		}

		/// <summary>Server or singleplayer: <paramref name="quest"/>'s target is dead; the quest is over for the world.</summary>
		internal static void Complete(WantedQuest quest) {
			if (Main.netMode == NetmodeID.MultiplayerClient || quest == null || quest.Done) {
				return;
			}
			WorldFlagSystem.Flag(quest.doneFlag) = true;
			SyncWorld();
			Announce("Mods.Cogpunk.Secrets.Wanted." + quest.Key + ".Done", "");
		}

		private static void Announce(string key, string name) {
			Color colour = new(223, 185, 78);
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key, NetworkText.FromLiteral(name)), colour);
			}
			else {
				Main.NewText(Language.GetTextValue(key, name), colour);
			}
		}

		/// <summary>Whether <paramref name="player"/> stands in <paramref name="where"/> (vanilla's zones; Cogpunk's biomes).</summary>
		public static bool InBiome(Player player, WantedBiome where) => where switch {
			WantedBiome.Forest => player.ZoneForest,
			WantedBiome.Desert => player.ZoneDesert || player.ZoneUndergroundDesert,
			WantedBiome.Snow => player.ZoneSnow,
			WantedBiome.Jungle => player.ZoneJungle,
			WantedBiome.Ocean => player.ZoneBeach,
			WantedBiome.Evil => player.ZoneCorrupt || player.ZoneCrimson,
			WantedBiome.Caverns => player.ZoneNormalUnderground || player.ZoneNormalCaverns,
			WantedBiome.Mushroom => player.ZoneGlowshroom,
			WantedBiome.Coghaven => player.InModBiome<CoghavenBiome>(),
			WantedBiome.Junkyard => player.InModBiome<JunkyardBiome>(),
			WantedBiome.Westworld => player.InModBiome<OldBrassTownBiome>(),
			WantedBiome.UndergroundJungle => player.ZoneJungle && (player.ZoneDirtLayerHeight || player.ZoneRockLayerHeight),
			WantedBiome.FundamentalRuins => player.InModBiome<FundamentalRuinsBiome>(),
			WantedBiome.UndergroundDesert => player.ZoneUndergroundDesert,
			WantedBiome.Surface => player.ZoneOverworldHeight,
			_ => false,
		};
	}

	/// <summary>Client -> server: "I took the poster whose top-left is here." Checked: the sender alive and within <see
	/// cref="WantedPosterSystem.TakeReach"/>, the tile a poster's top-left (any quest's: the server reads the style from it).</summary>
	public sealed class WantedPosterPacket : CogpunkPacket
	{
		public void Send(int left, int top) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((short)left);
			packet.Write((short)top);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int left = reader.ReadInt16(), top = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			Player player = Main.player[sender];
			if (!player.active || player.dead || !WantedPosterTile.StyleAt(left, top, out _)) {
				return;
			}
			Vector2 centre = new(left * 16f + 16f, top * 16f + 16f);
			if (Vector2.DistanceSquared(player.Center, centre) > WantedPosterSystem.TakeReach * WantedPosterSystem.TakeReach) {
				return;
			}
			WantedPosterSystem.Take(left, top, player);
		}
	}
}
