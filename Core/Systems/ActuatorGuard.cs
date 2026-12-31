using System;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// An unbreakable block of ours can't be switched off by an actuator either (2026-12-25, 0.75.0; found on the Ancient Disposal
	/// Facility's shell). Decompiled <c>Wiring.DeActive</c> asks <c>WorldGen.CanKillTile</c> only when something lies on the block, so
	/// the top course of an unbreakable floor or roof (the facility's, the Fundamental arena's, the Jade Vault's, the tar pit's rim)
	/// opened to an actuator and a lever. This asks for every block of ours, whatever is over it; vanilla's blocks and other mods' keep
	/// vanilla's rule, but for those of them a dungeon of ours is built with (<see cref="Keep"/>, 0.100.0: the ruins' platforms and spikes). Runs only when a wire reaches an actuator. If the detour can't be made, the game plays on as before (D0 rule 14).
	/// </summary>
	public sealed class ActuatorGuard : ModSystem
	{
		public override void Load() {
			try {
				On_Wiring.DeActive += Refuse;
			}
			catch (Exception e) {
				SafeLog.Warn("ActuatorGuard", "Unbreakable blocks can be switched off by actuators: " + e.Message);
			}
		}

		private static Func<int, int, bool> kept;

		/// <summary>In a <c>Load</c>: tiles that aren't ours, and are to be asked for as ours are.</summary>
		public static void Keep(Func<int, int, bool> which) => kept += which;

		public override void Unload() => kept = null;

		private static bool Kept(int i, int j) {
			if (kept != null) {
				foreach (Func<int, int, bool> which in kept.GetInvocationList()) {
					if (which(i, j)) {
						return true;
					}
				}
			}
			return false;
		}

		private static void Refuse(On_Wiring.orig_DeActive orig, int i, int j) {
			if (TileSafety.TryGetTile(i, j, out Tile tile) && tile.HasTile && (TileLoader.GetTile(tile.TileType) is { Mod: CogpunkMod } || Kept(i, j))) {
				bool damaged = false;
				if (!TileLoader.CanKillTile(i, j, tile.TileType, ref damaged)) {
					return;
				}
			}
			orig(i, j);
		}
	}
}
