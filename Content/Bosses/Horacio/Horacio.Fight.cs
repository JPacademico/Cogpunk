using System;
using Cogpunk.Content.Bosses.Horacio.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Horacio.HoracioRigData;

namespace Cogpunk.Content.Bosses.Horacio
{
	/// <summary>
	/// Horacio's fight (0.58.0 remake). Every side runs the same code from the synced state (the phase, its timer, the sub-step
	/// and its timer, the target, his facing, the held player); only the server decides (the next attack, the leap's arc, a grab,
	/// spawning shots and ghost cogs) and sends it (<c>netUpdate</c>). The attacks' timelines are shared with the drawing, so a
	/// fist hurts exactly while the art strikes and a shot leaves the hand that throws it.
	/// </summary>
	public partial class Horacio
	{
		private enum Attack : byte
		{
			Leap,
			Hadouken,
			DashPunch,
			Burst,
			Flurry,
		}

		// --- shared timelines (frame lengths in ticks; the drawing reads the same arrays) ---

		private static readonly int[] SummonLens = { 10, 10, 14, 18, 8, 12 };   // lift, rise, high, hold, sweep, settle
		private const int SummonCogTick = 34;                                       // the cog takes shape over the raised hand
		private static readonly int[] OrbLens = { 10, 30, 4, 6, 18, 14 };        // draw, charge, push, thrust, hold, recover
		private const int OrbThrowTick = 44;
		private const int OrbChargeStart = 10;
		private static readonly int[] BurstLens = { 14, 16, 6, 18, 12, 12 };     // rear, deep, thrust, hold, back, back2
		private const int BurstFireTick = 30;
		// 0.61.0 (user: "his slam animation ... has to feel more impactfull instead of feeling like he is casualy puting the player
		// down"): the held player is swung back behind his hood (the wind-up), brought down in two quick smeared frames, and the
		// impact frame holds for a hit-stop before a rebound; the landings (the leap's, the dash slam's) share impact to recover.
		private static readonly int[] GrabSlamLens = { 12, 10, 3, 2, 10, 4, 12, 10, 12 };   // overhead, wind-up, swing, swing low, impact, rebound, hold, rise, recover
		private const int GrabImpactTick = 27;                                                // the four frames before the impact: 12 + 10 + 3 + 2
		private const int GrabSwingTick = 22;                                                 // the swing starts: 12 + 10
		private static readonly int[] LandLens = { 8, 4, 12, 10, 12 };                       // impact, rebound, hold, rise, recover

		private static int Total(int[] lens) {
			int sum = 0;
			for (int i = 0; i < lens.Length; i++) {
				sum += lens[i];
			}
			return sum;
		}

		private static int FlurryTicks => FlurryGuardTicks + FlurryPunches * FlurryEvery + FlurryEndTicks;

		/// <summary>The flurry at tick <paramref name="t"/>: the punch (-1 the guard, <see cref="FlurryPunches"/> the end) and the
		/// tick into it.</summary>
		private static void FlurryAt(int t, out int punch, out int local) {
			local = t - FlurryGuardTicks;
			if (local < 0) {
				punch = -1;
				return;
			}
			punch = Math.Min(FlurryPunches, local / FlurryEvery);
			local -= punch * FlurryEvery;
		}

		private enum DashStage { Coil, Lunge, Pause, SlamWindup, SlamFall, SlamImpact }

		private DashStage DashPart(out int local) {
			int t = (int)SubTimer;
			if (Step >= Dashes + 1) {
				local = t;
				return DashStage.SlamImpact;
			}
			if (Step == Dashes) {
				local = t;
				return t <= DashSlamWindup ? DashStage.SlamWindup : DashStage.SlamFall;
			}
			if (t < DashCoil) {
				local = t;
				return DashStage.Coil;
			}
			if (t < DashCoil + DashRun) {
				local = t - DashCoil;
				return DashStage.Lunge;
			}
			local = t - DashCoil - DashRun;
			return DashStage.Pause;
		}

		private bool DashFar => (int)Step % 2 == 0;                                // far fist, then near, then far

