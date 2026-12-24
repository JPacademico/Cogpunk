using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Umbuzeiro
{
	/// <summary>The local player finds the tree: within <see cref="UmbuzeiroSystem.FindRange"/> tiles of its trunk (checked every
	/// half second; the server decides in multiplayer).</summary>
	public sealed class UmbuzeiroPlayer : ModPlayer
	{
		private int timer;

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || ++timer < 30) {
				return;
			}
			timer = 0;
			if (UmbuzeiroSystem.Found || !UmbuzeiroSystem.Near(Player, UmbuzeiroSystem.FindRange)) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				UmbuzeiroSystem.MarkFound();
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<UmbuFoundPacket>().Send();
			}
		}
	}

	/// <summary>Client -> server: "I found the tree." Checked: the sender alive and within reach of it (lag allowed for).</summary>
	public sealed class UmbuFoundPacket : CogpunkPacket
	{
		public void Send() {
			ModPacket packet = Begin();
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			if (UmbuzeiroSystem.Near(Main.player[sender], UmbuzeiroSystem.FindRange + 20)) {
				UmbuzeiroSystem.MarkFound();
			}
		}
	}

	/// <summary>Client -> server: "I put one of this item in this socket" (the client took it from its cursor already). The server
	/// checks the sender, the socket and the item; a refused item is dropped back at the sender's feet.</summary>
	public sealed class UmbuSocketPacket : CogpunkPacket
	{
		public void Send(int slot, int type) {
			ModPacket packet = Begin();
			packet.Write((byte)slot);
			packet.Write(type);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int slot = reader.ReadByte();
			int type = reader.ReadInt32();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || type <= 0 || type >= ItemLoader.ItemCount) {
				return;
			}
			Player player = Main.player[sender];
			if (!player.active) {
				return;
			}
			if (!UmbuzeiroSystem.TrySocket(player, slot, type)) {
				UmbuzeiroSystem.GiveBack(player, type);
			}
		}
	}

	/// <summary>Client -> server: "I planted a tree here" (its top-left; the object itself came first, decompiled
	/// <c>Player.PlaceThing_Tiles_PlaceIt</c>). The server checks the tree is there before it guards those columns.</summary>
	public sealed class UmbuPlantedPacket : CogpunkPacket
	{
		public void Send(Point16 topLeft) {
			ModPacket packet = Begin();
			packet.Write(topLeft.X);
			packet.Write(topLeft.Y);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			short x = reader.ReadInt16(), y = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server || !TileSafety.InWorld(x, y)) {
				return;
			}
			UmbuzeiroSystem.AddTree(new Point16(x, y));
		}
	}

	/// <summary>Server -> clients: the tree took the last offering (no payload: its place came with the world data).</summary>
	public sealed class UmbuBlessPacket : CogpunkPacket
	{
		public void Send() {
			ModPacket packet = Begin();
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				UmbuzeiroSystem.Bless();
			}
		}
	}
}
