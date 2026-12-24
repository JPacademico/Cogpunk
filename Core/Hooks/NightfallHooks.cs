using System;
using Cogpunk.Core.Events;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Cogpunk's night events are rolled before vanilla's (0.67.0, user, about the Rat Fever: "can spawn at nightime (event roll, but
	/// with priority over other events)").
	/// <para>Why a detour in Core/Hooks: vanilla rolls the Eye of Cthulhu (1 in 3), a mechanical boss (1 in 10) and the Blood Moon (1 in
	/// 9) inside <c>Main.UpdateTime_StartNight(ref bool stopEvents)</c> (decompiled 1.4.4), and skips all three when its
	/// <c>stopEvents</c> is already true (it sets it itself under lanterns); tModLoader has no hook before it. So the roll is made just
	/// before it (<see cref="InvasionDirector.RollDusk"/>), and when a Cogpunk event starts vanilla's own flag keeps the others out: no
	/// message of theirs is ever shown. A lantern night that would have come up over it is put off to the next night. Vanilla calls this
	/// from the clock and from <c>Main.SkipToTime</c>, on every side; the roll is the server's (or a single player's). If the detour
	/// can't be applied (a tModLoader update renamed the method), one error is logged, <see cref="Applied"/> stays false and the
	/// director rolls right after vanilla instead, taking back what vanilla rolled. tModLoader removes <c>On_</c> detours itself on
	/// unload.</para>
	/// </summary>
	public sealed class NightfallHooks : ModSystem
	{
		/// <summary>The detour is in place.</summary>
		public static bool Applied { get; private set; }

		public override void Load() {
			try {
				On_Main.UpdateTime_StartNight += RollFirst;
				Applied = true;
			}
			catch (Exception e) {
				Applied = false;
				SafeLog.Error("Hooks.Nightfall", e);
			}
		}

		public override void Unload() {
			Applied = false;
		}

		private static void RollFirst(On_Main.orig_UpdateTime_StartNight orig, ref bool stopEvents) {
			bool ours = false;
			// vanilla rolls nothing in a night the Enchanted Sundial is racing through (its own test, after it cleared the Moondial's)
			if (Main.netMode != NetmodeID.MultiplayerClient && !Main.fastForwardTimeToDawn && !stopEvents) {
				ours = InvasionDirector.RollDusk();
				stopEvents |= ours;
			}
			orig(ref stopEvents);
			if (ours && LanternNight.GenuineLanterns) {
				LanternNight.GenuineLanterns = false;                  // rolled inside vanilla's own night start: tomorrow instead
				LanternNight.NextNightIsLanternNight = true;
			}
		}
	}
}