		/// <summary>The box that hurts beyond his body this tick (a dash's lunging fist, a flurry punch) and its Expert damage,
		/// from the rig's points of the frame being drawn.</summary>
		private bool TryStrikeBox(out Rectangle box, out int damage) {
			box = Rectangle.Empty;
			damage = 0;
			switch (CurrentPhase) {
				case Phase.DashPunch: {
					if (DashPart(out _) != DashStage.Lunge) {
						return false;
					}
					bool far = DashFar;
					int frame = R.DashPunch + (far ? R.DashLungeFar : R.DashLungeNear);
					box = far ? BoxAt(R.FarFistX, R.FarFistY, frame, DashFistW, DashFistH) : BoxAt(R.NearFistX, R.NearFistY, frame, DashFistW, DashFistH);
					damage = DashPunchDamage;
					return true;
				}
				case Phase.Flurry: {
					FlurryAt((int)Timer, out int punch, out int local);
					if (punch < 0 || punch >= FlurryPunches || local >= FlurryOut) {
						return false;
					}
					bool far = punch % 2 == 0;
					int frame = R.Flurry + (far ? R.FlurryFar : R.FlurryNear);
					box = far ? BoxAt(R.FarFistX, R.FarFistY, frame, FlurryFistW, FlurryFistH) : BoxAt(R.NearFistX, R.NearFistY, frame, FlurryFistW, FlurryFistH);
					damage = FlurryFistDamage;
					return true;
				}
			}
			return false;
		}

		/// <summary>A box of <paramref name="w"/> x <paramref name="h"/> game px round a rig point of <paramref name="frame"/>, mirrored
		/// for his facing.</summary>
		private Rectangle BoxAt(short[] xs, short[] ys, int frame, int w, int h) {
			frame = Math.Clamp(frame, 0, R.Frames - 1);
			Vector2 p = RigPoint(xs[frame], ys[frame]);
			return new Rectangle((int)(p.X - w * 0.5f), (int)(p.Y - h * 0.5f), w, h);
		}

		/// <summary>A rig point (game px from the origin, facing left) in the world, for his facing.</summary>
		private Vector2 RigPoint(int x, int y) => NPC.Bottom + new Vector2(x * -NPC.direction, y);

		/// <summary>The middle of both fists in <paramref name="frame"/> (the hands that hold, throw or cup), in the world.</summary>
		private Vector2 HandsAt(int frame) {
			frame = Math.Clamp(frame, 0, R.Frames - 1);
			return (RigPoint(R.FarFistX[frame], R.FarFistY[frame]) + RigPoint(R.NearFistX[frame], R.NearFistY[frame])) * 0.5f;
		}

		// --- the intro: it ends in the first ghost cog's summoning (user: "first he must allways start by summoning a ghost cog") ---

		/// <summary>Every side, from the synced timer: hidden while the portal opens; the run out of it at the reader (his facing,
		/// set at the spawn), quickly up to his run speed, up steps and over a wall as in the chase; the skid's speed falling to
		/// nothing; then he stands for the roar. The server starts the first summon at the end.</summary>
		private void RunIntro() {
			NPC.noGravity = false;
			int t = (int)Timer;
			if (portalAt == Vector2.Zero) {
				portalAt = NPC.Bottom;                                       // a side that joined after the spawn: where he stands
			}
			if (t < PortalOpen) {
				NPC.velocity.X = 0f;
			}
			else if (t < IntroSkidStart) {
				float speed = RunSpeed * MathHelper.Lerp(EmergeSpeed, 1f, MathHelper.Clamp((t - PortalOpen) / 8f, 0f, 1f));
				NPC.velocity.X = NPC.direction * speed;
				Climb(true);
			}
			else if (t < IntroSkidStart + IntroSkidTicks) {
				float u = (t - IntroSkidStart + 1) / (float)IntroSkidTicks;
				NPC.velocity.X = NPC.direction * RunSpeed * (1f - u) * (1f - u * 0.5f);
			}
			else {
				NPC.velocity.X = 0f;
			}
			if (IsAuthority && t >= IntroTicks) {
				StartSummon();
			}
		}

		// --- between attacks: the run at his target ---

