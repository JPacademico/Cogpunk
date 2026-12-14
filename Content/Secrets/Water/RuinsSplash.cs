using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Water
{
	/// <summary>
	/// Splash droplets of the ruins' light cyan water (<see cref="RuinsWaterStyle.GetSplashDust"/>). Moves and fades like vanilla's
	/// water splash (<c>UpdateType = DustID.Water</c>, as <see cref="Junkyard.Tar.TarSplash"/>). Sheet: 3 frames of 8x8 at the
	/// modded-dust default offsets.
	/// </summary>
	public class RuinsSplash : ModDust
	{
		public override void SetStaticDefaults() {
			UpdateType = DustID.Water;
		}
	}
}
