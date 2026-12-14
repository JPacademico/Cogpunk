using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Core.Templates
{
	/// <summary>
	/// What an enemy is going for this tick: a player or another NPC (0.38.0: enemies that fight each other, the Nagas and
	/// the ruins' beetles). A plain copy of the target's box and motion, made fresh each tick (a struct: no allocation), so an
	/// AI written against it moves the same way after either kind. <see cref="Valid"/> is false for "nothing".
	/// </summary>
	public readonly struct AimTarget
	{
		public readonly Vector2 Position;
		public readonly int Width, Height;
		public readonly Vector2 Velocity;
		/// <summary>The player's or NPC's index (<see cref="IsPlayer"/> tells which array); -1 when not valid.</summary>
		public readonly int Index;
		public readonly bool IsPlayer;
		public readonly bool Valid;

		private AimTarget(Vector2 position, int width, int height, Vector2 velocity, int index, bool isPlayer) {
			Position = position;
			Width = width;
			Height = height;
			Velocity = velocity;
			Index = index;
			IsPlayer = isPlayer;
			Valid = true;
		}

		public static readonly AimTarget None = default;

		public static AimTarget Of(Player player) => player == null ? None
			: new AimTarget(player.position, player.width, player.height, player.velocity, player.whoAmI, true);

		public static AimTarget Of(NPC npc) => npc == null ? None
			: new AimTarget(npc.position, npc.width, npc.height, npc.velocity, npc.whoAmI, false);

		public Vector2 Center => Position + new Vector2(Width * 0.5f, Height * 0.5f);
		public Vector2 Top => Position + new Vector2(Width * 0.5f, 0f);
		public Vector2 Bottom => Position + new Vector2(Width * 0.5f, Height);
		public Rectangle Hitbox => new((int)Position.X, (int)Position.Y, Width, Height);

		/// <summary>The player this is, or null (an NPC, or nothing).</summary>
		public Player Player => Valid && IsPlayer && Index >= 0 && Index < Main.maxPlayers ? Main.player[Index] : null;

		/// <summary>The NPC this is, or null (a player, or nothing).</summary>
		public NPC Npc => Valid && !IsPlayer && Index >= 0 && Index < Main.maxNPCs ? Main.npc[Index] : null;
	}
}
