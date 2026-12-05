using System;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Lets a biome's water style win over vanilla's background water. Vanilla picks the water style in
	/// <c>Main.CalculateWaterStyle</c> (decompiled 1.4.4): an active water fountain first, then the Blood Moon, then
	/// by the surface background (<c>Main.bgStyle</c>: the ocean 13, the desert 6, the jungle 3, the corruption
	/// 2,.), and only with any other background does it ask tModLoader's water styles
	/// (<c>WaterStylesLoader.ChooseStyle</c>). So a <c>ModBiome.WaterStyle</c> on a vanilla background, the
	/// Junkyard's tar on the ocean's, was never drawn. This detours that method: when a registered chooser (<see
	/// cref="Add"/>: content registers them, so Core stays content-free) names a style for the local player and no water
	/// fountain is running, that style is the answer; the first chooser that answers wins. Until 0.18.0 there was one
	/// chooser (<c>Override</c>, the Junkyard's tar); Coghaven's jungle water made it a short list.
	/// </summary>
	public sealed class WaterStyleHooks : ModSystem
	{
		public const int MaxChoosers = 8;

		/// <summary>The choosers: each returns the water style slot to draw for the local player now, or -1 for "not mine"
		/// (added by content in Load, removed in Unload). A fixed array: the hook allocates nothing.</summary>
		private static readonly Func<int>[] choosers = new Func<int>[MaxChoosers];

		/// <summary>Registers a chooser (its biome's water style while the local player is in it); refused past <see
		/// cref="MaxChoosers"/>.</summary>
		public static void Add(Func<int> chooser) {
			if (chooser == null) {
				return;
			}
			for (int k = 0; k < MaxChoosers; k++) {
				if (choosers[k] == null) {
					choosers[k] = chooser;
					return;
				}
			}
			SafeLog.Warn("Hooks.WaterStyleFull", "Water style chooser refused: all {0} slots are taken.", MaxChoosers);
		}

		public static void Remove(Func<int> chooser) {
			for (int k = 0; k < MaxChoosers; k++) {
				if (choosers[k] == chooser) {
					choosers[k] = null;
				}
			}
		}

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			try {
				On_Main.CalculateWaterStyle += Calculate;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.WaterStyle", e);
			}
		}

		public override void Unload() {
			Array.Clear(choosers);
		}

		private static int Calculate(On_Main.orig_CalculateWaterStyle orig, bool ignoreFountains) {
			int vanilla = orig(ignoreFountains);
			if (!ignoreFountains && Main.SceneMetrics.ActiveFountainColor >= 0) {
				return vanilla;                                 // a player's own fountain still colours the water
			}
			for (int k = 0; k < MaxChoosers; k++) {
				int style = choosers[k]?.Invoke() ?? -1;
				if (style >= 0) {
					return style;
				}
			}
			return vanilla;
		}
	}
}
