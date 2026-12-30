using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles
{
	/// <summary>
	/// One of the Lethal Learning Mechanism's tentacles reaching for somebody (0.88.0, user: "the spear attack should be a grab attack"): marks run along the line it will take for <c>ai[2]</c> ticks, then the
	/// claw goes along it, <see cref="Reach"/> px in <see cref="Out"/> ticks, open, and back. It hurts nobody by itself: whoever the claw meets on its way out is caught, which their own client sees, as they
	/// see every hit on them (<see cref="MindVictim.Caught"/>). <c>ai[0]</c> its angle; <c>ai[1]</c> which tentacle of whom (0..7 + 8 x his index): he draws it (<see
	/// cref="LethalLearningMechanism.Reach"/>).
	/// </summary>
	public sealed class WireGrab : CogpunkProjectile, IMindShot, IBlastProjectile
	{
		public override string Texture => "Cogpunk/Content/Bosses/LethalLearningMechanism/MindClaw";

		public const float Reach = 540f, Grip = 26f;
		private const float DrawnBack = 24f;
		public const int Out = 14, Stay = 4, Back = 14, Strike = Out + Stay + Back;
		private const int MostDelay = 90, Life = MostDelay + Strike;
		private static readonly Color Warn = new(236, 113, 40), Bright = new(255, 214, 120);

		private int Age => Life - Projectile.timeLeft;
		private int Clock => Age - (int)Projectile.ai[2];
		public Vector2 Heading => new(MathF.Cos(Projectile.ai[0]), MathF.Sin(Projectile.ai[0]));
		private int Wire => ((int)Projectile.ai[1] % MindWires.Count + MindWires.Count) % MindWires.Count;

		/// <summary>How far out the claw is at a tick of the strike.</summary>
		private static float Far(int t) {
			if (t <= 0) {
				return 0f;
			}
			if (t < Out) {
				float u = t / (float)Out;
				return Reach * (1f - (1f - u) * (1f - u));
			}
			return t < Out + Stay ? Reach : Reach * Math.Max(0f, 1f - (t - Out - Stay) / (float)Back);
		}

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 900;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 20;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => false;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			int t = Clock, who = (int)Projectile.ai[1] / MindWires.Count;
			LethalLearningMechanism mind = who >= 0 && who < Main.maxNPCs && Main.npc[who].active ? Main.npc[who].ModNPC as LethalLearningMechanism : null;
			if (t >= Strike || !float.IsFinite(Projectile.ai[0]) || mind == null || mind.CurrentPhase != LethalLearningMechanism.Phase.Grab || mind.Kind != 0 || mind.HeldWith(Wire) >= 0) {
				Projectile.Kill();                                              // back, called off, or round somebody: from there on it is his (Seat)
				return;
			}
			if (Main.dedServ) {
				return;
			}
			Vector2 heading = Heading, head = Projectile.Center + heading * Far(t);
			// just before it goes, the claw is drawn back
			float back = t >= 0 ? 0f : MathHelper.SmoothStep(0f, 1f, (t + 14f) / 11f) * Math.Min(DrawnBack, 0.3f * Vector2.Distance(Projectile.Center, mind.NPC.Center + MindWires.Collar));
			mind.Reach(Wire, t < 0 ? MindWires.Way.Coil : MindWires.Way.Strike, head - heading * back, Projectile.ai[0]);
			if (Age == 1) {
				SoundEngine.PlaySound(SoundID.Item149 with { Pitch = -0.2f + 0.05f * Wire, Volume = 0.55f, MaxInstances = 4 }, Projectile.Center);
			}
			if (t == 1) {
				SoundEngine.PlaySound(SoundID.Item153 with { Pitch = -0.35f, Volume = 0.8f, MaxInstances = 4 }, Projectile.Center);
			}
			if (t is > 0 and < Out + Stay) {
				Lighting.AddLight(head, 0.7f, 0.4f, 0.1f);
				MindSparks.Burst(head, 1, 2f, Warn, heading * -3f);
				Player me = Main.LocalPlayer;
				if (SwingPose.CapsuleHitsRect(Projectile.Center + heading * Math.Max(0f, Far(t - 1) - 10f), head + heading * 18f, Grip * 0.5f, me.Hitbox)) {
					me.GetModPlayer<MindVictim>().Caught(mind, Wire, Projectile);
				}
			}
		}

		/// <summary>What one will cover that begins to aim now and strikes in <paramref name="delay"/> ticks.</summary>
		internal static MindStrike Planned(Vector2 from, float angle, int delay) => MindStrike.Line(from, new Vector2(MathF.Cos(angle), MathF.Sin(angle)), Reach + 18f, Grip * 0.5f, delay, Out + Stay);

		public void Foresee(ref WayOut room, int from, int to) {
			int t = Clock;
			if (t + to > 0 && t + from < Out + Stay) {
				room.Cover(Projectile.Center, Projectile.Center + Heading * (Reach + 18f), Grip * 0.5f, Grip * 0.5f);
			}
		}

		/// <summary>The test bed's: would it have <paramref name="box"/> at this tick?</summary>
		public bool Grips(Rectangle box, int clock) => clock is > 0 and < Out + Stay
			&& SwingPose.CapsuleHitsRect(Projectile.Center + Heading * Math.Max(0f, Far(clock - 1) - 10f), Projectile.Center + Heading * (Far(clock) + 18f), Grip * 0.5f, box);

		public int StrikeClock => Clock;

		public override bool PreDraw(ref Color lightColor) {
			if (MindArt.Ready) {
				Draw(Main.spriteBatch, Main.screenPosition, Clock);
			}
			return false;
		}

		public void Draw(Microsoft.Xna.Framework.Graphics.SpriteBatch sb, Vector2 screen, int t) {
			Vector2 heading = Heading, a = Projectile.Center - screen, side = new(-heading.Y, heading.X);
			if (t >= 5) {
				return;
			}
			float delay = Math.Max(1f, Projectile.ai[2]), k = MathHelper.Clamp((t + delay) / delay, 0f, 1f);
			bool now = t > -8;                                              // it comes: the rails close up
			Color c = Color.Lerp(Warn, Bright, k * k);
			float reach = Reach * Math.Min(1f, k * 2.6f), apart = MathHelper.Lerp(30f, now ? 6f : 13f, k), gone = Far(t) / reach;          // nothing of it is left behind the claw
			// two rails closing in on the line, and brackets running out along it
			MindArt.Line(sb, a + side * apart, a + side * apart + heading * reach, 2f, MindArt.Added(c, 0.45f + 0.45f * k), Math.Max(0.04f, gone), 1f);
			MindArt.Line(sb, a - side * apart, a - side * apart + heading * reach, 2f, MindArt.Added(c, 0.45f + 0.45f * k), Math.Max(0.04f, gone), 1f);
			if (now) {
				MindArt.Line(sb, a, a + heading * reach, 6f, MindArt.Added(c, 0.55f), Math.Max(0.03f, gone), 1f);
				MindArt.Line(sb, a, a + heading * reach, 2f, MindArt.Added(Color.White, 0.9f), Math.Max(0.03f, gone), 1f);
			}
			for (int n = 0; n < 7; n++) {                                        // arrowheads that run out along it
				float far = (n + (t + 200f) / 12f % 1f) / 7f * reach;
				if (far < gone * reach) {
					continue;
				}
				Vector2 tip = a + heading * (far + apart * 0.8f), root = a + heading * far;
				Color mark = MindArt.Added(c, (0.55f + 0.45f * k) * (1f - far / Reach * 0.45f));
				MindArt.Line(sb, root + side * (apart * 0.8f), tip, 4f, mark);
				MindArt.Line(sb, root - side * (apart * 0.8f), tip, 4f, mark);
			}
		}
	}
}
