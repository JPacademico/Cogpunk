using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// The Cacti Whip's catch (0.38.0, user: "a small chance to be fished from the oasis ... (the chance is lower when one has
	/// already been fished)"). Vanilla's own "oasis" catches (the Oasis Crate) are any water fished from the Desert (decompiled
	/// <c>Projectile.FishingCheck_RollItemDrop</c>: <c>ZoneDesert</c>); here the Desert's surface water: the angler in the Desert,
	/// the bobber at the surface or above (<c>heightLevel</c> 0-1), not on a beach; not lava, honey or shimmer. After vanilla's roll
	/// (<c>ModPlayer.CatchFish</c>, the bobber owner's client) a catch that isn't a crate, the Angler's quest fish or an enemy
	/// becomes the whip 1 in <see cref="FirstOdds"/>, or 1 in <see cref="LaterOdds"/> once one has been fished in the world (<see
	/// cref="CactiWhipSystem.Fished"/>, a world flag the catcher's client reports: <see cref="CactiWhipFishedPacket"/>). From the
	/// start of a world (0.40.0, user: "cacti whip should be able to be fished before skeletron (its kind of a secret weapon so it
	/// makes sense that it is stronger, like the shark pickaxe being stronger than other pre hardmod pickaxes)"; 0.38.0 held it
	/// until Skeletron): a lucky catch above its tier, as vanilla's Reaver Shark is.
	/// </summary>
	public sealed class CactiWhipFishing : ModPlayer
	{
		public const int FirstOdds = 30, LaterOdds = 150;     // my calls: "a small chance", "lower" once one is out

		public override void CatchFish(FishingAttempt attempt, ref int itemDrop, ref int npcSpawn, ref AdvancedPopupRequest sonar, ref Vector2 sonarPosition) {
			if (attempt.inLava || attempt.inHoney || attempt.crate || npcSpawn > 0 || itemDrop <= 0
				|| (attempt.questFish > 0 && itemDrop == attempt.questFish)) {
				return;
			}
			if (!Player.ZoneDesert || Player.ZoneBeach || attempt.heightLevel > 1) {
				return;
			}
			if (!Main.rand.NextBool(CactiWhipSystem.Fished ? LaterOdds : FirstOdds)) {
				return;
			}
			itemDrop = ModContent.ItemType<CactiWhip>();
			CactiWhipSystem.ReportFished();
		}
	}

	/// <summary>The world's memory of a Cacti Whip fished (saved by name, sent with the world data).</summary>
	public sealed class CactiWhipSystem : ModSystem
	{
		public const string FlagName = "CactiWhipFished";
		private static int flag = -1;

		public static bool Fished => WorldFlagSystem.Get(flag);

		public override void Load() {
			flag = WorldFlagSystem.Register(FlagName);
		}

		public override void Unload() {
			flag = -1;
		}

		/// <summary>The catcher's client: set at once in singleplayer, else the server is told (once a catch; it only lowers odds).</summary>
		public static void ReportFished() {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				WorldFlagSystem.Flag(flag) = true;
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient && !Fished) {
				ModContent.GetInstance<CactiWhipFishedPacket>().Send();
			}
		}

		/// <summary>Server or singleplayer: the flag set and the world data sent.</summary>
		internal static void SetFished() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Fished) {
				return;
			}
			WorldFlagSystem.Flag(flag) = true;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}
	}

	/// <summary>Client -> server: "I fished a Cacti Whip." No payload; the sender must be an active player.</summary>
	public sealed class CactiWhipFishedPacket : CogpunkPacket
	{
		public void Send() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			Begin().Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			CactiWhipSystem.SetFished();
		}
	}
}
