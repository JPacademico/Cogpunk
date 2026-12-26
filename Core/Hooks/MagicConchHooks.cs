using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// The Magic Conch in a world with one ocean (0.80.0, the Jogger node's reward: user: "replace it with the "magic conch" that terraria already has as the quest
	/// reward"). Vanilla's <c>Player.MagicConch</c> (decompiled 1.4.4; the conch and the Shellphone, on the server or in singleplayer) takes whoever blows it to the
	/// beach on the other half of the world. Where something else has the left one's place (<see cref="NoLeftOcean"/>, content says so: the Junkyard), a call from the
	/// right half would end there; it goes to the right-hand beach too, found by vanilla's own search. Whatever goes wrong, vanilla's own way is what happens.
	/// </summary>
	public sealed class MagicConchHooks : ModSystem
	{
		/// <summary>Whether this world has no ocean on its left (set by content in Load, null when it unloads).</summary>
		public static Func<bool> NoLeftOcean;

		/// <summary>Tiles from the world's edge the search begins at, as vanilla's.</summary>
		private const int Shore = 50;

		public override void Load() {
			try {
				On_Player.MagicConch += ToTheOcean;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.MagicConch", e);
			}
		}

		public override void Unload() {
			NoLeftOcean = null;
		}

		private static void ToTheOcean(On_Player.orig_MagicConch orig, Player self) {
			if (NoLeftOcean?.Invoke() != true || !ToTheRight(self)) {
				orig(self);
			}
		}

		private static bool ToTheRight(Player player) {
			int from = Main.maxTilesX - Shore;
			if (!TileSafety.InWorld(from, Shore) || !TeleportHelpers.RequestMagicConchTeleportPosition(player, -1, from, out Point at) || !TileSafety.InWorld(at.X, at.Y)) {
				return false;
			}
			Vector2 to = at.ToWorldCoordinates(8f, 16f) - new Vector2(player.width / 2, player.height);
			player.Teleport(to, TeleportationStyleID.MagicConch);
			player.velocity = Vector2.Zero;
			if (Main.netMode == NetmodeID.Server) {
				RemoteClient.CheckSection(player.whoAmI, player.position);
				NetMessage.SendData(MessageID.TeleportEntity, -1, -1, null, 0, player.whoAmI, to.X, to.Y, TeleportationStyleID.MagicConch);
			}
			return true;
		}
	}
}
