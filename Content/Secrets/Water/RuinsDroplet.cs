using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Water
{
	/// <summary>
	/// A drop of the ruins' light cyan water hanging from a ceiling, then falling and splashing (<see
	/// cref="RuinsWaterStyle.GetDropletGore"/>). Behaves exactly like vanilla's water drip (ExampleMod 1.4.4 <c>ExampleDroplet</c>,
	/// as <see cref="Junkyard.Tar.TarDroplet"/>): 15 frames of 18x20, 0-4 forming, 5-9 falling, 10-14 splash.
	/// </summary>
	public class RuinsDroplet : ModGore
	{
		public override void SetStaticDefaults() {
			ChildSafety.SafeGore[Type] = true;
			GoreID.Sets.LiquidDroplet[Type] = true;
			UpdateType = GoreID.WaterDrip;
		}
	}
}
