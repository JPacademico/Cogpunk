using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Armor
{
	/// <summary>Cloud in a Bottle's jump duration with two jets of steam under the boots.</summary>
	public sealed class ScrapSteamJump : ExtraJump
	{
		public const int BurstPairs = 9, TrailInterval = 3;
		public static readonly Color SteamColor = new(216, 225, 226);

		public override Position GetDefaultPosition() => AfterBottleJumps;

		public override float GetDurationMultiplier(Player player) => CloudInABottle.GetDurationMultiplier(player);

		public override void OnStarted(Player player, ref bool playSound) {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < BurstPairs; i++) {
				if (CogpunkClientConfig.RollEffect()) {
					EmitJets(player, Main.rand.NextFloat(1.2f, 3.1f), Main.rand.NextFloat(1.1f, 1.65f));
				}
			}
		}

		public override void ShowVisuals(Player player) {
			if (!Main.dedServ && player.jump % TrailInterval == 0 && CogpunkClientConfig.RollEffect()) {
				EmitJets(player, 1f, 0.85f);
			}
		}

		private static void EmitJets(Player player, float speed, float scale) {
			Vector2 feet = player.gravDir == -1f ? player.Top : player.Bottom;
			for (int side = -1; side <= 1; side += 2) {
				Vector2 at = feet + new Vector2(side * 5f - 2f, -2f);
				if (SafeSpawn.TryNewDust(at, 4, 4, DustID.Smoke, out Dust puff, 0f, 0f, 90, SteamColor, scale)) {
					puff.velocity = new Vector2(side * speed * 0.5f + player.velocity.X * 0.25f, speed * player.gravDir);
					puff.noGravity = true;
				}
			}
		}
	}
}
