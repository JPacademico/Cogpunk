using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Weapons
{
	/// <summary>
	/// The Scrapmancer's junk shockwave: Trash-Tr0m's slam wave (<see cref="Projectiles.TrashTr0mShockwave"/>: same size, hitbox and terrain following) in friendly
	/// colours: it is aether that burns in it. It climbs steps of up to <see cref="MaxStepUp"/> tiles and drops up to <see cref="MaxDrop"/>; a taller wall or a deeper pit
	/// breaks it. It hits up to <see cref="MaxHits"/> enemies, each once (<c>localNPCHitCooldown = -1</c>; vanilla takes one <c>penetrate</c> a hit and kills it at 0), and
	/// knocks them away along its path. 0.15.0: <see cref="MaxHits"/> (every enemy before) and slower (<see cref="Scrapmancer.WaveSpeed"/>), its reach kept at a screen.
	/// </summary>
	public class ScrapmancerWave : SlamWave
	{
		public const int HitboxWidth = Projectiles.TrashTr0mShockwave.HitboxWidth;
		public const int HitboxHeight = Projectiles.TrashTr0mShockwave.HitboxHeight;
		public const int Lifetime = 192;                  // 192 x 10 px/tick = 1920 px: a full screen
		public const int MaxHits = 5;                     // user, 2026-12-03: "pierce up to 5 enemies"
		public const int MaxStepUp = 3;
		public const int MaxDrop = 8;

		private static readonly SlamWaveLook look = new() {
			Fire = false, High = 62f, Back = 54f, Lean = 20f, Bite = 17f, Torn = 8f, Spin = 0.50f, Glow = 0.70f, Heave = 12f,
			Ramp = SlamWaveLook.Colours(0x15161c, 0x2f1b14, 0x2a120c, 0x5b3626, 0x5e2817, 0x8a5a3c, 0x93441f, 0xc28e62, 0xdeb484),
			Hot = SlamWaveLook.Colours(0x221a45, 0x463a93, 0x7c6be0, 0xc6bdff),
			Sheet = "SlamScrap", Kinds = 8, Pieces = 12, Light = new Vector3(0.34f, 0.28f, 0.66f), Spark = new Color(150, 130, 255),
		};

		public override SlamWaveLook Look => look;
		protected override int StepUp => MaxStepUp;
		protected override int Drop => MaxDrop;

		public override void SetDefaults() {
			WaveDefaults(HitboxWidth, HitboxHeight, Lifetime);
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Magic;
			Projectile.penetrate = MaxHits;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;          // each enemy once per wave
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = Projectile.direction;   // thrown along the wave, not by which side it touched
		}

		/// <summary>The slam that sends it.</summary>
		protected override void OnRise() {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.DD2_OgreGroundPound with { Pitch = 0.2f, Volume = 0.7f }, Projectile.Bottom);
			if (Projectile.owner == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Bottom, Vector2.UnitY, 3f, 10f, 10, 800f, "Cogpunk:Scrapmancer"));
			}
			int tx = (int)(Projectile.Center.X / 16f);
			int ty = (int)(Projectile.Bottom.Y / 16f);
			for (int i = 0; i < 10; i++) {
				SafeSpawn.TryTileDust(tx + Main.rand.Next(-2, 3), ty);
			}
		}
	}
}
