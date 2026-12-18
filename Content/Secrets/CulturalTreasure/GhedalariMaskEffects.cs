using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	/// <summary>
	/// A mask supplies the same scene effects as nearby furniture. Each client measures its own range from the synced
	/// masks and their owners' synced gold bars. Terraria applies the buffs and sends candle zones to the server for spawning.
	/// </summary>
	internal sealed class GhedalariMaskEffects : ModSystem
	{
		private static readonly Vector3 ShinyLight = new(1.35f, 1.12f, 0.86f);

		internal static void UpdateLight(Projectile pet, Player owner, float strength) {
			if (!Main.dedServ && strength > 0f && owner.active && !owner.dead && !owner.ghost && MathSafety.IsFinite(pet.Center)
				&& AncientGhedalarGoldBar.FindCarried(owner, out _)?.HasUpgrade(MaskUpgrade.Shiny) == true) {
				Lighting.AddLight(pet.Center, ShinyLight * strength);
			}
		}

		internal static Rectangle BuffScanArea(Vector2 playerCenter) {
			Point tile = playerCenter.ToTileCoordinates();
			return WorldUtils.ClampToWorld(new Rectangle(tile.X - Main.buffScanAreaWidth / 2,
				tile.Y - Main.buffScanAreaHeight / 2, Main.buffScanAreaWidth, Main.buffScanAreaHeight));
		}

		public override void TileCountsAvailable(ReadOnlySpan<int> tileCounts) {
			if (Main.dedServ || Main.gameMenu || Main.myPlayer < 0 || Main.myPlayer >= Main.maxPlayers) {
				return;
			}
			Player player = Main.LocalPlayer;
			if (!player.active || player.dead || player.ghost || !MathSafety.IsFinite(player.Center)) {
				return;
			}

			// SceneMetrics uses this same tile rectangle to find Campfires, Lanterns, Bast Statues and Candles.
			Rectangle area = BuffScanArea(player.Center);
			int maskType = ModContent.ProjectileType<GhedalariMaskPet>();
			SceneMetrics metrics = Main.SceneMetrics;
			foreach (Projectile pet in Main.ActiveProjectiles) {
				if (pet.type != maskType || pet.owner < 0 || pet.owner >= Main.maxPlayers || !MathSafety.IsFinite(pet.Center)
					|| !area.Contains(pet.Center.ToTileCoordinates())) {
					continue;
				}
				Player owner = Main.player[pet.owner];
				if (!owner.active || owner.dead || owner.ghost) {
					continue;
				}
				AncientGhedalarGoldBar bar = AncientGhedalarGoldBar.FindCarried(owner, out _);
				if (bar == null) {
					continue;
				}
				if (bar.HasUpgrade(MaskUpgrade.Warming)) {
					metrics.HasCampfire = true;
				}
				if (bar.HasUpgrade(MaskUpgrade.Uplifting)) {
					metrics.HasHeartLantern = true;
					metrics.HasStarInBottle = true;
				}
				if (bar.HasUpgrade(MaskUpgrade.Warding)) {
					metrics.HasCatBast = true;
				}
				if (bar.HasUpgrade(MaskUpgrade.Peacefull)) {
					metrics.PeaceCandleCount = Math.Max(1, metrics.PeaceCandleCount);
				}
				if (bar.HasUpgrade(MaskUpgrade.Chaotic)) {
					metrics.WaterCandleCount = Math.Max(1, metrics.WaterCandleCount);
				}
			}
		}
	}
}
