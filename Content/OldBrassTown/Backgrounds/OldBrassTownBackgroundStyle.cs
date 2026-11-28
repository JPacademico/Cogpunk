using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Backgrounds
{
	/// <summary>
	/// Underground cavern background strata for Westworld / Old Brass Town (0.6.0 visual quality update),
	/// paired with <see cref="Core.Visuals.UndergroundVistaSystem"/> for multi-plane subterranean canyon parallax.
	/// </summary>
	public sealed class OldBrassTownBackgroundStyle : ModUndergroundBackgroundStyle
	{
		private const string BasePath = "Content/OldBrassTown/Backgrounds/WestworldUG";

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
