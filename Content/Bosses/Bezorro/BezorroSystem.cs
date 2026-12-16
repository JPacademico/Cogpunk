using System;
using System.IO;
using Cogpunk.Content.Secrets;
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

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// Bezorro's world state: his kill (a world flag, saved by name, sent with the world data: it opens the ruins' Fundamental
	/// Stone for good, <see cref="FundamentalStones.GuardianDefeated"/>) and the fight now (the boss reports itself every tick on
	/// every side: <see cref="FightActive"/>, <see cref="IntroActive"/>; the arena's lock and the intro's grace read them).
	/// </summary>
	public sealed class BezorroSystem : ModSystem
	{
		public const string DownedFlagName = "DownedBezorro";
		private static int downedFlag = -1;
		private static int bossIndex = -1;
		private static uint bossSeen;
		private static bool intro, dying;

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
			BezorroSummon.ResetCooldown();
		}

		internal static void Track(int whoAmI, bool inIntro, bool isDying) {
			bossIndex = whoAmI;
			bossSeen = Main.GameUpdateCount;
			intro = inIntro;
			dying = isDying;
		}

		/// <summary>The boss, if he updated within the last two ticks.</summary>
		public static bool TryGetBoss(out NPC boss) {
			boss = null;
			if (bossIndex < 0 || bossIndex >= Main.maxNPCs || Main.GameUpdateCount - bossSeen > 2) {
				return false;
			}
			NPC npc = Main.npc[bossIndex];
			if (!npc.active || npc.ModNPC is not Bezorro) {
				return false;
			}
			boss = npc;
			return true;
		}

		/// <summary>Bezorro fights in the arena now (alive, not in his last bow).</summary>
		public static bool FightActive => TryGetBoss(out _) && !dying;

		/// <summary>His intro runs (nobody can be hurt).</summary>
		public static bool IntroActive => TryGetBoss(out _) && intro;
	}

	/// <summary>
	/// Waking Bezorro: a touch on the ruins' sealed Fundamental Stone before his first defeat (user: "he should spawn once the
	/// player try to interact with the fundamental stone of the ruin"), or the Rift Sigil used in the arena afterwards (the town
	/// NPC sells it once he has fallen: every boss's refight). The client asks; the server checks (the stone at that spot, the
	/// asker alive within reach, or in the arena for the sigil; no fight on; the ruins' wards down) and opens the rift on the
	/// arena's far side from the asker (<see cref="Bezorro"/>'s intro).
	/// </summary>
	public static class BezorroSummon
	{
		public const float StoneReach = 20f * 16f;
		public const int RequestCooldown = 60;
		public const int RiftOffsetTiles = 20;
		public const int FloorSearchRows = 40;
		private static readonly Color AwokenColor = new(175, 75, 255);   // vanilla's "has awoken!" colour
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

		/// <summary>Client: the ruins' stone (top-left <paramref name="left"/>, <paramref name="top"/>) was touched while sealed. True
		/// when it woke him (or he is already awake): the stone then says nothing else.</summary>
		public static bool RequestFromStone(Player player, int left, int top) {
			if (player == null || BezorroSystem.Downed || !FundamentalRuinsWards.AnyMechanicalBossDefeated) {
				return false;
			}
			if (NPC.AnyNPCs(ModContent.NPCType<Bezorro>())) {
				return true;
			}
			if (CoolingDown()) {
				return true;
			}
			SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.8f, Volume = 0.8f }, new Vector2(left * 16 + 32, top * 16 + 48));
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TrySpawn(player.whoAmI, left, top, false);
			}
			else {
				ModContent.GetInstance<BezorroSummonPacket>().Send(left, top, false);
			}
			return true;
		}

		/// <summary>Client: the Rift Sigil was used (its use already checked the arena and that he is absent).</summary>
		public static void RequestBySigil(Player player) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TrySpawn(player.whoAmI, -1, -1, true);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<BezorroSummonPacket>().Send(-1, -1, true);
			}
		}

		/// <summary>Server or singleplayer: validates the request and opens the rift.</summary>
		internal static bool TrySpawn(int playerIndex, int left, int top, bool bySigil) {
			if (Main.netMode == NetmodeID.MultiplayerClient || playerIndex < 0 || playerIndex >= Main.maxPlayers) {
				return false;
			}
			Player player = Main.player[playerIndex];
			int type = ModContent.NPCType<Bezorro>();
			if (!player.active || player.dead || NPC.AnyNPCs(type) || !BezorroArena.TryGetArena(out Rectangle arena)) {
				return false;
			}
			if (bySigil) {
				if (!BezorroArena.InArena(player, arena, 0)) {
					return false;
				}
			}
			else {
				if (BezorroSystem.Downed || !FundamentalRuinsWards.AnyMechanicalBossDefeated || !IsRuinsStone(left, top)) {
					return false;
				}
				Vector2 stone = new(left * 16 + FundamentalStoneTile.Width * 8, top * 16 + FundamentalStoneTile.Height * 8);
				if (Vector2.DistanceSquared(player.Center, stone) > StoneReach * StoneReach) {
					return false;
				}
			}
			int midX = arena.X + arena.Width / 2;
			int side = player.Center.X < midX * 16f ? 1 : -1;
			int riftX = Math.Clamp(midX + side * RiftOffsetTiles, arena.Left + 6, arena.Right - 6);
			if (!FloorUnder(riftX, arena, out int floorY)) {
				return false;
			}
			var source = bySigil ? player.GetSource_ItemUse(player.HeldItem) : (IEntitySource)new EntitySource_TileInteraction(player, left, top);
			if (!SafeSpawn.TryNewNPC(source, riftX * 16 + 8, floorY * 16, type, out NPC boss, target: playerIndex, critical: true)) {
				return false;
			}
			boss.direction = boss.spriteDirection = -side;
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Main.NewText(Language.GetTextValue("Announcement.HasAwoken", boss.TypeName), AwokenColor);
			}
			else if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Announcement.HasAwoken", boss.GetTypeNetName()), AwokenColor);
			}
			return true;
		}

		/// <summary>The ruins' stone's top-left tile.</summary>
		private static bool IsRuinsStone(int left, int top) {
			return TileSafety.TryGetTile(left, top, out Tile tile, TileSafety.EditMargin) && tile.HasTile
				&& tile.TileType == ModContent.TileType<FundamentalStoneTile>()
				&& FundamentalStoneTile.StyleAt(left, top, out int x0, out int y0) == FundamentalStones.Ruins && x0 == left && y0 == top;
		}

		/// <summary>The arena's floor under column <paramref name="x"/>: the first solid block going down from the middle of the dome
		/// (a bounded search, every tile checked).</summary>
		private static bool FloorUnder(int x, Rectangle arena, out int floorY) {
			floorY = 0;
			int start = arena.Y + arena.Height / 2;
			for (int y = start; y < start + FloorSearchRows && y < arena.Bottom + 2; y++) {
				if (TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) && t.HasTile && !t.IsActuated
					&& Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) {
					floorY = y;
					return true;
				}
			}
			return false;
		}
	}

	/// <summary>Client -> server: wake Bezorro (two shorts: the stone's top-left, -1 for the sigil; a flag: the sigil). Every field
	/// is checked by <see cref="BezorroSummon.TrySpawn"/>.</summary>
	public sealed class BezorroSummonPacket : CogpunkPacket
	{
		public void Send(int left, int top, bool bySigil) {
			ModPacket packet = Begin();
			packet.Write((short)left);
			packet.Write((short)top);
			packet.Write(bySigil);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			short left = reader.ReadInt16();
			short top = reader.ReadInt16();
			bool bySigil = reader.ReadBoolean();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			BezorroSummon.TrySpawn(sender, left, top, bySigil);
		}
	}

	/// <summary>Nobody is hurt while his intro plays (its camera holds; as the ruins' gate cutscene).</summary>
	public sealed class BezorroIntroPlayer : ModPlayer
	{
		public override void PostUpdateEquips() {
			if (!BezorroSystem.IntroActive) {
				return;
			}
			Player.immune = true;
			Player.immuneTime = Math.Max(Player.immuneTime, 6);
			Player.immuneNoBlink = true;
		}

		public override bool CanBeHitByNPC(NPC npc, ref int cooldownSlot) => !BezorroSystem.IntroActive;

		public override bool CanBeHitByProjectile(Projectile proj) => !BezorroSystem.IntroActive;
	}
}
