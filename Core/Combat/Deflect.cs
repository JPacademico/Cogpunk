using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>What bouncing and parrying an attack have in common (0.97.0, user, 2026-12-30: "bounces should give less imunity frames than getting hit. Parry aswell").</summary>
	public static class Deflect
	{
		/// <summary>How many ticks nothing hurts a player after they turned an attack: three quarters of what a hit gives (decompiled <c>Player.Hurt</c>: 40, and twice that with the Cross Necklace). The Parry key's own half a
		/// second (<c>ParryNumbers.WardTicks</c>, the user's) is the same 30.</summary>
		public static int Immunity(Player player) => player.longInvince ? 60 : 30;
	}
}