		private void RunIdle() {
			NPC.noGravity = false;
			if (IsAuthority) {
				if (Main.dayTime) {
					StartLeave();
					return;
				}
				if (!EnsureTarget()) {
					if (++noTarget >= NoTargetTicks) {
						StartLeave();
					}
					Brake(0.8f);
					return;
				}
				noTarget = 0;
				CountCogs();
				if (Grounded && cogsSummoned < CogsDue()) {
					StartSummon();                                           // another 20% of his life gone (or a cog lost)
					return;
				}
			}
			Player target = TargetPlayer;
			if (target == null) {
				Brake(0.8f);
				return;
			}
			if (IsAuthority) {
				Face(target.Center.X);
			}
			float dx = target.Center.X - NPC.Center.X;
			float want = Math.Abs(dx) > ChaseDeadZone ? NPC.direction * RunSpeed : 0f;
			NPC.velocity.X += Math.Clamp(want - NPC.velocity.X, -RunAccel, RunAccel);
			Climb(want != 0f);
			if (!IsAuthority) {
				return;
			}
			if (want != 0f && Math.Abs(NPC.velocity.X) < 0.4f && Grounded) {
				if (++stuck >= StuckTicks) {
					forceLeap = true;
				}
			}
			else {
				stuck = 0;
			}
			if (--downtime <= 0 && Grounded) {
				PickAttack(target);
			}
		}

		private bool Grounded => NPC.velocity.Y == 0f;

		private const float FaceDeadZone = 8f;

		/// <summary>Every side: up one-tile steps as vanilla's walkers do, and a hop at a wall (server-timed).</summary>
		private void Climb(bool moving) {
			if (!moving) {
				return;
			}
			Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
			if (IsAuthority) {
				if (hopCooldown > 0) {
					hopCooldown--;
				}
				if (NPC.collideX && Grounded && hopCooldown <= 0) {
					NPC.velocity.Y = -HopSpeed;
					hopCooldown = HopCooldown;
					NPC.netUpdate = true;
				}
			}
		}

		private void Brake(float k) {
			NPC.velocity.X *= k;
			if (Math.Abs(NPC.velocity.X) < 0.05f) {
				NPC.velocity.X = 0f;
			}
		}

		/// <summary>Server: turn to <paramref name="x"/> (a dead zone of <see cref="FaceDeadZone"/> px: a player on his head doesn't
		/// flip him, and a sync, every tick).</summary>
		private void Face(float x) {
			if (Math.Abs(x - NPC.Center.X) < FaceDeadZone) {
				return;
			}
			int dir = x > NPC.Center.X ? 1 : -1;
			if (dir != NPC.direction) {
				NPC.direction = NPC.spriteDirection = dir;
				NPC.netUpdate = true;
			}
			NPC.spriteDirection = NPC.direction;
		}

		/// <summary>Server: the next attack, weighted by where the target is, never the last one (the boss rules: retarget each
		/// attack, never the same attack twice in a row). An airborne or high target draws the grabbing leap.</summary>
		private void PickAttack(Player target) {
			float dx = Math.Abs(target.Center.X - NPC.Center.X) / 16f;
			float above = (NPC.Bottom.Y - target.Bottom.Y) / 16f;
			bool airborne = target.velocity.Y != 0f || above > 3f;
			Span<float> w = stackalloc float[5];
			w[(int)Attack.Leap] = 1.1f + (airborne && dx < 34f ? 2.6f : 0f) + (dx > 30f ? 1.2f : 0f);
			w[(int)Attack.Hadouken] = dx > 6f ? 1.6f : 0.6f;
			w[(int)Attack.DashPunch] = dx <= 40f && (dx >= 5f || airborne) ? 1.7f : 0.2f;
			w[(int)Attack.Burst] = dx <= 18f ? 1.6f : 0.4f;
			w[(int)Attack.Flurry] = dx <= 26f ? 1.4f : 0.5f;
			if (forceLeap || above > 18f || dx > 50f) {
				w.Clear();
				w[(int)Attack.Leap] = 1f;
			}
			if (lastAttack < w.Length && (!forceLeap || lastAttack != (byte)Attack.Leap)) {
				float keep = w[lastAttack];
				w[lastAttack] = 0f;
				float sum0 = 0f;
				for (int i = 0; i < w.Length; i++) {
					sum0 += w[i];
				}
				if (sum0 <= 0f) {
					w[lastAttack] = keep;                          // nothing else fits: better the same than nothing
					if (keep <= 0f) {
						w[(int)Attack.Hadouken] = 1f;
					}
				}
			}
			float sum = 0f;
			for (int i = 0; i < w.Length; i++) {
				sum += w[i];
			}
			float roll = Main.rand.NextFloat(sum);
			int pick = (int)Attack.Hadouken;
			for (int i = 0; i < w.Length; i++) {
				if (w[i] <= 0f) {
					continue;
				}
				pick = i;
				if (roll < w[i]) {
					break;
				}
				roll -= w[i];
			}
			forceLeap = false;
			stuck = 0;
			lastAttack = (byte)pick;
			Face(target.Center.X);
			Step = 0f;
			SubTimer = 0f;
			switch ((Attack)pick) {
				case Attack.Leap:
					leapLanding = PredictLanding(target);
					ChangeState((int)Phase.Leap);
					break;
				case Attack.DashPunch:
					AimDash(target);
					ChangeState((int)Phase.DashPunch);
					break;
				case Attack.Burst:
					ChangeState((int)Phase.Burst);
					break;
				case Attack.Flurry:
					ChangeState((int)Phase.Flurry);
					break;
				default:
					ChangeState((int)Phase.Hadouken);
					break;
			}
		}

