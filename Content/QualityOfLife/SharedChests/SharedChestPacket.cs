using System.IO;
using Cogpunk.Core.Networking;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife.SharedChests
{
	public sealed class SharedChestPacket : CogpunkPacket
	{
		internal enum Op : byte { Open, Request, Grant, Release, ReturnGrant, Reservations }

		internal void Send(Op op, int chest, uint session, byte scope, int client = -1, ulong mask = 0) {
			ModPacket packet = Begin();
			packet.Write((byte)op);
			packet.Write((short)chest);
			packet.Write(session);
			packet.Write(scope);
			if (op == Op.Reservations) {
				packet.Write(mask);
			}
			packet.Send(client);
		}

		public override void Receive(BinaryReader reader, int sender) {
			Op op = (Op)reader.ReadByte();
			int chest = reader.ReadInt16();
			uint session = reader.ReadUInt32();
			byte scope = reader.ReadByte();
			if ((uint)chest >= (uint)Main.maxChests || session == 0
				|| (scope > SharedChestSystem.Solo && scope != SharedChestSystem.None)) {
				return;
			}
			if (Main.netMode == NetmodeID.Server) {
				if ((uint)sender >= (uint)Main.maxPlayers || !Main.player[sender].active) {
					return;
				}
				if (op == Op.Request) {
					SharedChestSystem.Request(sender, chest, session, scope);
				}
				else if (op == Op.Release) {
					SharedChestSystem.Release(sender, chest, session, scope);
				}
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ulong mask = op == Op.Reservations ? reader.ReadUInt64() & SharedChestSystem.AllSlots : 0;
				SharedChestClient.Receive(op, chest, session, scope, mask);
			}
		}
	}
}
