using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Unrestricted pylons (0.22.0, user: "the player can teletransport to pylons using the map freely (without needing
	/// to be next to another pylon)"): with <see cref="CogpunkServerConfig.UnrestrictedPylons"/> on, every player counts
	/// as standing next to a pylon wherever they are.
	/// <para>Why a detour in Core/Hooks: vanilla asks <see cref="TeleportPylonsSystem.IsPlayerNearAPylon"/> in two places
	/// (decompiled 1.4.4): <c>TeleportPylonsMapLayer.Draw</c> (the map's icons are grey and can't be clicked when it is
	/// false) and step 1 of <c>TeleportPylonsSystem.HandleTeleportRequest</c> on the server, where a false skips every
	/// destination check (its townsfolk, danger, the Lihzahrd temple, its biome) and no <c>GlobalPylon</c> hook comes
	/// before it. Answering true here lets vanilla run all of those destination rules as usual; the second proximity
	/// rule (a valid pylon near the player, the loop after them) is waived by
	/// <c>Content/QualityOfLife/UnrestrictedPylons</c> through tModLoader's own <c>GlobalPylon.PostValidTeleportCheck</c>.
	/// If the detour can't be applied (a tModLoader update renamed the method), one error is logged, <see cref="Applied"/>
	/// stays false and pylons keep vanilla's rule everywhere. tModLoader removes <c>On_</c> detours itself on unload.</para>
	/// </summary>
	public sealed class PylonHooks : ModSystem
	{
		/// <summary>The detour is in place (the content side waives the nearby-pylon rule only then, so client and server agree).</summary>
		public static bool Applied { get; private set; }

		public override void Load() {
			try {
				On_TeleportPylonsSystem.IsPlayerNearAPylon += NearAnyPylon;
				Applied = true;
			}
			catch (Exception e) {
				Applied = false;
				SafeLog.Error("Hooks.Pylons", e);
			}
		}

		public override void Unload() {
			Applied = false;
		}

		private static bool NearAnyPylon(On_TeleportPylonsSystem.orig_IsPlayerNearAPylon orig, Player player) {
			return CogpunkServerConfig.UnrestrictedPylonsOn || orig(player);
		}
	}
}
