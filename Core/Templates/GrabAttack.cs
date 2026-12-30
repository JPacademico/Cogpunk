using System;
using Cogpunk.Core.Combat;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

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
	/// <item><b>Nothing else</b> (0.88.0, user: "during grab attacks animation players should not be able to be damaged by other stuff outside of the grab untill the grab ends (so it does not feel
	/// unfair)"): as long as a grab has somebody, no other shot, touch, trap, burn, poison or water takes life from them (<see cref="Hold"/>, <see cref="GrabGuard"/>).</item>
	/// </list>
	/// So far: Trash-Tr0m's suck, crush and spit (<c>TrashTr0m.Attacks</c>), Horacio's leap and slam (<c>Horacio.Fight</c>), the Salamancer's lunge and leap
	/// (<c>Salamancer.Fight</c>), the Lethal Learning Mechanism's tentacles (<c>MindVictim</c>), and the Blob (<c>Blob</c>), which takes its hit bite by bite and, by the user's own words, is not
	/// invincible meanwhile.
	/// </summary>
	public static class GrabAttack
	{
		public const float DamageScale = 1.5f;

		/// <summary>What a grab deals (Expert), from the boss's hardest normal hit (Expert).</summary>
		public static int Damage(int hardestNormalHit) => (int)MathF.Round(hardestNormalHit * DamageScale);

		/// <summary>The blow being struck now is a grab's own: the only one that reaches whoever is held.</summary>
		internal static bool Striking { get; private set; }

		/// <summary>Every tick a grab has <paramref name="player"/>, from whatever carries them (their own client at least): nothing but the grab hurts them.</summary>
		public static void Hold(Player player) => player.GetModPlayer<GrabGuard>().Hold();

		/// <summary>A grab has them now. What takes life without a blow of its own (<c>statLife</c>) asks this first.</summary>
		public static bool Holds(Player player) => player.GetModPlayer<GrabGuard>().Held;

		/// <summary>
		/// The held player's own client: the hit, <paramref name="expertDamage"/> in Expert and scaled to the mode as the
		/// boss's touch is (<paramref name="expertContact"/>: that touch in Expert). The boss immunity is cleared first: the catch was the
		/// warning. <paramref name="share"/>: of a hit struck in several parts, how much this one is; their armor counts for as much, so all the parts together take what one blow would.
		/// False when this isn't that player's client or it can't be hurt.
		/// </summary>
		public static bool Strike(NPC boss, int held, int expertDamage, int expertContact, int hitDirection, float knockback, HitElement element = HitElement.None, float share = 1f) {
			if (boss == null || held < 0 || held >= Main.maxPlayers || held != Main.myPlayer) {
				return false;
			}
			Player player = Main.player[held];
			if (!player.active || player.dead) {
				return false;
			}
			share = Math.Clamp(share, 0.05f, 1f);
			int damage = Math.Max(1, (int)Math.Round(boss.defDamage * (expertDamage / (float)Math.Max(1, expertContact)) * share));
			player.hurtCooldowns[ImmunityCooldownID.Bosses] = 0;
			Striking = true;
			Elements.Striking = element;
			try {
				return player.Hurt(PlayerDeathReason.ByNPC(boss.whoAmI), damage, hitDirection, cooldownCounter: ImmunityCooldownID.Bosses,
					dodgeable: false, scalingArmorPenetration: 1f - share, knockback: knockback) > 0.0;
			}
			finally {
				Striking = false;
				Elements.Striking = HitElement.None;
			}
		}
	}

	/// <summary>
	/// Whoever a grab attack has (<see cref="GrabAttack.Hold"/>): every blow but its own goes past them (vanilla asks <c>ImmuneTo</c> before anything else, on the hurt player's own client), what burns or
	/// poisons them waits, and so does their breath. It ends by itself a tick after nobody holds them any more.
	/// </summary>
	public sealed class GrabGuard : ModPlayer
	{
		private int held;

		public bool Held => held > 0;

		internal void Hold() => held = 2;

		public override void PreUpdate() {
			if (held > 0) {
				held--;
			}
		}

		public override void UpdateDead() => held = 0;

		public override void OnRespawn() => held = 0;

		public override bool ImmuneTo(PlayerDeathReason damageSource, int cooldownCounter, bool dodgeable) => Held && !GrabAttack.Striking;

		/// <summary>After every debuff has taken its share (decompiled <c>Player.UpdateLifeRegen</c>: the bad ones, then this, then what comes back by itself).</summary>
		public override void UpdateLifeRegen() {
			if (Held && Player.lifeRegen < 0) {
				Player.lifeRegen = 0;
			}
		}

		public override void PostUpdate() {
			if (Held) {
				Player.breathCD = 0;                                       // no breath is lost, and none drowns
			}
		}
	}
}
