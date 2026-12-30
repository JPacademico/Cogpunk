using System;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Networking
{
	/// <summary>
	/// A projectile that something else has changed tells the other players of it (0.98.0; found by <c>tools/server-test/Mirror.cs.txt</c>, which holds every shot against what another player sees of it).
	/// <para>Decompiled <c>Projectile.Update</c> begins with <c>netUpdate = false</c>: a projectile that asks for it in its own turn is sent at the end of that turn, but one that is asked for it by somebody else (the whip whose
	/// blow bursts the spikes an enemy carries, a newer soul that lets the oldest one fade, the whistle that hitches a wagon on) forgets it before it is ever sent, and stays as it was on every other screen. <c>netUpdate2</c>
	/// is vanilla's own note for a sending that has to wait, read at the end of the turn: what was asked for between two turns goes there. Ours only.</para>
	/// If the detour can't be made, the game plays on as before (D0 rule 14).
	/// </summary>
	public sealed class OutsideUpdates : ModSystem
	{
		public override void Load() {
			try {
				On_Projectile.Update += Keep;
			}
			catch (Exception e) {
				SafeLog.Warn("OutsideUpdates", "Shots changed by others are not sent to other players: " + e.Message);
			}
		}

		private static void Keep(On_Projectile.orig_Update orig, Projectile self, int i) {
			if (self.netUpdate && self.active && Main.netMode != NetmodeID.SinglePlayer && self.ModProjectile is { Mod: CogpunkMod }) {
				self.netUpdate2 = true;
			}
			orig(self, i);
		}
	}
}
