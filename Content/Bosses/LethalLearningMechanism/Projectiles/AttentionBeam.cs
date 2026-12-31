using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles
{
	/// <summary>
	/// The Lethal Learning Mechanism's whole attention: a beam out of his eye, in any direction (0.88.0, user: "it should be able to perform on any direction and also improves the effects so it looks cooler
	/// (like salamancer laser, but not so big and not green)"). It goes with him, through everything. <c>ai[0]</c> its angle, <c>ai[1]</c> his index, <c>ai[2]</c> how it behaves:
	/// <list type="bullet">
	/// <item><see cref="Follows"/>: it turns after his target, never faster than so many rad a tick, so whoever keeps going round him keeps ahead of it;</item>
	/// <item><see cref="Turns"/>: it goes round him at one pace, one of two or three;</item>
	/// <item><see cref="Stays"/>: a short shot that doesn't turn at all.</item>
	/// </list>
	/// Every side turns it alike; of the first the server says where it is now and then. Drawn by <see cref="LightningFx.Beam"/>.
	/// </summary>
	public sealed class AttentionBeam : CogpunkProjectile, IMindShot, IBlastProjectile
	{
		public override string Texture => "Cogpunk/Content/Bosses/LethalLearningMechanism/MindEye";

		public const int FollowLife = 122, TurnLife = 178, ShotLife = 19, Opens = 8, Closes = 10;
		public const float Length = 2200f, From = 34f, Glare = 40f;

		public static float Follows(float most) => MathHelper.Clamp(most, 0.001f, 0.5f);
		public static float Turns(float way) => 2f + MathHelper.Clamp(way, -0.5f, 0.5f);
		public const float Stays = 4f;

		private bool Following => Projectile.ai[2] < 1f;
		private bool Turning => Projectile.ai[2] is >= 1f and < 3f;
		private int Life => Following ? FollowLife : Turning ? TurnLife : ShotLife;
		private int Age => (int)Projectile.localAI[0];
		/// <summary>Half its width, px: what is drawn and what hurts.</summary>
		public float Half => Following ? 17f : Turning ? 14f : 13f;
		public Vector2 Heading => new(MathF.Cos(Projectile.ai[0]), MathF.Sin(Projectile.ai[0]));

		/// <summary>0..1: how wide it is open.</summary>
		private float Open(int age) => MathHelper.Clamp(Math.Min(age / (Turning || Following ? (float)Opens : 3f), (Life - age) / (Turning || Following ? (float)Closes : 7f)), 0f, 1f);

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 2300;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 24;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = TurnLife + 4;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool ShouldUpdatePosition() => false;

		public override void AI() {
			int who = (int)Projectile.ai[1];
			LethalLearningMechanism mind = who >= 0 && who < Main.maxNPCs && Main.npc[who].active ? Main.npc[who].ModNPC as LethalLearningMechanism : null;
			if (mind == null || mind.IsDying || mind.CurrentPhase != LethalLearningMechanism.Phase.Beam || !float.IsFinite(Projectile.ai[0]) || ++Projectile.localAI[0] > Life) {
				Projectile.Kill();
				return;
			}
			int age = Age;
			Projectile.velocity = Vector2.Zero;
			Projectile.Center = mind.NPC.Center;
			int at = mind.NPC.target;
			if (Following && at >= 0 && at < Main.maxPlayers && Main.player[at].active && !Main.player[at].dead) {
				Vector2 to = Main.player[at].Center - Projectile.Center;
				float most = Projectile.ai[2] * MathHelper.Clamp(age / 22f, 0f, 1f);
				Projectile.ai[0] = MathHelper.WrapAngle(Projectile.ai[0] + MathHelper.Clamp(MathHelper.WrapAngle(MathF.Atan2(to.Y, to.X) - Projectile.ai[0]) * 0.2f, -most, most));
				if (Main.netMode == NetmodeID.Server && age % 20 == 0) {
					Projectile.netUpdate = true;
				}
			}
			else if (Turning) {
				Projectile.ai[0] = MathHelper.WrapAngle(Projectile.ai[0] + (Projectile.ai[2] - 2f) * MathHelper.Clamp((age - 10f) / 40f, 0f, 1f));
			}
			if (Main.dedServ) {
				return;
			}
			if (age == 1) {
				SoundEngine.PlaySound(SoundID.Zombie104 with { Pitch = Following ? 0.2f : Turning ? 0.35f : 0.8f, Volume = Following ? 0.85f : 0.6f, MaxInstances = 3 }, Projectile.Center);
			}
			Vector2 heading = Heading;
			float open = Open(age);
			Core.Visuals.LaserShaderSystem.AddBeamLight(Projectile.Center, heading, Length, new Vector3(1f, 0.42f, 0.48f) * open, 16);
			if (open > 0.5f) {
				Vector2 side = new(-heading.Y, heading.X);
				for (int k = 0; k < 2; k++) {                                   // sparks off its flanks, carried along with it
					float far = Main.rand.NextFloat(50f, 1000f), flank = Main.rand.NextBool() ? 1f : -1f;
					MindSparks.Burst(Projectile.Center + heading * far + side * flank * Half, 1, 1.4f, Hot, heading * Main.rand.NextFloat(5f, 13f) + side * flank * Main.rand.NextFloat(1f, 3.5f), falls: false);
				}
			}
		}

		private static readonly Color Hot = new(240, 72, 90);

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (Open(Age) < 0.6f) {
				return false;
			}
			Vector2 heading = Heading, eye = Projectile.Center;
			// the glare where it leaves him burns as well: his own eye is no place to hide from it
			Vector2 near = new(MathHelper.Clamp(eye.X, targetHitbox.Left, targetHitbox.Right), MathHelper.Clamp(eye.Y, targetHitbox.Top, targetHitbox.Bottom));
			return Vector2.DistanceSquared(near, eye) < Glare * Glare || SwingPose.CapsuleHitsRect(eye + heading * From, eye + heading * Length, Half * 0.86f, targetHitbox);
		}

		public void Foresee(ref WayOut room, int from, int to) {
			int age = Age, left = Life - age, who = (int)Projectile.ai[1];
			if (from < left) {
				Player at = Following && who >= 0 && who < Main.maxNPCs && Main.npc[who].target is >= 0 and < Main.maxPlayers ? Main.player[Main.npc[who].target] : null;
				Shade(ref room, Projectile.Center, Projectile.ai[0], Projectile.ai[2], age, Half, at, from, Math.Min(to, left));
			}
		}

		/// <summary>Covers what a beam sweeps between <paramref name="from"/> and <paramref name="to"/> ticks from now: one that behaves as <paramref name="how"/> says, <paramref name="age"/> ticks old now and at
		/// <paramref name="angle"/>. One that follows is taken to go straight for where <paramref name="at"/> is now.</summary>
		public static void Shade(ref WayOut room, Vector2 eye, float angle, float how, int age, float half, Player at, int from, int to) {
			float first = angle + Turned(from), last = angle + Turned(to);
			Line(ref room, first);
			if (last != first) {
				Line(ref room, last);
				if (Math.Abs(last - first) > 0.05f) {
					Line(ref room, (first + last) * 0.5f);
				}
			}

			float Turned(int ticks) {
				if (how >= 3f) {
					return 0f;
				}
				float sum = 0f, off = 0f;
				if (how < 1f) {
					if (at == null) {
						return 0f;
					}
					off = MathHelper.WrapAngle(MathF.Atan2(at.Center.Y - eye.Y, at.Center.X - eye.X) - angle);
				}
				for (int k = 1; k <= ticks && k < 200; k++) {
					sum += how < 1f ? how * MathHelper.Clamp((age + k) / 22f, 0f, 1f) : (how - 2f) * MathHelper.Clamp((age + k - 10f) / 40f, 0f, 1f);
				}
				return how < 1f ? MathHelper.Clamp(off, -sum, sum) : sum;
			}

			void Line(ref WayOut into, float a) {
				Vector2 heading = new(MathF.Cos(a), MathF.Sin(a));
				into.Cover(eye, eye + heading * Length, half * 0.86f, half * 0.86f);
				into.Cover(eye, eye, Glare, Glare);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (MindArt.Ready) {
				Draw(Main.spriteBatch, Main.screenPosition, Age);
			}
			return false;
		}

		public void Draw(Microsoft.Xna.Framework.Graphics.SpriteBatch sb, Vector2 screen, int age) {
			Vector2 eye = Projectile.Center - screen, heading = Heading;
			float open = Open(age);
			if (!LightningFx.Beam(sb, eye, heading, Length, Half, open, Projectile.whoAmI * 1.7f % 9f)) {        // no shader: plain light, for what hurts must be seen
				MindArt.Line(sb, eye, eye + heading * Length, Half * 2.6f * open, MindArt.Added(new Color(151, 14, 21), 0.6f * open));
				MindArt.Line(sb, eye, eye + heading * Length, Half * 1.7f * open, MindArt.Added(Hot, 0.9f * open));
				MindArt.Line(sb, eye, eye + heading * Length, Half * 0.7f * open, MindArt.Added(Color.White, open));
			}
		}
	}
}
