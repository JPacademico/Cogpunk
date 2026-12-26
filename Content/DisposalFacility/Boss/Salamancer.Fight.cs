using System;
using Cogpunk.Content.DisposalFacility.Boss.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.DisposalFacility.Boss.SalamancerRigData;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer's fight. Every side runs the same timelines from the synced state (the phase, its timer, the step and when it began, where it will come
	/// down, which way its breath goes), so what is drawn is what hurts; only the server decides the next attack and makes what it throws.
	/// </summary>
	public partial class Salamancer
	{
		private static int Part(int[] lens, int t, out int into) {
			for (int k = 0; k < lens.Length; k++) {
				if (t < lens[k]) {
					into = t;
					return k;
				}
				t -= lens[k];
			}
			into = lens[^1];
			return lens.Length - 1;
		}

		private static int Total(int[] lens) {
			int sum = 0;
			foreach (int n in lens) {
				sum += n;
			}
			return sum;
		}

		/// <summary>She draws in, rears, and throws it out of her; the last five are the roar itself.</summary>
		private static int RoarFrame(int t) => R.Roar + (t < 9 ? 0 : t < RoarOut - 3 ? 1 : t < RoarOut ? 2 : 3 + (t - RoarOut) / 4 % (R.RoarFrames - 3));

		/// <summary>The tick of a roar when it comes out of her.</summary>
		public const int RoarOut = 25;

		private static int AirFrame(float rise) => R.Leap + (rise < -7f ? 0 : rise < -1f ? 1 : rise < 4f ? 2 : 3);

		private static int LandFrame(int t) => R.Land + Part(LandLens, t, out _);

		/// <summary>The frame of its sheets now, on every side.</summary>
		public int Frame {
			get {
				if (NPC.IsABestiaryIconDummy) {
					return R.Idle + (int)(Main.GlobalTimeWrappedHourly * 7f) % R.IdleFrames;
				}
				int t = (int)Timer;
				switch (CurrentPhase) {
					case Phase.Intro:
						return t < IntroBreak ? R.Crouch + 2 : t < IntroBreak + Total(LandLens) ? LandFrame(t - IntroBreak) : t < IntroRoar ? R.Idle : RoarFrame(t - IntroRoar);
					case Phase.Sweep:
						return R.Sweep + Part(SweepLens, t, out _);
					case Phase.Bite:
						return BiteFrame();
					case Phase.Burp:
						return R.Burp + (t < 14 ? 0 : t < 28 ? 1 : t < BurpOpen ? 2 : t < BurpOpen + BurpGrow / 2 ? 3 : t < BurpOpen + BurpGrow + 6 ? 4 : 5);
					case Phase.Breath: {
						int fire = t - ChargeTicks, slow = ChargeTicks - SlowLead;
						if (fire < 0) {                              // six frames of plates lighting, then all the way back while time stands still
							return R.Charge + (t < slow ? t * (R.ChargeFrames - 2) / slow : t < slow + 6 ? R.ChargeFrames - 2 : R.ChargeFrames - 1);
						}
						if (fire < FireTicks) {
							return R.Breath + NearestAim(BreathAngle(fire)) * 2 + fire / 3 % 2;
						}
						return R.Spent + Math.Min(R.SpentFrames - 1, (fire - FireTicks) * R.SpentFrames / BreathEnd);
					}
					case Phase.Dive:
						return Step switch {
							0f => CrouchFrame(DiveCrouch),
							1f or 4f => AirFrame(NPC.velocity.Y),
							2f or 3f => R.Swim + t / 7 % R.SwimFrames,
							_ => LandFrame(StepTimer),
						};
					case Phase.Shout:
						return t < ShoutWarn + ShoutParts * ShoutPart ? RoarFrame(t) : R.Spent + Math.Min(R.SpentFrames - 1, 1 + (t - ShoutWarn - ShoutParts * ShoutPart) * (R.SpentFrames - 1) / ShoutRest);
					case Phase.Critical:
						return CriticalFrame(t);
					case Phase.Shift:
						return t < StaggerTicks ? R.Stagger + t * R.StaggerFrames / StaggerTicks : RoarFrame(t - StaggerTicks);
					case Phase.Leave:
						return R.Dying + 9 + Math.Min(7, t / 9);
					case Phase.Dying:
						return R.Dying + Part(DyingLens, t, out _);
					default:
						return Step > 0f ? R.Walk + ((int)Step - 1) % 2 * StepFrames + Part(Stride, StepTimer, out _) : R.Idle + t / 10 % R.IdleFrames;
				}
			}
		}

		private int CrouchFrame(int length) => R.Crouch + Math.Min(R.CrouchFrames - 1, StepTimer * R.CrouchFrames / Math.Max(1, length));

		private bool Falling => CurrentPhase == Phase.Dive && Step == 4f && NPC.velocity.Y > 4f;

		/// <summary>It is under the sludge: nothing can touch it, nor it anything.</summary>
		public bool Sunk => CurrentPhase == Phase.Dive && Step == 3f;

		/// <summary>From a point of its art (game px from the origin, facing left) to the world.</summary>
		private Vector2 Rig(float x, float y) => Feet + new Vector2(NPC.direction < 0 ? x : -x, y);

		private Vector2 Mouth => Rig(R.MouthX[Frame], R.MouthY[Frame]);

		/// <summary>The end of her jaws.</summary>
		private Vector2 Grip => Rig(R.GripX[Frame], R.GripY[Frame]);

		private void NextStep() {
			Step++;
			StepAt = Timer;
			NPC.netUpdate = true;
		}

		private void Turn() {
			Player t = TargetPlayer;
			if (t != null && Math.Abs(t.Center.X - Feet.X) > 24f) {
				NPC.direction = NPC.spriteDirection = t.Center.X > Feet.X ? 1 : -1;
			}
		}

		private void Begin(Phase phase) {
			if (!IsAuthority) {
				return;
			}
			Turn();
			Step = StepAt = 0f;
			if (phase is Phase.Sweep or Phase.Bite or Phase.Burp or Phase.Dive) {
				lastAttack = (byte)phase;
			}
			if (phase == Phase.Bite) {
				aim = AimAt(TargetPlayer);
				leapAt = TargetPlayer?.Center ?? Feet;
				thud = 0;
			}
			if (CurrentPhase is Phase.Breath or Phase.Shout or Phase.Critical || phase == Phase.Critical) {
				lit = litClock = 0;                                  // spent; and before her last charge everything goes out
			}
			held = Nobody;
			ChangeState((int)phase);
		}

		// --- the intro (nobody can be hurt; the pictures are Visuals') ---

		private void RunIntro() {
			NPC.velocity = Vector2.Zero;
			Settle();
			if (!IsAuthority) {
				return;
			}
			if (hidden && Timer >= IntroBreak) {
				hidden = false;
				Turn();
				NPC.netUpdate = true;
			}
			if (Timer >= IntroTicks) {
				Begin(Phase.Walk);
			}
		}

		// --- between attacks ---

		/// <summary>
		/// Foot by foot: <c>Step</c> counts the steps of this walk (0: she stands), <c>StepAt</c> is when the one she is on began. While it lasts nothing turns or stops
		/// her; every side moves her the way its frames go over the planted foot (<c>R.WalkStep</c>). At the end of it the server decides: another, a stop, a turn, an
		/// attack.
		/// </summary>
		private void RunWalk() {
			int[] lens = Stride;
			bool walking = Step > 0f && StepTimer < Total(lens);
			if (walking) {
				int k = Part(lens, StepTimer, out _);
				NPC.velocity.X = NPC.direction * R.WalkStep[k] / (float)lens[k];
			}
			else {
				NPC.velocity.X *= 0.5f;
			}
			Settle();
			if (!IsAuthority || walking) {
				return;
			}
			if (!EnsureTarget()) {
				Stand();
				if (++nobody >= NobodyTicks) {
					Begin(Phase.Leave);
				}
				return;
			}
			nobody = 0;
			if (!meltdown && NPC.life < NPC.lifeMax * MeltdownAt) {
				Begin(Phase.Shift);
				return;
			}
			if (lit >= R.Plates) {
				Unleash();
				return;
			}
			if (Timer >= Downtime) {
				Choose();
				return;
			}
			Player target = TargetPlayer;
			float dx = target != null ? target.Center.X - Feet.X : 0f;
			if (Math.Abs(dx) > 24f && Math.Sign(dx) != NPC.direction) {
				Stand();
				if (StepTimer >= TurnTicks) {                         // she comes to rest, then turns round
					NPC.direction = NPC.spriteDirection = Math.Sign(dx);
					StepAt = Timer;
					NPC.netUpdate = true;
				}
			}
			else if (Math.Abs(dx) >= StandOff && (Step > 0f || StepTimer >= TurnTicks || Timer <= 2f)) {
				NextStep();
			}
			else {
				Stand();
			}
		}

		/// <summary>Server: she stops where she is.</summary>
		private void Stand() {
			if (Step != 0f) {
				Step = 0f;
				StepAt = Timer;
				NPC.netUpdate = true;
			}
		}

		/// <summary>Her target is on the far side of the hall (user: "like she is on the left corner and the player in the right corner").</summary>
		private bool IsFar(Player t) {
			if (t == null || !FacilitySystem.InHall(NPC.Center, 4)) {
				return false;
			}
			float middle = FacilitySystem.Hall.Center.X * 16f;
			return Math.Abs(t.Center.X - Feet.X) >= DiveFar && t.Center.X > middle != Feet.X > middle;
		}

		/// <summary>Server: the next attack, one that fits where her target is, never the last one again. Into the basin only when they are far away, and then more
		/// often than not.</summary>
		private void Choose() {
			Player t = TargetPlayer;
			float dx = t != null ? Math.Abs(t.Center.X - Feet.X) : 0f, up = t != null ? Feet.Y - t.Bottom.Y : 0f;
			Span<int> weight = stackalloc int[4];
			weight[0] = dx < 13f * 16f && up < 9f * 16f ? 5 : dx < 34f * 16f ? 3 : 1;                       // the tail, and the fan off it
			weight[1] = up + 21f < BiteUp ? dx is > 4f * 16f and < 23f * 16f ? 5 : 0 : up < LeapTop && dx < 27f * 16f ? 7 : 0;      // the lunge, or the leap
			weight[2] = RadiationBubble.Count(NPC.whoAmI) < MaxBubbles ? 3 : 0;                             // the bubble
			weight[3] = IsFar(t) ? 14 : 0;                                                                  // the dive
			ReadOnlySpan<Phase> phases = stackalloc Phase[] { Phase.Sweep, Phase.Bite, Phase.Burp, Phase.Dive };
			int sum = 0;
			for (int k = 0; k < weight.Length; k++) {
				if ((byte)phases[k] == lastAttack) {
					weight[k] = 0;
				}
				sum += weight[k];
			}
			int roll = Main.rand.Next(Math.Max(1, sum));
			for (int k = 0; k < weight.Length; k++) {
				roll -= weight[k];
				if (roll < 0) {
					Start(phases[k]);
					return;
				}
			}
			Start(Phase.Sweep);
		}

		private void Start(Phase phase) {
			if (phase == Phase.Sweep) {
				upward = Main.rand.NextBool();                       // the fan along the floor, or over the heads of those who stand
			}
			Begin(phase);
		}

		// --- 1: the tail ---

		/// <summary>The tail's reach along the ground before it, while it is out.</summary>
		private bool TailBox(out Rectangle box) {
			box = Rectangle.Empty;
			if (CurrentPhase != Phase.Sweep) {
				return false;
			}
			int reach = TailReach[Part(SweepLens, (int)Timer, out _)];
			if (reach == 0) {
				return false;
			}
			box = new Rectangle((int)Feet.X + (NPC.direction < 0 ? -reach : -10), (int)Feet.Y - 44, reach + 10, 44);
			return true;
		}

		private void RunSweep() {
			NPC.velocity.X *= 0.8f;
			Settle();
			if (!IsAuthority) {
				return;
			}
			if (Timer == FanTick) {
				for (int k = 0; k < FanShots; k++) {
					FanLine(k, out Vector2 from, out Vector2 way);
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, way * (meltdown ? FanSpeedMeltdown : FanSpeed), ModContent.ProjectileType<PlateShard>(), ExpertStats.HostileProjectile(NPC, ShardDamage), 2f, out _);
				}
			}
			if (Timer >= Total(SweepLens)) {
				Begin(Phase.Walk);
			}
		}

		/// <summary>The tick her tail is all the way out in front, and what it threw comes off it.</summary>
		public const int FanTick = 41;                              // the first six of SweepLens (the server test adds them up)

		/// <summary>Where shard <paramref name="k"/> of her tail's fan starts and which way it flies: six of them, <see cref="FanStep"/> degrees from each other, off an arc
		/// before her as wide as her tail reaches, so that from about fourteen tiles off there is room for a player between any two (user: "with player sized gaps
		/// beetween then": the server test measures them), and more beyond.</summary>
		private void FanLine(int k, out Vector2 from, out Vector2 way) {
			float a = MathHelper.ToRadians((upward ? FanHigh : FanLow) + k * FanStep);
			way = new Vector2(NPC.direction * MathF.Cos(a), -MathF.Sin(a));
			from = Feet - new Vector2(0f, FanUp) + way * FanFrom;
		}

		private void Glob(Vector2 at, Vector2 velocity) {
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at, velocity, ModContent.ProjectileType<SludgeGlob>(), ExpertStats.HostileProjectile(NPC, GlobDamage), 2f, out _);
		}

		// --- 2: the bite (user: "a lunge bite grab attack (bites, quickly shakes then throw into a pool)") ---

		private int CoilLength => meltdown ? CoilMeltdown : CoilTicks;

		private int BiteFrame() {
			int t = StepTimer;
			if (aim == Leaping && Step is 0f or 1f or 2f or 5f) {
				return LeapFrame(t);
			}
			return (int)Step switch {
				0 => R.Coil + Math.Min(R.CoilFrames - 1, t * R.CoilFrames / Math.Max(1, CoilLength - 8)),
				1 => R.Lunge + aim * 2 + (t < 6 ? 0 : 1),
				2 => R.Snap + aim,
				3 => R.Shake + t / ShakeFrame % R.ShakeFrames,
				4 => R.Throw + (t < 7 ? 0 : t < ThrowAt ? 1 : t < ThrowAt + 8 ? 2 : 3),
				_ => t < 9 ? R.Snap + aim : R.Miss + Math.Min(R.MissFrames - 1, (t - 9) * R.MissFrames / (MissTicks - 9)),
			};
		}

		/// <summary>Of <see cref="aim"/>: they are over her reach, and she leaps.</summary>
		private const byte Leaping = 3;

		/// <summary>She is off the ground in a leap at somebody.</summary>
		private bool InLeap => CurrentPhase == Phase.Bite && aim == Leaping && thud == 0 && Step is 1f or 2f or 5f;

		/// <summary>The leap's pictures: down on her haunches; up, stretched out, reaching; shut on them or on the air; down with them; into the floor.</summary>
		private int LeapFrame(int t) {
			if (Step == 0f) {
				return R.Squat + Math.Min(R.SquatFrames - 1, t * R.SquatFrames / Math.Max(1, CoilLength - 8));
			}
			if (Step == 1f) {
				return R.Spring + (t < 4 ? 0 : t < RiseTicks - 7 ? 1 : 2);
			}
			if (thud == 0) {
				return t < 6 ? R.Nab : t < 13 ? R.Nab + 1 : R.Drop + t / 5 % R.DropFrames;
			}
			return thud <= ThudTicks ? R.Thud + (thud < 7 ? 0 : thud < 13 ? 1 : 2) : R.Miss + Math.Min(R.MissFrames - 1, 1 + (thud - ThudTicks) * 2 / LeapMiss);
		}

		/// <summary>How her jaws go for somebody: low along the floor, level, up at somebody over her, or after them in a leap.</summary>
		private byte AimAt(Player target) {
			float high = target != null ? Feet.Y - target.Center.Y : 0f;
			return (byte)(high < BiteLow ? 0 : high < BiteLevel ? 1 : high < BiteUp ? 2 : Leaping);
		}

		private static Vector2 Reach => new(R.GripX[R.Spring + 2], R.GripY[R.Spring + 2]);

		/// <summary>How high she has to go for her jaws to be where she wants them, and how long that takes her.</summary>
		private float RiseHeight => Math.Max(30f, Reach.Y - (leapAt.Y - LeapFloor));

		private float LeapFloor {
			get {
				Ground(out _, out _, out float floor);
				return floor;
			}
		}

		private int RiseTicks => (int)MathHelper.Clamp(11f + RiseHeight / 24f, RiseLeast, RiseMost);

		/// <summary>Server, as she makes up her mind: where they will be when she is up there, as far as the hall lets her go.</summary>
		private void PlanLeap(Player target) {
			Ground(out float left, out float right, out float floor);
			Vector2 to = target.Center;
			leapAt = to;
			to += target.velocity * (AimLock + RiseTicks) * 0.8f;
			float roof = floor - LeapTop;
			if (FacilitySystem.InHall(NPC.Center, 8)) {
				Rectangle hall = FacilitySystem.Hall;
				int column = (int)MathHelper.Clamp(to.X / 16f, hall.Left + 2, hall.Right - 3), row = hall.Bottom - 1;
				while (row > hall.Top && !(FacilitySystem.Cell(column, row) is '#' or 'L' or 'H')) {
					row--;
				}
				roof = Math.Max(roof, row * 16f + 16f + LeapHeadroom);
			}
			leapAt = new Vector2(to.X, MathHelper.Clamp(to.Y, roof, floor - BiteUp));
			float ahead = -Reach.X * NPC.direction, aside = Math.Min(LeapAside, RiseHeight * 0.6f);      // no further out over the sludge than she can come back from
			leapAt.X = MathHelper.Clamp(to.X - ahead, left - aside, right + aside) + ahead;
			int n = RiseTicks;
			leapPull = 2f * RiseHeight / (n * (n + 1f));
		}

		/// <summary>Server: up.</summary>
		private void Spring() {
			int n = RiseTicks;
			NPC.velocity = new Vector2((leapAt.X + Reach.X * NPC.direction - Feet.X) / n, -leapPull * n);
		}

		/// <summary>Every side, in the air and where she comes down: she rises as she was thrown, hangs a moment, and falls onto dry floor.</summary>
		private void FlyLeap() {
			bool rising = Step == 1f;
			if (!rising) {
				Ground(out float left, out float right, out _);
				float to = MathHelper.Clamp(Feet.X, left, right), way = thud > 0 ? 0f : NPC.velocity.X * 0.94f;
				NPC.velocity.X = to != Feet.X ? MathHelper.Lerp(way, (to - Feet.X) * 0.12f, 0.4f) : way;
			}
			Settle(anywhere: true, gravity: rising ? leapPull : LeapFall);
			thud = rising || Feet.Y < LeapFloor - 1f ? 0 : thud + 1;
		}

		/// <summary>
		/// Drawn back, thrown at them mouth first; whoever is in her jaws' way is caught (the server says who: <see cref="held"/>), shaken, and thrown into the basin
		/// nearest to her. Their own client puts them where her jaws are (<see cref="SalamancerVictim"/>), and there takes the hit (<see cref="GrabAttack"/>).
		/// Nobody in them: she stumbles, and can be punished for it.
		/// <para>Somebody too high for that (<see cref="BiteUp"/>), on a catwalk or in the air, she leaps at (0.79.0): to where they will be when she is up there (<see
		/// cref="PlanLeap"/>), and comes down with them in her jaws, or without.</para>
		/// </summary>
		private void RunBite() {
			int t = StepTimer;
			if (aim == Leaping && Step is 1f or 2f or 5f) {
				FlyLeap();
			}
			else {
				NPC.velocity.X = Step == 1f ? NPC.direction * LungeSpeed * MathF.Pow(LungeDrag, Math.Max(0, t)) : NPC.velocity.X * (Step == 5f ? 0.86f : 0.7f);
				Settle();
			}
			if (Step == 0f && t < CoilLength - AimLock) {
				Turn();
			}
			if (!IsAuthority) {
				return;
			}
			if (held != Nobody && (!Main.player[held].active || Main.player[held].dead)) {
				held = Nobody;
				NPC.netUpdate = true;
			}
			switch (Step) {
				case 0f:
					if (t <= CoilLength - AimLock) {
						Player target = TargetPlayer;
						byte now = AimAt(target);
						bool last = t == CoilLength - AimLock;
						if (last || now != aim && (now == Leaping || aim == Leaping)) {      // she sits down for a leap as soon as they are up there, and settles on where to at the last
							aim = now;
							if (last && aim == Leaping) {
								PlanLeap(target);
							}
							NPC.netUpdate = true;
						}
					}
					if (t >= CoilLength) {
						NextStep();
						if (aim == Leaping) {
							Spring();
						}
					}
					break;
				case 1f:
					if (t >= LungeOpen && Catch()) {
						NextStep();
						if (aim == Leaping) {
							NPC.velocity = new Vector2(NPC.velocity.X * 0.4f, Math.Max(NPC.velocity.Y, -3.5f));      // she has them: for an instant she hangs there
						}
					}
					else if (t >= (aim == Leaping ? RiseTicks + 4 : LungeTicks)) {
						Step = 4f;                                       // past the shaking and the throw
						NextStep();
					}
					break;
				case 2f:
					if (aim == Leaping ? thud >= ThudTicks || t > 150 : t >= ClampTicks) {
						NextStep();
					}
					break;
				case 3f:
					if (t >= ShakeTicks) {
						Rectangle hall = FacilitySystem.Hall;
						basin = (byte)(FacilitySystem.InHall(NPC.Center, 8) && Feet.X > hall.Center.X * 16f ? 1 : 0);
						if (FacilitySystem.InHall(NPC.Center, 8)) {
							NPC.direction = NPC.spriteDirection = basin == 0 ? -1 : 1;
						}
						NextStep();
					}
					break;
				case 4f:
					if (t == ThrowAt && held != Nobody) {
						flung = held;
						flungFrom = Grip;
						flungClock = 0;
						held = Nobody;
						NPC.netUpdate = true;
					}
					if (t >= ThrowTicks) {
						Begin(Phase.Walk);
					}
					break;
				default:
					if (aim == Leaping ? thud >= ThudTicks + LeapMiss || t > 240 : t >= MissTicks) {
						Begin(Phase.Walk);
					}
					break;
			}
		}

		/// <summary>Server: the first player in the way of her jaws.</summary>
		private bool Catch() {
			Vector2 jaws = Grip;
			Rectangle box = new((int)(jaws.X - BiteBox * 0.5f), (int)(jaws.Y - BiteBox * 0.5f), BiteBox, BiteBox);
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.creativeGodMode && CanTarget(player) && box.Intersects(player.Hitbox)) {
					held = (byte)player.whoAmI;
					return true;
				}
			}
			return false;
		}

		/// <summary>Every side: whoever she has thrown flies on by the clock, whatever she does meanwhile.</summary>
		private void CarryFlung() {
			if (flung == Nobody) {
				return;
			}
			if (++flungClock > FlyTicks) {
				if (IsAuthority || flungClock > FlyTicks + 30) {
					flung = Nobody;
					NPC.netUpdate |= IsAuthority;
				}
			}
		}

		/// <summary>Every side, at the end of her tick: vanilla moves the players before the enemies, so whoever she has is put where her jaws are now, not where they
		/// were a tick ago (she shakes them a long way in a tick).</summary>
		private void CarryVictims() {
			if (held != Nobody && Main.player[held].active) {
				Main.player[held].GetModPlayer<SalamancerVictim>().Carry();
			}
			if (flung != Nobody && flung != held && Main.player[flung].active) {
				Main.player[flung].GetModPlayer<SalamancerVictim>().Carry();
			}
		}

		/// <summary>
		/// Every side: where the player she has (or has thrown) is this tick, and which way their head points; false when she has nothing to do with them. <paramref
		/// name="fly"/>: 0 in her jaws, else how far along the throw (0 to 1; at 1 they are let go over the sludge).
		/// </summary>
		public bool TryGetHold(int player, out Vector2 at, out Vector2 head, out float fly) {
			at = head = Vector2.Zero;
			fly = 0f;
			if (player == held && Grabbing) {
				float a = MathHelper.ToRadians(R.MouthAngle[Frame]);
				head = new Vector2(NPC.direction * MathF.Cos(a), -MathF.Sin(a));
				at = Grip + head * 7f;                               // her teeth are in their waist
				return MathSafety.IsFinite(at);
			}
			if (player == flung && flung != Nobody && flungClock <= FlyTicks) {
				float t = flungClock;
				fly = Math.Max(0.001f, t / FlyTicks);
				Vector2 v = FlungSpeed(0f);
				at = flungFrom + new Vector2(v.X * t, v.Y * t + 0.5f * FlyFall * t * t);
				float turn = t * 0.34f * Math.Sign(v.X == 0f ? 1f : v.X);
				head = (-Vector2.UnitY).RotatedBy(turn);
				return MathSafety.IsFinite(at);
			}
			return false;
		}

		/// <summary>How fast whoever she threw goes, <paramref name="t"/> ticks after: an arc from her jaws to the middle of the basin.</summary>
		public Vector2 FlungSpeed(float t) {
			Vector2 to = FacilitySystem.InHall(NPC.Center, 8) ? Basin(basin) - new Vector2(0f, 14f) : flungFrom + new Vector2(NPC.direction * 420f, 60f);
			return new Vector2((to.X - flungFrom.X) / FlyTicks, (to.Y - flungFrom.Y) / FlyTicks - 0.5f * FlyFall * FlyTicks + FlyFall * t);
		}

		/// <summary>The held player's own client asks once a grab: her teeth close on them.</summary>
		internal bool Bites(int player) => player == held && CurrentPhase == Phase.Bite && (Step == 2f && StepTimer >= StrikeAt || Step == 3f);

		// --- 3: the bubble ---

		public bool Burping => CurrentPhase == Phase.Burp;

		private void RunBurp() {
			int t = (int)Timer;
			NPC.velocity.X *= 0.8f;
			Settle();
			if (t < 20) {
				Turn();
			}
			if (!IsAuthority) {
				return;
			}
			if (t == BurpOpen) {
				Vector2 at = Mouth;
				SafeSpawn.TryNewNPC(NPC.GetSource_FromAI(), (int)at.X, (int)at.Y, ModContent.NPCType<RadiationBubble>(), out _, NPC.whoAmI + 1, ai0: NPC.whoAmI, target: NPC.target);
			}
			if (t >= BurpTicks) {
				Begin(Phase.Walk);
			}
		}

		/// <summary>Where the bubble at her lips is, <paramref name="wide"/> px across: it touches them.</summary>
		internal Vector2 Lips(float wide) {
			float a = MathHelper.ToRadians(R.MouthAngle[Frame]);
			return Grip + new Vector2(NPC.direction * MathF.Cos(a), -MathF.Sin(a)) * (wide * 0.5f + 4f);
		}

		// --- 4: its breath ---

		private int FireTicks => meltdown ? BreathBack : BreathTicks;

		/// <summary>How many ticks it has been breathing (-1: not now).</summary>
		public int Firing {
			get {
				int fire = CurrentPhase == Phase.Breath ? (int)Timer - ChargeTicks : -1;
				return fire < FireTicks ? fire : -1;
			}
		}

		/// <summary>The breath's angle <paramref name="fire"/> ticks in, degrees up from level: one sweep, or there and back in the meltdown.</summary>
		private float BreathAngle(int fire) {
			float p = MathHelper.Clamp(fire / (float)FireTicks, 0f, 1f);
			if (meltdown) {
				p = 1f - Math.Abs(1f - 2f * p);
			}
			p = p * p * (3f - 2f * p);
			return upward ? MathHelper.Lerp(BreathLow, BreathHigh, p) : MathHelper.Lerp(BreathHigh, BreathLow, p);
		}

		private static int NearestAim(float angle) {
			int best = 0;
			for (int k = 1; k < R.Aims.Length; k++) {
				if (Math.Abs(R.Aims[k] - angle) < Math.Abs(R.Aims[best] - angle)) {
					best = k;
				}
			}
			return best;
		}

		/// <summary>Where its breath comes from and which way it goes, <paramref name="fire"/> ticks in (before that, where it will begin).</summary>
		public void BreathLine(int fire, out Vector2 from, out Vector2 way) {
			float angle = BreathAngle(Math.Max(0, fire));
			int k = 0;
			while (k < R.Aims.Length - 2 && angle > R.Aims[k + 1]) {
				k++;
			}
			float t = MathHelper.Clamp((angle - R.Aims[k]) / (R.Aims[k + 1] - R.Aims[k]), 0f, 1f);
			int a = R.Breath + k * 2, b = a + 2;
			from = Rig(MathHelper.Lerp(R.MouthX[a], R.MouthX[b], t), MathHelper.Lerp(R.MouthY[a], R.MouthY[b], t));
			float rad = MathHelper.ToRadians(angle);
			way = new Vector2(NPC.direction * MathF.Cos(rad), -MathF.Sin(rad));
		}

		private void RunBreath() {
			int t = (int)Timer, fire = t - ChargeTicks;
			NPC.velocity.X = fire is >= 0 && fire < FireTicks ? -NPC.direction * Math.Max(0.4f, 4.2f - fire * 0.42f) : NPC.velocity.X * 0.8f;      // thrown back, then pushed
			Settle();
			if (t < ChargeTicks - SlowLead) {
				heldBreath = false;
			}
			else if (fire < 0 && !heldBreath) {
				heldBreath = true;
				HoldBreath();
			}
			if (t is > 0 and < ChargeTicks / 2) {
				Turn();                                           // it has settled which way by half its breath
			}
			if (!IsAuthority) {
				return;
			}
			if (fire == 0) {
				BreathLine(0, out Vector2 from, out Vector2 way);
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, way, ModContent.ProjectileType<AtomicBreath>(), ExpertStats.HostileProjectile(NPC, BreathDamage), 4f, out _,
					ai0: NPC.whoAmI, critical: true);
			}
			else if (fire > 0 && fire < FireTicks && fire % 7 == 0) {
				BreathLine(fire, out Vector2 from, out Vector2 way);
				Vector2 end = from + way * AtomicBreath.Reach(from, way);
				Ground(out _, out _, out float floor);
				if (way.Y > -0.1f && Math.Abs(end.Y - floor) < 40f) {
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), new Vector2(end.X, floor - Fallout.High / 2f), Vector2.Zero, ModContent.ProjectileType<Fallout>(),
						ExpertStats.HostileProjectile(NPC, FalloutDamage), 1f, out _);
				}
			}
			if (fire >= FireTicks + BreathEnd) {
				Begin(Phase.Walk);
			}
		}

		/// <summary>
		/// Every side, once a breath: time all but stops for everyone in the hall as she draws the last of it (user: "add a brief slow motion before firing the mega
		/// laser"). Each side starts its own when its own Salamancer gets there, as every slow motion of ours; it takes in the whole hall, so nobody is
		/// quicker than anybody.
		/// </summary>
		private void HoldBreath() {
			Vector2 at = NPC.Center, half = new(70f * 16f, 45f * 16f);
			if (FacilitySystem.InHall(NPC.Center, 8)) {
				Rectangle hall = FacilitySystem.Hall;
				at = new Vector2(hall.X + hall.Width * 0.5f, hall.Y + hall.Height * 0.5f) * 16f;
				half = new Vector2(hall.Width * 0.5f + 12f, hall.Height * 0.5f + 20f) * 16f;
			}
			SlowMotion.ForceZone(at, half, SlowTicks);
		}

		private void Jump(float toX, int ticks, float rise = 0f) {
			NPC.velocity.X = (toX - Feet.X) / ticks;
			NPC.velocity.Y = -Gravity * ticks * 0.5f - rise / ticks;
		}

		// --- 5: from one basin to the other (user: "keep the dive into pool teleport slam but remove the default slam") ---

		/// <summary>Server: it has come down: a wave along the floor to each side, and the ceiling gives way over the players.</summary>
		private void Slam() {
			NPC.velocity = Vector2.Zero;
			Ground(out _, out _, out float floor);
			for (int side = -1; side <= 1; side += 2) {
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), new Vector2(Feet.X + side * 70f, floor - StompWave.High / 2f), new Vector2(side * (meltdown ? 9.5f : 8f), 0f),
					ModContent.ProjectileType<StompWave>(), ExpertStats.HostileProjectile(NPC, WaveDamage), 5f, out _);
			}
			if (!FacilitySystem.InHall(NPC.Center, 8)) {
				return;
			}
			int chunks = meltdown ? ChunksMeltdown : Chunks, k = 0;
			Rectangle hall = FacilitySystem.Hall;
			while (k < chunks) {                                    // over each player in turn, then anywhere
				int before = k;
				foreach (Player player in Main.ActivePlayers) {
					if (k >= chunks) {
						break;
					}
					if (CanTarget(player)) {
						Drop(player.Center.X + Main.rand.NextFloat(-150f, 150f), k++, hall);
					}
				}
				if (k == before || k > 4) {
					Drop((hall.Left + 4 + Main.rand.Next(hall.Width - 8)) * 16f, k++, hall);
				}
			}
		}

		private void Drop(float x, int k, Rectangle hall) {
			int column = (int)MathHelper.Clamp(x / 16f, hall.Left + 2, hall.Right - 3), row = hall.Top;
			while (row < hall.Bottom && FacilitySystem.Cell(column, row) is '#' or 'L' or 'H') {
				row++;
			}
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), new Vector2(column * 16f + 8f, row * 16f + 14f), Vector2.Zero, ModContent.ProjectileType<CeilingChunk>(),
				ExpertStats.HostileProjectile(NPC, ChunkDamage), 3f, out _, ai0: CeilingChunk.WarnTicks + k * 9, ai1: Main.rand.Next(3));
		}

		private int diveTicks = DiveFlight;                       // server: how long this jump into the near basin takes

		private void RunDive() {
			int side = (int)leapX & 1;                               // Step 0 sets it: the basin it goes into, the nearer one
			switch (Step) {
				case 0f:
					NPC.velocity.X *= 0.7f;
					Settle();
					if (!IsAuthority) {
						return;
					}
					if (StepTimer == 1) {
						Rectangle hall = FacilitySystem.Hall;
						side = Feet.X < hall.Center.X * 16f ? 0 : 1;
						leapX = side;
						NPC.direction = NPC.spriteDirection = side == 0 ? -1 : 1;
						NPC.netUpdate = true;
					}
					if (StepTimer >= DiveCrouch) {
						NextStep();
						diveTicks = (int)MathHelper.Clamp(Math.Abs(Basin(side).X - Feet.X) / 11f, DiveFlight, DiveFlightLong);
						Jump(Basin(side).X, diveTicks);
					}
					return;
				case 1f:
					Settle(anywhere: true);
					if (IsAuthority && StepTimer >= diveTicks) {
						NPC.velocity = Vector2.Zero;
						NPC.Bottom = Basin(side);
						NextStep();
					}
					return;
				case 2f:                                             // its plates go through the sludge, and under
					NPC.velocity = new Vector2(NPC.direction * 0.4f, 0f);
					if (IsAuthority && StepTimer >= SwimTicks) {
						NextStep();
					}
					return;
				case 3f:
					NPC.velocity = Vector2.Zero;
					if (!IsAuthority) {
						return;
					}
					if (StepTimer == SunkTicks) {
						side = 1 - side;                             // out of the other one; the hall sees where before it comes
						leapX = side;
						NPC.Bottom = Basin(side);
						NPC.direction = NPC.spriteDirection = side == 0 ? 1 : -1;
						NPC.netUpdate = true;
					}
					if (StepTimer >= SunkTicks + BubbleTicks) {
						Player t = TargetPlayer;
						Ground(out float left, out float right, out float floor);
						float to = MathHelper.Clamp(t != null ? t.Center.X + t.velocity.X * 14f : Feet.X + NPC.direction * 400f, left, right);
						leapX = to;
						NextStep();
						Jump(to, BurstFlight);
						for (int k = 0; k < BurstGlobs; k++) {
							Glob(new Vector2(Feet.X, floor - 20f), new Vector2(NPC.direction * (k * 1.25f - 1.5f) + Main.rand.NextFloat(-0.4f, 0.4f), -12.5f + Main.rand.NextFloat(-1.4f, 1.4f)));
						}
					}
					return;
				case 4f: {
					bool landed = Settle(anywhere: StepTimer < BurstFlight / 2);
					if (IsAuthority && StepTimer > 8 && (landed || StepTimer > 120)) {
						Slam();
						NextStep();
					}
					return;
				}
				default:
					NPC.velocity.X *= 0.6f;
					Settle();
					if (IsAuthority && StepTimer >= Total(LandLens) + 6) {
						Begin(Phase.Walk);
					}
					return;
			}
		}

		/// <summary>The basin it is about to burst out of, and how near that is (0-1); false when it isn't.</summary>
		private bool Bubbling(out Vector2 at, out float near) {
			at = Vector2.Zero;
			near = 0f;
			if (!Sunk || StepTimer < SunkTicks) {
				return false;
			}
			at = Basin((int)leapX & 1);
			near = MathHelper.Clamp((StepTimer - SunkTicks) / (float)BubbleTicks, 0f, 1f);
			return true;
		}

		// --- the meltdown, leaving ---

		private void RunShift() {
			NPC.velocity.X *= 0.8f;
			Settle();
			if (IsAuthority) {
				if (Timer >= StaggerTicks + RoarOut && !meltdown) {
					meltdown = true;
					NPC.netUpdate = true;
				}
				if (Timer >= ShiftTicks) {
					Begin(Phase.Walk);
				}
			}
		}

		/// <summary>Nobody left to fight: it runs away to sludge, and is grown again.</summary>
		private void RunLeave() {
			NPC.velocity = Vector2.Zero;
			Settle();
			if (IsAuthority && Timer >= LeaveTicks) {
				NPC.active = false;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
				}
			}
		}
	}
}
