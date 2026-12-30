using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// The game's own shield dashes no longer parry (0.97.0, user, 2026-12-30: "remove the dash parry tech of base terraria shield dashes on our mod, the dash should still bounce and deal damage but it should not ignore contact
	/// damage"): the Shield of Cthulhu's (<c>dash</c> 2) and the Solar Flare armor's (3).
	/// <para>Vanilla (decompiled <c>Player.DashMovement</c>) gives whoever rams an enemy 4 ticks in which nothing hurts them, and the enemy the Shield of Cthulhu hit can't touch them until that dash is over
	/// (<c>Update_NPCCollision</c>: <c>i == eocHit &amp;&amp; eocDash &gt; 0</c>). Both are taken back between the two, in vanilla's own order: the immunity is noted before the dash moves (<see cref="PostUpdateRunSpeeds"/>), and
	/// just before each enemy's touch is worked out (<see cref="CanBeHitByNPC"/>) it is what it was. The strike, the knockback, the bounce and the solar dash's way through everybody stay vanilla's: being hurt by whom they ram
	/// doesn't stop it.</para>
	/// <para>The Shield of Cthulhu strikes from a little further than a body touches (half a tick's way and 4 px), so that by its luck they would bounce off before the enemy could: whoever is rammed is met (<see
	/// cref="Meet"/>).</para>
	/// </summary>
	public sealed class ShieldDash : ModPlayer
	{
		private bool immune, noBlink, noted, safe;
		private int immuneTime, struck, rammed = -1;
		private Vector2 speed;                                     // what the dash made of it this tick

		private bool Shield => Player.dash is 2 or 3 && !Player.mount.Active;

		/// <summary>Before the dash of this tick.</summary>
		public override void PostUpdateRunSpeeds() {
			(immune, noBlink, immuneTime, struck) = (Player.immune, Player.immuneNoBlink, Player.immuneTime, Player.eocHit);
			noted = false;
			rammed = -1;
		}

		/// <summary>Asked for each enemy that could touch them, after the dash and before vanilla looks at the immunity and at whom the shield has hit.</summary>
		public override bool CanBeHitByNPC(NPC npc, ref int cooldownSlot) {
			TakeBack();
			return true;
		}

		private void TakeBack() {
			if (noted || !Shield) {
				return;
			}
			noted = true;
			bool strikes = Player.dash == 2 ? struck < 0 && Player.eocHit >= 0 : Player.dashDelay < 0;
			if (strikes && Player.immune && !immune && Player.immuneTime <= 4) {
				(Player.immune, Player.immuneNoBlink, Player.immuneTime) = (false, noBlink, immuneTime);
			}
			if (Player.dash == 2 && Player.eocHit >= 0 && Player.eocHit < Main.maxNPCs && Player.eocDash > 0) {
				if (struck < 0) {
					rammed = Player.eocHit;
				}
				Player.eocHit = Main.maxNPCs;                       // it has hit, as before, but nobody in particular: whom it rammed can touch them
			}
			(speed, safe) = (Player.velocity, Player.immune);
		}

		public override void PreUpdateMovement() {
			TakeBack();
			if (!noted || Player.whoAmI != Main.myPlayer || Player.dead) {
				return;
			}
			if (rammed >= 0 && !Player.immune && Main.npc[rammed].active) {
				Meet(Main.npc[rammed]);
			}
			if (Player.immune && !safe && (rammed >= 0 || Player.dash == 3 && Player.dashDelay < 0)) {
				Player.velocity = speed;                               // hurt by it, not held up
			}
		}

		/// <summary>The owner: vanilla's own contact rules once more, as if the bodies had met.</summary>
		private void Meet(NPC npc) {
			Rectangle me = Player.Hitbox, it = npc.Hitbox;
			if (me.Intersects(it)) {
				return;                                                // they did, and it couldn't hurt them
			}
			Vector2 at = Player.position;
			Player.position += new Vector2(it.Left >= me.Right ? it.Left - me.Right + 2 : it.Right <= me.Left ? it.Right - me.Left - 2 : 0, it.Top >= me.Bottom ? it.Top - me.Bottom + 2 : it.Bottom <= me.Top ? it.Bottom - me.Top - 2 : 0);
			Player.Update_NPCCollision();
			Player.position = at;
		}
	}
}