		/// <summary>Server: back to the run with <paramref name="pause"/> ticks before the next attack.</summary>
		private void EndAttack(int pause) {
			if (!IsAuthority) {
				return;
			}
			downtime = pause;
			NPC.noGravity = false;
			Step = 0f;
			SubTimer = 0f;
			ChangeState((int)Phase.Idle);
		}

		// --- 1: the ghost cogs ---

		/// <summary>How many ghost cogs he should have: one, and another for each 20% of his life lost (user: "every time the boss
		/// loses 20% health another ghost cog appears"), five at most.</summary>
		private int CogsDue() {
			float lost = 1f - NPC.life / (float)Math.Max(1, NPC.lifeMax);
			return Math.Clamp(1 + (int)(lost / CogLifeStep + 0.0001f), 1, MaxGhostCogs);
		}

		/// <summary>Server, every <see cref="CogCountEvery"/> ticks of the run: a cog that is gone (cut by a weapon skill, or the
		/// projectile array full when it was due) is summoned again.</summary>
		private void CountCogs() {
			if (++cogCount < CogCountEvery) {
				return;
			}
			cogCount = 0;
			int living = LivingCogs(out _);
			if (living < cogsSummoned) {
				cogsSummoned = (byte)living;
				NPC.netUpdate = true;
			}
		}

