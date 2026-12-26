using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria.ID;

namespace Cogpunk.Content.Bosses.TrashTr0m.Projectiles
{
	/// <summary>
	/// The slam's shockwave: a breaker of the Junkyard itself, soil over embers with a hooked lip, scrap tumbling round in it, that runs along the ground away from
	/// Trash-Tr0m's fist (0.80.0, user: "improve the design/effects of every wave slam projectyle"; a mound of dirt until then). Its hitbox (<see cref="HitboxWidth"/>
	/// x <see cref="HitboxHeight"/>) is its body and its foot, not its lip or what flies off it, so a jump at the right moment clears it: a vanilla jump keeps the feet
	/// above 40 px for ~25 ticks and the wave passes under a 20 px player in (76 + 20) / <see cref="TrashTr0m.ShockwaveSpeed"/> = 8 ticks.
	/// <para>0.2.2: it climbs <see cref="MaxStepUp"/> tiles (3 before) and drops <see cref="MaxDrop"/> (6 before), and runs <see cref="RangePx"/> px, a 1080p screen's
	/// width (1008 before).</para>
	/// </summary>
	public class TrashTr0mShockwave : SlamWave
	{
		public const int HitboxWidth = 76;
		public const int HitboxHeight = 40;
		public const float RangePx = 1920f;                // a full screen: vanilla's 1920 x 1080 view (Main.maxScreenW)
		public const int Lifetime = (int)(RangePx / TrashTr0m.ShockwaveSpeed) + 1;
		public const int MaxStepUp = 8;                    // tiles: the Junkyard's scrap heaps and bumps
		public const int MaxDrop = 10;

		private static readonly SlamWaveLook look = new() {
			Fire = false, High = 66f, Back = 54f, Lean = 20f, Bite = 17f, Torn = 8f, Spin = 0.55f, Glow = 0.60f, Heave = 14f,
			Ramp = SlamWaveLook.Colours(0x15161c, 0x2f1b14, 0x2a120c, 0x5b3626, 0x5e2817, 0x8a5a3c, 0x93441f, 0xc28e62, 0xdeb484),
			Hot = SlamWaveLook.Colours(0x4d140a, 0xa3301a, 0xec7128, 0xffc75a),
			Sheet = "SlamScrap", Kinds = 8, Pieces = 14, Light = new Vector3(0.62f, 0.30f, 0.09f), Spark = new Color(255, 150, 50),
		};

		public override SlamWaveLook Look => look;
		protected override int StepUp => MaxStepUp;
		protected override int Drop => MaxDrop;

		public override void SetDefaults() {
			WaveDefaults(HitboxWidth, HitboxHeight, Lifetime);
			Projectile.hostile = true;
			Projectile.friendly = false;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}
	}
}
