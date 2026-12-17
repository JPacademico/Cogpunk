using System;
using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Horacio
{
	/// <summary>
	/// Horacio's world state: his first defeat (a world flag, saved by name and sent with the world data: the Last Ghedalari sells
	/// the Cultist Flyer from then on) and the boss now (he reports himself every tick on every side).
	/// </summary>
	public sealed class HoracioSystem : ModSystem
	{
		public const string DownedFlagName = "DownedHoracio";
		private static int downedFlag = -1;
		private static int bossIndex = -1;
		private static uint bossSeen;

		public static bool Downed => WorldFlagSystem.Get(downedFlag);
		public static ref bool DownedFlag => ref WorldFlagSystem.Flag(downedFlag);

		public override void Load() {
			downedFlag = WorldFlagSystem.Register(DownedFlagName);
		}

		public override void Unload() {
			downedFlag = -1;
			bossIndex = -1;
		}

		public override void OnWorldUnload() {
			bossIndex = -1;
			HoracioSummon.ResetCooldown();
		}

		internal static void Track(int whoAmI) {
			bossIndex = whoAmI;
			bossSeen = Main.GameUpdateCount;
		}

		/// <summary>The boss, if he updated within the last two ticks.</summary>
		public static bool TryGetBoss(out NPC boss) {
			boss = null;
			if (bossIndex < 0 || bossIndex >= Main.maxNPCs || Main.GameUpdateCount - bossSeen > 2) {
				return false;
			}
			NPC npc = Main.npc[bossIndex];
			if (!npc.active || npc.ModNPC is not Horacio) {
				return false;
			}
			boss = npc;
			return true;
		}
	}

	/// <summary>
	/// The reader's client requests Horacio with a Cultist Flyer. The server checks Hardmode, nighttime, a living reader
	/// and that Horacio is absent, then raises him kneeling on the ground about <see cref="SideTiles"/> tiles to the
	/// reader's side (the side they face first, a clear box on a floor found by a bounded search), so his awakening plays on screen.
	/// No spot on either side: vanilla's boss call (<c>NPC.SpawnOnPlayer</c>), and he settles on the floor under him.
	/// </summary>
	public static class HoracioSummon
	{
		public const int SideTiles = 22;
		public const int RequestCooldown = 60;
		private static readonly Color AwokenColor = new(175, 75, 255);   // vanilla's "has awoken!" colour
		private static uint lastRequest;
		private static bool requested;

		internal static void ResetCooldown() {
			requested = false;
		}

		public static bool CanSummon(Player player) {
			return Main.hardMode && !Main.dayTime && player != null && player.active && !player.dead
				&& !NPC.AnyNPCs(ModContent.NPCType<Horacio>());
		}

		/// <summary>The reader's client: asks for him (directly in singleplayer). False when it can't be asked now.</summary>
		public static bool Request(Player player) {
			if (!CanSummon(player)) {
				return false;
			}
			if (requested && Main.GameUpdateCount - lastRequest < RequestCooldown) {
				return false;
			}
			requested = true;
			lastRequest = Main.GameUpdateCount;
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TrySpawn(player.whoAmI);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<HoracioSummonPacket>().Send();
			}
			return true;
		}

		/// <summary>Server or singleplayer: validates and raises him.</summary>
		internal static void TrySpawn(int who) {
			if (Main.netMode == NetmodeID.MultiplayerClient || who < 0 || who >= Main.maxPlayers) {
				return;
			}
			Player player = Main.player[who];
			if (!CanSummon(player)) {
				return;
			}
			int type = ModContent.NPCType<Horacio>();
			if (!TryFindSpot(player, out Vector2 bottom)) {
				NPC.SpawnOnPlayer(who, type);                              // vanilla's fallback (it announces itself)
				return;
			}
			if (!SafeSpawn.TryNewNPC(player.GetSource_ItemUse(player.HeldItem), (int)bottom.X, (int)bottom.Y, type,
				out NPC npc, target: who, critical: true)) {
				return;
			}
			npc.target = who;
			npc.netUpdate = true;
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Main.NewText(Language.GetTextValue("Announcement.HasAwoken", npc.TypeName), AwokenColor);
			}
			else {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Announcement.HasAwoken", npc.GetTypeNetName()), AwokenColor);
			}
		}

		/// <summary>A floor about <see cref="SideTiles"/> tiles to either side of the player with room for his body.</summary>
		private static bool TryFindSpot(Player player, out Vector2 bottom) {
			bottom = player.Bottom;
			int first = player.direction == 0 ? 1 : player.direction;
			for (int k = 0; k < 2; k++) {
				int side = k == 0 ? first : -first;
				Vector2 want = player.Bottom + new Vector2(side * SideTiles * 16f, -4f * 16f);
				if (TryFloor(want, out Vector2 floor)
					&& SpawnSpots.TryFindClear(floor, Horacio.HitboxWidth, Horacio.HitboxHeight, 3, out bottom)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The first floor at or below <paramref name="from"/> (within 24 tiles; a bounded march), through <see cref="TileSafety"/>.</summary>
		private static bool TryFloor(Vector2 from, out Vector2 floor) {
			floor = from;
			int x = (int)(from.X / 16f);
			int y0 = (int)(from.Y / 16f);
			for (int y = y0; y < y0 + 24; y++) {
				if (!TileSafety.TryGetTile(x, y, out Tile tile)) {
					return false;
				}
				if (tile.HasTile && !tile.IsActuated && (Main.tileSolid[tile.TileType] || Main.tileSolidTop[tile.TileType])) {
					floor = new Vector2(x * 16f + 8f, y * 16f);
					return true;
				}
			}
			return false;
		}
	}

	/// <summary>A client requests a Cultist Flyer summon. The packet sender identifies the player.</summary>
	public sealed class HoracioSummonPacket : CogpunkPacket
	{
		public void Send() {
			ModPacket packet = Begin();
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			HoracioSummon.TrySpawn(sender);
		}
	}
}
