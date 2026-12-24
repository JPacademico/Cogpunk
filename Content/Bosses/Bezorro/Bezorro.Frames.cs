using System;
using Terraria;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Bezorro.BezorroRigData;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// Which frame of his sheets every moment shows (0.70.0, the rebuilt Bezorro: art/bosses/bezorro/make_bezorro_art.py), from the synced phase and
	/// its timer, so every client shows the same.
	/// <list type="bullet">
	/// <item><b>The cuts</b> (<see cref="Cut"/>): two draws from the scabbard up, the steep one (<see cref="R.Steep"/>) and the flat lunge (<see
	/// cref="R.Flat"/>), taking turns in the flurry and the marked dashes: the blade slides out (<see cref="R.Loose"/>), sweeps, is held, and goes
	/// home over the shoulder (<see cref="R.Home"/>).</item>
	/// <item><b>The sheathing</b> (<see cref="Sheathing"/>): the flick, the blade laid to the scabbard's mouth, the click.</item>
	/// <item><b>His end</b> (<see cref="EndFrame"/>): <see cref="EndTicks"/> a frame.</item>
	/// </list>
	/// </summary>
	public partial class Bezorro
	{
		/// <summary>Ticks each frame of his end lasts (the last one stays): he totters and tries one more guard, plants the sword and kneels, his
		/// head sinks; the light breaks out of him; he comes apart; his helmet falls.</summary>
		private static readonly byte[] EndTicks = {
			6, 7, 9, 8, 13, 6, 5, 6, 8, 5, 5, 6, 7,
			9, 9, 10,
			4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
			7, 3, 3, 3, 3, 4, 4, 4 };

		/// <summary>The tick of his death a frame of his end begins on (<paramref name="frame"/> counted from <see cref="R.End"/>).</summary>
		private static int EndAt(int frame) {
			int at = 0;
			for (int k = 0; k < frame && k < EndTicks.Length; k++) {
				at += EndTicks[k];
			}
			return at;
		}

		public static int DeathPlantTick => EndAt(6);
		public static int DeathKneelTick => EndAt(8);
		public static int DeathCrackTick => EndAt(R.EndCrack - R.End);
		public static int DeathPartTick => EndAt(R.EndPart - R.End);
		public static int DeathHelmetTick => EndAt(R.EndHelmet - R.End);
		public static int DeathLandTick => EndAt(R.EndHelmet - R.End + 4);

		// clients
		private int shown = R.Idle;                                  // the frame he showed last tick, and as this phase began
		private int phaseFrom = R.Idle;

		private static int EndFrame(int t) {
			for (int k = 0; k < EndTicks.Length - 1; k++) {
				t -= EndTicks[k];
				if (t < 0) {
					return R.End + k;
				}
			}
			return R.End + R.EndFrames - 1;
		}

		/// <summary>Frames <paramref name="first"/> on, <paramref name="ticks"/> each, the last one held.</summary>
		private static int Play(int first, int count, int t, int ticks) => first + Math.Clamp(t / ticks, 0, count - 1);

		private static int Loop(int first, int count, int t, int ticks) => first + Math.Max(0, t) / ticks % count;

		/// <summary>The blade home over <paramref name="span"/> ticks, the click with the last frame, which stays.</summary>
		private static int Sheathing(int t, int span) => R.Noto + (t < span ? Math.Clamp(t * (R.NotoFrames - 1) / span, 0, R.NotoFrames - 2) : R.NotoFrames - 1);

		/// <summary>He shows a drawn blade in it.</summary>
		private static bool BladeOut(int frame) => frame >= R.Steep && frame < R.End && frame != R.Home + 2 && frame != R.Raise
			&& (frame < R.Noto + 3 || frame >= R.Noto + R.NotoFrames);

		/// <summary>A cut from its first tick: the sweep (its light in the sheet), the blade held where it ended.</summary>
		private static int Cut(bool steep, int into) {
			int first = steep ? R.Steep : R.Flat;
			return into < 2 ? first + 1 : into < 5 ? first + 2 : into < 9 ? first + 3 : first + 4;
		}

		private int IdleFrame() => R.Idle + (int)(animClock / 8f) % R.IdleFrames;

		private int HoverFrame() => R.Hover + (int)(animClock / 7f) % R.HoverFrames;

		private int WalkFrame() => R.Walk + (int)(walkClock / R.WalkStep) % R.WalkFrames;

		/// <summary>He dashes through the air the way he faces.</summary>
		private int AirFrame(int t) => t < 3 ? R.AirDash : Loop(R.AirDash + 1, 2, t, 3);

		private int BodyFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroSheathe) {
						return t < IntroSlash + 6 ? R.Hold : t < IntroSlash + 14 ? R.Hold + 1 : t < IntroSlash + 26 ? R.Hold + 2 : R.Hold + 3;
					}
					return t < IntroClick + 12 ? Sheathing(t - IntroSheathe, IntroClick - IntroSheathe) : IdleFrame();
				case Phase.Idle:
					if (dodgeTicks > 0) {
						return dodgeTicks > 3 ? AirFrame(DodgeTicks - dodgeTicks) : R.AirDash;
					}
					if (flying) {
						return NPC.velocity.X * NPC.spriteDirection > 3.6f ? R.AirDash : HoverFrame();
					}
					if (NPC.velocity.Y != 0f) {
						return NPC.velocity.Y < 0f ? R.Jump : R.Jump + 1;
					}
					if (t < 9 && BladeOut(phaseFrom)) {
						return R.Noto + 3 + Math.Clamp(t / 3, 0, 2);        // an attack that ended with the blade out: he puts it away
					}
					return Math.Abs(NPC.velocity.X) > 0.3f ? WalkFrame() : IdleFrame();
				case Phase.Parry:
					if (t < ParryRaise) {
						return Play(R.Raise, R.RaiseFrames, t, 3);
					}
					if (t < ParryRaise + ParryWindow) {
						return Loop(R.Guard, R.GuardFrames, t - ParryRaise, 9);
					}
					return Play(R.Home, R.HomeFrames, t - ParryRaise - ParryWindow, 4);
				case Phase.Counter: {
					if (t < CounterWindup) {
						return t < 4 ? R.Clash : t < 7 ? R.Clash + 1 : R.Steep;
					}
					int after = t - CounterWindup;
					return after < 14 ? Cut(true, after) : Play(R.Home, R.HomeFrames, after - 14, 4);
				}
				case Phase.ZCharge:
					return t < 6 ? Play(R.ToCoil, R.ToCoilFrames, t, 3) : t >= ZChargeTicks - 3 ? R.Loose : Loop(R.Crouch, R.CrouchFrames, t - 6, 5);
				case Phase.ZCut:
					return t < ZHoldTicks ? HoldFrame(t) : Sheathing(t - ZHoldTicks, ZSheatheTicks - 5);
				case Phase.Dashes: {
					int k = (int)Step, windup = k == 0 ? DashFirstWindup : DashWindup;
					if (t < windup) {
						if (t >= windup - 4) {
							return R.Loose;
						}
						return k == 0 ? (t < 6 ? Play(R.ToCoil, R.ToCoilFrames, t, 3) : Loop(R.Crouch, R.CrouchFrames, t - 6, 5))
							: t < 4 ? R.Home + 2 : Loop(R.Crouch, R.CrouchFrames, t - 4, 4);
					}
					if (t < windup + DashTicks) {
						return t < windup + 2 ? R.Thrust : Loop(R.Thrust + 1, 2, t - windup, 3);
					}
					int after = t - windup - DashTicks;
					return after < 4 ? R.Hold : after < 8 ? R.Hold + 1 : R.Home + 1;
				}
				case Phase.Flurry: {
					if (t < FlurryDraw) {
						return t < 8 ? Play(R.ToCoil, R.ToCoilFrames, t, 4) : R.Crouch;
					}
					int local = t - FlurryDraw, shot = local / FlurryEvery, ph = local % FlurryEvery;
					if (shot >= FlurryShots) {
						return Sheathing(local - FlurryShots * FlurryEvery, FlurryEnd - 5);
					}
					bool steep = shot % 2 == 0;
					if (ph < FlurryWindup) {
						if (ph == FlurryWindup - 1) {
							return steep ? R.Steep : R.Flat;
						}
						return ph >= FlurryWindup - 3 ? R.Loose : shot == 0 ? R.Crouch + 1 : ph < 2 ? R.Home : ph < 4 ? R.Home + 1 : R.Home + 2;
					}
					return Cut(steep, ph - FlurryWindup);
				}
				case Phase.Shield:
					return t < ShieldDraw ? Play(R.Lift, R.LiftFrames, t, ShieldDraw / 2) : Loop(R.Charge, R.ChargeFrames, t - ShieldDraw, t > ShieldChargeTicks - 50 ? 3 : 7);
				case Phase.FinalDash: {
					if (t < PathTelegraph) {
						return t < 7 ? R.Lean : R.Lean + 1;
					}
					int after = t - PathTelegraph;
					if (after < FinalDashTicks) {
						return after < 1 ? R.Thrust : Loop(R.Thrust + 1, 2, after, 2);
					}
					after -= FinalDashTicks;
					return after < FinalHold ? HoldFrame(after) : Sheathing(after - FinalHold, FinalSheathe - 5);
				}
				case Phase.Stunned:
					return t < 16 ? Play(R.Reel, R.ReelFrames, t, 8) : Loop(R.Stun, R.StunFrames, t - 16, 9);
				case Phase.Marking:
					// his stance moves with the slowed world (markAnim), while the marks keep the real timer
					if (t >= MarkSlowTicks - 6) {
						return R.Loose;                                    // the world speeding up: the blade breaking out of the scabbard
					}
					return markAnim < 6f ? Play(R.ToCoil, R.ToCoilFrames, (int)markAnim, 3) : Loop(R.Crouch, R.CrouchFrames, (int)(markAnim - 6f), 8);
				case Phase.MarkDash:
					return MarkDashFrame(t);
				case Phase.Leave:
					return t < 10 ? R.Noto + R.NotoFrames - 1 : IdleFrame();
				case Phase.Dying:
					return EndFrame(t);
			}
			return IdleFrame();
		}

		/// <summary>The end of a stroke too fast to see: low in the lunge, the cloth coming to rest.</summary>
		private static int HoldFrame(int t) => t < 4 ? R.Hold : t < 11 ? R.Hold + 1 : t < 19 ? R.Hold + 2 : R.Hold + 3;

		/// <summary>The marked dashes (0.47.0, user: "bezorro should perform a slash animation on the sequencial dodge attack not just a straight
		/// sword point movement"): every stroke a draw, the flat lunge and the steep cut taking turns, the sweep while he crosses, the blade held at the
		/// mark, then home and out again for the next; after the last it is held, then sheathed.</summary>
		private int MarkDashFrame(int t) {
			if (t < MarkDashWindup) {
				return R.Loose;
			}
			int strokes = Math.Max(1, pathCount - 1);
			int local = t - MarkDashWindup;
			int k = local / MarkDashEvery, into = local % MarkDashEvery;
			if (k < strokes) {
				bool steep = k % 2 == 1;
				if (k + 1 < strokes && into >= MarkDashEvery - 7) {
					int left = MarkDashEvery - into;
					return left > 5 ? R.Home + 1 : left > 3 ? R.Home + 2 : left > 1 ? R.Loose : steep ? R.Flat : R.Steep;
				}
				return Cut(steep, into);
			}
			int after = local - ((strokes - 1) * MarkDashEvery + MarkDashTicks);
			return after < MarkHold ? Cut((strokes - 1) % 2 == 1, after + MarkDashTicks) : Sheathing(after - MarkHold, MarkSheathe - 5);
		}

		private static int Clamp(int frame) => Math.Clamp(frame, 0, R.Frames - 1);
	}
}
