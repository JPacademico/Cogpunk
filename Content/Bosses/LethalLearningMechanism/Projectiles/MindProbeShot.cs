using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles
{
	/// <summary>
	/// What one of the Lethal Learning Mechanism's probes shoots (<see cref="MindProbe"/>): a short red bolt, straight on, stopped by walls as the Destroyer's Probe's (decompiled projectile 84). An ordinary shot: a
	/// weapon's skill can cut it. It shares the immunity of his own blows, so one of these and one of his never land together.
	/// </summary>
	public sealed class MindProbeShot : CogpunkProjectile, IMindShot
	{
		public override string Texture => "Cogpunk/Content/Bosses/LethalLearningMechanism/MindProbe";

		public const float Half = 5f;
		private const float Long = 34f;
		private static readonly Color Hot = new(240, 72, 90), Pale = new(255, 226, 222);

		public override void SetDefaults() {
			Projectile.width = Projectile.height = (int)(Half * 2f);
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = 110;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0]++ == 0f) {
				SoundEngine.PlaySound(SoundID.Item33 with { Pitch = 0.35f, Volume = 0.5f, MaxInstances = 5 }, Projectile.Center);
				MindSparks.Burst(Projectile.Center, 6, 2.6f, Hot, Projectile.velocity * 0.25f);
			}
			Lighting.AddLight(Projectile.Center, 0.75f, 0.2f, 0.25f);
			if (Main.rand.NextBool(3)) {
				MindSparks.Burst(Projectile.Center, 1, 0.8f, Hot, Projectile.velocity * 0.12f, falls: false);
			}
		}

		public void Foresee(ref WayOut room, int from, int to) => room.Cover(Projectile.Center + Projectile.velocity * from, Projectile.Center + Projectile.velocity * to, Half, Half);

		public override void OnKill(int timeLeft) {
			if (!Main.dedServ) {
				MindSparks.Burst(Projectile.Center, 10, 3.4f, Hot);
				SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.4f, Volume = 0.35f, MaxInstances = 4 }, Projectile.Center);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (MindArt.Ready) {
				Draw(Main.spriteBatch, Main.screenPosition);
			}
			return false;
		}

		public void Draw(SpriteBatch sb, Vector2 screen) {
			Vector2 way = Projectile.velocity.SafeNormalize(Vector2.UnitY), at = Projectile.Center - screen, head = at + way * 8f, tail = head - way * Long;
			MindArt.Halo(sb, at, 66f, Hot, 0.55f);
			MindArt.Line(sb, tail - way * 22f, tail + way * 4f, 4f, MindArt.Added(Hot, 0.45f));
			MindArt.Line(sb, tail, head, 8f, MindArt.Added(Hot, 0.9f));
			MindArt.Line(sb, tail + way * 5f, head - way * 2f, 4f, Pale);
		}
	}
}
