using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria.ID;

namespace Cogpunk.Content.Bosses.Horacio.Projectiles
{
	/// <summary>
	/// The landing's high shockwave (0.58.0, user: "every time he lands from a jump he sends a high shockwave both directions"): a breaker of green soul fire as high as
	/// he is, dark inside with the fire racing round in it, broken tombstones in its curl and souls leaving its crest (0.80.0, user: "improve the design/effects of
	/// every wave slam projectyle"; a flat green spike until then). Its hitbox is the front of it (<see cref="Width"/> x <see cref="Height"/>: its foot and the barrel
	/// under its lip; the back behind that is only light), so it takes wings, a double jump or a high jump to clear (T5: D3 assumes wings), and it is telegraphed by the
	/// leap itself and the mark where he lands. Boss cooldown slot (D3).
	/// </summary>
	public class HoracioShockwave : SlamWave
	{
		public const int Width = 26, Height = 100;
		public const float RangePx = 1600f;
		public const int Lifetime = (int)(RangePx / Horacio.ShockwaveSpeed) + 1;
		public const int MaxStepUp = 3, MaxDrop = 8;

		private static readonly SlamWaveLook look = new() {
			Fire = true, High = 118f, Back = 58f, Lean = 22f, Bite = 25f, Torn = 12f, Spin = 0.85f, Glow = 1f, Heave = 12f,
			Ramp = SlamWaveLook.Colours(0x0a2220, 0x104c21, 0x1e7828, 0x28a834, 0x48cc3e, 0x8ce458, 0xc4f630, 0xe2fc96, 0xffffff),
			Hot = SlamWaveLook.Colours(0x1e7828, 0x28a834, 0x8ce458, 0xe2fc96),
			Sheet = "SlamStone", Kinds = 6, Pieces = 9, Souls = true, Light = new Vector3(0.22f, 0.75f, 0.20f), Spark = new Color(140, 230, 80),
		};

		public override SlamWaveLook Look => look;
		protected override int StepUp => MaxStepUp;
		protected override int Drop => MaxDrop;

		public override void SetDefaults() {
			WaveDefaults(Width, Height, Lifetime);
			Projectile.hostile = true;
			Projectile.friendly = false;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}
	}
}
