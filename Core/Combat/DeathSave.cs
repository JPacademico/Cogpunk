using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// One death is refused once (0.99.0). Vanilla's <c>PreKill</c> asks every hook, whatever the first of them has said (decompiled <c>PlayerLoader.PreKill</c>: their answers are and-ed), so two things that can each keep a player
	/// alive would both be spent on the same blow. Whoever refuses it says so (<see cref="Take"/>); whoever is asked after that looks first (<see cref="Taken"/>). The local player's only: nobody else's death is decided here.
	/// </summary>
	public static class DeathSave
	{
		private static uint at;
		private static bool any;

		/// <summary>Something has refused this player's death in this very tick.</summary>
		public static bool Taken(Player player) => any && at == Main.GameUpdateCount && player.whoAmI == Main.myPlayer;

		public static void Take(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				(any, at) = (true, Main.GameUpdateCount);
			}
		}
	}
}
