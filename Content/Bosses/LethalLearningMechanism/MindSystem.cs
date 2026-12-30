using System.IO;
using Cogpunk.Core.Events;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's world: his first defeat (a world flag, saved by name and sent with the world's data), the boss now (he reports himself from his own update, on every side), and the nights he
	/// comes by himself.
	/// <para>Vanilla's mechanical bosses do that (decompiled <c>Main.UpdateTime_StartNight</c>, <c>Main.UpdateTime</c>): once an altar is broken, one night in ten one of those not beaten yet announces itself, and
	/// comes 81 seconds later for the first player on the surface. So does he, by the same rules and the same odds, in a night vanilla has sent nobody.</para>
	/// </summary>
	public sealed class MindSystem : ModSystem
	{
		public const string DownedFlagName = "DownedLethalLearningMechanism";
		public const int NightOdds = 10;
		public const double ComesAt = 4860.0;
		private static readonly Color Omen = new(50, 255, 130);                  // vanilla's for such words

		private static int downedFlag = -1;
		private static Sighting<LethalLearningMechanism> sighting;
		private static Sighting<LethalLearningMechanismCopy> copySighting;
		private static bool wasDay, tonight;

		public static bool Downed => WorldFlagSystem.Get(downedFlag);
		public static ref bool DownedFlag => ref WorldFlagSystem.Flag(downedFlag);

		/// <summary>He has announced himself for this night (server).</summary>
		public static bool Tonight => tonight;

		public override void Load() => downedFlag = WorldFlagSystem.Register(DownedFlagName);

		public override void Unload() {
			downedFlag = -1;
			sighting.Forget();
			copySighting.Forget();
		}

		public override void ClearWorld() {
			sighting.Forget();
			copySighting.Forget();
			wasDay = tonight = false;
		}

		internal static void Track(NPC npc) => sighting.Note(npc);

		/// <summary>Him, not his duplicate (which is one of his kind to the compiler, and may one day have his old slot).</summary>
		public static bool TryGet(out LethalLearningMechanism mind) => sighting.TryGet(out mind) && !mind.IsCopy;

		// --- his duplicate (0.88.0) ---

		internal static void TrackCopy(NPC npc) => copySighting.Note(npc);

		/// <summary>His duplicate, as long as it is in the fight.</summary>
		public static bool TryGetCopy(out LethalLearningMechanismCopy copy) => copySighting.TryGet(out copy) && copy.CurrentPhase is not (LethalLearningMechanism.Phase.Dying or LethalLearningMechanism.Phase.Leaving);

		/// <summary>Server: there are two of him from now on.</summary>
		internal static void CallCopy(LethalLearningMechanism mind) {
			if (Main.netMode == NetmodeID.MultiplayerClient || TryGetCopy(out _)) {
				return;
			}
			NPC npc = mind.NPC;
			if (SafeSpawn.TryNewNPC(npc.GetSource_FromAI(), (int)npc.Center.X, (int)npc.Center.Y, ModContent.NPCType<LethalLearningMechanismCopy>(), out NPC it, target: npc.target, critical: true)
				&& it.ModNPC is LethalLearningMechanismCopy copy) {
				copy.Become(mind);
				TrackCopy(it);
			}
		}

		/// <summary>Server: the cups have been shuffled: it goes its own way.</summary>
		internal static void ReleaseCopy() {
			if (TryGetCopy(out LethalLearningMechanismCopy copy) && copy.CurrentPhase == LethalLearningMechanism.Phase.Split) {
				copy.EndAttack();
			}
		}

		/// <summary>Server: he begins something it has no part in.</summary>
		internal static void StandBy() {
			if (TryGetCopy(out LethalLearningMechanismCopy copy)) {
				copy.StandDown();
			}
		}

		/// <summary>Server: he puts the lights out: does his duplicate hunt with him?</summary>
		internal static bool HuntTogether() => TryGetCopy(out LethalLearningMechanismCopy copy) && copy.Hunt();

		/// <summary>Whoever of the two has <paramref name="player"/> in a tentacle.</summary>
		public static bool TryGetHolder(int player, out LethalLearningMechanism holder) {
			if (TryGet(out holder) && holder.HasHold(player)) {
				return true;
			}
			if (TryGetCopy(out LethalLearningMechanismCopy copy) && copy.HasHold(player)) {
				holder = copy;
				return true;
			}
			holder = null;
			return false;
		}

		/// <summary>Server or singleplayer.</summary>
		public override void PostUpdateWorld() {
			bool day = Main.dayTime;
			if (wasDay && !day) {
				RollNight(Main.rand.NextBool(NightOdds));
			}
			wasDay = day;
			if (!tonight) {
				return;
			}
			if (day) {
				tonight = false;
			}
			else if (Main.time > ComesAt) {
				tonight = false;
				Come();
			}
		}

		/// <summary>Nightfall: may he come, and does he?</summary>
		internal static bool RollNight(bool lucky) {
			tonight = lucky && !Downed && Main.hardMode && WorldGen.altarCount > 0 && WorldGen.spawnHardBoss == 0 && !WorldGen.spawnEye && !Main.bloodMoon && !Main.pumpkinMoon && !Main.snowMoon
				&& !DD2Event.Ongoing && !LanternNight.LanternsUp && !CogpunkInvasion.AnyActive && !AnyBoss();
			if (tonight) {
				Say("Mods.Cogpunk.Bosses.LethalLearningMechanism.Omen");
			}
			return tonight;
		}

		private static bool AnyBoss() {
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.boss) {
					return true;
				}
			}
			return false;
		}

		private static void Come() {
			if (AnyBoss()) {
				return;
			}
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && (player.position.Y < Main.worldSurface * 16.0 || Main.remixWorld)) {
					Call(player.whoAmI);
					return;
				}
			}
		}

		/// <summary>May <paramref name="player"/> call him now?</summary>
		public static bool CanCall(Player player) => player != null && player.active && !player.dead && !Main.IsItDay() && !NPC.AnyNPCs(ModContent.NPCType<LethalLearningMechanism>());

		/// <summary>
		/// Server or singleplayer: he comes for somebody. Not by vanilla's <c>NPC.SpawnOnPlayer</c>: that looks for free ground at the edge of their screen and now and then finds none (decompiled; seen in the
		/// test bed), and whoever used a <see cref="Items.MechanicalBrain"/> would have used it for nothing. He takes his place in the air by himself (<see cref="LethalLearningMechanism.OnSpawn"/>).
		/// </summary>
		public static bool Call(int who) {
			if (Main.netMode == NetmodeID.MultiplayerClient || who < 0 || who >= Main.maxPlayers || !CanCall(Main.player[who])) {
				return false;
			}
			Player player = Main.player[who];
			if (!SafeSpawn.TryNewNPC(new EntitySource_BossSpawn(player), (int)player.Center.X, (int)player.Center.Y, ModContent.NPCType<LethalLearningMechanism>(), out NPC npc, target: who, critical: true)) {
				return false;
			}
			Color awoken = new(175, 75, 255);                                    // vanilla's words and colour
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Announcement.HasAwoken", npc.GetTypeNetName()), awoken);
			}
			else {
				Main.NewText(Language.GetTextValue("Announcement.HasAwoken", npc.TypeName), awoken);
			}
			return true;
		}

		/// <summary>Server or singleplayer: a line for everybody, in vanilla's colour for omens.</summary>
		internal static void Say(string key) {
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), Omen);
			}
			else {
				Main.NewText(Language.GetTextValue(key), Omen);
			}
		}
	}

	/// <summary>Client to server: its player has wound up a Mechanical Brain. Who sent it says who; the server looks again whether he may come.</summary>
	public sealed class MindSummonPacket : CogpunkPacket
	{
		public void Send() => Begin().Send();

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.Server) {
				MindSystem.Call(sender);
			}
		}
	}
}