		/// <summary>His ghost cogs alive, and the slots they hold (bit k: slot k taken). A bounded scan of the projectile array.</summary>
		private int LivingCogs(out int slots) {
			slots = 0;
			int living = 0;
			int type = ModContent.ProjectileType<HoracioGhostCog>();
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == type && (int)p.ai[0] == NPC.whoAmI && p.ModProjectile is HoracioGhostCog cog && !cog.Fading) {
					living++;
					slots |= 1 << Math.Clamp(cog.Slot, 0, MaxGhostCogs - 1);
				}
			}
			return living;
		}

		private void StartSummon() {
			if (!IsAuthority) {
				return;
			}
			Player target = TargetPlayer;
			if (target != null) {
				Face(target.Center.X);
			}
			NPC.velocity.X = 0f;
			Step = 0f;
			SubTimer = 0f;
			ChangeState((int)Phase.Summon);
		}

		private void RunSummon() {
			Brake(0.75f);
			NPC.noGravity = false;
			int t = (int)Timer;
			if (IsAuthority && t == SummonCogTick) {
				SpawnGhostCog();
			}
			if (IsAuthority && t >= Total(SummonLens)) {
				EndAttack(DowntimeTicks / 2);
			}
		}

		/// <summary>Server: the ghost cog takes shape above his raised hand, in the first free slot round him.</summary>
		private void SpawnGhostCog() {
			int living = LivingCogs(out int slots);
			if (living >= MaxGhostCogs) {
				cogsSummoned = (byte)living;
				return;
			}
			int slot = 0;
			while (slot < MaxGhostCogs - 1 && (slots & (1 << slot)) != 0) {
				slot++;
			}
			int frame = R.Summon + R.SummonHold;
			Vector2 at = RigPoint(R.NearFistX[frame], R.NearFistY[frame]) - new Vector2(0f, CogRise);
			int damage = ExpertStats.HostileProjectile(NPC, GhostCogDamage);
			if (SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at, Vector2.Zero, ModContent.ProjectileType<HoracioGhostCog>(), damage, 3f,
				out Projectile cog, ai0: NPC.whoAmI, ai1: 0f, ai2: -1f, critical: true) && cog.ModProjectile is HoracioGhostCog ghost) {
				ghost.Slot = slot;
				cog.netUpdate = true;
			}
			cogsSummoned = (byte)Math.Min(MaxGhostCogs, living + 1);
			NPC.netUpdate = true;
		}

		// --- 2: the leap that grabs, the slam of a held player, the landing's shockwaves ---

		private void RunLeap() {
			SubTimer++;
			switch ((int)Step) {
				case 0:                                                   // the crouch (the landing is marked meanwhile)
					Brake(0.75f);
					NPC.noGravity = false;
					if (IsAuthority && SubTimer >= LeapCrouch) {
						Launch();
					}
					break;
				case 1: {                                                 // the flight: his own gravity, so every side flies the same arc
					NPC.noGravity = true;
					// landed: he was falling last tick and the tiles stopped him (a ceiling stops him rising: that is no landing)
					bool landed = SubTimer > LeapLaunchTicks && NPC.velocity.Y == 0f && leapFall > 0f;
					NPC.velocity.Y = Math.Min(NPC.velocity.Y + LeapGravity, LeapMaxFall);
					leapFall = NPC.velocity.Y;
					if (!IsAuthority) {
						break;
					}
					CheckGrab();
					if (grabbed == NoGrab && SubTimer >= LeapLaunchTicks && NPC.velocity.Y < 5f) {
						TryGrab();
					}
					if (landed || SubTimer >= LeapMaxAir) {
						Land();
					}
					break;
				}
				case 2: {                                                 // the slam: the held player into the ground before him
					NPC.noGravity = false;
					Brake(0.6f);
					if (!IsAuthority) {
						break;
					}
					CheckGrab();
					if (SubTimer == GrabImpactTick + 2) {
						ReleaseGrab();                                    // the held player's own client has struck itself by now
					}
					if (SubTimer >= Total(GrabSlamLens)) {
						ReleaseGrab();
						EndAttack(DowntimeTicks);
					}
					break;
				}
				default:                                                  // the landing without a catch
					NPC.noGravity = false;
					Brake(0.7f);
					if (IsAuthority && SubTimer >= Total(LandLens)) {
						EndAttack(DowntimeTicks);
					}
					break;
			}
		}

		/// <summary>His hands in the reach frame, from his bottom (world offset for his facing).</summary>
		private Vector2 ReachOffset() {
			int frame = R.Grab + R.GrabReach;
			return HandsAt(frame) - NPC.Bottom;
		}

		/// <summary>Server: the jump at the target: an arc that brings his reaching hands to where the target is now in
		/// 20-44 ticks under <see cref="LeapGravity"/> (user: "jumps to grab them in the air").</summary>
		private void Launch() {
			Player target = TargetPlayer;
			Vector2 from = NPC.Bottom + ReachOffset();
			Vector2 to = target != null ? target.Center : from + new Vector2(NPC.direction * 160f, -80f);
			if (target != null) {
				Face(target.Center.X);
				from = NPC.Bottom + ReachOffset();
			}
			float dx = to.X - from.X;
			float dy = to.Y - from.Y;                                        // down is positive
			int flight = Math.Clamp((int)(Math.Abs(dx) / 9f) + 14, LeapMinFlight, LeapMaxFlight);
			float vx = Math.Clamp(dx / flight, -LeapMaxSpeedX, LeapMaxSpeedX);
			float vy = (dy - 0.5f * LeapGravity * flight * flight) / flight;
			vy = Math.Clamp(vy, -18f, -6f);
			NPC.velocity = new Vector2(vx, vy);
			NPC.noGravity = true;
			leapFall = vy;
			leapLanding = Landing(NPC.Bottom, NPC.velocity);
			Step = 1f;
			SubTimer = 0f;
			NPC.netUpdate = true;
		}

		/// <summary>Where an arc from <paramref name="bottom"/> at <paramref name="v"/> comes down to the height it left (the
		/// telegraph's mark, then its floor).</summary>
		private Vector2 Landing(Vector2 bottom, Vector2 v) {
			float t = Math.Max(1f, -2f * v.Y / LeapGravity);
			return FloorUnder(bottom + new Vector2(v.X * t, -8f));
		}

		/// <summary>The landing mark while he crouches: the arc he would jump at the target now.</summary>
		private Vector2 PredictLanding(Player target) {
			Vector2 from = NPC.Bottom + ReachOffset();
			float dx = target.Center.X - from.X;
			float dy = target.Center.Y - from.Y;
			int flight = Math.Clamp((int)(Math.Abs(dx) / 9f) + 14, LeapMinFlight, LeapMaxFlight);
			float vx = Math.Clamp(dx / flight, -LeapMaxSpeedX, LeapMaxSpeedX);
			float vy = Math.Clamp((dy - 0.5f * LeapGravity * flight * flight) / flight, -18f, -6f);
			return Landing(NPC.Bottom, new Vector2(vx, vy));
		}

		/// <summary>Server: the box round his reaching hands this tick (a frame of the reach, the grab's art).</summary>
		private Rectangle GrabBox() {
			Vector2 hands = HandsAt(R.Grab + R.GrabReach);
			return new Rectangle((int)(hands.X - GrabBoxW * 0.5f), (int)(hands.Y - GrabBoxH * 0.5f), GrabBoxW, GrabBoxH);
		}

		/// <summary>Server: the first living player inside his reaching hands is caught (its own client pins itself to them:
		/// <see cref="HoracioGrabPlayer"/>).</summary>
		private void TryGrab() {
			Rectangle box = GrabBox();
			foreach (Player p in Main.ActivePlayers) {
				if (p.dead || p.whoAmI >= Main.maxPlayers || !box.Intersects(p.Hitbox)) {
					continue;
				}
				grabbed = (byte)p.whoAmI;
				grabbedAt = (byte)Math.Clamp((int)SubTimer, 0, 255);
				NPC.netUpdate = true;
				return;
			}
		}

		/// <summary>Server: a held player who died or left is let go.</summary>
		private void CheckGrab() {
			if (grabbed == NoGrab) {
				return;
			}
			Player p = Main.player[grabbed];
			if (!p.active || p.dead) {
				ReleaseGrab();
			}
		}

		private void ReleaseGrab() {
			if (grabbed == NoGrab) {
				return;
			}
			grabbed = NoGrab;
			if (IsAuthority) {
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server: he lands. A high shockwave runs each way from his feet (user: "every time he lands from a jump he sends a
		/// high shockwave both directions"); a held player is slammed next.</summary>
		private void Land() {
			NPC.velocity = Vector2.Zero;
			NPC.noGravity = false;
			Shockwaves(NPC.Bottom);
			Step = grabbed != NoGrab ? 2f : 3f;
			SubTimer = 0f;
			NPC.netUpdate = true;
		}

		private void Shockwaves(Vector2 feet) {
			int damage = ExpertStats.HostileProjectile(NPC, ShockwaveDamage);
			int type = ModContent.ProjectileType<HoracioShockwave>();
			for (int side = -1; side <= 1; side += 2) {
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), feet + new Vector2(side * 18f, -HoracioShockwave.Height * 0.5f),
					new Vector2(side * ShockwaveSpeed, 0f), type, damage, 4f, out _);
			}
		}

		/// <summary>The floor under <paramref name="at"/> for his body (a bounded march down, then up out of the rock).</summary>
		private Vector2 FloorUnder(Vector2 at) {
			Vector2 half = new(NPC.width * 0.5f, NPC.height);
			Vector2 p = at;
			for (int k = 0; k < 24 && Collision.SolidCollision(p - half, NPC.width, NPC.height); k++) {
				p.Y -= 16f;                                                   // inside the rock: climb out
			}
			for (int k = 0; k < 60; k++) {
				Vector2 next = p + new Vector2(0f, 8f);
				if (next.Y > (Main.maxTilesY - 42) * 16f || Collision.SolidCollision(next - half, NPC.width, NPC.height)) {
					return p;
				}
				p = next;
			}
			return at;
		}

		/// <summary>Every side: where the held player is pinned this tick (its own client moves it there), and whether that is the
		/// ground (the slam's impact: its feet on his floor) rather than his hands.</summary>
		public bool TryGetHold(int player, out Vector2 at, out bool ground) {
			at = Vector2.Zero;
			ground = false;
			if (grabbed == NoGrab || player != grabbed || CurrentPhase != Phase.Leap || Step < 1f || Step > 2f) {
				return false;
			}
			int frame = Math.Clamp(BodyFrame(), 0, R.Frames - 1);
			at = HandsAt(frame);
			if (Step == 2f && SubTimer >= GrabImpactTick) {
				at = new Vector2(at.X, NPC.Bottom.Y);
				ground = true;
			}
			return MathSafety.IsFinite(at);
		}

		/// <summary>The held player's own client, at the slam's impact: the grab attack's hit, from him, so the server credits it to his
		/// shield.</summary>
		private void SlamHeld() {
			if (grabbed != NoGrab) {
				GrabAttack.Strike(NPC, grabbed, GrabSlamDamage, ContactDamage, NPC.direction, 6f);
			}
		}

		// --- 3: the fel orb ---

		private void RunHadouken() {
			Brake(0.8f);
			NPC.noGravity = false;
			int t = (int)Timer;
			if (IsAuthority && t == OrbChargeStart && TargetPlayer != null) {
				Face(TargetPlayer.Center.X);
			}
			if (IsAuthority && t == OrbThrowTick) {
				ThrowOrb();
			}
			if (IsAuthority && t >= Total(OrbLens)) {
				EndAttack(DowntimeTicks);
			}
		}

		/// <summary>Server: the orb leaves his palms at the target (it homes, grows and slows on its own: <see cref="HoracioFelOrb"/>).</summary>
		private void ThrowOrb() {
			Player target = TargetPlayer;
			Vector2 palms = HandsAt(R.Hadouken + R.HadoukenThrust) + new Vector2(NPC.direction * 16f, 0f);
			Vector2 aim = target != null ? (target.Center - palms).SafeNormalize(new Vector2(NPC.direction, 0f)) : new Vector2(NPC.direction, 0f);
			if (aim.X * NPC.direction < 0.2f) {
				aim = new Vector2(NPC.direction * 0.6f, aim.Y < 0f ? -0.8f : 0.8f);   // never thrown backwards out of his palms
			}
			int damage = ExpertStats.HostileProjectile(NPC, FelOrbDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), palms, aim.SafeNormalize(Vector2.UnitX) * OrbSpeed, ModContent.ProjectileType<HoracioFelOrb>(),
				damage, 4f, out _, ai0: target?.whoAmI ?? -1);
		}

		// --- 4: the fel dash punches ---

		/// <summary>Server: lock each dash's heading before its telegraph. Comparing feet heights keeps level dashes level.</summary>
		private void AimDash(Player target) {
			Vector2 forward = new(NPC.direction < 0 ? -1f : 1f, 0f);
			if (target == null) {
				dashDirection = forward;
				return;
			}
			Face(target.Center.X);
			Vector2 offset = target.Bottom - NPC.Bottom;
			if (Math.Abs(offset.Y) <= DashLevelTolerance) {
				offset.Y = 0f;
			}
			dashDirection = offset.SafeNormalize(new Vector2(NPC.direction < 0 ? -1f : 1f, 0f));
		}

		private void RunDashPunch() {
			SubTimer++;
			DashStage part = DashPart(out int local);
			NPC.noGravity = part != DashStage.SlamImpact;
			switch (part) {
				case DashStage.Coil:
					Brake(0.7f);
					NPC.velocity.Y = 0f;
					break;
				case DashStage.Lunge: {
					float ease = Math.Min(1f, (DashRun - local) / 4f);
					NPC.velocity = dashDirection * (DashSpeed * ease);
					if (dashDirection.Y == 0f) {
						Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
					}
					if (IsAuthority && local > 0 && (NPC.collideX || (dashDirection.Y != 0f && NPC.collideY))) {
						NPC.velocity = Vector2.Zero;
						SubTimer = DashCoil + DashRun;
						NPC.netUpdate = true;
					}
					break;
				}
				case DashStage.Pause:
					NPC.velocity = Vector2.Zero;
					if (IsAuthority && (Step == Dashes - 1 || local >= DashGap)) {
						Step++;
						SubTimer = 0f;
						if (Step == Dashes) {
							NPC.velocity.Y = -DashSlamLift;
						}
						else {
							AimDash(EnsureTarget() ? TargetPlayer : null);
						}
						NPC.netUpdate = true;
					}
					break;
				case DashStage.SlamWindup:
					NPC.velocity.Y *= DashSlamLiftBrake;
					break;
				case DashStage.SlamFall:
					// Only terrain that stopped a downward step counts as an impact.
					if (IsAuthority && local > DashSlamWindup + 1 && NPC.collideY && NPC.velocity.Y <= 0f) {
						NPC.velocity = Vector2.Zero;
						NPC.noGravity = false;
						Shockwaves(NPC.Bottom);
						Step = Dashes + 1;
						SubTimer = 0f;
						NPC.netUpdate = true;
					}
					else if (IsAuthority && local >= DashSlamWindup + DashSlamMaxFall) {
						EndAttack(DowntimeTicks);
					}
					else {
						NPC.velocity = new Vector2(0f, DashSlamSpeed);
					}
					break;
				case DashStage.SlamImpact:
					Brake(0.7f);
					if (IsAuthority && local >= Total(LandLens)) {
						EndAttack(DowntimeTicks);
					}
					break;
			}
		}

		// --- 5: the cog burst ---

		private void RunBurst() {
			Brake(0.8f);
			NPC.noGravity = false;
			int t = (int)Timer;
			if (IsAuthority && t == 1 && TargetPlayer != null) {
				Face(TargetPlayer.Center.X);
			}
			if (IsAuthority && t == BurstFireTick) {
				FireBurst();
			}
			if (IsAuthority && t >= Total(BurstLens)) {
				EndAttack(DowntimeTicks);
			}
		}

		/// <summary>Server: six rusted cogs in a fan from the grille in his belly, at the target (user: "a shotgun burst of 6 rusted
		/// cogs").</summary>
		private void FireBurst() {
			int frame = R.Burst + R.BurstThrust;
			Vector2 vent = RigPoint(R.VentX[frame], R.VentY[frame]);
			Player target = TargetPlayer;
			Vector2 aim = target != null ? (target.Center - vent).SafeNormalize(new Vector2(NPC.direction, 0f)) : new Vector2(NPC.direction, 0f);
			if (aim.X * NPC.direction < 0.3f) {
				aim = new Vector2(NPC.direction * 0.75f, Math.Sign(aim.Y) * 0.66f);
			}
			aim = aim.SafeNormalize(new Vector2(NPC.direction, 0f));
			int damage = ExpertStats.HostileProjectile(NPC, BurstCogDamage);
			int type = ModContent.ProjectileType<HoracioRustedCog>();
			for (int k = 0; k < BurstCogs; k++) {
				float a = MathHelper.Lerp(-BurstSpread, BurstSpread, k / (float)(BurstCogs - 1));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), vent, aim.RotatedBy(a) * BurstSpeed, type, damage, 2f, out _);
			}
		}

		// --- 6: the punch flurry ---

		private void RunFlurry() {
			Brake(0.85f);
			NPC.noGravity = false;
			int t = (int)Timer;
			FlurryAt(t, out int punch, out int local);
			if (IsAuthority && punch >= 0 && punch < FlurryPunches && local == 0) {
				Player target = TargetPlayer;
				if (target != null) {
					Face(target.Center.X);
				}
				FlurryCog(punch, target);
			}
			if (IsAuthority && t >= FlurryTicks) {
				EndAttack(DowntimeTicks);
			}
		}

		/// <summary>Server: the punching fist throws a rusted cog at the target (user: "shooting rusted cog on every punch (10)"),
		/// a hair above or below the line by turns.</summary>
		private void FlurryCog(int punch, Player target) {
			bool far = punch % 2 == 0;
			int frame = R.Flurry + (far ? R.FlurryFar : R.FlurryNear);
			Vector2 fist = far ? RigPoint(R.FarFistX[frame], R.FarFistY[frame]) : RigPoint(R.NearFistX[frame], R.NearFistY[frame]);
			fist += new Vector2(NPC.direction * 10f, 0f);
			Vector2 aim = target != null ? (target.Center - fist).SafeNormalize(new Vector2(NPC.direction, 0f)) : new Vector2(NPC.direction, 0f);
			if (aim.X * NPC.direction < 0.25f) {
				aim = new Vector2(NPC.direction * 0.7f, Math.Sign(aim.Y) * 0.7f);
			}
			aim = aim.SafeNormalize(new Vector2(NPC.direction, 0f)).RotatedBy((punch % 2 == 0 ? -1f : 1f) * FlurrySpread);
			int damage = ExpertStats.HostileProjectile(NPC, FlurryCogDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), fist, aim * FlurryCogSpeed, ModContent.ProjectileType<HoracioRustedCog>(), damage, 2f, out _);
		}

		// --- leaving and the death ---

		private void StartLeave() {
			if (!IsAuthority) {
				return;
			}
			NPC.velocity.X = 0f;
			ReleaseGrab();
			ChangeState((int)Phase.Leave);
		}

		private void RunLeave() {
			Brake(0.7f);
			NPC.noGravity = false;
			if (IsAuthority && Timer >= LeaveTicks) {
				NPC.active = false;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
				}
			}
		}

		private void RunDying() {
			UpdateDeath();
			NPC.noGravity = false;
			Brake(0.85f);
		}
	}
}
