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
	/// <summary>Where the wanted bandit is last seen: one a day (saved by name). The pre-Hardmode places a player can reach
	/// after Skeletron, vanilla's and Cogpunk's.</summary>
	public enum WantedBiome : byte { Forest, Desert, Snow, Jungle, Ocean, Evil, Caverns, Mushroom, Coghaven, Junkyard, Westworld }

	/// <summary>
	/// The secret quest "Procurado: Trio Parada Dura" (0.16.0, user, 2026-12-03). The world's side of it:
	/// <list type="bullet">
	/// <item><b>The poster</b> (<see cref="WantedPosterTile"/>): once Skeletron is down, each dawn there is a 1 in <see
	/// cref="PosterOdds"/> chance (my call for "spawns at random") that a small wanted poster is nailed to the wall of a town
	/// NPC's house (a random housed townsperson; a 2x2 spot of empty tiles over house walls, above the room's floor, near its
	/// home: <see cref="FindSpot"/>, a capped scan). Only one ever stands; it stays until someone right-clicks it, and never
	/// comes back once taken.</item>
	/// <item><b>Taking it</b> (the server, <see cref="Take"/>): the poster is gone (its tiles only: the wall stays), the quest
	/// is the world's (<see cref="Taken"/>, a world flag sent with the world data), and every character in the world, now or
	/// joining later, finds it in the Secrets tab of their research (<c>ResearchPlayer</c>'s 30-tick check).</item>
	/// <item><b>The chase</b>: the bandit leader is seen in one place a day (<see cref="Biome"/>, rolled at each dawn while
	/// the quest runs, never the same twice in a row; sent with the world data); there he joins the spawns at 10% (<see
	/// cref="WantedBandit"/>), never two at once.</item>
	/// <item><b>The end</b> (<see cref="Complete"/>): his death finishes the quest for the world (<see cref="Done"/>); he
	/// never spawns again, and the research node shows a green check.</item>
	/// </list>
	/// </summary>
	public sealed class WantedPosterSystem : ModSystem
	{
		public const string TakenFlagName = "WantedPosterTaken", DoneFlagName = "TrioParadaDuraDone";
		public const int PosterOdds = 2;
		public const int SearchHalfWidth = 14, SearchUp = 12, FloorBelowMax = 6;   // tiles round a townsperson's home
		public const int MaxHomesTried = 8;
		public const float TakeReach = 12f * 16f;                                   // the server's check on a taker (lag included)
		public const int BiomeCount = (int)WantedBiome.Westworld + 1;

		private static int takenFlag = -1, doneFlag = -1;
		private static Point poster;                                                // the top-left tile; (0, 0): none
		private static byte biome;
		private static bool wasDay, posterChecked;

		public static bool Taken => WorldFlagSystem.Get(takenFlag);
		public static bool Done => WorldFlagSystem.Get(doneFlag);
		public static bool QuestActive => Taken && !Done;
		public static WantedBiome Biome => (WantedBiome)Math.Min(biome, (byte)(BiomeCount - 1));
		public static bool PosterUp => poster != Point.Zero;

		public override void Load() {
			takenFlag = WorldFlagSystem.Register(TakenFlagName);
			doneFlag = WorldFlagSystem.Register(DoneFlagName);
		}

		public override void Unload() {
			takenFlag = doneFlag = -1;
		}

		public override void ClearWorld() {
			poster = Point.Zero;
			biome = 0;
			wasDay = true;
			posterChecked = false;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (poster != Point.Zero) {
				tag["WantedPosterX"] = poster.X;
				tag["WantedPosterY"] = poster.Y;
			}
			tag["WantedBiome"] = Biome.ToString();
		}

		public override void LoadWorldData(TagCompound tag) {
			poster = Point.Zero;
			if (tag.ContainsKey("WantedPosterX")) {
				Point p = new(tag.GetInt("WantedPosterX"), tag.GetInt("WantedPosterY"));
				if (TileSafety.InWorld(p.X, p.Y) && TileSafety.InWorld(p.X + 1, p.Y + 1)) {
					poster = p;
				}
			}
			biome = tag.ContainsKey("WantedBiome") && Enum.TryParse(tag.GetString("WantedBiome"), out WantedBiome saved) ? (byte)saved : (byte)0;
			wasDay = Main.dayTime;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write(biome);
		}

		public override void NetReceive(BinaryReader reader) {
			biome = (byte)Math.Min((int)reader.ReadByte(), BiomeCount - 1);
		}

		/// <summary>Server or singleplayer, every tick: the saved poster checked once a world, and each dawn the day's roll.</summary>
		public override void PostUpdateWorld() {
			if (!posterChecked) {
				posterChecked = true;
				if (poster != Point.Zero && !WantedPosterTile.IsPosterAt(poster.X, poster.Y)) {
					poster = Point.Zero;                                            // gone some other way (another mod): it may come again
				}
			}
			bool day = Main.dayTime;
			if (day && !wasDay) {
				Dawn();
			}
			wasDay = day;
		}

		private static void Dawn() {
			if (QuestActive) {
				RollBiome();
				SyncWorld();
			}
			if (!Taken && poster == Point.Zero && NPC.downedBoss3 && Main.rand.NextBool(PosterOdds)) {
				TryPlacePoster();
			}
		}

		/// <summary>Server: a different place for the day (the quest's own clock).</summary>
		private static void RollBiome() {
			int next = Main.rand.Next(BiomeCount - 1);
			biome = (byte)(next >= biome ? next + 1 : next);
		}

		private static void SyncWorld() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>
		/// Server: the poster on a random housed townsperson's wall (up to <see cref="MaxHomesTried"/> homes tried); false when no
		/// home has room for it (the next dawn tries again).
		/// </summary>
		public static bool TryPlacePoster() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Taken || poster != Point.Zero) {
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
						Place(at);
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

		/// <summary>Server: writes the poster's four tiles (nothing was there: <see cref="Fits"/>) and sends them.</summary>
		private static void Place(Point at) {
			ushort type = (ushort)ModContent.TileType<WantedPosterTile>();
			for (int dy = 0; dy < 2; dy++) {
				for (int dx = 0; dx < 2; dx++) {
					Tile t = Main.tile[at.X + dx, at.Y + dy];
					t.HasTile = true;
					t.TileType = type;
					t.TileFrameX = (short)(dx * 18);
					t.TileFrameY = (short)(dy * 18);
				}
			}
			poster = at;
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
		/// <paramref name="taker"/>: its tiles cleared (the wall stays), the quest the world's, the day's place rolled, the world
		/// data sent, the chat told.
		/// </summary>
		public static void Take(int left, int top, Player taker) {
			if (Main.netMode == NetmodeID.MultiplayerClient || Taken || !WantedPosterTile.IsPosterAt(left, top)) {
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
			poster = Point.Zero;
			WorldFlagSystem.Flag(takenFlag) = true;
			RollBiome();
			SyncWorld();
			Announce("Mods.Cogpunk.Secrets.Wanted.Taken", taker?.name ?? "");
		}

		/// <summary>Server or singleplayer: the leader is dead; the quest is over for the world.</summary>
		public static void Complete() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Done) {
				return;
			}
			WorldFlagSystem.Flag(doneFlag) = true;
			SyncWorld();
			Announce("Mods.Cogpunk.Secrets.Wanted.Done", "");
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
			_ => false,
		};

		/// <summary>"Last seen at: ..." (the research node's line while the quest runs).</summary>
		public static string LastSeenText() => Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.LastSeen",
			Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.Biomes." + Biome));
	}

	/// <summary>Client -> server: "I took the poster whose top-left is here." Checked: the sender alive and within <see
	/// cref="WantedPosterSystem.TakeReach"/>, the tile the poster's top-left.</summary>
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
			if (!player.active || player.dead || !WantedPosterTile.IsPosterAt(left, top)) {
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
