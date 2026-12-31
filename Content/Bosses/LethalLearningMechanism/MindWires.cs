using System;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's eight wire tentacles (0.87.0). Each is a line of <see cref="Nodes"/> points that follow a curve from the collar under him to where its claw is
	/// wanted, the nearer ones closely, the farther ones late: so they trail behind him, swing on and settle without a rope to simulate. Along that line pieces of cable are laid, each
	/// one of 32 drawn directions on the 2 px grid of his art: one sheet, one batch, nothing turned by the game.
	/// <para><b>One bow from the collar to the claw</b> (0.89.1, user: "users pointed visual disruptive feeling on the tentacle stretch because the stretch from a weird breaking point. Make it so the tentacles
	/// stretch dinamically from the botton of the brain (were they are connected) seamlessly without generating weird angles"): whatever a tentacle reaches for, it leaves the collar under him, bends once and comes
	/// in behind its claw the way that points (<see cref="Bend"/>). Drawn back it has slack to spare and lies in waves; as it shoots out the slack goes, and the cable runs out of the collar: its stripes hang on the
	/// claw (<see cref="DrawCable"/>). There is no point it has to pass on its way, so there is nowhere for it to fold.</para>
	/// <para>Clients only. What a tentacle strikes at is a projectile of its own (<see cref="Projectiles.WireGrab"/>); the tentacle is drawn to it, and to whoever it has caught.</para>
	/// </summary>
	public sealed class MindWires
	{
		public const int Count = 8, Nodes = 14;
		private const int Bends = 4;                                             // straight bits drawn between two points
		private const float MostTurn = 1.15f;                                     // rad: how far a raised claw turns aside
		private const float MostBack = 1.9f;                                     // rad: how far any claw points away from where its cable goes
		private const int MostPieces = 420;                                      // of one cable: 2,500 px

		/// <summary>Hang: idle. Cock: raised round his head, a threat. Coil: drawn back beside him, about to strike. Strike: on its way, out or back. Hold: taut, its claw round somebody. Limp: dead.</summary>
		public enum Way : byte { Hang, Cock, Coil, Strike, Hold, Limp }

		/// <summary>The tentacles that aren't there, a bit each (the duplicate's two).</summary>
		public int Missing;

		private readonly Vector2[] node = new Vector2[Count * Nodes];
		private readonly float[] aim = new float[Count], grip = new float[Count];
		// the bow each makes now: where it would like to pass (px from its place at the collar), and how hard its claw pulls. Both follow what they should be, so one bow becomes the next
		private readonly Vector2[] pull = new Vector2[Count];
		private readonly float[] hand = new float[Count];
		public readonly Way[] Ways = new Way[Count];
		/// <summary>World px. Cock: what it looks at. Coil, Strike, Hold: where its claw is.</summary>
		public readonly Vector2[] Goals = new Vector2[Count];
		/// <summary>Coil, Strike: which way its claw points, along the very line it takes.</summary>
		public readonly float[] Headings = new float[Count];
		private int clock;
		private bool set;

		public static float Side(int i) => i < Count / 2 ? -1f : 1f;

		/// <summary>0 the innermost of its side, 3 the outermost.</summary>
		public static int Rank(int i) => i < Count / 2 ? Count / 2 - 1 - i : i - Count / 2;

		/// <summary>Where a cable leaves the collar (px from the eye).</summary>
		public static Vector2 Socket(int i) => new(Side(i) * (4f + 4f * Rank(i)), 92f);

		/// <summary>Where its claw is while it threatens (px from the eye): a ring of claws round his head. There he holds whom they catch, too (<see cref="LethalLearningMechanism.Seat"/>).</summary>
		public static Vector2 Cocked(int i) {
			float angle = MathHelper.ToRadians(34f - 29f * Rank(i));
			return new Vector2(Side(i) * MathF.Cos(angle), MathF.Sin(angle)) * 186f;
		}

		/// <summary>
		/// Where its claw is drawn back to before it strikes at somebody <paramref name="to"/> px from the eye (px from the eye): on the way from the collar to them, so that all of the tentacle goes one way; each a
		/// little beside the next, the outer ones higher. Somebody close by: halfway to them, and all of them nearly one way. Somebody above him: beside his body, not on it. <paramref name="fan"/>: how
		/// far apart they lie (1: 14 degrees). The server sends it out from there.
		/// </summary>
		public static Vector2 Drawn(int i, Vector2 to, float fan = 1f) {
			Vector2 way = to - Collar;
			float far = way.Length();
			way = far > 12f ? way / far : Vector2.UnitY;
			float side = MathF.Abs(way.X) < 0.2f ? Side(i) : MathF.Sign(way.X), angle = MathF.Atan2(way.Y, way.X) - side * ((Rank(i) - 1.5f) * 0.24f + (Side(i) == side ? 0f : 0.12f)) * fan * Math.Clamp(far / 220f, 0.25f, 1f);
			Vector2 at = Collar + Direction(angle) * Math.Clamp(far * 0.5f, 16f, 126f);
			if (at.Y < 70f && far > 60f) {
				at.Y = Math.Max(at.Y, -70f);
				at.X = side * Math.Max(MathF.Abs(at.X), 150f * MathF.Sqrt(1f - at.Y * at.Y / (128f * 128f)));
			}
			return at;
		}

		/// <summary>Where all of them come from (px from the eye): the collar under his brain.</summary>
		public static readonly Vector2 Collar = new(0f, 92f);

		private static Vector2 Hanging(int i) => Rank(i) switch {
			0 => new Vector2(Side(i) * 28f, 246f),
			1 => new Vector2(Side(i) * 86f, 238f),
			2 => new Vector2(Side(i) * 142f, 206f),
			_ => new Vector2(Side(i) * 186f, 156f),
		};

		public void Forget() => set = false;

		public Vector2 Claw(int i) => node[i * Nodes + Nodes - 1];

		/// <summary>One tick, his eye at <paramref name="eye"/> (world px).</summary>
		public void Tick(Vector2 eye) {
			clock++;
			for (int i = 0; i < Count; i++) {
				float side = Side(i);
				int rank = Rank(i);
				Way way = Ways[i];
				Vector2 root = eye + Socket(i), goal, before;
				Vector2 lead = root + new Vector2(side * (4f + rank * 20f), 66f - rank * 10f);
				float waves = 0f, slack = 0f, near, far, openness, facing;
				switch (way) {
					case Way.Cock: {
						goal = Round(i, eye, eye + Cocked(i) + new Vector2(MathF.Sin(clock / 9f + i) * 3f, MathF.Cos(clock / 11f + i * 2f) * 3f), 0.24f);
						// it comes up round him and out; its claw turns to what it means only as far as that goes without a hook in the cable
						Vector2 to = Goals[i] - goal;
						facing = Upward(goal - eye);
						facing += Math.Clamp(MathHelper.WrapAngle(MathF.Atan2(to.Y, to.X) - facing), -MostTurn, MostTurn);
						lead = root + new Vector2(side * (72f + rank * 38f), 74f - rank * 30f);
						Bend(i, root, goal, facing, 92f, 0.24f, 0.3f, 1f - MathHelper.SmoothStep(0f, 1f, Vector2.Distance(goal, eye + Cocked(i)) / 150f), ref lead, out before);
						(near, far, openness) = (0.6f, 1f, 1f);
						break;
					}
					case Way.Coil:
					case Way.Strike:
					case Way.Hold: {
						goal = way == Way.Coil ? Round(i, eye, Goals[i], 0.3f) : Goals[i];
						facing = Headings[i];
						if (way == Way.Hold) {                                          // along the cable to whoever it has: far out straight from the collar, by his head up round him
							Vector2 to = goal - root, off = goal - eye;
							facing = MathF.Atan2(to.Y, to.X);
							facing += MathHelper.WrapAngle(Upward(off) - facing) * MathHelper.SmoothStep(0f, 1f, (72f - off.Y) / 140f) * (1f - MathHelper.SmoothStep(0f, 1f, (off.Length() - 240f) / 160f));
						}
						slack = Reaching(i, eye, root, goal, out lead, out float handle);
						Bend(i, root, goal, facing, handle, way == Way.Strike ? 0.9f : 0.3f, way == Way.Strike ? 0.6f : 0.3f, 0f, ref lead, out before);
						(near, far, openness) = way switch { Way.Coil => (0.8f, 1f, 1f), Way.Strike => (0.85f, 1f, 0.55f), _ => (0.7f, 1f, 0.5f) };
						break;
					}
					case Way.Limp: {
						goal = eye + new Vector2(Hanging(i).X * 0.55f + MathF.Sin(clock / 40f + i) * 5f, 262f - rank * 8f);
						facing = MathHelper.PiOver2;
						before = goal - new Vector2(side * 4f, 80f);
						(near, far, openness) = (0.16f, 0.05f, 0.5f);
						break;
					}
					default: {
						goal = eye + Hanging(i) + new Vector2(MathF.Sin(clock / 47f + i * 1.7f) * 15f, MathF.Sin(clock / 34f + i * 2.3f) * 9f);
						before = goal + new Vector2(-side * (4f + rank * 17f), -76f + rank * 11f);
						Vector2 to = goal - before;
						facing = MathF.Atan2(to.Y, to.X);
						(near, far, openness, waves) = (0.40f, 0.12f, 0.30f + 0.30f * MathF.Sin(clock / 29f + i * 1.3f), 13f);
						break;
					}
				}
				grip[i] += (openness - grip[i]) * 0.22f;
				if (way is Way.Hang or Way.Limp) {
					aim[i] = set ? aim[i] + MathHelper.WrapAngle(facing - aim[i]) * 0.24f : facing;
					(pull[i], hand[i]) = (lead - root, Vector2.Distance(goal, before));
				}
				int first = i * Nodes;
				Vector2 across = slack > 0f ? Vector2.Normalize(new Vector2(root.Y - goal.Y, goal.X - root.X) + new Vector2(0.01f, 0f)) : Vector2.Zero;
				for (int k = 0; k < Nodes; k++) {
					float t = k / (float)(Nodes - 1), s = 1f - t;
					Vector2 want = root * (s * s * s) + lead * (3f * s * s * t) + before * (3f * s * t * t) + goal * (t * t * t);
					if (waves > 0f) {
						float wave = MathF.Sin(t * 7.5f - clock / 13f + i * 1.1f) * waves * 4f * t * s;
						want += new Vector2(wave, wave * 0.35f * side);
					}
					if (slack > 0f) {                                           // cable to spare: it lies in waves, none at either end
						want += across * (MathF.Sin(t * 8.2f - clock / 10f + i * 1.9f) * slack * 4f * t * s);
					}
					ref Vector2 p = ref node[first + k];
					if (!set || !float.IsFinite(p.X) || !float.IsFinite(p.Y) || Vector2.DistanceSquared(p, want) > 2200f * 2200f) {
						p = want;                                               // the first tick, or he has jumped across the world
						continue;
					}
					p += (want - p) * MathHelper.Lerp(near, far, t);
				}
				node[first] = root;
			}
			set = true;
		}

		/// <summary>
		/// The bow of tentacle <paramref name="i"/> a tick on towards the one it should be, as the two points that pull at it (a cubic curve's): its claw turns to <paramref name="facing"/> (<paramref name="turn"/> of the
		/// way) and pulls from behind (<paramref name="before"/>); and it passes <paramref name="lead"/> (<paramref name="pace"/> of the way there), but only on the side from which it then turns to its claw: it bends
		/// one way, never back again. So whatever it does and wherever the claw is, there is no fold in it. <paramref name="free"/> 1: raised beside his head there is room for an S round his body (0: none).
		/// </summary>
		private void Bend(int i, Vector2 root, Vector2 goal, float facing, float handle, float turn, float pace, float free, ref Vector2 lead, out Vector2 before) {
			// the claw turns by way of straight on, never by way of backwards, and never points back along its own cable
			float along = MathF.Atan2(goal.Y - root.Y, goal.X - root.X), to = Math.Clamp(MathHelper.WrapAngle(facing - along), -MostBack, MostBack);
			if (set && float.IsFinite(aim[i] + hand[i] + pull[i].X + pull[i].Y)) {
				float now = Math.Clamp(MathHelper.WrapAngle(aim[i] - along), -MostBack, MostBack);
				aim[i] = along + now + (to - now) * turn;
				pull[i] += (lead - root - pull[i]) * pace;
				hand[i] += (handle - hand[i]) * pace;
			}
			else {
				(aim[i], pull[i], hand[i]) = (along + to, lead - root, handle);
			}
			before = goal - Direction(aim[i]) * Math.Min(hand[i], Vector2.Distance(goal, root) * 0.42f);
			Vector2 way = before - root, last = goal - before;
			float far = way.Length();
			lead = root + way * 0.5f;
			if (far > 1f) {
				way /= far;
				float turns = MathF.Atan2(way.X * last.Y - way.Y * last.X, Vector2.Dot(way, last)), aside = way.X * pull[i].Y - way.Y * pull[i].X;
				aside *= Math.Clamp(-MathF.Sign(aside) * turns / 0.6f, 0f, 1f);
				lead = Vector2.Lerp(lead + new Vector2(-way.Y, way.X) * Math.Clamp(aside, -0.9f * far, 0.9f * far), root + pull[i], free);
			}
		}

		/// <summary>Which way a cable comes that has gone up round his body to <paramref name="off"/> (px from the eye): up, and a little away from him.</summary>
		private static float Upward(Vector2 off) {
			Vector2 out_ = off.SafeNormalize(Vector2.UnitX), way = out_ * 0.55f + new Vector2(MathF.Sign(out_.X) * out_.Y, -MathF.Abs(out_.X)) * 0.85f;
			return MathF.Atan2(way.Y, way.X);
		}

		/// <summary>A claw on its way to <paramref name="goal"/>, part <paramref name="pace"/> of it a tick: round his body, not through it, so that its cable never has to fold.</summary>
		private Vector2 Round(int i, Vector2 eye, Vector2 goal, float pace) {
			Vector2 now = Claw(i) - eye, to = goal - eye;
			float from = now.Length(), far = to.Length();
			if (!set || !(from > 20f) || !(far > 20f) || from > 700f) {
				return goal;
			}
			float angle = MathF.Atan2(now.Y, now.X);
			return eye + Direction(angle + MathHelper.WrapAngle(MathF.Atan2(to.Y, to.X) - angle) * pace) * MathHelper.Lerp(from, far, pace);
		}

		/// <summary>
		/// How a tentacle reaches from its place at the collar to its claw at <paramref name="goal"/>: where it would like to pass, and how hard its claw pulls. It leaves the collar down and out on that side while the
		/// claw is near, straight for it the farther it is; and round his body, not across it, where the claw is above him. How much slack is left (px of waves).
		/// </summary>
		private static float Reaching(int i, Vector2 eye, Vector2 root, Vector2 goal, out Vector2 lead, out float handle) {
			Vector2 chord = goal - root;
			float far = Math.Max(1f, chord.Length()), rank = Rank(i), lean = MathHelper.Clamp((goal.X - eye.X) / 90f, -1f, 1f);
			float side = MathHelper.Lerp(Side(i), MathF.Sign(lean), MathF.Abs(lean));
			handle = Math.Min(far * 0.36f, 190f);
			Vector2 straight = chord / far, own = Vector2.Normalize(new Vector2(side * (52f + rank * 22f), 58f - rank * 14f));
			Vector2 leaves = Vector2.Lerp(own, straight, 0.5f + 0.5f * MathHelper.SmoothStep(0f, 1f, (far - 120f) / 330f)) * handle;
			lead = root + Vector2.Lerp(leaves, new Vector2(side * 158f, 26f) * Math.Min(1f, far / 170f), MathHelper.SmoothStep(0f, 1f, (-straight.Y - 0.2f) / 0.55f));
			return Math.Min(9f, far * 0.07f) * (1f - MathHelper.SmoothStep(0f, 1f, (far - 150f) / 260f));
		}

		/// <summary>All of them go with him when he jumps from one place to another.</summary>
		public void Move(Vector2 by) {
			for (int k = 0; k < node.Length; k++) {
				node[k] += by;
			}
		}

		private static Vector2 Direction(float angle) => new(MathF.Cos(angle), MathF.Sin(angle));

		/// <summary>
		/// Draws the cables of one plane (<paramref name="behind"/>: every other one, a little darker, before his body), the eye at <paramref name="eye"/> in the world and at <paramref
		/// name="at"/> on the screen, <paramref name="view"/> px wide and high.
		/// </summary>
		public void Draw(SpriteBatch sb, Vector2 eye, Vector2 at, Color light, bool behind, Vector2 view) {
			if (!set) {
				return;
			}
			if (behind) {
				light = new Color((int)(light.R * 0.72f), (int)(light.G * 0.72f), (int)(light.B * 0.78f), light.A);
			}
			for (int i = 0; i < Count; i++) {
				if ((Rank(i) % 2 == 1) == behind && (Missing & (1 << i)) == 0) {
					DrawCable(sb, i, eye, at, light, view);
				}
			}
		}

		/// <summary>Where tentacle <paramref name="i"/>'s claw points.</summary>
		public float Aim(int i) => aim[i];

		/// <summary>The claw's picture for a direction and how far it is open (0 shut .. 1).</summary>
		public static Rectangle ClawCellOf(float angle, float open) {
			int n = ((int)MathF.Round(angle / MathHelper.TwoPi * R.ClawAims) % R.ClawAims + R.ClawAims) % R.ClawAims;
			int cell = Math.Clamp((int)MathF.Round(open * (R.ClawGrips - 1)), 0, R.ClawGrips - 1) * R.ClawAims + n;
			return new Rectangle(cell % R.ClawColumns * R.ClawPitch, cell / R.ClawColumns * R.ClawPitch, R.ClawCell, R.ClawCell);
		}

		/// <summary>
		/// The current in a tentacle (between <see cref="LightningFx.Open"/> and <see cref="LightningFx.Shut"/>): lightning along it from the collar to its claw, as far as <paramref name="front"/> (0..1).
		/// </summary>
		public void DrawCurrent(SpriteBatch sb, int i, Vector2 eye, Vector2 at, float front, float power, Color hue) {
			if (!set || (Missing & (1 << i)) != 0) {
				return;
			}
			const int step = 2;
			int first = i * Nodes;
			for (int k = 0; k < Nodes - 1; k += step) {
				int to = Math.Min(Nodes - 1, k + step);
				float a = k / (Nodes - 1f), b = to / (Nodes - 1f);
				if (front <= a) {
					return;
				}
				ArcLook look = ArcLook.Of(hue, power, i * 17 + k * 5 + 1);
				(look.Sway, look.Strands, look.Glow, look.Wide, look.Forks, look.Front) = (11f, 2, 13f, 1.5f, 0.35f, MathHelper.Clamp((front - a) / (b - a), 0f, 1f));
				LightningFx.Arc(sb, at + node[first + k] - eye, at + node[first + to] - eye, look);
			}
		}

		/// <summary>The cable between two of its points, <paramref name="s"/> of <see cref="Bends"/> bits along, px from the eye.</summary>
		private Vector2 Along(int first, int k, int s, Vector2 eye) =>
			Vector2.CatmullRom(node[first + Math.Max(0, k - 1)] - eye, node[first + k] - eye, node[first + k + 1] - eye, node[first + Math.Min(Nodes - 1, k + 2)] - eye, s / (float)Bends);

		private void DrawCable(SpriteBatch sb, int i, Vector2 eye, Vector2 at, Color light, Vector2 view) {
			Texture2D cable = MindArt.Cable;
			if (cable == null) {
				return;
			}
			int first = i * Nodes, laid = 0;
			Vector2 last = node[first] - eye;
			float whole = 0f;
			for (int k = 0; k < Nodes - 1; k++) {
				for (int s = 1; s <= Bends; s++) {
					Vector2 q = Along(first, k, s, eye);
					whole += Vector2.Distance(q, last);
					last = q;
				}
			}
			if (!(whole > 1f) || whole > 9000f) {
				return;
			}
			// its pieces are counted from the claw: as it goes out, cable comes out of the collar, and the stripes go with it
			int pieces = (int)(whole / R.CableStep), hang = R.CablePhases - pieces % R.CablePhases;
			float carried = whole - pieces * R.CableStep;
			last = node[first] - eye;
			for (int k = 0; k < Nodes - 1 && laid < MostPieces; k++) {
				for (int s = 1; s <= Bends && laid < MostPieces; s++) {
					Vector2 q = Along(first, k, s, eye), step = q - last;
					float length = step.Length();
					if (!(length > 0.01f)) {
						continue;
					}
					Vector2 way = step / length;
					int turn = (int)MathF.Round(MathF.Atan2(way.Y, way.X) / MathF.PI * R.CableTurns);
					bool back = turn < 0 || turn >= R.CableTurns;
					turn = ((turn % R.CableTurns) + R.CableTurns) % R.CableTurns;
					while (carried <= length && laid < MostPieces) {
						Vector2 p = at + MindArt.Snap(last + way * carried) - new Vector2(R.CableCell * 0.5f);
						if (MindArt.Keep < 1f) {                                           // a picture that breaks up breaks up here, too
							if (MindArt.Hash(i * 97 + laid / 3, MindArt.Seed) >= MindArt.Keep) {
								laid++;
								carried += R.CableStep;
								continue;
							}
							p.X += MindArt.Aside((int)MathF.Floor((p.Y - at.Y) / MindArt.Band));
						}
						if (p.X > -30f && p.Y > -30f && p.X < view.X + 6f && p.Y < view.Y + 6f) {
							int stripe = (laid + hang) % R.CablePhases, phase = back ? (R.CablePhases - stripe) % R.CablePhases : stripe;
							sb.Draw(cable, p, new Rectangle(turn * R.CablePitch, phase * R.CablePitch, R.CableCell, R.CableCell), light);
						}
						laid++;
						carried += R.CableStep;
					}
					carried -= length;
					last = q;
				}
			}
			Texture2D claw = MindArt.Claw;
			if (claw != null) {
				Vector2 p = at + MindArt.Snap(node[first + Nodes - 1] - eye) - new Vector2(R.ClawCell * 0.5f);
				sb.Draw(claw, p, ClawCellOf(aim[i], grip[i]), light);
			}
		}
	}
}
