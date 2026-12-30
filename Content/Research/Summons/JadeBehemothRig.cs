using System;
using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using R = Cogpunk.Content.Research.Summons.JadeBehemothRigData;

namespace Cogpunk.Content.Research.Summons
{
	/// <summary>
	/// The Jade Behemoth's body, put together every frame out of its carved stones (0.93.0, user: "redesign/rework jade behemoth as the sprite animations are not matching our quality level (it seems too stiff, and
	/// two of his feet still arent touching the ground propperly i believe its a perspective problem)"; art/research/make_jade_behemoth_art.py). Nothing of it is a drawn pose:
	/// <list type="bullet">
	/// <item><b>Its feet</b> stand in the world, each on the ground that is under it, all four soles on one line where that is level (<see cref="Steps"/>). They move only by a step: up, over and down, two at a
	/// time crosswise, when what they carry has gone too far from them. The leg between hip and foot is reckoned from there (<see cref="Leg"/>), each stone the picture drawn for its angle.</item>
	/// <item><b>Its body</b> hangs over them on a spring (<see cref="Sway"/>): it breathes, dips as a foot comes down, crouches before the beam, is thrown back by it, slumps when it is spent, sinks as it lands.
	/// The mask follows its aim, the jade on its back rises out of its sockets with the charge.</item>
	/// <item><b>Its tail</b> is a chain of jointed stones with a mace of jade at its end (<see cref="Swing"/>; 0.94.0, user: "the tail feels strange and could use improvement": it was three floating stones): each
	/// is turned by what the one before it does, a little later, and by its own weight as the body starts, stops, hops and falls; raised against the beam's push, let down when it is spent.</item>
	/// <item><b>Its light</b> runs through the runes from the tail to the lens, quicker as it charges (<see cref="Shine"/>); at rest they are dark green cuts in dark stone.</item>
	/// </list>
	/// For the eye only: the clients' own, nothing of it is sent, and its beam does not ask it (<see cref="JadeSpirit"/> reckons its lens without a spring, <see cref="Lens"/>). Everything is in its own frame:
	/// ahead and up from the ground under its middle.
	/// </summary>
	internal sealed class JadeBehemothRig
	{
		internal enum Mood : byte { Rest, Brace, Fire, Cool }

		/// <summary>How deep its soles are drawn in the ground, as every walker's (px; user, 2026-12-22: "feet 2 px into the block").</summary>
		public const int Sink = 2;
		private const int Fore = 0, FarFore = 1, Hind = 2, FarHind = 3;
		private const float TooFar = 18f, StepTicks = 9f, StepHigh = 13f, RiseHigh = 14f, ToesLong = 22f;

		// how it carries its tail, stone by stone from the root, degrees (180: straight behind it): at rest, braced, against its beam, spent
		private static readonly float[] Easy = { 212f, 205f, 190f, 170f, 148f }, Low = { 200f, 200f, 194f, 184f, 174f }, High = { 188f, 176f, 162f, 148f, 136f }, Spent = { 222f, 226f, 222f, 212f, 200f };

		private readonly Vector2[] foot = new Vector2[4], from = new Vector2[4];                                                                 // in the world
		private readonly float[] step = new float[4], rise = new float[R.Stones], curl = new float[R.TailParts], curlSpeed = new float[R.TailParts];      // step 0: planted; curl: which way each of the tail's stones points, radians
		private Vector2 ground, was, body, bodySpeed;
		private float lean, leanSpeed, look, lookSpeed;
		private int dir = 1, clock;
		private bool set, stood;
		private Mood mood;
		private float into;

		public void Forget() => set = false;

		// --- where it is ---

		private static Vector2 Turn(float x, float y, float degrees) {
			float a = MathHelper.ToRadians(degrees), c = MathF.Cos(a), s = MathF.Sin(a);
			return new Vector2(x * c - y * s, x * s + y * c);
		}

		/// <summary>The lens, ahead and up from the ground, its mask raised <paramref name="pitch"/> degrees and the rest of it at ease: where its beam is reckoned from on every side.</summary>
		public static Vector2 Lens(float pitch) => new Vector2(R.BodyX + R.NeckX, R.BodyY + R.NeckY) + Turn(R.LensX, R.LensY, pitch);

		/// <summary>As far as its mask turns.</summary>
		public static float Within(float pitch) => MathHelper.Clamp(pitch, R.PitchLeast, R.PitchLeast + (R.Pitches - 1) * R.PitchStep);

