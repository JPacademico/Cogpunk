using System;
using System.IO;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>
	/// "Shes Mocking You!", a secret quest (0.66.0, user: "add a new secret quest that unlocks after a witch passes flying on her
	/// broom on the sky. This witch passes flying every at night every 3 days and throws explosive pumpkins while passing, the quest
	/// is simply to manage to kill her before she goes away. She should fly at lightining boots speed from left to right or right to
	/// left (alternating every 3 days) and vanishes after geting out of range (when no player sees her) or after 30 seconds flying
	/// (puffs with magic) then it only appears again after 3 days ... The witch should stop spawning after it is completed").
	/// <list type="bullet">
	/// <item><b>The clock</b>: dusks are counted (from 0 in a new world, or in an older one from this update); on the <see
	/// cref="NightsBetween"/>rd she is due, at an hour of the night rolled at dusk (<see cref="EarliestHour"/> to <see
	/// cref="LatestHour"/>). She needs somebody to mock: a living player on the surface or in the sky, awake, with no boss about; with
	/// nobody out there by <see cref="LastCall"/> she waits for the next night.</item>
	/// <item><b>The pass</b> (<see cref="MockingWitch"/>): she comes in from off the screen, from the left one pass and from the right the
	/// next. It counts from the moment a player has her in view (<see cref="CameIntoView"/>), so leaving the world under her never brings
	/// her back early.</item>
	/// <item><b>The quest</b>: the first time she gets away it unlocks for the world (<see cref="GotAway"/>); killing her completes it
	/// (<see cref="Slain"/>), even on her first pass, and she never comes again.</item>
	/// </list>
	/// The server decides all of it; the quest's two flags and the count of nights go out with the world data (the quest log shows when she
	/// is back). Saved by name, with defaults for older worlds.
	/// </summary>
	public sealed class MockingWitchSystem : ModSystem
	{
		public const int NightsBetween = 3;
		public const int EarliestHour = 1800, LatestHour = 19800;      // ticks into the night: 8:00 PM to 1:00 AM
		public const int LastCall = 28800;                             // 3:30 AM
		public const int TryEvery = 60, RetryTicks = 1800;
		public const float SpawnDistance = 1440f;                      // px from the player: off a 1920 px view, and a 2560 px one
		public const int EdgeMargin = 60;                              // tiles from the world's sides

		private const string TextKey = "Mods.Cogpunk.Secrets.MockingWitch.";
		private static readonly Color WitchText = new(206, 164, 236);  // Witch 6

		private static int foundFlag = -1, doneFlag = -1;
		private static int nights;                                     // dusks since her last pass, at most NightsBetween
		private static bool fromRight;                                 // the side of her next pass
		private static int passTime = -1;                              // server: tonight's hour, -1 until it is rolled
		private static int tryTimer;
		private static bool clockRead, wasNight;

		public static bool Found => foundFlag >= 0 && WorldFlagSystem.Get(foundFlag);
		public static bool Done => doneFlag >= 0 && WorldFlagSystem.Get(doneFlag);

		/// <summary>Nights until she is due again (0: tonight, or the next night somebody is out there).</summary>
		public static int NightsLeft => Math.Max(0, NightsBetween - nights);

		/// <summary>The quest log's line: out there now, tonight, or in how many nights; null once the quest is done.</summary>
		public static string StatusText {
			get {
				if (Done) {
					return null;
				}
				if (MockingWitch.Alive) {
					return Language.GetTextValue(TextKey + "OutThere");
				}
				int left = NightsLeft;
				return left == 0 ? Language.GetTextValue(TextKey + "Tonight")
					: left == 1 ? Language.GetTextValue(TextKey + "NextNight") : Language.GetTextValue(TextKey + "InNights", left);
			}
		}

		public override void Load() {
			foundFlag = WorldFlagSystem.Register("MockingWitchFound");
			doneFlag = WorldFlagSystem.Register("MockingWitchDone");
		}

		public override void Unload() {
			foundFlag = doneFlag = -1;
		}

		public override void ClearWorld() {
			nights = 0;
			fromRight = false;
			passTime = -1;
			tryTimer = 0;
			clockRead = wasNight = false;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (nights > 0) {
				tag["MockingWitchNights"] = nights;
			}
			if (fromRight) {
				tag["MockingWitchFromRight"] = true;
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			nights = Math.Clamp(tag.GetInt("MockingWitchNights"), 0, NightsBetween);
			fromRight = tag.GetBool("MockingWitchFromRight");
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((byte)nights);
		}

		public override void NetReceive(BinaryReader reader) {
			nights = Math.Clamp((int)reader.ReadByte(), 0, NightsBetween);
		}

		// ---- the server's (or a single player's) clock --------------------------------------------------------------------------

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Done) {
				return;
			}
			bool night = !Main.dayTime;
			if (clockRead && night && !wasNight) {
				Dusk();
			}
			clockRead = true;                                          // the first reading after a load is no dusk
			wasNight = night;
			if (!night || nights < NightsBetween || MockingWitch.Alive) {
				return;
			}
			int now = (int)Main.time;
			if (passTime < 0) {
				passTime = now >= LatestHour ? now : Main.rand.Next(Math.Max(now, EarliestHour), LatestHour + 1);
			}
			if (now < passTime || now > LastCall || Main.IsFastForwardingTime() || ++tryTimer < TryEvery) {
				return;
			}
			tryTimer = 0;
			TrySend();
		}

		private static void Dusk() {
			passTime = -1;
			if (nights >= NightsBetween) {
				return;
			}
			nights++;
			if (Found && Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);              // the quest log counts the nights down
			}
		}

		/// <summary>Sends her past a random player who is out there: from this pass's side, or from the other one where the world's edge
		/// is too close to them. Nobody, a boss about or an invasion of ours: tried again in a second.</summary>
		private static void TrySend() {
			if (Core.Events.CogpunkInvasion.AnyActive) {
				return;                                                // the Rat Fever has the night (0.67.0): she waits for a quiet one
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.boss) {
					return;
				}
			}
			int course = fromRight ? -1 : 1;
			Player watcher = PickWatcher(course);
			if (watcher == null) {
				course = -course;
				watcher = PickWatcher(course);
				if (watcher == null) {
					return;
				}
			}
			float x = watcher.Center.X - course * SpawnDistance;
			float y = MockingWitch.CruiseHeight(x, course, watcher);
			SafeSpawn.TryNewNPC(new EntitySource_WorldEvent("Cogpunk:MockingWitch"), (int)x, (int)y, ModContent.NPCType<MockingWitch>(), out _,
				ai2: course, ai3: y);
		}

		private static Player PickWatcher(int course) {
			Player pick = null;
			int count = 0;
			float left = EdgeMargin * 16f, right = (Main.maxTilesX - EdgeMargin) * 16f;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost || player.sleeping.isSleeping || player.position.Y >= Main.worldSurface * 16.0) {
					continue;
				}
				float x = player.Center.X - course * SpawnDistance;
				if (x > left && x < right && Main.rand.NextBool(++count)) {
					pick = player;                                     // each of them as likely as the others
				}
			}
			return pick;
		}

		// ---- what she reports ---------------------------------------------------------------------------------------------------

		/// <summary>Server or singleplayer: a player has her in view for the first time this pass: the pass counts from now on.</summary>
		internal static void CameIntoView() {
			nights = 0;
			passTime = -1;
			fromRight = !fromRight;
			Announce("Arrives");
		}

		/// <summary>Server or singleplayer: she is gone and alive. Seen: the quest unlocks (once), and she is back in three nights. Nobody
		/// ever saw her: she tries again later this night.</summary>
		internal static void GotAway(bool seen) {
			if (!seen) {
				passTime = (int)Main.time + RetryTicks;
				return;
			}
			bool first = !Found;
			WorldFlagSystem.Flag(foundFlag) = true;
			Sync();
			Announce(first ? "Found" : "GotAway");
		}

		/// <summary>Server or singleplayer: somebody killed her: the quest is done for the world and she never comes again.</summary>
		internal static void Slain() {
			if (Done) {
				return;
			}
			WorldFlagSystem.Flag(foundFlag) = true;
			WorldFlagSystem.Flag(doneFlag) = true;
			Sync();
			Announce("Slain");
		}

		private static void Sync() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		private static void Announce(string line) {
			string key = TextKey + line;
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), WitchText);
			}
			else {
				Main.NewText(Language.GetTextValue(key), WitchText);
			}
		}
	}
}
