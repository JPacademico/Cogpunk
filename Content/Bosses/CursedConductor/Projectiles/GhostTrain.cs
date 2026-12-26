using System;
using Cogpunk.Content.Bosses.CursedConductor.Buffs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using G = Cogpunk.Content.Bosses.CursedConductor.Projectiles.GhostTrainData;

namespace Cogpunk.Content.Bosses.CursedConductor.Projectiles
{
	/// <summary>
	/// The Cursed Conductor's ghost train: one projectile is the whole train, an engine and <see cref="Cars"/>
	/// passenger cars. The engine flies the route; every car follows the engine's own trail (a ring buffer of its
	/// last positions, walked by arc length) one spacing behind the one before, so the cars bend round the loop and
	/// the wave as a real train would. It flies through anything (a ghost); each segment is a thick line along its
	/// own heading (vanilla <c>Collision.CheckAABBvLineCollision</c>): the engine hits for the full damage, a car
	/// for <see cref="CarDamageScale"/>, and a cursed player takes <see cref="ConductorCurse.DamageTaken"/>x more.
	/// Drawn translucent with its windows and headlamp solid (the glow sheets), at 49 headings with its wheels turning (0.81.0: nine and still until then, so it
	/// snapped round a loop), ghost fire off its chimney and its wheels (<see cref="GhostFire"/>).
	/// <para>Routes (<c>ai[0]</c>, <see cref="Route"/>): <b>Express</b>, <b>Dive</b> and <b>Diagonal</b> run
	/// straight across a player's screen: each segment materializes as it crosses the entry line (the engine's
	/// start) and vanishes over <see cref="FadeOut"/> px before the exit line <c>ai[1]</c> px on; <b>Wave</b> does
	/// the same along a sine of <see cref="WaveAmplitude"/> and <see cref="WaveLength"/> (its phase in <c>ai[2]</c>;
	/// the whistle's express); <b>Loop</b> runs in along a tangent of the circle round (<c>ai[1]</c>, <c>ai[2]</c>),
	/// round it for <see cref="LoopLaps"/> laps and out along the tangent; <b>Farewell</b> (the death: harmless)
	/// flies <c>ai[1]</c> px to the Conductor and then climbs away into the sky, fading.</para>
	/// <para>A server (or singleplayer) projectile whose whole path follows from what vanilla syncs when it is made
	/// (its position, velocity and <c>ai[]</c>): every side flies the same route from its own first tick, so nothing
	/// is sent afterwards; a client's player is hit (or not) by the train it sees, and which segment hit it is that
	/// client's (<see cref="Colliding"/> then <see cref="ModifyHitPlayer"/>, decompiled
	/// <c>Projectile.Damage</c>).</para>
	/// </summary>
	public class GhostTrain : CogpunkProjectile
	{
		public enum Route { Express = 0, Dive = 1, Loop = 2, Farewell = 3, Wave = 4, Diagonal = 5 }

		public const int Cars = 7;
		public const float EngineLength = 88f, CarLength = 74f, Gap = 6f;
		public const float EngineThickness = 40f, CarThickness = 34f;
		/// <summary>Trail distance between the middles of the engine and the first car, and of two cars.</summary>
		public const float FirstSpacing = EngineLength * 0.5f + Gap + CarLength * 0.5f, Spacing = CarLength + Gap;
		public const float Length = EngineLength + Cars * (CarLength + Gap);
		public const float LoopLaps = 3f;
		public const float CarDamageScale = 0.5f;
		public const int TrailLength = 160;                 // ticks of the engine's path kept (the whole train at 5+ px/tick)
		public const float Opacity = 0.82f;
		public const float FadeIn = 40f, FadeOut = 64f;     // px over which a segment appears past the entry / vanishes before the exit
		public const float Solid = 0.4f;                    // a segment fainter than this can't hurt
		public const float WaveAmplitude = 6f * 16f, WaveLength = 36f * 16f;
		public const float FarewellTurn = 0.05f;            // radians a tick it turns up, once past the Conductor
		public const int FarewellTicks = 150, FadeTicks = 40;
		public const int MaxLifetime = 900;

		private static Asset<Texture2D>[] engineSheet, engineGlow, carSheet, carGlow;
		/// <summary>Ticks a wheel's picture is held; the carriages: the dead at their windows (0), a hearse (1), the last one with its red lamp (2).</summary>
		private const int WheelTicks = 2, CarTicks = 5;
		private static readonly byte[] Consist = { 0, 0, 1, 0, 0, 1, 2 };
		/// <summary>The mouth of its chimney from the engine's middle (px forward, px up).</summary>
		private const float ChimneyX = 22f, ChimneyY = 38f;

