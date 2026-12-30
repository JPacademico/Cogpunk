using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>What the eye says. Each is a row of <see cref="MindEye"/>'s table, and every look between two of them exists.</summary>
	public enum Mood : byte { Rest, Angry, Furious, Wide, Curious, Sly, Bored, Laugh, Sad, Pain, Aim, Shut }

	/// <summary>
	/// A look: the edges of the two lids (left, middle, right, in art px from the eye's middle; the bend is 0 for a round edge and 1 for a sharp V), how big the pupil is (a number between
	/// two of its pictures) and where it stands.
	/// </summary>
	public struct EyePose
	{
		public float UpLeft, UpMiddle, UpRight, UpBend, LowLeft, LowMiddle, LowRight, LowBend, Size, X, Y;

		public EyePose(float ul, float um, float ur, float ub, float ll, float lm, float lr, float lb, float size) {
			(UpLeft, UpMiddle, UpRight, UpBend, LowLeft, LowMiddle, LowRight, LowBend, Size, X, Y) = (ul, um, ur, ub, ll, lm, lr, lb, size, 0f, 0f);
		}
	}

	/// <summary>
	/// The Lethal Learning Mechanism's eye (0.87.0, user: "a very expressive eye that also changes color. Ensure cool design and expresive sooth eye expression frames"). There are no
	/// pictures of its moods: its lids are two plates drawn a column (an art px) at a time down to an edge that is worked out, so it passes through everything between two looks, a pixel at a
	/// time, for the price of two small pictures. Every number of a look hangs on a spring (<see cref="Spring"/>): it hurries, overshoots a little and settles.
	/// <para>The colour changes from the pupil outwards. A sign in place of the pupil (<see cref="Sign"/>) is swapped behind a blink.</para>
	/// <para>Clients only, its own clock and its own dice; nothing of it matters to the fight.</para>
	/// </summary>
	public sealed class MindEye
	{
		private const int Half = R.OpeningHalfWidth, Columns = 2 * R.OpeningHalfWidth;
		private const int WipeTicks = 16;
		public const float Hurry = 2f;
		private const float FarthestX = 12f;                                     // how far the pupil looks aside, art px

		private static readonly EyePose[] Moods = {
			new(-13f, -7f, -13f, 1f, 12f, 16f, 12f, 0f, 4f),                      // Rest: the V of its brow, as it always is
			new(-12f, -1f, -12f, 1f, 9f, 11f, 9f, 0f, 3f),                       // Angry
			new(-13f, 1f, -13f, 1f, 6f, 8f, 6f, 0.3f, 1f),                       // Furious
			new(-16f, -16f, -16f, 0f, 16f, 16f, 16f, 0f, 1f),                     // Wide
			new(-15f, -14f, -6f, 0f, 14f, 16f, 12f, 0f, 6f),                      // Curious: one side up
			new(-4f, -5f, -9f, 0f, 9f, 8f, 6f, 0f, 4f),                         // Sly
			new(-2f, -3f, -2f, 0f, 14f, 16f, 14f, 0f, 5f),                       // Bored
			new(-5f, -13f, -5f, 0f, 6f, -2f, 6f, 0f, 5f),                       // Laugh
			new(-3f, -13f, -3f, 0f, 12f, 14f, 12f, 0f, 6f),                      // Sad
			new(-1f, -4f, -1f, 0f, 4f, 3f, 4f, 0f, 2f),                         // Pain
			new(-7f, -5f, -7f, 0.6f, 5f, 6f, 5f, 0f, 0f),                        // Aim
			new(1f, 2f, 1f, 0f, 2f, 3f, 2f, 0f, 4f),                           // Shut
		};
		private static readonly float[] BlinkShut = { 0.45f, 0.86f, 1f, 1f, 0.8f, 0.5f, 0.22f, 0.06f };

		/// <summary>The light each colour throws (the middle of its ramp), by its number in <see cref="R"/>.</summary>
		public static readonly Color[] Tints = { new(216, 30, 62), new(236, 113, 40), new(250, 187, 45), new(72, 204, 62), new(7, 200, 200), new(74, 136, 244), new(184, 58, 190), new(224, 230, 236),
			new(26, 30, 46) };

		private EyePose pose = Moods[(int)Mood.Shut], speed;
		private int colour = R.ColourOff, was = R.ColourOff, wipe = WipeTicks;
		private int sign = -1, nextSign = -1, blink = -1, untilBlink = 120;
		private uint dice = 2463534242u;
		private bool mirrored;

		public int Colour => colour;

		/// <summary>The light it throws now, between two colours while it changes.</summary>
		public Color Tint => Color.Lerp(Tints[was], Tints[colour], Math.Min(1f, wipe / (float)WipeTicks));

		public int Sign => sign;
		public EyePose Pose => pose;

		/// <summary>0..1: how far its lids are open in the middle.</summary>
		public float Openness {
			get {
				float shut = Blinking;
				return MathHelper.Clamp((pose.LowMiddle - pose.UpMiddle) * (1f - shut) / 23f, 0f, 1f);
			}
		}

		private float Blinking => blink >= 0 && blink < BlinkShut.Length ? BlinkShut[blink] : 0f;

		/// <summary>Straight to a look, without a way there.</summary>
		public void Snap(Mood mood, int colourNow) {
			pose = Moods[(int)mood];
			pose.Y = (pose.UpMiddle + pose.LowMiddle) * 0.5f;
			speed = default;
			colour = was = Math.Clamp(colourNow, 0, R.Colours - 1);
			wipe = WipeTicks;
			sign = nextSign = -1;
			blink = -1;
		}

		public void Blink() {
			if (blink < 0) {
				blink = 0;
			}
		}

		/// <summary>
		/// One tick: towards <paramref name="mood"/> in <paramref name="tone"/> (a colour of <see cref="R"/>), looking <paramref name="look"/> (-1..1 either way), with <paramref
		/// name="mark"/> for a pupil (a sign of <see cref="R"/>, -1 its own). <paramref name="quick"/> 1 is its usual pace; over <see cref="Hurry"/> (his hunt in the dark, where it is all there is to see) its colour
		/// changes in four ticks, not sixteen, and it doesn't blink of itself: red says that he comes, and nothing may hide it (0.89.1).
		/// </summary>
		public void Tick(Mood mood, int tone, Vector2 look, int mark = -1, float quick = 1f) {
			tone = Math.Clamp(tone, 0, R.Colours - 1);
			if (tone != colour) {
				was = wipe > WipeTicks / 2 ? colour : was;
				colour = tone;
				wipe = 0;
			}
			else if (wipe < WipeTicks) {
				wipe = Math.Min(WipeTicks, wipe + (quick > Hurry ? 4 : 1));
			}
			if (mark != nextSign) {
				bool dots = mark >= R.SignDots1 && mark <= R.SignDots3 && nextSign >= R.SignDots1 && nextSign <= R.SignDots3;
				nextSign = mark;
				if (dots) {
					sign = mark;                                               // it only goes on counting
				}
				else {
					Blink();
				}
			}
			if (blink >= 0) {
				if (blink >= 2) {
					sign = nextSign;
				}
				if (++blink >= BlinkShut.Length) {
					blink = -1;
				}
			}
			else if (--untilBlink <= 0) {
				dice ^= dice << 13;
				dice ^= dice >> 17;
				dice ^= dice << 5;
				untilBlink = dice % 5 == 0 ? 14 : 80 + (int)(dice % 170);        // now and then twice
				if (mood is not (Mood.Shut or Mood.Aim or Mood.Pain or Mood.Wide or Mood.Laugh) && quick <= Hurry) {
					Blink();
				}
			}
			if (look.X < -0.2f) {
				mirrored = true;
			}
			else if (look.X > 0.2f) {
				mirrored = false;
			}
			EyePose goal = Moods[(int)mood];
			if (mirrored) {
				(goal.UpLeft, goal.UpRight, goal.LowLeft, goal.LowRight) = (goal.UpRight, goal.UpLeft, goal.LowRight, goal.LowLeft);
			}
			float room = Math.Max(0f, goal.LowMiddle - goal.UpMiddle);
			goal.X = MathHelper.Clamp(look.X, -1f, 1f) * FarthestX;
			goal.Y = (goal.UpMiddle + goal.LowMiddle) * 0.5f + MathHelper.Clamp(look.Y, -1f, 1f) * room * 0.2f;
			float pull = 0.17f * quick, drag = 0.62f;
			Spring(ref pose.UpLeft, ref speed.UpLeft, goal.UpLeft, pull, drag);
			Spring(ref pose.UpMiddle, ref speed.UpMiddle, goal.UpMiddle, pull, drag);
			Spring(ref pose.UpRight, ref speed.UpRight, goal.UpRight, pull, drag);
			Spring(ref pose.UpBend, ref speed.UpBend, goal.UpBend, pull, drag);
			Spring(ref pose.LowLeft, ref speed.LowLeft, goal.LowLeft, pull, drag);
			Spring(ref pose.LowMiddle, ref speed.LowMiddle, goal.LowMiddle, pull, drag);
			Spring(ref pose.LowRight, ref speed.LowRight, goal.LowRight, pull, drag);
			Spring(ref pose.LowBend, ref speed.LowBend, goal.LowBend, pull, drag);
			Spring(ref pose.Size, ref speed.Size, goal.Size, pull, drag);
			Spring(ref pose.X, ref speed.X, goal.X, 0.10f * quick, 0.60f);
			Spring(ref pose.Y, ref speed.Y, goal.Y, 0.12f * quick, 0.60f);
		}

		private static void Spring(ref float value, ref float speed, float goal, float pull, float drag) {
			speed = (speed + (goal - value) * Math.Min(pull, 0.6f)) * drag;
			value += speed;
			if (!float.IsFinite(value)) {
				value = goal;
				speed = 0f;
			}
		}

		// what is drawn

		private static int Edge(float left, float middle, float right, float bend, int column) {
			float u = (column + 0.5f - Half) / Half, a = Math.Abs(u);
			return (int)MathF.Floor(middle + ((u < 0f ? left : right) - middle) * MathHelper.Lerp(a * a, a, MathHelper.Clamp(bend, 0f, 1f)) + 0.5f);
		}

		/// <summary>The first row the upper lid leaves free in a column, and the first the lower one covers.</summary>
		private void Edges(int column, in EyePose shutPose, float shut, out int upper, out int lower) {
			upper = Edge(MathHelper.Lerp(pose.UpLeft, shutPose.UpLeft, shut), MathHelper.Lerp(pose.UpMiddle, shutPose.UpMiddle, shut), MathHelper.Lerp(pose.UpRight, shutPose.UpRight, shut), pose.UpBend * (1f - shut), column);
			lower = Edge(MathHelper.Lerp(pose.LowLeft, shutPose.LowLeft, shut), MathHelper.Lerp(pose.LowMiddle, shutPose.LowMiddle, shut), MathHelper.Lerp(pose.LowRight, shutPose.LowRight, shut), pose.LowBend * (1f - shut), column);
		}

		/// <summary>
		/// The eye, its middle at <paramref name="at"/> (screen px). <paramref name="alone"/>: nothing else is to be seen (his blackout): no frame, and lids lit only by the eye itself.
		/// </summary>
		public void Draw(SpriteBatch sb, Vector2 at, Color light, bool alone = false, float strength = 1f) {
			Color full = Color.White * strength;
			short[] t = R.Eye;
			Texture2D sheet = MindArt.Eye;
			MindArt.Put(sb, sheet, t, R.Field + (wipe < WipeTicks ? was : colour), at, full);
			int px = (int)MathF.Round(pose.X), py = (int)MathF.Round(pose.Y);
			if (wipe < WipeTicks) {
				DrawSpreading(sb, sheet, at, px, py, wipe / (float)WipeTicks * 46f, full);
			}
			if (sign >= 0) {
				MindArt.Put(sb, sheet, t, R.Sign + sign, at + new Vector2(MathF.Round(px * 0.4f) * 2f, py * 2f), full);
			}
			else {
				MindArt.Put(sb, sheet, t, R.Pupil + Math.Clamp((int)MathF.Round(pose.Size), 0, R.PupilSizes - 1), at + new Vector2(px, py) * 2f, full);
			}
			MindArt.Put(sb, sheet, t, R.Gloss, at, full * 0.9f);
			DrawLids(sb, sheet, at, alone ? Color.Lerp(Color.Black, Tint, 0.20f) * strength : light);
			if (!alone) {
				MindArt.Put(sb, sheet, t, R.Rim, at, light);
			}
		}

		/// <summary>The new colour, in a disc round the pupil.</summary>
		private void DrawSpreading(SpriteBatch sb, Texture2D sheet, Vector2 at, int px, int py, float radius, Color full) {
			short[] t = R.Eye;
			int i = (R.Field + colour) * R.Fields;
			for (int c = 0; c < Columns; c++) {
				float dx = c + 0.5f - Half - px, rest = radius * radius - dx * dx;
				if (rest <= 0f) {
					continue;
				}
				float half = MathF.Sqrt(rest) * 0.8f;
				int a = Math.Max(R.OpeningTop[c], (int)MathF.Round(py - half)), b = Math.Min(R.OpeningLow[c], (int)MathF.Round(py + half));
				if (b >= a) {
					Strip(sb, sheet, t, i, at, c - Half, 1, a, a, b - a + 1, full);
				}
			}
		}

		private void DrawLids(SpriteBatch sb, Texture2D sheet, Vector2 at, Color light) {
			short[] t = R.Eye;
			int up = R.LidUpper * R.Fields, low = R.LidLower * R.Fields;
			float shut = Blinking;
			EyePose shutPose = Moods[(int)Mood.Shut];
			int c = 0;
			Edges(0, shutPose, shut, out int e, out int f);
			while (c < Columns) {
				int a = R.OpeningTop[c], b = R.OpeningLow[c], n = c + 1, e2 = 0, f2 = 0;
				while (n < Columns) {
					Edges(n, shutPose, shut, out e2, out f2);
					if (R.OpeningTop[n] != a || R.OpeningLow[n] != b || e2 != e || f2 != f) {
						break;
					}
					n++;
				}
				if (e > a) {
					Strip(sb, sheet, t, up, at, c - Half, n - c, a, Math.Max(a - (e - 1), 1 - R.LidDeep), Math.Min(e, b + 1) - a, light);
				}
				int first = Math.Max(a, Math.Max(f, e));
				if (first <= b) {
					Strip(sb, sheet, t, low, at, c - Half, n - c, first, Math.Clamp(first - f, 0, R.LidDeep - 1), b + 1 - first, light);
				}
				c = n;
				(e, f) = (e2, f2);
			}
		}

		/// <summary>Some columns of a picture: rows of it from <paramref name="from"/> on, laid from row <paramref name="row"/> of the eye (art px).</summary>
		private static void Strip(SpriteBatch sb, Texture2D sheet, short[] t, int i, Vector2 at, int x, int wide, int row, int from, int rows, Color color) {
			if (sheet == null || rows <= 0) {
				return;
			}
			Rectangle source = new(t[i] + t[i + 4] + x * 2, t[i + 1] + t[i + 5] + from * 2, wide * 2, rows * 2);
			sb.Draw(sheet, at + new Vector2(x, row) * 2f, source, color);
		}
	}
}
