using System;
using System.IO;
using Cogpunk.Content.Secrets.MetalCactus;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus
{
	/// <summary>
	/// Mechactus's world progression flags and O(1) active-boss lookup.
	/// <para><see cref="Downed"/> completes the <c>thats punk!</c> secret quest, stops the Metal Cactus from regrowing,
	/// and unlocks <see cref="Items.MeteorCactusPod"/> in the Last Ghedalari's shop for desert refights.</para>
	/// <para><see cref="Triggered"/> records that the Metal Cactus has been struck with a Meteor Hamaxe at least once in
	/// this world so every player discovers the <c>thats punk!</c> secret node.</para>
	/// </summary>
	public sealed class MechactusSystem : ModSystem
	{
		public const string DownedFlagName = "DownedMechactus";
		public const string TriggeredFlagName = "MetalCactusTriggered";

		private static int downedFlag = -1;
		private static int triggeredFlag = -1;
		private static int bossIndex = -1;
		private static uint bossSeen;

		public static bool Downed => WorldFlagSystem.Get(downedFlag);

		public static ref bool DownedFlag => ref WorldFlagSystem.Flag(downedFlag);

		public static bool Triggered => WorldFlagSystem.Get(triggeredFlag);

		public static ref bool TriggeredFlag => ref WorldFlagSystem.Flag(triggeredFlag);

		public override void Load() {
			downedFlag = WorldFlagSystem.Register(DownedFlagName);
			triggeredFlag = WorldFlagSystem.Register(TriggeredFlagName);
		}

		public override void Unload() {
			downedFlag = -1;
			triggeredFlag = -1;
			bossIndex = -1;
		}

		public override void OnWorldUnload() {
			bossIndex = -1;
			MechactusSummon.ResetCooldown();
		}

		internal static void Track(int whoAmI) {
			bossIndex = whoAmI;
			bossSeen = Main.GameUpdateCount;
		}

		public static bool TryGetBoss(out Mechactus boss) {
			boss = null;
			if (bossIndex < 0 || bossIndex >= Main.maxNPCs || Main.GameUpdateCount - bossSeen > 2) {
				return false;
			}
			NPC npc = Main.npc[bossIndex];
			if (!npc.active || npc.ModNPC is not Mechactus m) {
				bossIndex = -1;
				return false;
			}
			boss = m;
			return true;
		}
	}

	/// <summary>
	/// Validated summon paths for <see cref="Mechactus"/>:
	/// <list type="bullet">
	/// <item>Striking <see cref="MetalCactusTile"/> with <see cref="ItemID.MeteorHamaxe"/>.</item>
	/// <item>Using <see cref="Items.MeteorCactusPod"/> in the Desert for refights.</item>
	/// </list>
	/// </summary>
	public static class MechactusSummon
	{
		public const float MaxReach = 18f * 16f;
		public const int RequestCooldown = 45;
		public const int PodSpawnDistance = 16;
		public const int ScanUp = 20, ScanDown = 36;
		public const float MeteorDropHeight = 860f;
		public const float MeteorDropSlant = 200f;
		public const int LandOffset = 12;      // tiles from the Metal Cactus to where the meteor lands (0.29.0)
		public const int LandScan = 10;        // rows over and under the cactus's ground searched for that spot
		private static readonly Color AwokenColor = new(175, 75, 255);

		private static uint lastRequest;
		private static bool requested;

		internal static void ResetCooldown() {
			requested = false;
		}

		private static bool CoolingDown() {
			if (requested && Main.GameUpdateCount - lastRequest < RequestCooldown) {
				return true;
			}
			requested = true;
			lastRequest = Main.GameUpdateCount;
			return false;
		}

		public static void RequestFromCactus(Player player, int x, int y) {
			if (player == null || !player.active || NPC.AnyNPCs(ModContent.NPCType<Mechactus>())) {
				return;
			}
			if (CoolingDown()) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item52 with { Pitch = -0.25f, Volume = 0.9f }, new Vector2(x * 16 + 8, y * 16 + 8));
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TrySpawnFromCactus(player.whoAmI, x, y);
			}
			else if (player.whoAmI == Main.myPlayer) {
				ModContent.GetInstance<MechactusSummonPacket>().Send(fromItem: false, x, y);
			}
		}

		internal static bool TrySpawnFromCactus(int playerIndex, int x, int y) {
			if (!ValidPlayer(playerIndex, out Player player)) {
				return false;
			}
			int cactusType = ModContent.TileType<MetalCactusTile>();
			if (!TileSafety.TryGetTile(x, y, out Tile hit, 5) || !hit.HasTile || hit.TileType != cactusType) {
				return false;
			}
			Vector2 hitWorld = new(x * 16 + 8, y * 16 + 8);
			if (Vector2.DistanceSquared(player.Center, hitWorld) > MaxReach * MaxReach) {
				return false;
			}

			// Walk down at most 8 tiles to find the sand directly beneath the Metal Cactus column.
			int groundY = y + 1;
			for (int k = 1; k <= 8; k++) {
				if (TileSafety.TryGetTile(x, y + k, out Tile below, 5) && below.HasTile && below.TileType != cactusType
					&& (Main.tileSolid[below.TileType] || Main.tileSolidTop[below.TileType])) {
					groundY = y + k;
					break;
				}
			}

			// 0.29.0 (user: "make so the metal cactus explodes after mechactus is defeated"): the cactus is no longer chopped down;
			// it stands through the fight and blows up after it (MetalCactusDetonation). The meteor lands beside it, on the side
			// away from the striker, so it neither buries the cactus nor lands on them.
			int away = player.Center.X <= x * 16 + 8 ? 1 : -1;
			FindLanding(x, groundY, away, out int landX, out int landY);
			if (!MechactusSystem.Triggered) {
				MechactusSystem.TriggeredFlag = true;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.WorldData);
				}
			}

			var source = new EntitySource_TileInteraction(player, x, y);
			return SpawnMeteorDrop(source, landX * 16 + 8, landY * 16, playerIndex);
		}

		/// <summary>Ground <see cref="LandOffset"/> tiles from the cactus on side <paramref name="dir"/> (then the other side), the
		/// first surface within <see cref="LandScan"/> rows of the cactus's ground; none: the cactus's own spot (before 0.29.0's).</summary>
		private static bool FindLanding(int cactusX, int groundY, int dir, out int landX, out int landY) {
			for (int side = 0; side < 2; side++) {
				int lx = cactusX + (side == 0 ? dir : -dir) * LandOffset;
				for (int k = 0; k <= LandScan * 2; k++) {
					int y = groundY + (k % 2 == 0 ? k / 2 : -(k + 1) / 2);
					if (TileSafety.InWorld(lx, y, 50) && IsSolidGround(lx, y) && !IsSolidGround(lx, y - 1)) {
						landX = lx;
						landY = y;
						return true;
					}
				}
			}
			landX = cactusX;
			landY = groundY;
			return false;
		}

		public static bool CanUsePod(Player player) {
			return player != null && player.active && player.ZoneDesert && !NPC.AnyNPCs(ModContent.NPCType<Mechactus>())
				&& FindPodGround(player, out _, out _);
		}

		public static void RequestFromPod(Player player) {
			if (player == null || player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TrySpawnFromPod(player.whoAmI);
			}
			else if (!CoolingDown()) {
				ModContent.GetInstance<MechactusSummonPacket>().Send(fromItem: true, 0, 0);
			}
		}

		internal static bool TrySpawnFromPod(int playerIndex) {
			if (!ValidPlayer(playerIndex, out Player player) || !player.ZoneDesert) {
				return false;
			}
			if (!FindPodGround(player, out int gx, out int gy)) {
				return false;
			}
			if (!MechactusSystem.Triggered) {
				MechactusSystem.TriggeredFlag = true;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.WorldData);
				}
			}
			return SpawnMeteorDrop(player.GetSource_ItemUse(player.HeldItem), gx * 16 + 8, gy * 16, playerIndex);
		}

		public static bool FindPodGround(Player player, out int x, out int ground) {
			int px = (int)(player.Center.X / 16f);
			int py = (int)(player.Bottom.Y / 16f);
			int dir = player.direction >= 0 ? 1 : -1;
			for (int i = 0; i < 3; i++) {
				x = px + (i == 0 ? dir * PodSpawnDistance : i == 1 ? -dir * PodSpawnDistance : 0);
				for (int y = py - ScanUp; y <= py + ScanDown; y++) {
					if (IsSolidGround(x, y) && !IsSolidGround(x, y - 1) && TileSafety.InWorld(x, y, 50)) {
						ground = y;
						return true;
					}
				}
			}
			x = ground = 0;
			return false;
		}

		private static bool IsSolidGround(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile tile, 2) && tile.HasTile && !tile.IsActuated
				&& (Main.tileSolid[tile.TileType] || Main.tileSolidTop[tile.TileType]);
		}

		private static bool ValidPlayer(int playerIndex, out Player player) {
			player = null;
			if (Main.netMode == NetmodeID.MultiplayerClient || playerIndex < 0 || playerIndex >= Main.maxPlayers) {
				return false;
			}
			player = Main.player[playerIndex];
			return player.active && !player.dead && !NPC.AnyNPCs(ModContent.NPCType<Mechactus>());
		}

		private static bool SpawnMeteorDrop(IEntitySource source, int landX, int landBottomY, int targetIndex) {
			Player target = Main.player[targetIndex];
			float slant = target.Center.X <= landX ? MeteorDropSlant : -MeteorDropSlant;
			int spawnX = (int)Math.Clamp(landX + slant, 640f, Main.maxTilesX * 16f - 640f);
			int spawnY = (int)Math.Max(320f, landBottomY - MeteorDropHeight);
			int type = ModContent.NPCType<Mechactus>();
			// Pass landing coordinates in ai2/ai3; Mechactus.OnSpawn captures them into synced extra-AI and zeroes ai2/ai3.
			if (!SafeSpawn.TryNewNPC(source, spawnX, spawnY, type, out NPC boss, ai2: landX, ai3: landBottomY, target: targetIndex, critical: true)) {
				return false;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Main.NewText(Language.GetTextValue("Announcement.HasAwoken", boss.TypeName), AwokenColor);
			}
			else if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Announcement.HasAwoken", boss.GetTypeNetName()), AwokenColor);
			}
			return true;
		}
	}

	/// <summary>Client -> server summon request for <see cref="Mechactus"/>.</summary>
	public sealed class MechactusSummonPacket : CogpunkPacket
	{
		public void Send(bool fromItem, int x, int y) {
			ModPacket packet = Begin();
			packet.Write(fromItem);
			packet.Write((short)x);
			packet.Write((short)y);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			bool fromItem = reader.ReadBoolean();
			short x = reader.ReadInt16();
			short y = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			if (fromItem) {
				MechactusSummon.TrySpawnFromPod(sender);
			}
			else {
				MechactusSummon.TrySpawnFromCactus(sender, x, y);
			}
		}
	}
}
