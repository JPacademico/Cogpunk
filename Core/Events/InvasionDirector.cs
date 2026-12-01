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
				if (!invasion.CanHappen || chance <= 0 || Main.rand.Next(chance) != 0) {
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
