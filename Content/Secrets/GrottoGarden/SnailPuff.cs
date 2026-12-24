using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using R = Cogpunk.Content.Secrets.GrottoGarden.MagicalSnailRigData;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>The burst of magic the <see cref="MagicalSnail"/> leaves in, big enough to cover it.</summary>
	public class SnailPuff : FrameBurst
	{
		private static readonly SoundStyle Burst = SoundID.Item8 with { Pitch = -0.5f, Volume = 1.2f }, Shatter = SoundID.Item27 with { Pitch = -0.4f, Volume = 0.9f };

		protected override int Cell => R.PuffCell;
		protected override int Frames => R.PuffFrames;
		protected override Vector3 Light => new(1.3f, 0.6f, 0.9f);

		/// <summary>Clients: the burst, what is thrown out of it and its sound, at <paramref name="at"/>.</summary>
		public static void Play(Vector2 at) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(Burst, at);
			SoundEngine.PlaySound(Shatter, at);
			TryPlay<SnailPuff>(at);
			for (int k = 0; k < 60; k++) {
				if (k >= 12 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(at - new Vector2(50f, 40f), 100, 80, (k % 4) switch { 0 => DustID.Enchanted_Gold, 1 => DustID.BlueFairy, _ => DustID.GemRuby }, out Dust d)) {
					d.noGravity = k % 4 != 2;                          // half of the crystal dust falls
					d.velocity = (d.position - at).SafeNormalize(-Vector2.UnitY) * Main.rand.NextFloat(2f, 8f);
					d.scale = Main.rand.NextFloat(0.9f, 1.7f);
				}
			}
		}
	}
}
