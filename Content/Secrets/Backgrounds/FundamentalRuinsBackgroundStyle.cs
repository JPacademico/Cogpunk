using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Backgrounds
{
	/// <summary>
	/// Underground temple strata for the Fundamental Ruins (0.6.0 visual quality update),
	/// paired with <see cref="Core.Visuals.UndergroundVistaSystem"/> for multi-plane sunken colonnade &amp; glowing obelisk parallax.
	/// </summary>
	public sealed class FundamentalRuinsBackgroundStyle : ModUndergroundBackgroundStyle
	{
		private const string BasePath = "Content/Secrets/Backgrounds/RuinsUG";

		public override void FillTextureArray(int[] textureSlots) {
			if (textureSlots == null || textureSlots.Length < 4) {
				return;
			}
			for (int i = 0; i < 4; i++) {
				if (BackgroundTextureLoader.TryGetBackgroundSlot(Mod, BasePath + i, out int slot)) {
					textureSlots[i] = slot;
				}
			}
		}
	}
}
