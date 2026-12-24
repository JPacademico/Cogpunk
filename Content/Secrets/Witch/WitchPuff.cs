using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using R = Cogpunk.Content.Secrets.Witch.MockingWitchRigData;

namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>The <see cref="MockingWitch"/>'s puff of magic: she goes in one, and leaves one when she is shot down.</summary>
	public class WitchPuff : FrameBurst
	{
		private static readonly SoundStyle Poof = SoundID.Item8 with { Pitch = -0.15f };

		protected override int Cell => R.PuffCell;
		protected override int Frames => R.PuffFrames;
		protected override Vector3 Light => new(0.75f, 0.4f, 0.95f);

		/// <summary>Clients: the puff, its sparkles and its sound at <paramref name="at"/>.</summary>
		public static void Burst(Vector2 at) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(Poof, at);
			TryPlay<WitchPuff>(at);
			for (int k = 0; k < 18; k++) {
				if (k >= 6 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(at - new Vector2(10f), 20, 20, k % 3 == 0 ? DustID.Enchanted_Gold : DustID.PurpleTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(6f, 6f);
					d.scale = Main.rand.NextFloat(1.1f, 1.7f);
				}
			}
		}
	}
}
