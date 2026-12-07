using Terraria;
using Terraria.ID;

namespace Cogpunk.Core.Networking
{
	/// <summary>
	/// Rules for packets that carry a <c>ModPlayer</c>'s own state (the <c>SyncPlayer</c> / <c>SendClientChanges</c>
	/// pattern: research bits, the Cogpunk slot, melee focus).
	/// <para><b>Why (0.22.0):</b> a client sends its join-time <c>SyncPlayer</c> while the server is still filling in
	/// that player (decompiled 1.4.4 <c>MessageBuffer</c> case 3: messages 4, 68, 16, 42, 50, the inventory, then
	/// <c>PlayerLoader.SyncPlayer(..., newPlayer: true)</c>), but the server only sets <c>Player.active</c> in
	/// <c>Player.Spawn</c>, when the client's message 12 arrives after it has loaded the world (case 12). A receive
	/// that dropped packets for an inactive player therefore threw away every join-time sync: the server kept empty
	/// research bits after each rejoin, so Rest in Peace's tombstone check (run on the server, decompiled
	/// <c>Player.DropTombstone</c>: <c>Main.netMode != 1</c>) failed until a node changed and a gravestone dropped.
	/// Vanilla's own join messages (4, 5, 16, 42, 50) write the joining player's slot whether or not it is active, and
	/// so do these now.</para>
	/// </summary>
	public static class PlayerStateSync
	{
		/// <summary>
		/// The player a received state packet may write. On the server: only the sender's own slot (a client speaks
		/// for its own player), active or still joining, while its connection is up. On clients: the slot the server
		/// named. False for an index out of range.
		/// </summary>
		public static bool TryAccept(int player, int sender, out Player target) {
			target = null;
			if (player < 0 || player >= Main.maxPlayers) {
				return false;
			}
			if (Main.netMode == NetmodeID.Server) {
				if (player != sender || sender < 0 || sender >= Netplay.Clients.Length || !Netplay.Clients[sender].IsActive) {
					return false;
				}
			}
			target = Main.player[player];
			return target != null;
		}

		/// <summary>
		/// The server relays a player's state to the other clients only once that player is active: a joining
		/// player's state reaches them with the rest of its sync when it spawns (decompiled
		/// <c>NetMessage.SyncOnePlayer</c>: message 14, then every <c>ModPlayer.SyncPlayer</c>), and a client that
		/// received it for an inactive slot would lose it (case 14 makes a new <c>Player</c> for a slot that wasn't active).
		/// </summary>
		public static bool ShouldRelay(Player target) => Main.netMode == NetmodeID.Server && target != null && target.active;
	}
}
