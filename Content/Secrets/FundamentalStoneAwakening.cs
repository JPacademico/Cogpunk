using System;
using System.IO;
using Cogpunk.Core.Configs;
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

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// Waking the Fundamental Stones, the puzzle itself (0.78.0, user: "they should not need an item to activate. they should only need their guardian defeated and they
	/// activate when interacted with. ... to complete it the player has to activate all 5 stones in order (if it activates all 5 but in the wrong order they just
	/// deactivate again)"; until then a stone woke only in its turn, and two of them for an offering).
	/// <para>Any stone whose guardian is dead wakes at a touch, and stays awake: nothing says whether it was its turn. When the fifth wakes they hold for a moment (<see
	/// cref="VerdictTicks"/>); then, if they woke in the order of the poem's verses (<see cref="Order"/>), they are awake for good (<see cref="Aligned"/>); if not, all
	/// five fall asleep.</para>
	/// <para>The server decides (a client's touch is a <see cref="StoneTouchPacket"/>, checked: that stone at that spot, the sender alive within reach). Which stones are
	/// awake are world flags (saved by name, sent with the world data); in which order they woke only the server knows, and saves (<see cref="woken"/>).</para>
	/// <para>An awake stone's cuts glow gold instead of blue (<see cref="FundamentalStoneTile"/>); a client that sees a stone wake or fall asleep plays it (<see
	/// cref="Seen"/>).</para>
	/// </summary>
	public sealed class FundamentalStoneAwakening : ModSystem
	{
		/// <summary>The order of the poem's verses, by stone: the sun's, the fleur's, the mountain's, the cross's, the wave's.</summary>
		public static readonly int[] Order = { FundamentalStones.Westworld, FundamentalStones.Fleur, FundamentalStones.Ruins, FundamentalStones.Cross, FundamentalStones.Grotto };

		public const float TouchReach = 20f * 16f;               // the server's check of a touch (vanilla reach + lag slack)
		public const int VerdictTicks = 100;                     // all five awake, and then
		public const int DimTicks = 45;                          // a client: how long a stone's gold takes to go out

		private static readonly int[] awakeFlags = new int[FundamentalStones.Count];
		private static int alignedFlag = -1;
		private static readonly byte[] woken = new byte[FundamentalStones.Count];     // server: the stones in the order they woke
		private static int wokenCount, verdictIn;
		private static bool checkedOldStone;
		private static readonly sbyte[] seen = new sbyte[FundamentalStones.Count];   // clients: -1 unseen, 0 asleep, 1 awake
		private static readonly uint[] dimmedAt = new uint[FundamentalStones.Count];

		public override void Load() {
			for (int k = 0; k < FundamentalStones.Count; k++) {
				awakeFlags[k] = WorldFlagSystem.Register("StoneAwake" + (k + 1));
			}
			alignedFlag = WorldFlagSystem.Register("StonesAligned");
		}

		public override void ClearWorld() {
			wokenCount = verdictIn = 0;
			checkedOldStone = false;
			Array.Clear(woken);
			Array.Clear(dimmedAt);
			ResetSeen();
		}

		public override void SaveWorldData(TagCompound tag) {
			if (wokenCount > 0) {
				tag["StonesWoken"] = woken.AsSpan(0, wokenCount).ToArray();
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			wokenCount = 0;
			if (tag.ContainsKey("StonesWoken")) {
				foreach (byte stone in tag.GetByteArray("StonesWoken")) {
					Note(stone);
				}
			}
		}

		private static void Note(int stone) {
			if (stone >= 0 && stone < FundamentalStones.Count && wokenCount < woken.Length && Array.IndexOf(woken, (byte)stone, 0, wokenCount) < 0) {
				woken[wokenCount++] = (byte)stone;
			}
		}

		/// <summary>A new world: no stone seen yet (so a world loaded with stones awake plays nothing).</summary>
		public static void ResetSeen() => Array.Fill(seen, (sbyte)-1);

		public static bool Awake(int stone) => stone >= 0 && stone < FundamentalStones.Count && WorldFlagSystem.Get(awakeFlags[stone]);

		public static int AwakeCount {
			get {
				int n = 0;
				for (int k = 0; k < FundamentalStones.Count; k++) {
					if (Awake(k)) {
						n++;
					}
				}
				return n;
			}
		}

		/// <summary>All five stones woke in their order (for good).</summary>
		public static bool Aligned => WorldFlagSystem.Get(alignedFlag);

		/// <summary>The local player touched stone <paramref name="stone"/> (its top-left tile at <paramref name="left"/>, <paramref name="top"/>): asks the server to wake
		/// it.</summary>
		public static void RequestTouch(int stone, int left, int top) {
			if (FundamentalStones.Sealed(stone) || Awake(stone)) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TryWake(stone);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<StoneTouchPacket>().Send(stone, left, top);
			}
		}

		/// <summary>Server or singleplayer: stone <paramref name="stone"/> wakes, whichever it is, if its guardian is dead.</summary>
		public static void TryWake(int stone) {
			if (Main.netMode == NetmodeID.MultiplayerClient || stone < 0 || stone >= FundamentalStones.Count || FundamentalStones.Sealed(stone) || Awake(stone)) {
				return;
			}
			CatchUp();
			WorldFlagSystem.Flag(awakeFlags[stone]) = true;
			Note(stone);
			if (AwakeCount >= FundamentalStones.Count && !Aligned) {
				verdictIn = VerdictTicks;
			}
			Tell();
		}

		/// <summary>The flags and the order agree: in a world from before 0.78.0 stones are awake that no order was written down for, and they could only have woken in the
		/// poem's; and one that is asleep is in no order.</summary>
		private static void CatchUp() {
			int kept = 0;
			for (int k = 0; k < wokenCount; k++) {
				if (Awake(woken[k])) {
					woken[kept++] = woken[k];
				}
			}
			wokenCount = kept;
			foreach (int stone in Order) {
				if (Awake(stone)) {
					Note(stone);
				}
			}
		}

		public override void PostUpdateWorld() {
			if (!checkedOldStone) {                                  // once a world, on its first tick
				checkedOldStone = true;
				if (FundamentalStones.RemoveFromTarPit() && Awake(FundamentalStones.Fleur) && !Aligned) {
					WorldFlagSystem.Flag(awakeFlags[FundamentalStones.Fleur]) = false;       // it will wake where it stands next
					Tell();
				}
				CatchUp();
				if (AwakeCount >= FundamentalStones.Count && !Aligned) {
					verdictIn = VerdictTicks;                        // saved while they held
				}
			}
			if (verdictIn <= 0 || --verdictIn > 0) {
				return;
			}
			bool right = wokenCount == Order.Length;
			for (int k = 0; k < Order.Length && right; k++) {
				right = woken[k] == Order[k];
			}
			if (right) {
				WorldFlagSystem.Flag(alignedFlag) = true;
				Announce("Mods.Cogpunk.Secrets.StonesAligned");
			}
			else {
				for (int k = 0; k < FundamentalStones.Count; k++) {
					WorldFlagSystem.Flag(awakeFlags[k]) = false;
				}
				wokenCount = 0;
				Announce("Mods.Cogpunk.Secrets.StonesAsleep");
			}
			Tell();
		}

		private static void Tell() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		private static void Announce(string key) {
			Color colour = new(223, 185, 78);
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), colour);
			}
			else {
				Main.NewText(Language.GetTextValue(key), colour);
			}
		}

		// what clients see

		/// <summary>Clients: the stone's top-left tile is drawn this frame (<see cref="FundamentalStoneTile.DrawEffects"/>); a
		/// stone this client saw asleep that is now awake wakes here (and the other way round), once.</summary>
		public static void Seen(int stone, int left, int top) {
			if (stone < 0 || stone >= FundamentalStones.Count) {
				return;
			}
			bool awake = Awake(stone);
			sbyte was = seen[stone];
			seen[stone] = (sbyte)(awake ? 1 : 0);
			if (was < 0 || was == seen[stone]) {
				return;
			}
			Vector2 centre = new(left * 16f + FundamentalStoneTile.Width * 8f, top * 16f + FundamentalStoneTile.Height * 8f);
			if (awake) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.35f }, centre);
				SoundEngine.PlaySound(SoundID.Item4 with { Pitch = -0.5f, Volume = 0.6f }, centre);
				Burst(centre, DustID.GoldFlame, 30, -1f);
			}
			else {
				dimmedAt[stone] = Main.GameUpdateCount;
				SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.7f, Volume = 0.8f }, centre);
				Burst(centre, DustID.Smoke, 18, 0.5f);
			}
		}

		private static void Burst(Vector2 centre, int dust, int count, float rise) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(centre - new Vector2(28f, 40f), 56, 80, dust, out Dust d)) {
					d.noGravity = true;
					d.velocity = new Vector2(Main.rand.NextFloat(-1.2f, 1.2f), rise * Main.rand.NextFloat(0.5f, 2f));
					d.scale = 1.2f;
				}
			}
		}

		/// <summary>What is left of the gold of a stone this client saw fall asleep: 1 at once, 0 after <see cref="DimTicks"/> (0 for any other).</summary>
		public static float Flare(int stone) {
			if (stone < 0 || stone >= FundamentalStones.Count || dimmedAt[stone] == 0) {
				return 0f;
			}
			return Math.Max(0f, 1f - (Main.GameUpdateCount - dimmedAt[stone]) / (float)DimTicks);
		}
	}

	/// <summary>A client touched a stone: its number and its top-left tile (a byte and two shorts). The
	/// server acts only if that tile is that stone and the sender's living player stands within reach of it.</summary>
	public sealed class StoneTouchPacket : CogpunkPacket
	{
		public void Send(int stone, int left, int top) {
			ModPacket packet = Begin();
			packet.Write((byte)stone);
			packet.Write((short)left);
			packet.Write((short)top);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int stone = reader.ReadByte();
			int left = reader.ReadInt16(), top = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server || stone >= FundamentalStones.Count || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			Player player = Main.player[sender];
			if (!player.active || player.dead || !TileSafety.TryGetTile(left, top, out Tile tile) || !tile.HasTile
				|| tile.TileType != ModContent.TileType<FundamentalStoneTile>()
				|| FundamentalStoneTile.StyleAt(left, top, out int x0, out int y0) != stone || x0 != left || y0 != top) {
				return;
			}
			Vector2 centre = new(left * 16f + FundamentalStoneTile.Width * 8f, top * 16f + FundamentalStoneTile.Height * 8f);
			if (Vector2.DistanceSquared(player.Center, centre) > FundamentalStoneAwakening.TouchReach * FundamentalStoneAwakening.TouchReach) {
				return;
			}
			FundamentalStoneAwakening.TryWake(stone);
		}
	}
}