		private float Leaning => MathHelper.Clamp(MathF.Round(lean / R.TiltStep), -(R.Tilts / 2), R.Tilts / 2) * R.TiltStep;
		private int Pitch => (int)MathF.Round((Within(look) - R.PitchLeast) / R.PitchStep);
		private Vector2 Middle => new(R.BodyX + body.X, R.BodyY + body.Y);
		private Vector2 Neck => Middle + Turn(R.NeckX, R.NeckY, Leaning);

		/// <summary>The lens as it is drawn now (world).</summary>
		public Vector2 LensAt => World(Neck + Turn(R.LensX, R.LensY, R.PitchLeast + Pitch * R.PitchStep));

		/// <summary>The top of one of its back's columns (world).</summary>
		public Vector2 StoneTop(int k) {
			float a = MathHelper.ToRadians(R.BackLean[k]);
			return World(Middle + Turn(R.Back[k * 2], R.Back[k * 2 + 1], Leaning) + new Vector2(MathF.Cos(a), MathF.Sin(a)) * (R.BackTall[k] - 4f + rise[k] * RiseHigh));
		}

		private Vector2 World(Vector2 local) => ground + new Vector2(local.X * dir, Sink - local.Y);

		// --- a tick ---

		/// <summary>One tick on. <paramref name="at"/>: the ground under its middle (or its lowest point, in the air); <paramref name="t"/>: how far into its <paramref name="now"/> it is, 0..1; <paramref
		/// name="pitch"/>: where it looks, degrees up.</summary>
		public void Tick(Vector2 at, Vector2 velocity, int facing, bool landed, Mood now, float t, float pitch) {
			clock++;
			(mood, into) = (now, MathHelper.Clamp(t, 0f, 1f));
			facing = facing < 0 ? -1 : 1;
			if (!set || !MathSafety.IsFinite(at) || Vector2.DistanceSquared(at, ground) > 300f * 300f) {
				Reset(at, facing);
			}
			if (facing != dir) {                                            // turned about on the spot: its feet with it, and a hop
				for (int i = 0; i < 4; i++) {
					foot[i].X = 2f * at.X - foot[i].X;
					from[i].X = 2f * at.X - from[i].X;
				}
				dir = facing;
				for (int i = 0; i < 4 && landed; i++) {
					foot[i].X = Room(foot[i].X, at.X, at.Y);
				}
				body.X = -body.X;
				bodySpeed = new Vector2(-bodySpeed.X, bodySpeed.Y + 1.6f);
				for (int k = 0; k < R.TailParts; k++) {
					curlSpeed[k] += 0.05f + 0.02f * k;                       // it comes round late
				}
			}
			float jump = ground.Y - at.Y;
			if (landed && stood && Math.Abs(jump) is > 4f and < 40f) {        // up a step or down one: the body takes its time
				body.Y -= jump;
			}
			ground = at;
			Sway(velocity, landed);
			Steps(velocity, landed);
			if (landed) {
				Hold();
			}
			Look(pitch);
			(stood, was) = (landed, velocity);
		}

		private void Reset(Vector2 at, int facing) {
			(ground, dir, set, stood) = (at, facing, true, false);
			body = bodySpeed = Vector2.Zero;
			lean = leanSpeed = look = lookSpeed = 0f;
			for (int i = 0; i < 4; i++) {
				foot[i] = from[i] = at + new Vector2(R.Feet[i] * dir, 0f);
				step[i] = 0f;
			}
			for (int k = 0; k < R.TailParts; k++) {
				curl[k] = MathHelper.ToRadians(Easy[k]);
				curlSpeed[k] = 0f;
			}
			Array.Clear(rise);
		}

