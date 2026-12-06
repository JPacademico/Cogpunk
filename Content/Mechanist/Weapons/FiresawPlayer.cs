using System;
using System.IO;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Networking;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// The owner's swing lasts as long as its item animation. Observers time the pose from the swing message,
	/// since vanilla doesn't send the alternate item use or its animation timer.
	/// </summary>
	public sealed class FiresawPlayer : ModPlayer
	{
		private const int ResetGap = 20;
		private const byte UpFlag = 1, FireFlag = 2, LeftFlag = 4;
		internal const byte ValidFlags = UpFlag | FireFlag | LeftFlag;
		internal const int MaxSyncedDuration = 600;

		private uint startedAt;
		private int duration;
		private byte flags;

		private bool IsOwner => Player.whoAmI == Main.myPlayer;
		private uint Elapsed => Main.GameUpdateCount - startedAt;

		public bool Upswing => (flags & UpFlag) != 0;
		public bool Burning => (flags & FireFlag) != 0;
		public bool Active => duration > 0 && (IsOwner ? Player.itemAnimation > 0 : Elapsed < (uint)duration)
			&& Player.HeldItem.ModItem is Firesaw && !Player.dead && !Player.CCed && !Player.pulley;

		internal void BeginSwing() {
			bool upswing = duration > 0 && Elapsed <= (uint)(duration + ResetGap) && !Upswing;
			startedAt = Main.GameUpdateCount;
			duration = Math.Max(1, Player.itemAnimationMax);
			flags = (byte)((upswing ? UpFlag : 0) | (Player.altFunctionUse == 2 ? FireFlag : 0) | (Player.direction == -1 ? LeftFlag : 0));
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<FiresawSwingPacket>().Send(Player.whoAmI, (ushort)Math.Min(duration, MaxSyncedDuration), flags);
			}
		}

		internal void ApplyRemoteSwing(ushort ticks, byte swingFlags) {
			startedAt = Main.GameUpdateCount;
			duration = ticks;
			flags = swingFlags;
			DirectionalSwingPlayer aim = Player.GetModPlayer<DirectionalSwingPlayer>();
			aim.Offset = aim.Target;
		}

		public float Progress(int ticksBack) {
			int elapsed = IsOwner ? duration - Player.itemAnimation : (int)Math.Min(Elapsed, (uint)duration);
			return Math.Clamp((elapsed - ticksBack) / (float)Math.Max(1, duration), 0f, 1f);
		}

		public override void UpdateDead() => duration = 0;

		public override void PostItemCheck() {
			if (Main.dedServ) {
				return;
			}
			if (!Active) {
				if (IsOwner && Elapsed < (uint)duration) {
					duration = 0;
					if (Main.netMode == NetmodeID.MultiplayerClient) {
						ModContent.GetInstance<FiresawSwingPacket>().Send(Player.whoAmI, 0, 0);
					}
				}
				return;
			}
			if (!IsOwner) {
				Player.ChangeDir((flags & LeftFlag) == 0 ? 1 : -1);
				DirectionalSwing.Aim(Player);
				SwingPose.Apply(Player, Firesaw.SwingAngle(Player));
			}
			Firesaw.SwingEffects(Player);
		}
	}

	/// <summary>The swing's timing, direction and fire mode for the other clients' rendering.</summary>
	public sealed class FiresawSwingPacket : CogpunkPacket
	{
		internal void Send(int player, ushort ticks, byte flags, int ignoreClient = -1) {
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write(ticks);
			packet.Write(flags);
			packet.Send(-1, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int playerIndex = reader.ReadByte();
			ushort ticks = reader.ReadUInt16();
			byte flags = reader.ReadByte();
			if (playerIndex >= Main.maxPlayers || playerIndex == Main.myPlayer || ticks > FiresawPlayer.MaxSyncedDuration
				|| (flags & ~FiresawPlayer.ValidFlags) != 0 || (Main.netMode == NetmodeID.Server && playerIndex != sender)) {
				return;
			}
			Player player = Main.player[playerIndex];
			if (player == null || !player.active) {
				return;
			}
			if (Main.netMode == NetmodeID.Server) {
				Send(playerIndex, ticks, flags, sender);
			}
			else {
				player.GetModPlayer<FiresawPlayer>().ApplyRemoteSwing(ticks, flags);
			}
		}
	}
}
