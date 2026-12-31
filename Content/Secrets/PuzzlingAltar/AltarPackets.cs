using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>Server -> everybody: how the quest stands, four bytes (<see cref="PuzzlingAltarSystem.WriteState"/>): the pieces on the altar, those in place, the two that are out there, where the sleepless one is.</summary>
	public sealed class AltarStatePacket : CogpunkPacket
	{
		public void Send() {
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			ModPacket packet = Begin();
			PuzzlingAltarSystem.WriteState(packet);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) => PuzzlingAltarSystem.ReadState(reader);
	}

	/// <summary>Client -> server, one byte: a piece I have put where it belongs, or <see cref="LayAll"/>: whatever I carry goes on the altar. The server looks whether the sender stands by the altar, and into their bags itself.</summary>
	public sealed class AltarHandPacket : CogpunkPacket
	{
		public const byte LayAll = 255;

		public void Send(byte what) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(what);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			byte what = reader.ReadByte();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			if (what == LayAll) {
				PuzzlingAltarSystem.Lay(Main.player[sender]);
			}
			else if (what < PuzzlingAltarSystem.Pieces) {
				PuzzlingAltarSystem.Place(Main.player[sender], what);
			}
		}
	}

	/// <summary>Server -> everybody: the altar goes to dust, there.</summary>
	public sealed class AltarDustPacket : CogpunkPacket
	{
		public void Send(Vector2 at) {
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			ModPacket packet = Begin();
			packet.WriteVector2(at);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			Vector2 at = reader.ReadVector2();
			if (Main.netMode == NetmodeID.MultiplayerClient && MathSafety.IsFinite(at)) {
				AltarFinale.Begin(at);
			}
		}
	}
}