		private void Sway(Vector2 velocity, bool landed) {
			float breath = MathF.Sin(clock * 0.05f), shift = MathF.Sin(clock * 0.021f);
			Vector2 want = new(shift * 2f, breath * 2f);
			float leaning = shift * 1.4f;
			switch (mood) {
				case Mood.Brace:                                              // down and back on its haunches, its front low
					float u = MathHelper.SmoothStep(0f, 1f, into);
					want = new Vector2(-9f, -9f) * u;
					leaning = -5f * u;
					break;
				case Mood.Fire:                                               // held against its own beam
					if (into <= 0.004f) {
						bodySpeed += new Vector2(-5.5f, 3f);
						leanSpeed += 3.4f;
					}
					want = new Vector2(-7f + 1.5f * MathF.Sin(clock * 0.9f), -4f + (clock / 3 % 2 == 0 ? 1.4f : 0f) + 1.2f * MathF.Sin(clock * 0.13f));
					leaning = 4f + 1.5f * MathF.Sin(clock * 0.07f);
					break;
				case Mood.Cool:                                               // it slumps, and pulls itself up again
					float low = 1f - MathHelper.SmoothStep(0f, 1f, (into - 0.45f) / 0.55f);
					want = new Vector2(2f, breath * 2f) + new Vector2(0f, -9f) * low;
					leaning = -4f * low;
					break;
			}
			if (landed) {
				float mean = 0f;                                               // over uneven ground it goes with its feet
				for (int i = 0; i < 4; i++) {
					mean += step[i] > 0f ? 0f : ground.Y - foot[i].Y;
				}
				want.Y += MathHelper.Clamp(mean * 0.25f, -12f, 12f);
				if (!stood) {
					bodySpeed.Y -= 4.5f + Math.Clamp(was.Y, 0f, 12f) * 0.45f;           // it comes down hard
					leanSpeed -= 1.6f;
				}
				want.Y += Math.Abs(velocity.X) * 0.8f * MathF.Sin(clock * 0.35f);
			}
			else {
				want = new Vector2(0f, 4f);
				leaning = MathHelper.Clamp(velocity.Y * -0.9f, -8f, 8f);
			}
			Vector2 pushed = velocity - was;
			bodySpeed -= new Vector2(pushed.X * dir * 0.7f, landed ? 0f : -pushed.Y * 0.3f);          // it is heavy: it stays behind as it starts, and goes on as it stops
			bodySpeed = (bodySpeed + (want - body) * 0.13f) * 0.80f;
			body += bodySpeed;
			body = new Vector2(MathHelper.Clamp(body.X, -22f, 22f), MathHelper.Clamp(body.Y, -22f, 18f));
			leanSpeed = (leanSpeed + (leaning + velocity.X * dir * -0.6f - lean) * 0.12f) * 0.78f;
			lean += leanSpeed;
			for (int k = 0; k < R.Stones; k++) {
				float up = mood switch {
					Mood.Brace => MathHelper.SmoothStep(0f, 1f, into * 1.7f - k * 0.3f),
					Mood.Fire => 0.92f + 0.10f * MathF.Sin(clock * 0.8f + k * 2.1f),
					Mood.Cool => (1f - MathHelper.SmoothStep(0f, 1f, into * 1.5f - (2 - k) * 0.2f)) * 0.9f,
					_ => 0.12f + 0.12f * MathF.Sin(clock * 0.043f + k * 1.7f),
				};
				rise[k] += (up - rise[k]) * 0.25f;
			}
			Swing(velocity, pushed);
		}

		/// <summary>The tail, a tick on: <paramref name="pushed"/> is how much faster than a tick ago the body goes (it stays behind), <paramref name="velocity"/> what the air does to it.</summary>
		private void Swing(Vector2 velocity, Vector2 pushed) {
			Vector2 pull = new((-pushed.X - velocity.X * 0.06f) * dir - bodySpeed.X * 0.10f, pushed.Y + velocity.Y * 0.14f - bodySpeed.Y * 0.16f);      // ahead and up
			float off = 0f, walks = MathF.Abs(velocity.X);
			for (int k = 0; k < R.TailParts; k++) {
				float along = k / (float)(R.TailParts - 1), rest = mood switch {
					Mood.Brace => MathHelper.Lerp(Easy[k], Low[k], MathHelper.SmoothStep(0f, 1f, into)),
					Mood.Fire => High[k] + (1f + 2f * along) * MathF.Sin(clock * 0.8f + k * 1.3f),
					Mood.Cool => MathHelper.Lerp(Spent[k], Easy[k], MathHelper.SmoothStep(0f, 1f, (into - 0.45f) / 0.55f)),
					_ => Easy[k],
				};
				rest += (2f + 7f * along) * MathF.Sin(clock * 0.047f - k * 0.7f) * (mood == Mood.Fire ? 0.3f : 1f) + (1f + 3f * along) * Math.Min(3f, walks) * MathF.Sin(clock * 0.17f - k * 0.8f);
				float want = MathHelper.ToRadians(rest + lean * 0.6f) + off * 0.62f;                 // what the one before it is off by, it takes over
				float turn = MathF.Cos(curl[k]) * pull.Y - MathF.Sin(curl[k]) * pull.X;
				curlSpeed[k] = (curlSpeed[k] + (want - curl[k]) * MathHelper.Lerp(0.17f, 0.085f, along) + turn * MathHelper.Lerp(0.010f, 0.026f, along)) * MathHelper.Lerp(0.78f, 0.86f, along);
				curl[k] += curlSpeed[k];
				off = MathHelper.Clamp(curl[k] - MathHelper.ToRadians(rest), -0.7f, 0.7f);
				curl[k] = MathHelper.ToRadians(rest) + off;
			}
		}

