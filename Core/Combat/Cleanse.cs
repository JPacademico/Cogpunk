using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Takes every debuff off a player (the Mechactus Core, 0.65.0; user: "transforming into the mech should clear all debuff,
	/// leaving the mech should also clear debufs"). What stays is what isn't harm done to the player: the effects vanilla lists as
	/// debuffs only so they can't be clicked off (<see cref="BuffID.Sets.NurseCannotRemoveDebuff"/>: campfires, candles, hunger,
	/// merfolk...) and recharge timers. <see cref="CogpunkSets.Cleansed"/> puts the real ones of that list back in reach.
	/// </summary>
	public static class Cleanse
	{
		/// <summary>Whether a cleanse takes this buff type off.</summary>
		public static bool Takes(int type) => type > 0 && type < Main.debuff.Length && Main.debuff[type]
			&& (!BuffID.Sets.NurseCannotRemoveDebuff[type] || CogpunkSets.Cleansed[type]);

		/// <summary>The player's own client (vanilla syncs its buff list to everyone when it changes).</summary>
		public static void Debuffs(Player player) {
			if (player == null || player.whoAmI != Main.myPlayer) {
				return;
			}
			// Backwards: DelBuff moves the later buffs down one slot.
			for (int slot = Player.MaxBuffs - 1; slot >= 0; slot--) {
				int type = player.buffType[slot];
				if (player.buffTime[slot] <= 0 || !Takes(type)) {
					continue;
				}
				player.DelBuff(slot);
				if (type == BuffID.PotionSickness) {
					player.potionDelay = 0;                  // vanilla copies the buff's time into it, never back to zero early
				}
			}
			HealBlock.Lift(player);
		}

		/// <summary>Takes one of them off, whichever, but Potion Sickness: what cleanses this often mustn't be a second healing potion (0.100.0, the Irradiated Scales; user, 2026-12-30: "should cleanse a random debuff upon activation
		/// (except potion sickness)"). The player's own client. Which one it was; 0: there was none.</summary>
		public static int OneOf(Player player) {
			if (player == null || player.whoAmI != Main.myPlayer) {
				return 0;
			}
			int found = 0, slot = -1;
			for (int k = 0; k < Player.MaxBuffs; k++) {
				int type = player.buffType[k];
				if (player.buffTime[k] > 0 && type != BuffID.PotionSickness && Takes(type) && Main.rand.NextBool(++found)) {
					slot = k;                                          // each of those found so far is as likely as any other
				}
			}
			if (slot < 0) {
				return 0;
			}
			int gone = player.buffType[slot];
			player.DelBuff(slot);
			return gone;
		}
	}
}
