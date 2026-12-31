using System;
using System.IO;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// The one thing that digs the mod's dungeons (0.100.0, user, 2026-12-30: "data center should be unbreakable so players cant destroy it to bypass the golem requirement. our other dungeons area should aswell like fundamental
	/// ruins and the disposal facility. Only the drill containment unity should be able to mine the dungeons"): their blocks (<see cref="GuardedTile"/>) and walls (<see cref="GuardedWall"/>) ask <see cref="Digs"/> before they
	/// give way, and give way to nothing else.
	/// <para><b>Who is digging.</b> Vanilla's drill digs through the very methods a pickaxe does (decompiled <c>Mount.UseDrill</c>: <c>WorldGen.CanKillTile</c> as it looks for a block, <c>Player.PickTile</c>, <c>PickWall</c>), which
	/// don't say whose blow it is. So its use is marked while it runs (a detour; the rider's own client, and everybody else's, whose copy of the drill looks for the same blocks to draw its beams at), and so is a message about a
	/// tile while it is read (<see cref="HijackGetData"/>): the server asks whether the player it comes from rides one within reach, a client whether anybody does. If the detour can't be made the drill digs no more than a pickaxe
	/// does (D0 rule 14).</para>
	/// <para>The marks are each thread's own: a client may read its messages on another thread than it plays on.</para>
	/// <para><b>Block swap.</b> Vanilla asks nobody before it swaps a wall for another (decompiled <c>WorldGen.ReplaceWall</c>): anybody with a wall in hand could strip a dungeon of its walls from the outside. A second detour asks.</para>
	/// </summary>
	public sealed class DungeonDrill : ModSystem
	{
		/// <summary>px from the rider's middle: the beams end 272 from it, and reach 49 to each side (decompiled); the rest is what a rider moves while the message travels.</summary>
		private const float Reach = 480f;

		[ThreadStatic] private static Player rider;                // whose drill is at work right now
		[ThreadStatic] private static int teller;                  // 1 + who sent the message about a tile that is being read; 0: none is

		public override void Load() {
			try {
				On_Mount.UseDrill += Drill;
				On_WorldGen.ReplaceWall += Swap;
			}
			catch (Exception e) {
				SafeLog.Warn("DungeonDrill", "The Drill Containment Unit can't dig the dungeons, or their walls can be swapped: " + e.Message);
			}
		}

		private static void Drill(On_Mount.orig_UseDrill orig, Mount self, Player mountedPlayer) {
			rider = mountedPlayer;
			try {
				orig(self, mountedPlayer);
			}
			finally {
				rider = null;
			}
		}

		private static bool Swap(On_WorldGen.orig_ReplaceWall orig, int x, int y, ushort targetWall) =>
			!(TileSafety.TryGetTile(x, y, out Tile tile) && WallLoader.GetWall(tile.WallType) is GuardedWall wall && wall.Keeps(x, y)) && orig(x, y, targetWall);

		public override bool HijackGetData(ref byte messageType, ref BinaryReader reader, int playerNumber) {
			teller = messageType == MessageID.TileManipulation ? playerNumber + 1 : 0;
			return false;
		}

		/// <summary>The messages have all been read.</summary>
		public override void PreUpdateEntities() => teller = 0;

		private static bool Rides(Player player, int i, int j) => player.active && !player.dead && player.mount.Active && player.mount.Type == MountID.Drill
			&& Vector2.DistanceSquared(player.Center, new Vector2(i * 16f + 8f, j * 16f + 8f)) < Reach * Reach;

		/// <summary>Whether it is a Drill Containment Unit that is at the tile right now.</summary>
		public static bool Digs(int i, int j) {
			if (rider != null) {
				return true;                                           // it has chosen the tile itself
			}
			if (teller == 0) {
				return false;
			}
			if (Main.netMode == NetmodeID.Server) {
				return teller <= Main.maxPlayers && Rides(Main.player[teller - 1], i, j);
			}
			foreach (Player player in Main.ActivePlayers) {
				if (Rides(player, i, j)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The server didn't let somebody break a tile that is gone on their own screen: they get it back.</summary>
		internal static void Refuse(int i, int j) {
			if (Main.netMode == NetmodeID.Server && teller > 0 && teller <= Main.maxPlayers) {
				NetMessage.SendTileSquare(teller - 1, i, j, 1);
			}
		}
	}
}