		private void Look(float pitch) {
			if (mood == Mood.Cool) {
				pitch = MathHelper.Lerp(-34f, pitch, MathHelper.SmoothStep(0f, 1f, (into - 0.4f) / 0.6f));        // its head hangs
			}
			else if (mood == Mood.Rest) {
				pitch += 7f * MathF.Sin(clock * 0.027f) + 4f * MathF.Sin(clock * 0.061f);
			}
			lookSpeed = (lookSpeed + (Within(pitch) - look) * 0.16f) * 0.72f;
			look += lookSpeed;
		}

		/// <summary>The top of what is solid in the column of <paramref name="x"/>, near <paramref name="bottom"/>; that height itself over a pit.</summary>
		private static float Floor(float x, float bottom) {
			int column = (int)MathF.Floor(x / 16f);
			if (!SlamWave.Surface(column, bottom, 2, 2, out int row)) {
				return bottom;
			}
			float top = row * 16f;
			if (TileSafety.TryGetTile(column, row, out Tile tile)) {
				float along = MathHelper.Clamp(x - column * 16f, 0f, 16f);
				top += tile.IsHalfBlock ? 8f : tile.Slope == SlopeType.SlopeDownLeft ? along : tile.Slope == SlopeType.SlopeDownRight ? 16f - along : 0f;
			}
			return top;
		}

		/// <summary>The nearest place to <paramref name="x"/>, towards <paramref name="middle"/>, that isn't in a wall: it draws its legs in before one.</summary>
		private static float Clear(float x, float middle, float bottom) {
			int row = (int)((bottom - 1f) / 16f);
			for (int k = 0; k < 4; k++) {
				int column = (int)MathF.Floor(x / 16f);
				if (!SlamWave.Solid(column, row) || !SlamWave.Solid(column, row - 1) || !SlamWave.Solid(column, row - 2)) {
					return x;                                                  // open, or a step it can stand on
				}
				x = middle > x ? (column + 1) * 16f + 8f : column * 16f - 8f;
			}
			return middle;
		}

		/// <summary>Where a foot that wants to stand at <paramref name="x"/> has room: not in a wall (<see cref="Clear"/>), and not with its toes in the side of a step: it is longer before its ankle than behind
		/// it.</summary>
		private float Room(float x, float middle, float bottom) {
			x = Clear(x, middle, bottom);
			int there = (int)MathF.Floor((x + dir * ToesLong) / 16f), row = (int)((Floor(x, bottom) - 1f) / 16f);
			for (int column = (int)MathF.Floor(x / 16f) + dir; column != there + dir; column += dir) {
				if (TileSafety.TryGetTile(column, row, out Tile tile) && tile.HasUnactuatedTile && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType]) {
					return (dir > 0 ? column : column + 1) * 16f - dir * ToesLong;
				}
			}
			return x;
		}

		private void Steps(Vector2 velocity, bool landed) {
			bool pairA = step[Fore] > 0f || step[FarHind] > 0f, pairB = step[FarFore] > 0f || step[Hind] > 0f;
			for (int i = 0; i < 4; i++) {
				float home = Room(ground.X + dir * R.Feet[i] + MathHelper.Clamp(velocity.X * 6f, -18f, 18f), ground.X, ground.Y);
				if (!landed) {                                                 // they hang under it, drawn up the faster it falls, and reach for the ground at the last
					Vector2 hang = new(ground.X + dir * R.Feet[i] * 0.86f - velocity.X * 1.5f, ground.Y - 6f - MathHelper.Clamp(velocity.Y, 0f, 12f) * 1.3f);
					foot[i] = Vector2.Lerp(foot[i] + velocity, hang, 0.3f);
					step[i] = 0f;
					continue;
				}
				if (!stood) {
					float down = Room(ground.X + dir * R.Feet[i], ground.X, ground.Y);
					foot[i] = new Vector2(down, Floor(down, ground.Y));
				}
				if (step[i] <= 0f) {
					float under = Floor(foot[i].X, ground.Y);
					foot[i].Y += MathHelper.Clamp(under - foot[i].Y, -8f, 8f);
					bool a = i is Fore or FarHind;
					if (Math.Abs(foot[i].X - home) > TooFar && !(a ? pairB : pairA)) {
						from[i] = foot[i];
						step[i] = 0.001f;
						if (a) {
							pairA = true;
						}
						else {
							pairB = true;
						}
					}
					else {
						continue;
					}
				}
				step[i] += (1f + Math.Abs(velocity.X) * 0.16f) / StepTicks;
				float t = Math.Min(1f, step[i]), goal = Room(home + velocity.X * 3f, ground.X, ground.Y);
				float to = Floor(goal, ground.Y);
				foot[i] = new Vector2(MathHelper.Lerp(from[i].X, goal, MathHelper.SmoothStep(0f, 1f, t)), MathHelper.Lerp(from[i].Y, to, t) - MathF.Sin(MathHelper.Pi * t) * StepHigh);
				if (t >= 1f) {
					step[i] = 0f;
					bodySpeed.Y -= 1.1f;
					Tread(foot[i], i is Fore or Hind);
				}
			}
		}

