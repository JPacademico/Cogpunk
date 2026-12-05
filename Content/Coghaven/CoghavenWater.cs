using Cogpunk.Core.Hooks;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven
{
	/// <summary>
	/// Coghaven's water is drawn as the jungle's (0.18.0, user: "the small pond water should look like jungle waters"): vanilla's
	/// jungle water style (<see cref="WaterStyleID.Jungle"/>) while the local player is in Coghaven, through <see
	/// cref="WaterStyleHooks"/> (vanilla would pick the sky's water there). A player's own water fountain still wins. Clients only.
	/// </summary>
	public sealed class CoghavenWater : ModSystem
	{
		public override void Load() {
			if (!Main.dedServ) {
				WaterStyleHooks.Add(ForLocalPlayer);
			}
		}

		public override void Unload() {
			WaterStyleHooks.Remove(ForLocalPlayer);
		}

		private static int ForLocalPlayer() {
			Player player = Main.LocalPlayer;
			return player != null && player.active && !Main.gameMenu && player.InModBiome<CoghavenBiome>() ? WaterStyleID.Jungle : -1;
		}
	}
}
