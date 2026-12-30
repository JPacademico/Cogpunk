using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Continuous beams (0.97.0, user, 2026-12-30: "continuous beam attacks cant be bounced"): what holds its place and burns along a line, or pours out of a mouth, tick after tick. There is nothing in them to send back. Ours
	/// never move by their velocity (<c>ShouldUpdatePosition</c>); vanilla's are told by their AI (decompiled <c>Projectile.SetDefaults</c>): the flamethrowers (23), the Martian Saucer's death ray (79), the thick lasers (84:
	/// the Moon Lord's, the Stardust Cell's), Betsy's breath (136) and the Empress of Light's sun dance (180).
	/// </summary>
	public static class BeamShot
	{
		public static bool Is(Projectile p) => p.aiStyle is 23 or 79 or 84 or 136 or 180 || p.ModProjectile?.ShouldUpdatePosition() == false;
	}
}
