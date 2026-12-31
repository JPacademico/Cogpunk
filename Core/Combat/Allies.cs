using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>Who shares what a player gives to those around them.</summary>
	public static class Allies
	{
		/// <summary>Anyone who isn't an enemy in PvP (vanilla's rule: both hostile and not on the same team); a player is their own ally.</summary>
		public static bool Are(Player a, Player b) => a.whoAmI == b.whoAmI || !(a.hostile && b.hostile && (a.team == 0 || a.team != b.team));
	}
}
