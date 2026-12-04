using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Fungimancer
{
	/// <summary>
	/// The prism's confusion (0.16.0, user: "all players get confusion debuff (inverted controls)"): while the Fungimancer
	/// holds the prism, every player within the fight's reach (<see cref="Fungimancer.PrismConfusionRange"/>) is Confused
	/// (vanilla's <c>BuffID.Confused</c>: left and right swap, decompiled <c>Player.Update</c>). Each client gives it to its own
	/// player from the boss's synced state (buffs are the owner's; vanilla sends them); vanilla's immunities (the Trifold Map,
	/// the Ankh Charm) still count, as they do against his spores.
	/// <para>0.17.0 (user: "the confusion ... is lasting after the attack ends but it should end as the attack ends"): Confused
	/// is in vanilla's <c>BuffID.Sets.LongerExpertDebuff</c>, so <c>AddBuff</c> doubles its time in Expert (2.5x in Master,
	/// decompiled <c>Player.AddBuff_DetermineBuffTimeToAdd</c>): the prism's last 8 s became 16. Now its time is set to the
	/// prism's ticks left after each refresh (<see cref="RefreshTicks"/>), so it runs out with the attack; and if the attack is
	/// cut short (the boss dies, leaves or changes phase), the confusion this gave is taken away at once, unless something else
	/// has since given a longer one (<see cref="appliedUntil"/>).</para>
	/// </summary>
	public sealed class PrismPlayer : ModPlayer
	{
		public const int RefreshTicks = 10;

		private uint appliedUntil;                                         // the tick the prism's confusion was set to end; 0: none

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			NPC boss = FungimancerSystem.TrackedBoss();
			int left = boss?.ModNPC is Fungimancer f && !Player.dead
				&& Vector2.DistanceSquared(Player.Center, boss.Center) <= Fungimancer.PrismConfusionRange * Fungimancer.PrismConfusionRange
				? f.PrismTicksLeft : 0;
			if (left <= 0) {
				EndEarly();
				return;
			}
			if ((Main.GameUpdateCount + (uint)Player.whoAmI) % RefreshTicks != 0 && appliedUntil != 0) {
				return;
			}
			Player.AddBuff(BuffID.Confused, left);
			int i = Player.FindBuffIndex(BuffID.Confused);
			if (i >= 0 && Player.buffTime[i] > left) {
				Player.buffTime[i] = left;                                 // Expert's doubling undone: it ends with the prism
			}
			appliedUntil = i >= 0 ? Main.GameUpdateCount + (uint)left : 0u;
		}

		/// <summary>The prism is over (or out of reach): the confusion it gave, if it still has more than a tick or two to run
		/// and no other source has lengthened it, goes now.</summary>
		private void EndEarly() {
			if (appliedUntil == 0) {
				return;
			}
			uint now = Main.GameUpdateCount;
			uint until = appliedUntil;
			appliedUntil = 0;
			if (until <= now + 1) {
				return;                                                    // it is running out on its own this tick
			}
			int i = Player.FindBuffIndex(BuffID.Confused);
			if (i >= 0 && Player.buffTime[i] <= (int)(until - now) + 1) {
				Player.DelBuff(i);
			}
		}

		public override void OnEnterWorld() {
			appliedUntil = 0;
		}
	}
}