		private Vector2 Hip(int i) => Middle + Turn(R.Hips[i * 2], R.Hips[i * 2 + 1], Leaning);
		private Vector2 Ankle(int i) => new((foot[i].X - ground.X) * dir, ground.Y - foot[i].Y + R.Ankle);

		/// <summary>Its legs are only so long, and a foot that stands stays where it is: thrown back by the beam, or over a drop, the body gives way until all of them reach.</summary>
		private void Hold() {
			const float Most = R.UpperLong + R.LowerLong - 1f;
			for (int round = 0; round < 4; round++) {
				bool reach = true;
				for (int i = 0; i < 4; i++) {
					Vector2 way = Ankle(i) - Hip(i);
					float far = way.Length();
					if (step[i] <= 0f && far > Most + 0.01f) {
						body += way * (1f - Most / far);
						reach = false;
					}
				}
				if (reach) {
					return;
				}
			}
		}

		/// <summary>Clients: a foot comes down.</summary>
		private static void Tread(Vector2 at, bool near) {
			if (Main.dedServ) {
				return;
			}
			if (near) {
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = -0.7f, Volume = 0.45f, MaxInstances = 3 }, at);
			}
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(14f, 4f), 28, 4, DustID.Smoke, out Dust d, 0f, 0f, 140)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-1.4f, 1.4f), -Main.rand.NextFloat(0.2f, 0.8f));
					d.noGravity = true;
				}
			}
		}

		// --- drawn ---

		/// <summary>How bright its runes are <paramref name="along"/> px ahead of its middle.</summary>
		private float Shine(float along) => mood switch {
			Mood.Brace => 0.12f + 0.80f * into + 0.18f * into * MathF.Sin(clock * 0.42f - along * 0.07f),
			Mood.Fire => 0.86f + 0.14f * MathF.Sin(clock * 0.55f - along * 0.09f),
			Mood.Cool => MathHelper.Lerp(0.03f, 0.12f, into * into),
			_ => 0.12f + 0.09f * MathF.Sin(clock * 0.055f - along * 0.045f),
		};

		/// <summary>Lays all of it into <paramref name="into"/>, the ground under it at <paramref name="screen"/>: from the far legs to the mask, each stone with its own light on it, so that what lies over it covers
		/// that, too.</summary>
		public void Lay(List<DrawData> cache, Vector2 screen, Color light, Texture2D stone, Texture2D shine) {
			if (!set) {
				return;
			}
			Pen pen = new(cache, screen, dir, light, stone, shine);
			Vector2 middle = Middle;
			float tilt = Leaning;
			Color far = new((int)(light.R * 0.88f), (int)(light.G * 0.88f), (int)(light.B * 0.9f), light.A);
			Leg(pen with { Light = far }, FarFore, true);
			Leg(pen with { Light = far }, FarHind, true);
			Vector2 joint = middle + Turn(R.TailX, R.TailY, tilt);
			for (int k = 0; k < R.TailParts - 1; k++) {
				joint += new Vector2(MathF.Cos(curl[k]), MathF.Sin(curl[k])) * R.TailLong[k];
			}
			for (int k = R.TailParts - 1; k >= 0; k--) {                                       // from its end: each goes into the one before it
				int way = Math.Clamp((int)MathF.Round(curl[k] / MathHelper.TwoPi * R.Headings) - R.TailFrom, 0, R.TailWays - 1);
				pen.Put(R.Tail + k * R.TailWays + way, joint, Shine(-50f - 14f * k));
				if (k > 0) {
					joint -= new Vector2(MathF.Cos(curl[k - 1]), MathF.Sin(curl[k - 1])) * R.TailLong[k - 1];
				}
			}
			for (int k = 0; k < R.Stones; k++) {
				float a = MathHelper.ToRadians(R.BackLean[k]);
				Vector2 at = middle + Turn(R.Back[k * 2], R.Back[k * 2 + 1], tilt) + new Vector2(MathF.Cos(a), MathF.Sin(a)) * (rise[k] * RiseHigh);
				pen.Put(R.Stone + k, at, Shine(R.Back[k * 2]) + 0.25f * rise[k]);
			}
			pen.Put(R.Body + R.Tilts / 2 + (int)(tilt / R.TiltStep), middle, Shine(0f));
			Leg(pen, Hind, false);
			pen.Put(R.Shield + 1, Hip(Hind), Shine(-32f));
			Leg(pen, Fore, false);
			pen.Put(R.Shield, Hip(Fore), Shine(28f));
			pen.Put(R.Head + Pitch, Neck, Math.Min(1f, Shine(60f) + 0.12f));
		}

		/// <summary>What a piece is laid with.</summary>
		private readonly record struct Pen(List<DrawData> Cache, Vector2 Screen, int Dir, Color Light, Texture2D Stone, Texture2D Glow)
		{
			/// <summary>Piece <paramref name="cell"/>, its pivot <paramref name="at"/> px ahead and up; on the sprites' own 2 px grid.</summary>
			public void Put(int cell, Vector2 at, float shine) {
				int c = cell * 6;
				if (c < 0 || c + 5 >= R.Cells.Length) {
					return;
				}
				Rectangle source = new(R.Cells[c], R.Cells[c + 1], R.Cells[c + 2], R.Cells[c + 3]);
				Vector2 place = Screen + new Vector2(MathF.Round(at.X * Dir * 0.5f) * 2f, -MathF.Round(at.Y * 0.5f) * 2f + Sink);
				Vector2 origin = new(Dir > 0 ? R.Cells[c + 4] : source.Width - R.Cells[c + 4], R.Cells[c + 5]);
				SpriteEffects flip = Dir > 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally;
				Cache.Add(new DrawData(Stone, place, source, Light, 0f, origin, 1f, flip));
				if (shine > 0.02f) {
					Cache.Add(new DrawData(Glow, place, source, new Color(255, 255, 255, 0) * Math.Min(1f, shine) * (Light.A / 255f), 0f, origin, 1f, flip));
				}
			}
		}

		/// <summary>From its hip to its foot: two stones and the jade between them, bent ahead at the fore legs and back at the hind ones. A foot that is out of reach is held as far as the leg goes.</summary>
		private void Leg(in Pen pen, int i, bool far) {
			Vector2 hip = Hip(i), ankle = Ankle(i), way = ankle - hip;
			float d = Math.Max(1f, way.Length()), most = R.UpperLong + R.LowerLong - 0.5f, least = Math.Abs(R.UpperLong - R.LowerLong) + 4f;
			if (d > most) {
				ankle = hip + way * (most / d);
				d = most;
			}
			float reach = Math.Max(d, least), a = MathF.Atan2(way.Y, way.X);
			float bend = MathF.Acos(MathHelper.Clamp((R.UpperLong * R.UpperLong + reach * reach - R.LowerLong * R.LowerLong) / (2f * R.UpperLong * reach), -1f, 1f));
			float upper = a + (i is Fore or FarFore ? bend : -bend);
			Vector2 knee = hip + new Vector2(MathF.Cos(upper), MathF.Sin(upper)) * R.UpperLong;
			float lower = MathF.Atan2(ankle.Y - knee.Y, ankle.X - knee.X), shine = Shine(R.Feet[i]);
			pen.Put((far ? R.LowerFar : R.Lower) + Heading(lower), knee, shine);
			pen.Put((far ? R.FootFar : R.Foot) + (step[i] is > 0.1f and < 0.8f ? 1 : stood ? 0 : 2), ankle, shine);
			pen.Put((far ? R.UpperFar : R.Upper) + Heading(upper), hip, shine);
			pen.Put(far ? R.KneeFar : R.Knee, knee, 0.08f + 0.7f * shine);
		}

		private static int Heading(float angle) => ((int)MathF.Round(angle / MathHelper.TwoPi * R.Headings) % R.Headings + R.Headings) % R.Headings;
	}
}