		private Vector2[] trail;                             // made per train in SetDefaults
		private int head;                                    // index of the newest point
		private int filled;
		private bool started;
		private int age;
		private Vector2 start, direction, centre;
		private float speed, span, radius, angle, angularSpeed, approach, phase, baseY;
		private bool circling, leaving;
		private int hitSegment;

		private Route Path => (Route)(int)Projectile.ai[0];

		private bool Spans => Path == Route.Express || Path == Route.Dive || Path == Route.Wave || Path == Route.Diagonal;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)Length * 2;   // drawn while any car is on screen
			if (!Main.dedServ) {
				const string path = "Cogpunk/Content/Bosses/CursedConductor/Projectiles/GhostTrain";
				engineSheet = DepthLayers.RequestPages(path, G.EnginePages);
				engineGlow = DepthLayers.RequestPages(path + "_Glow", G.EngineGlowPages);
				carSheet = DepthLayers.RequestPages(path + "_Car", G.CarPages);
				carGlow = DepthLayers.RequestPages(path + "_CarGlow", G.CarGlowPages);
			}
		}

		public override void Unload() {
			engineSheet = engineGlow = carSheet = carGlow = null;
		}

		public override void SetDefaults() {
			Projectile.width = 40;
			Projectile.height = 40;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = MaxLifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;           // the boss's immunity (and the Tar Tyrant's attacks)
			trail = new Vector2[TrailLength];
		}

		public override bool CanHitPlayer(Player target) => Path != Route.Farewell && started && age > 2;

		public override void AI() {
			if (!started) {
				Begin();
			}
			age++;
			switch (Path) {
				case Route.Loop:
					FlyLoop();
					break;
				case Route.Wave:
					FlyWave();
					break;
				case Route.Farewell:
					FlyFarewell();
					break;
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			Record(Projectile.Center + Projectile.velocity);     // where vanilla moves it this tick
			if (!Main.dedServ) {
				Effects();
			}
		}

		/// <summary>Every side, on its first tick: the route's numbers from the synced spawn state, the trail laid out behind
		/// the engine in a straight line (the train arrives from beyond its entry line), and the lifetime.</summary>
		private void Begin() {
			started = true;
			start = Projectile.Center;
			speed = Math.Max(1f, Projectile.velocity.Length());
			direction = Projectile.velocity / speed;
			trail ??= new Vector2[TrailLength];
			for (int i = 0; i < TrailLength; i++) {
				trail[(TrailLength - i) % TrailLength] = start - direction * speed * i;
			}
			head = 0;
			filled = TrailLength;
			span = Math.Max(0f, Projectile.ai[1]);
			int life;
			switch (Path) {
				case Route.Loop: {
					centre = new Vector2(Projectile.ai[1], Projectile.ai[2]);
					approach = Math.Max(0f, Vector2.Dot(centre - start, direction));    // to the tangent point
					Vector2 tangentPoint = start + direction * approach;
					Vector2 r = tangentPoint - centre;
					radius = Math.Max(48f, r.Length());
					angle = MathF.Atan2(r.Y, r.X);
					float cross = r.X * Projectile.velocity.Y - r.Y * Projectile.velocity.X;
					angularSpeed = speed / radius * (cross >= 0f ? 1f : -1f);
					life = (int)((approach + LoopLaps * MathHelper.TwoPi * radius + Length + 60f * 16f) / speed);
					break;
				}
				case Route.Farewell:
					life = FarewellTicks;
					break;
				case Route.Wave:
					phase = Projectile.ai[2];
					baseY = start.Y - WaveAmplitude * MathF.Sin(phase);
					life = (int)((span + Length + FadeIn) * 1.5f / speed) + 4;   // a sine is longer than its run
					break;
				default:
					life = (int)((span + Length + FadeIn) / speed) + 4;
					break;
			}
			Projectile.timeLeft = Math.Clamp(life, 30, MaxLifetime);
			if (!Main.dedServ && Path != Route.Farewell) {
				// the train comes in from off screen: heard as it sets off (unplaced: a boss fight's sound), not where it starts
				SoundEngine.PlaySound(SoundID.DD2_BetsyFlyingCircleAttack with { Pitch = -0.5f, Volume = 0.8f, MaxInstances = 3 });
			}
		}

		/// <summary>In along the tangent, round the circle for <see cref="LoopLaps"/> laps, then out along the tangent. This
		/// tick's move (vanilla adds the velocity after the AI) takes the engine to where the route has it <see cref="age"/>
		/// ticks after it set off: on the line before the tangent point, on the circle after it.</summary>
		private void FlyLoop() {
			if (leaving) {
				return;
			}
			float travelled = age * speed;
			if (!circling) {
				if (travelled < approach) {
					return;
				}
				circling = true;
			}
			float a = angle + angularSpeed * (age - approach / speed);
			if ((travelled - approach) / radius >= LoopLaps * MathHelper.TwoPi) {
				leaving = true;                                 // off along the tangent at the same speed
				Projectile.velocity = new Vector2(-MathF.Sin(a), MathF.Cos(a)) * (Math.Sign(angularSpeed) * speed);
				return;
			}
			Projectile.velocity = centre + new Vector2(MathF.Cos(a), MathF.Sin(a)) * radius - Projectile.Center;
		}

		/// <summary>The whistle's express: along x at its speed, up and down a sine (its phase synced in <c>ai[2]</c>).</summary>
		private void FlyWave() {
			float run = age * speed;
			float x = start.X + direction.X * run;
			float y = baseY + WaveAmplitude * MathF.Sin(phase + MathHelper.TwoPi * run / WaveLength);
			Projectile.velocity = new Vector2(x, y) - Projectile.Center;
		}

		/// <summary>The death: on to the Conductor, then turning up into the sky.</summary>
		private void FlyFarewell() {
			if (age * speed < Projectile.ai[1]) {
				return;
			}
			float a = Projectile.velocity.ToRotation();
			float up = -MathHelper.PiOver2;
			float diff = MathHelper.WrapAngle(up - a);
			a += MathHelper.Clamp(diff, -FarewellTurn, FarewellTurn);
			Projectile.velocity = new Vector2(MathF.Cos(a), MathF.Sin(a)) * speed;
		}

		private void Record(Vector2 point) {
			head = (head + 1) % TrailLength;
			trail[head] = point;
			filled = Math.Min(TrailLength, filled + 1);
		}

		/// <summary>The point <paramref name="distance"/> px back along the engine's trail, by arc length (a wave's or a loop's
		/// path is longer per tick on its slopes; counting ticks would bunch the cars).</summary>
		private Vector2 Back(float distance) {
			int idx = head;
			if (distance <= 0f) {
				return trail[idx];
			}
			float acc = 0f;
			for (int k = 0; k < filled - 1; k++) {
				int prev = idx == 0 ? TrailLength - 1 : idx - 1;
				Vector2 a = trail[idx], b = trail[prev];
				float seg = Vector2.Distance(a, b);
				if (acc + seg >= distance) {
					return seg > 0.001f ? Vector2.Lerp(a, b, (distance - acc) / seg) : a;
				}
				acc += seg;
				idx = prev;
			}
			return trail[idx];
		}

		/// <summary>Segment <paramref name="index"/> (0 the engine): its middle and its heading (unit, the way it travels).</summary>
		private void Segment(int index, out Vector2 middle, out Vector2 heading) {
			float back = index == 0 ? 0f : FirstSpacing + (index - 1) * Spacing;
			middle = Back(back);
			Vector2 ahead = Back(Math.Max(0f, back - 12f));
			Vector2 behind = Back(back + 12f);
			heading = (ahead - behind).SafeNormalize(direction == Vector2.Zero ? Vector2.UnitX : direction);
		}

		/// <summary>
		/// 0.1: how much of a segment at <paramref name="at"/> is there (an Express, a Dive or a Wave appears past its
		/// entry line and vanishes before its exit line, a Loop appears past it); 1 for the farewell.
		/// </summary>
		private float Visibility(Vector2 at) {
			if (Path == Route.Loop) {                              // out of its gate a carriage at a time (0.81.0); on the ring and after it, all of it
				Vector2 from = at - start;
				float ahead = Vector2.Dot(from, direction);
				return ahead < FadeIn && Math.Abs(from.X * direction.Y - from.Y * direction.X) < 24f ? MathHelper.Clamp(ahead / FadeIn, 0f, 1f) : 1f;
			}
			if (!Spans) {
				return 1f;
			}
			float s = Path == Route.Wave ? (at.X - start.X) * Math.Sign(direction.X == 0f ? 1f : direction.X) : Vector2.Dot(at - start, direction);
			return MathHelper.Clamp(s / FadeIn, 0f, 1f) * MathHelper.Clamp((span - s) / FadeOut, 0f, 1f);
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (!started) {
				return false;
			}
			float point = 0f;
			for (int k = 0; k <= Cars; k++) {
				Segment(k, out Vector2 middle, out Vector2 heading);
				if (Visibility(middle) < Solid) {
					continue;
				}
				float half = (k == 0 ? EngineLength : CarLength) * 0.5f - 8f;
				float thick = k == 0 ? EngineThickness : CarThickness;
				if (Collision.CheckAABBvLineCollision(targetHitbox.TopLeft(), targetHitbox.Size(), middle - heading * half, middle + heading * half, thick, ref point)) {
					hitSegment = k;
					return true;
				}
			}
			return false;
		}

		/// <summary>Head on (the engine) the full damage, a car half; +25% on a cursed player.</summary>
		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (hitSegment > 0) {
				modifiers.SourceDamage *= CarDamageScale;
			}
			ConductorCurse.Amplify(target, ref modifiers);
		}

		/// <summary>A plume of soot and ghost fire from the chimney, licks of fire off the wheels, a light along it; the farewell fades out at its end.</summary>
		private void Effects() {
			GhostFire.MarkTrain();
			float fade = Fade;
			for (int k = 0; k <= Cars; k += 2) {
				Segment(k, out Vector2 at, out _);
				float seen = Visibility(at) * fade;
				Lighting.AddLight(at, 0.2f * seen, 0.55f * seen, 0.45f * seen);
			}
			Segment(0, out Vector2 middle, out Vector2 heading);
			if (Visibility(middle) * fade < Solid) {
				return;
			}
			Vector2 up = new Vector2(heading.Y, -heading.X) * (heading.X < 0f ? -1f : 1f);      // away from its wheels
			Vector2 chimney = middle + heading * ChimneyX + up * ChimneyY;
			if (age % 2 == 0) {
				GhostFire.Soot(GhostFire.Plane.Train, chimney, up * Main.rand.NextFloat(0.8f, 1.8f) - Projectile.velocity * 0.04f + Main.rand.NextVector2Circular(0.4f, 0.4f), Main.rand.Next(30, 44));
			}
			GhostFire.Wisp(GhostFire.Plane.Train, chimney, up * Main.rand.NextFloat(1f, 2.4f) + Projectile.velocity * 0.10f, Main.rand.Next(16, 26));
			int one = Main.rand.Next(Cars + 1);                      // off the wheels of one of them
			Segment(one, out Vector2 where, out Vector2 way);
			if (Visibility(where) * fade >= Solid) {
				Vector2 down = new Vector2(way.Y, -way.X) * (way.X < 0f ? 1f : -1f);
				Vector2 wheel = where + way * Main.rand.NextFloat(-34f, 34f) + down * 18f;
				GhostFire.Wisp(GhostFire.Plane.Train, wheel, -Projectile.velocity * 0.05f, Main.rand.Next(14, 24));
				if (Main.rand.NextBool(3)) {
					GhostFire.Spark(GhostFire.Plane.Train, wheel, -way * Main.rand.NextFloat(1f, 5f) + down * Main.rand.NextFloat(0f, 2f), Main.rand.Next(10, 20));
				}
			}
		}

		private float Fade => Path == Route.Farewell ? MathHelper.Clamp(Projectile.timeLeft / (float)FadeTicks, 0f, 1f) : 1f;

		public override bool PreDraw(ref Color lightColor) {
			if (!started) {
				return false;
			}
			SpriteBatch sb = Main.spriteBatch;
			GhostFire.DrawTrains(sb);
			float fade = Fade;
			int wheels = age / WheelTicks % G.Phases;
			for (int k = Cars; k >= 0; k--) {
				Segment(k, out Vector2 middle, out Vector2 heading);
				float vis = Visibility(middle) * fade;
				if (vis <= 0.02f) {
					continue;
				}
				Vector2 at = middle - Main.screenPosition;
				if (at.X < -100f || at.Y < -100f || at.X > Main.screenWidth + 100f || at.Y > Main.screenHeight + 100f) {
					continue;
				}
				at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
				int frame = HeadingFrame(heading, out bool flip);
				Color body = Color.White * (Opacity * vis), lit = Color.White * vis;
				if (k == 0) {
					frame += wheels * G.Headings;
					DepthLayers.DrawParts(sb, engineSheet, G.EngineAt, G.EngineParts, frame, at, 0, body, flip, whole: true);
					DepthLayers.DrawParts(sb, engineGlow, G.EngineGlowAt, G.EngineGlowParts, frame, at, 0, lit, flip, whole: true);
				}
				else {
					int kind = Math.Min((int)Consist[(k - 1) % Consist.Length], G.CarKinds - 1);
					frame += (kind * G.CarPhases + (age / CarTicks + k) % G.CarPhases) * G.Headings;
					DepthLayers.DrawParts(sb, carSheet, G.CarAt, G.CarParts, frame, at, 0, body, flip, whole: true);
					DepthLayers.DrawParts(sb, carGlow, G.CarGlowAt, G.CarGlowParts, frame, at, 0, lit, flip, whole: true);
				}
			}
			return false;
		}

		/// <summary>The drawn heading for a direction (they run from straight up to straight down, facing right, 3.75 degrees apart); a leftward direction uses its mirror
		/// image, flipped (so the train never rides upside down).</summary>
		public static int HeadingFrame(Vector2 heading, out bool flip) {
			float a = MathHelper.ToDegrees(MathF.Atan2(heading.Y, heading.X));
			flip = a > 90.5f || a < -90.5f;
			if (flip) {
				a = a > 0f ? 180f - a : -180f - a;
			}
			return Math.Clamp((int)MathF.Round((a + 90f) * (G.Headings - 1) / 180f), 0, G.Headings - 1);
		}
	}
}
