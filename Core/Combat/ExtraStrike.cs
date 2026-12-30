using System;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A strike of its own that comes with somebody's blow, its damage worked out already (0.91.0: the holy half of the Paladin's Hammer, what the third shock adds; before them the Star of Honor's burst). It
	/// runs none of the hooks a hit does, so it can't set anything off, itself included, and neither defense nor damage reduction is asked. Whoever works the blow out calls it: the striking player's
	/// client, or the server for its own.
	/// </summary>
	internal static class ExtraStrike
	{
		/// <param name="byPlayer">A player's own: the kill is theirs, and their DPS Meter counts it.</param>
		/// <param name="knockback">How hard it throws them, their own resistance not yet counted; it goes with the strike, so every side sees the same throw.</param>
		/// <returns>What it took.</returns>
		public static int Deal(NPC target, int damage, int direction, DamageClass kind, bool byPlayer = true, float knockback = 0f) {
			if (damage <= 0 || !target.active || target.life <= 0 || target.dontTakeDamage) {
				return 0;
			}
			NPC.HitInfo hit = new() { Damage = damage, SourceDamage = damage, DamageType = kind, HitDirection = direction, Knockback = Math.Max(0f, knockback * target.knockBackResist) };
			int done = target.StrikeNPC(hit, noPlayerInteraction: !byPlayer);
			if (Main.netMode != NetmodeID.SinglePlayer) {
				NetMessage.SendStrikeNPC(target, in hit);
			}
			if (Main.dedServ) {
				target.netUpdate = true;
			}
			else if (byPlayer && !target.HideStrikeDamage && Main.LocalPlayer.accDreamCatcher) {
				Main.LocalPlayer.addDPS(done);
			}
			return done;
		}
	}
}
