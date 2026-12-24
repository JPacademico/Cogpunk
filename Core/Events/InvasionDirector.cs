using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Events
{
	/// <summary>
	/// Runs every <see cref="CogpunkInvasion"/> on the server (or in singleplayer), around vanilla's own invasion
	/// code (decompiled <c>Main.DoUpdateInWorld</c>: <c>UpdateTime</c> -> <c>PostUpdateTime</c> ->
	/// <c>WorldGen.UpdateWorld</c> -> <c>UpdateInvasion</c> -> <c>PostUpdateInvasions</c>, server and singleplayer
	/// only from <c>UpdateInvasion</c> on).
	/// <para>Dawn rolls the invasions; nightfall rolls the night events (<see cref="CogpunkInvasion.NightEvent"/>, 0.67.0, user: "can
	/// spawn at nightime (event roll, but with priority over other events)"), from <see cref="NightfallHooks"/>, before vanilla rolls
	/// the Eye of Cthulhu, a mechanical boss and the Blood Moon: the night a Cogpunk event wins has none of them.</para>
	/// </summary>
	public sealed class InvasionDirector : ModSystem
	{
		private static bool lastDayTime;
		private static int lastVanillaType;
		private static bool tracking;

		public override void OnWorldLoad() {
			Track();
		}

		public override void OnWorldUnload() {
			tracking = false;
		}

		private static void Track() {
			lastDayTime = Main.dayTime;
			lastVanillaType = Main.invasionType;
			tracking = true;
		}

		public override void PostUpdateTime() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (!tracking) {
				Track();
				return;
			}
			bool dawn = !lastDayTime && Main.dayTime;
			if (lastDayTime && !Main.dayTime && !NightfallHooks.Applied && !Main.fastForwardTimeToDawn && RollDusk()) {
				ClearVanillaNight();                              // the detour is missing: vanilla has rolled already
			}
			bool vanillaStarted = lastVanillaType == 0 && Main.invasionType != 0;
			if (CogpunkInvasion.AnyActive) {
				if (vanillaStarted) {
					CancelVanilla();
				}
			}
			else if (dawn && lastVanillaType == 0) {
				RollDawn(vanillaStarted);
			}
			lastDayTime = Main.dayTime;
		}

		public override void PostUpdateInvasions() {
			var all = CogpunkInvasion.All;
			for (int i = 0; i < all.Count; i++) {
				all[i].UpdateServer();
			}
			lastDayTime = Main.dayTime;
			lastVanillaType = Main.invasionType;
		}

		private static void RollDawn(bool vanillaStarted) {
			if (Main.ShouldNormalEventsBeAbleToStart() || Main.eclipse || DD2Event.Ongoing || Main.snowMoon || Main.pumpkinMoon) {
				return;
			}
			var all = CogpunkInvasion.All;
			for (int i = 0; i < all.Count; i++) {
				CogpunkInvasion invasion = all[i];
				int chance = invasion.NaturalChanceDenominator;
				if (invasion.NightEvent || !invasion.CanHappen || chance <= 0 || Main.rand.Next(chance) != 0) {
					continue;
				}
				if (vanillaStarted) {
					CancelVanilla();
				}
				if (invasion.TryStart()) {
					return;
				}
			}
		}

		/// <summary>
		/// Server or singleplayer, as the night falls: rolls the night events. Not while an invasion of any kind, the Old One's Army or a
		/// Pumpkin or Frost Moon runs, during the lunar events or under lanterns. True when one started: it has the night (a slime rain
		/// still falling stops for it).
		/// </summary>
		internal static bool RollDusk() {
			if (Main.netMode == NetmodeID.MultiplayerClient || CogpunkInvasion.AnyActive || Main.invasionType != 0
				|| Main.ShouldNormalEventsBeAbleToStart() || DD2Event.Ongoing || Main.snowMoon || Main.pumpkinMoon) {
				return false;
			}
			var all = CogpunkInvasion.All;
			for (int i = 0; i < all.Count; i++) {
				CogpunkInvasion invasion = all[i];
				int chance = invasion.NaturalChanceDenominator;
				if (!invasion.NightEvent || !invasion.CanHappen || chance <= 0 || Main.rand.Next(chance) != 0) {
					continue;
				}
				if (invasion.TryStart()) {
					Main.StopSlimeRain();
					return true;
				}
			}
			return false;
		}

		/// <summary>Takes back what vanilla rolled for a night a Cogpunk event has won (only when <see cref="NightfallHooks"/> couldn't
		/// roll first).</summary>
		private static void ClearVanillaNight() {
			Main.bloodMoon = false;
			WorldGen.spawnEye = false;
			WorldGen.spawnHardBoss = 0;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>Stops a vanilla invasion that has just started, before vanilla's <c>UpdateInvasion</c> announces it.</summary>
		private static void CancelVanilla() {
			SafeLog.Info("Invasion.CancelVanilla", "Cancelled a vanilla invasion that started during or with a Cogpunk invasion (one invasion at a time).");
			Main.invasionType = 0;
			Main.invasionSize = 0;
			Main.invasionSizeStart = 0;
			Main.invasionWarn = 0;
			lastVanillaType = 0;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}
	}
}
