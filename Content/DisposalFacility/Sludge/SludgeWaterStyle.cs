using Cogpunk.Core.Hooks;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Sludge
{
	/// <summary>
	/// Toxic sludge (0.75.0): how water looks while the local player is in the Ancient Disposal Facility. The liquid stays vanilla's water, only its drawing
	/// changes, as the Junkyard's tar and the ruins' water do; its glow is the walls' (<see cref="Walls.FacilityWall"/>), what rises off it <see
	/// cref="SludgeSystem"/>'s, and what it does to whoever is in it <see cref="CorrosiveStain"/>. Clients only.
	/// </summary>
	public class SludgeWaterStyle : ModWaterStyle
	{
		public override void Load() {
			WaterStyleHooks.Add(ForLocalPlayer);
		}

		public override void Unload() {
			WaterStyleHooks.Remove(ForLocalPlayer);
		}

		private static int ForLocalPlayer() {
			Player player = Main.LocalPlayer;
			return player != null && player.active && !Main.gameMenu && FacilitySystem.Contains(player.Center) ? ModContent.GetInstance<SludgeWaterStyle>().Slot : -1;
		}

		public override int ChooseWaterfallStyle() => ModContent.GetInstance<SludgeWaterfallStyle>().Slot;

		public override int GetSplashDust() => ModContent.DustType<SludgeSplash>();

		public override int GetDropletGore() => ModContent.GoreType<SludgeDroplet>();

		public override void LightColorMultiplier(ref float r, ref float g, ref float b) {
			r = 0.80f;                                            // murkier than water, but for its own green
			g = 0.97f;
			b = 0.76f;
		}

		public override Color BiomeHairColor() => new(62, 214, 2);    // Fellfire 4
	}

	/// <summary>Sludge that runs down a wall: it lights what it passes.</summary>
	public class SludgeWaterfallStyle : ModWaterfallStyle
	{
		public override void AddLight(int i, int j) => Lighting.AddLight(new Vector2(i, j).ToWorldCoordinates(), 0.12f, 0.44f, 0.05f);
	}

	/// <summary>A drop of it: vanilla's water drip in every way but its colour.</summary>
	public class SludgeDroplet : ModGore
	{
		public override void SetStaticDefaults() {
			ChildSafety.SafeGore[Type] = true;
			GoreID.Sets.LiquidDroplet[Type] = true;
			UpdateType = GoreID.WaterDrip;
		}
	}

	public class SludgeSplash : ModDust
	{
		public override void SetStaticDefaults() {
			UpdateType = DustID.Water;
		}
	}
}
