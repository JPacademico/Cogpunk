using System;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;

namespace Cogpunk.Core.Templates
{
	/// <summary>
	/// Grab attacks (user, 2026-12-24: "attacks like the trashtr0m suck and spit and horacio grab slam should be called "grab attacks"
	/// and they render the boss invencible during the animation, they should also deal more damage than normal attacks"): a boss takes
	/// hold of a player, does something to them and lets go.
	/// <list type="bullet">
	/// <item><b>Invincible</b>: a boss says when one is on (<see cref="BossNPC.Grabbing"/>: from the catch to the end of the animation, not
	/// the reach before it, which can miss), and <see cref="BossNPC"/> makes it untouchable for as long.</item>
	/// <item><b>Harder</b>: its hit is <see cref="DamageScale"/> times the boss's hardest normal hit (<see cref="Damage"/>). It is struck on
	/// the held player's own client (<see cref="Strike"/>), which owns that player's life, and nothing dodges or parries it: the way out
	/// is not to be caught.</item>
	/// </list>
	/// So far: Trash-Tr0m's suck, crush and spit (<c>TrashTr0m.Attacks</c>), Horacio's leap and slam (<c>Horacio.Fight</c>), the Salamancer's lunge and leap
	/// (<c>Salamancer.Fight</c>), and the Blob (<c>Blob</c>), which takes its hit bite by bite and, by the user's own words, is not invincible meanwhile.
	/// </summary>
	public static class GrabAttack
	{
		public const float DamageScale = 1.5f;

		/// <summary>What a grab deals (Expert), from the boss's hardest normal hit (Expert).</summary>
		public static int Damage(int hardestNormalHit) => (int)MathF.Round(hardestNormalHit * DamageScale);

		/// <summary>
		/// The held player's own client, once a grab: the hit, <paramref name="expertDamage"/> in Expert and scaled to the mode as the
		/// boss's touch is (<paramref name="expertContact"/>: that touch in Expert). The boss immunity is cleared first: the catch was the
		/// warning. False when this isn't that player's client or it can't be hurt.
		/// </summary>
		public static bool Strike(NPC boss, int held, int expertDamage, int expertContact, int hitDirection, float knockback) {
			if (boss == null || held < 0 || held >= Main.maxPlayers || held != Main.myPlayer) {
				return false;
			}
			Player player = Main.player[held];
			if (!player.active || player.dead) {
				return false;
			}
			int damage = Math.Max(1, (int)Math.Round(boss.defDamage * (expertDamage / (float)Math.Max(1, expertContact))));
			player.hurtCooldowns[ImmunityCooldownID.Bosses] = 0;
			return player.Hurt(PlayerDeathReason.ByNPC(boss.whoAmI), damage, hitDirection, cooldownCounter: ImmunityCooldownID.Bosses,
				dodgeable: false, knockback: knockback) > 0.0;
		}
	}
}
