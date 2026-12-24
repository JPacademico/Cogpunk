using System;
using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Parry
{
	/// <summary>
	/// What the other sides must know of a player's parry, so that all of them run the same one (<see cref="ParryPlayer"/>):
	/// <list type="bullet">
	/// <item><b>Guard</b> (owner -> server -> others): the guard is up.</item>
	/// <item><b>Parried</b> (owner -> server -> others): it took a hit from <c>angle</c> at <c>at</c>; every side starts the same slow
	/// motion there.</item>
	/// <item><b>Struck</b> (another player's client -> server -> the owner): in PvP the attacker's client works the hit out and vanilla
	/// asks the victim nothing (decompiled <c>MessageBuffer</c>: <c>PlayerHurtV2</c> applies the damage), so the attacker's side holds
	/// its own hit back and tells the owner, whose guard then parries it.</item>
	/// </list>
	/// Always eleven bytes. The server passes on only what a player says of itself (or a hostile player's strike on a guard it knows
	/// of), no sooner than the cooldown allows, and every index and number is checked.
	/// </summary>
	public sealed class ParryPacket : CogpunkPacket
	{
		internal enum Kind : byte { Guard, Parried, Struck }

		/// <summary>How far from where this side has the player the spot may be, px (it moved while the packet travelled).</summary>
		private const float MaxDrift = 800f;

		internal void Send(Kind kind, int player, Vector2 at, float angle, int toClient = -1, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			Write(packet, kind, player, at, angle);
			packet.Send(toClient, ignoreClient);
		}

		internal static void Write(BinaryWriter writer, Kind kind, int player, Vector2 at, float angle) {
			writer.Write((byte)kind);
			writer.Write((byte)player);
			writer.Write((byte)(int)MathF.Round((MathHelper.WrapAngle(float.IsFinite(angle) ? angle : 0f) + MathHelper.Pi) / MathHelper.TwoPi * 255f));
			writer.Write(at.X);
			writer.Write(at.Y);
		}

		public override void Receive(BinaryReader reader, int sender) {
			byte kind = reader.ReadByte();
			int player = reader.ReadByte();
			float angle = reader.ReadByte() / 255f * MathHelper.TwoPi - MathHelper.Pi;
			Vector2 at = new(reader.ReadSingle(), reader.ReadSingle());
			if (kind > (byte)Kind.Struck || player >= Main.maxPlayers || !Main.player[player].active) {
				SafeLog.Warn("Net.Parry.Bad", "Dropped a parry packet of kind {0} for player {1}.", kind, player);
				return;
			}
			Player who = Main.player[player];
			ParryPlayer parry = who.GetModPlayer<ParryPlayer>();
			if (!float.IsFinite(at.X) || !float.IsFinite(at.Y) || Vector2.DistanceSquared(at, who.Center) > MaxDrift * MaxDrift) {
				at = who.Center;
			}
			if (Main.netMode == NetmodeID.Server) {
				Serve((Kind)kind, player, sender, parry, at, angle);
				return;
			}
			switch ((Kind)kind) {
				case Kind.Guard when player != Main.myPlayer:
					parry.Raise();
					break;
				case Kind.Parried when player != Main.myPlayer:
					parry.Land(at, angle);
					break;
				case Kind.Struck when player == Main.myPlayer:
					parry.StruckByPlayer(angle);
					break;
			}
		}

		private void Serve(Kind kind, int player, int sender, ParryPlayer parry, Vector2 at, float angle) {
			if (kind == Kind.Struck) {
				if (sender >= 0 && sender < Main.maxPlayers && sender != player && Main.player[sender].active && Main.player[sender].hostile
					&& Main.player[player].hostile && parry.GuardKnown) {
					Send(kind, player, at, angle, toClient: player);
				}
				return;
			}
			if (player != sender) {
				SafeLog.Warn("Net.Parry.Spoof", "Dropped a parry packet from client {0} for player {1}.", sender, player);
				return;
			}
			if (kind == Kind.Guard) {
				if (!parry.MayRaise) {
					return;
				}
				parry.Raise();
			}
			else {
				if (!parry.GuardKnown) {
					return;
				}
				parry.Land(at, angle);
			}
			Send(kind, player, at, angle, ignoreClient: sender);
		}
	}
}
