using System;
using System.IO;
using Cogpunk.Content.HellDataCenter.Tiles;
using Cogpunk.Content.HellDataCenter.Vault;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter.Coils
{
	/// <summary>
	/// What a Tesla coil (<see cref="PowerPylonTile"/>) knows (0.99.0, user, 2026-12-30: "they should charge with time (10 seconds) and deal eletric damage to the closest target (player or npc) when charged (5 blocks range only)
	/// then recharging again, make it unbreakable like a enviromental trap").
	/// <para>It charges for <see cref="ChargeTicks"/>, then waits. Whoever comes within <see cref="Reach"/> of its tower, in its sight, is felt for <see cref="FeelTicks"/> ticks (light reaches out for them: time to step back), then
	/// the nearest of all is struck (<see cref="TeslaBolt"/>) and it begins again. Players and enemies alike; townsfolk and critters it leaves alone (mine).</para>
	/// <para>One of the building's own that kills an enemy has fed (0.102.0, <see cref="CoilVault"/>): its light is green ever after.</para>
	/// <para>The server decides. The charge is counted from one moment on every side alike, so nothing is sent but that moment: with the tile's data, and when it strikes.</para>
	/// </summary>
	public sealed class TeslaCoilEntity : ModTileEntity
	{
		public const int ChargeTicks = 10 * 60, FeelTicks = 30, ReachTiles = 5;
		public const float Reach = ReachTiles * 16f;
		public const int Width = PowerPylonTile.Wide * 16, Height = PowerPylonTile.Tall * 16;

		private uint began = Main.GameUpdateCount;             // its charge began then
		private int feeling;                                    // server: ticks it has felt somebody

		/// <summary>It has struck before (a new one isn't hot).</summary>
		public bool Struck { get; private set; }

		/// <summary>Ticks since it began to charge, up to <see cref="ChargeTicks"/>.</summary>
		public int Elapsed => (int)Math.Min(ChargeTicks, unchecked(Main.GameUpdateCount - began));
		public float Charge => Elapsed / (float)ChargeTicks;
		public bool Full => Elapsed >= ChargeTicks;

		/// <summary>One of the building's six, and it has killed an enemy.</summary>
		public bool Fed => CoilVault.HasFed(Position.X, Position.Y);

		public Rectangle Body => new(Position.X * 16, Position.Y * 16, Width, Height);
		/// <summary>The middle of its torus, where its lightning leaves it.</summary>
		public Vector2 Crown => new(Position.X * 16 + Width * 0.5f, Position.Y * 16 + 18f);

		public override bool IsTileValidForEntity(int x, int y) => TileSafety.TryGetTile(x, y, out Tile tile) && tile.HasTile && tile.TileType == ModContent.TileType<PowerPylonTile>() && tile.TileFrameX == 0 && tile.TileFrameY == 0;

		/// <summary>The server or a single player, every tick.</summary>
		public override void Update() {
			if (Main.netMode == NetmodeID.MultiplayerClient || !IsTileValidForEntity(Position.X, Position.Y)) {
				return;
			}
			if (!Full) {
				feeling = 0;
				return;
			}
			if (!TryFindNearest(out int who, out Vector2 from)) {
				feeling = Math.Max(0, feeling - 2);
				return;
			}
			if (++feeling >= FeelTicks && SafeSpawn.TryNewProjectile(new EntitySource_TileUpdate(Position.X, Position.Y), from, Vector2.Zero, ModContent.ProjectileType<TeslaBolt>(), TeslaBolt.Field, 6f, out _, ai0: who,
				ai1: Main.rand.Next(1000), ai2: ID)) {
				began = Main.GameUpdateCount;
				Struck = true;
				feeling = 0;
				Tell();
			}
		}

		/// <summary>The server or a single player, once a world is loaded: its coils go on from somewhere in their round, each from somewhere else. One set down by hand begins at nothing.</summary>
		internal static void WakeAll() {
			foreach (TileEntity it in ByID.Values) {
				if (it is TeslaCoilEntity coil) {
					coil.began = unchecked(Main.GameUpdateCount - (uint)((coil.Position.X * 37 + coil.Position.Y * 91) % ChargeTicks));
				}
			}
		}

		internal void Tell() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.TileEntitySharing, number: ID, number2: Position.X, number3: Position.Y);
			}
		}

		// ---- whom ----------------------------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Players by their number, enemies as -(theirs + 1).</summary>
		public static int Encode(NPC npc) => -(npc.whoAmI + 1);

		/// <summary>Somebody it strikes: enemies, target dummies among them; nobody's friend, no critter, nobody who can't be hurt.</summary>
		public static bool Minds(NPC npc) => npc.active && npc.life > 0 && !npc.friendly && !npc.townNPC && !npc.dontTakeDamage && !npc.CountsAsACritter && !NPCID.Sets.ProjectileNPC[npc.type];

		public static bool Minds(Player player) => player.active && !player.dead && !player.ghost;

		private static float Gap(Rectangle a, Rectangle b) {
			float x = Math.Max(0, Math.Max(a.Left - b.Right, b.Left - a.Right)), y = Math.Max(0, Math.Max(a.Top - b.Bottom, b.Top - a.Bottom));
			return x * x + y * y;
		}

		/// <summary>The nearest of all within its reach that its torus, or the middle of its column, can see (<paramref name="from"/>: which). Every side finds the same: the server to strike, a client to show whom it feels for.</summary>
		public bool TryFindNearest(out int who, out Vector2 from) {
			who = 0;
			from = Crown;
			Rectangle body = Body;
			float best = Reach * Reach + 0.01f;
			bool any = false;
			foreach (Player player in Main.ActivePlayers) {
				if (Minds(player) && Gap(body, player.Hitbox) is float d && d < best && Sees(player.Hitbox, out Vector2 eye)) {
					(best, who, from, any) = (d, player.whoAmI, eye, true);
				}
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (Minds(npc) && Gap(body, npc.Hitbox) is float d && d < best && Sees(npc.Hitbox, out Vector2 eye)) {
					(best, who, from, any) = (d, Encode(npc), eye, true);
				}
			}
			return any;
		}

		private bool Sees(Rectangle it, out Vector2 eye) {
			eye = Crown;
			if (Collision.CanHitLine(eye, 1, 1, it.TopLeft(), it.Width, it.Height)) {
				return true;
			}
			eye.Y += Height * 0.4f;
			return Collision.CanHitLine(eye, 1, 1, it.TopLeft(), it.Width, it.Height);
		}

		// ---- kept and sent ----------------------------------------------------------------------------------------------------------------------------------------------

		public override void NetSend(BinaryWriter writer) {
			writer.Write((ushort)Elapsed);
			writer.Write(Struck);
		}

		public override void NetReceive(BinaryReader reader) {
			began = unchecked(Main.GameUpdateCount - Math.Min((uint)reader.ReadUInt16(), ChargeTicks));
			Struck = reader.ReadBoolean();
		}
	}
}
