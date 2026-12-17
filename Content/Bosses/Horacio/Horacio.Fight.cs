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
	/// Horacio's fight. Every side runs the same code from the synced state (the phase, its timer, the sub-step and its timer, the
	/// target, his facing); only the server decides (the next attack, the leap's landing, the charge's side, spawning shots) and
	/// sends it (<c>netUpdate</c>). The attacks' timelines are shared with the drawing (<see cref="ComboAt"/>, <see cref="SlamFrameAt"/>),
	/// so a fist hurts exactly while the art strikes.
	/// </summary>
	public partial class Horacio
	{
		private enum Attack : byte
		{
			Combo,
			Slam,
			Leap,
			Charge,
			Breath,
		}

		// --- shared timelines ---

		private int Punches => rage ? 4 : 3;                                           // jab, jab, haymaker (+ a second haymaker)

		private static bool IsHook(int punch) => punch >= 2;

		private int ComboTicks => ComboGuard + 2 * JabTicks + (Punches - 2) * HookTicks;

		/// <summary>The combo at tick <paramref name="t"/>: the punch (-1 the guard, <see cref="Punches"/> done) and the tick into it.</summary>
		private void ComboAt(int t, out int punch, out int local) {
			local = t - ComboGuard;
			if (local < 0) {
				punch = -1;
				return;
			}
			for (punch = 0; punch < Punches; punch++) {
				int len = IsHook(punch) ? HookTicks : JabTicks;
				if (local < len) {
					return;
				}
				local -= len;
			}
		}

		/// <summary>The jab's frame (in its sequence) and whether its fist hurts, <paramref name="local"/> ticks into it.</summary>
		private static int JabFrame(int local, out bool active) {
			active = false;
			if (local < JabWind) {
				return 1;
			}
			local -= JabWind;
			if (local < JabStrike) {
				active = true;
				return R.JabStrike;
			}
			local -= JabStrike;
			if (local < JabHold) {
				active = true;
				return 3;
			}
			local -= JabHold;
			return local < JabRecoil ? 4 : 5;
		}

		private static int HookFrame(int local, out bool active) {
			active = false;
			int[] lens = HookLens;
			for (int f = 0; f < lens.Length; f++) {
				if (local < lens[f]) {
					active = f == 2 || f == R.HookStrike;
					return f;
				}
				local -= lens[f];
			}
			return lens.Length - 1;
		}

		private static readonly int[] HookLens = { HookCock, HookDeep, HookSwing, HookStrike, HookFollow, HookBack, HookBack2 };

		private static int SlamImpactTick => SlamCrouch + SlamRaise + SlamApex + SlamSwing;
		private static int SlamTicks => SlamImpactTick + SlamImpact + SlamHold + SlamRise + SlamRecover;

		/// <summary>The slam's frame <paramref name="t"/> ticks in (its sequence: crouch, raise, apex, swing, impact, hold, rise,
		/// recover).</summary>
		private static int SlamFrameAt(int t) {
			int[] lens = SlamLens;
			for (int f = 0; f < lens.Length; f++) {
				if (t < lens[f]) {
					return f;
				}
				t -= lens[f];
			}
			return lens.Length - 1;
		}

		private static readonly int[] SlamLens = { SlamCrouch, SlamRaise, SlamApex, SlamSwing, SlamImpact, SlamHold, SlamRise, SlamRecover };

		/// <summary>The landing's frames after a leap (the slam's impact onwards), <paramref name="t"/> ticks after touching down.</summary>
		private static int LandFrameAt(int t) => SlamFrameAt(SlamImpactTick + t);

		private static int LandTicks => SlamImpact + SlamHold + SlamRise + SlamRecover;

		private static int BreathThrustTick => BreathRear + BreathDeep;
		private static int BreathTicks => BreathThrustTick + BreathThrust + BreathHold + BreathBack + BreathBack2;
		private static readonly int[] BreathLens = { BreathRear, BreathDeep, BreathThrust, BreathHold, BreathBack, BreathBack2 };

		private static int RageTicks => RageGather + RageRoar + RageSettle;

		/// <summary>True while the haymaker's fist is in its strike window (its knockback, every side).</summary>
		private bool HookActive {
			get {
				if (CurrentPhase != Phase.Combo) {
					return false;
				}
				ComboAt((int)Timer, out int punch, out int local);
				if (punch < 0 || punch >= Punches || !IsHook(punch)) {
					return false;
				}
				HookFrame(local, out bool active);
				return active;
			}
		}

		/// <summary>The shoulder charge's run (contact hits harder).</summary>
		private bool Charging => CurrentPhase == Phase.Charge && Step == 1;

		/// <summary>The box that hurts beyond his body this tick (a fist in its strike window, the slam's fists on the ground) and its
		/// Expert damage, from the rig's points of the frame being drawn.</summary>
		private bool TryStrikeBox(out Rectangle box, out int damage) {
			box = Rectangle.Empty;
			damage = 0;
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Combo: {
					ComboAt(t, out int punch, out int local);
					if (punch < 0 || punch >= Punches) {
						return false;
					}
					if (IsHook(punch)) {
						int f = HookFrame(local, out bool active);
						if (!active) {
							return false;
						}
						box = BoxAt(R.NearFistX, R.NearFistY, R.Hook + f, HookFistW, HookFistH);
						damage = HookDamage;
						return true;
					}
					int jf = JabFrame(local, out bool jabActive);
					if (!jabActive) {
						return false;
					}
					box = BoxAt(R.FarFistX, R.FarFistY, R.Jab + jf, JabFistW, JabFistH);
					damage = JabDamage;
					return true;
				}
				case Phase.Slam:
					if (t < SlamImpactTick || t >= SlamImpactTick + SlamImpact) {
						return false;
					}
					box = ImpactBox(R.Slam + R.SlamImpact);
					damage = SlamDamage;
					return true;
				case Phase.Leap:
					if (Step != 2 || SubTimer >= SlamImpact) {
						return false;
					}
					box = ImpactBox(R.Slam + R.SlamImpact);
					damage = SlamDamage;
					return true;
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

		private Rectangle ImpactBox(int frame) {
			frame = Math.Clamp(frame, 0, R.Frames - 1);
			Vector2 a = RigPoint(R.FarFistX[frame], R.FarFistY[frame]), b = RigPoint(R.NearFistX[frame], R.NearFistY[frame]);
			Vector2 mid = (a + b) * 0.5f;
			return new Rectangle((int)(mid.X - ImpactW * 0.5f), (int)(mid.Y - ImpactH * 0.5f), ImpactW, ImpactH);
		}

		/// <summary>A rig point (game px from the origin, facing left) in the world, for his facing.</summary>
		private Vector2 RigPoint(int x, int y) => NPC.Bottom + new Vector2(x * -NPC.direction, y);

		// --- the intro ---

		private void RunIntro() {
			NPC.velocity.X = 0f;
			NPC.noGravity = false;
			if (IsAuthority && Timer >= IntroTicks) {
				EndAttack(DowntimeTicks);
			}
		}

		// --- between attacks: the heavy walk ---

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
				if (rage && !roared) {
					roared = true;
					NPC.velocity.X = 0f;
					ChangeState((int)Phase.Rage);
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
			float speed = rage ? RageWalkSpeed : WalkSpeed;
			float want = Math.Abs(dx) > KeepClose ? NPC.direction * speed : 0f;
			NPC.velocity.X += Math.Clamp(want - NPC.velocity.X, -WalkAccel, WalkAccel);
			Climb(want != 0f);
			if (!IsAuthority) {
				return;
			}
			if (want != 0f && Math.Abs(NPC.velocity.X) < 0.3f && Grounded) {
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

		/// <summary>Server: the next attack, weighted by the range to the target, never the last one (the boss rules: retarget each
		/// attack, never the same attack twice in a row).</summary>
		private void PickAttack(Player target) {
			float dx = Math.Abs(target.Center.X - NPC.Center.X) / 16f;
			float above = (NPC.Bottom.Y - target.Bottom.Y) / 16f;
			Span<float> w = stackalloc float[5];
			w[(int)Attack.Combo] = dx <= 8f && above < 4f ? 3f : 0f;
			w[(int)Attack.Slam] = dx <= 12f ? 2f : 0.5f;
			w[(int)Attack.Leap] = dx > 8f || above >= 4f ? 2f : 0.6f;
			w[(int)Attack.Charge] = dx >= 6f && dx <= 45f && Math.Abs(above) < 5f ? 2f : 0f;
			w[(int)Attack.Breath] = 1.5f;
			if (forceLeap || above > 10f || dx > 45f) {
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
						w[(int)Attack.Breath] = 1f;
					}
				}
			}
			float sum = 0f;
			for (int i = 0; i < w.Length; i++) {
				sum += w[i];
			}
			float roll = Main.rand.NextFloat(sum);
			int pick = (int)Attack.Breath;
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
				case Attack.Combo:
					ChangeState((int)Phase.Combo);
					break;
				case Attack.Slam:
					ChangeState((int)Phase.Slam);
					break;
				case Attack.Leap:
					leapLanding = FloorUnder(target.Bottom);
					ChangeState((int)Phase.Leap);
					break;
				case Attack.Charge:
					chargeDir = (sbyte)(target.Center.X >= NPC.Center.X ? 1 : -1);
					ChangeState((int)Phase.Charge);
					break;
				default:
					ChangeState((int)Phase.Breath);
					break;
			}
		}

		/// <summary>Server: back to the walk with <paramref name="pause"/> ticks before the next attack (shorter in his rage).</summary>
		private void EndAttack(int pause) {
			if (!IsAuthority) {
				return;
			}
			downtime = rage ? Math.Min(pause, RageDowntimeTicks) : pause;
			NPC.noGravity = false;
			Step = 0f;
			SubTimer = 0f;
			ChangeState((int)Phase.Idle);
		}

		// --- 1: the combo ---

		private void RunCombo() {
			int t = (int)Timer;
			ComboAt(t, out int punch, out int local);
			if (punch >= Punches) {
				EndAttack(DowntimeTicks);
				return;
			}
			if (IsAuthority && local == 0 && punch >= 0 && TargetPlayer != null) {
				Face(TargetPlayer.Center.X);                      // each punch turns to the target (co-op: it may have moved)
			}
			bool lunging = false;
			float lunge = 0f;
			if (punch >= 0) {
				if (IsHook(punch)) {
					int f = HookFrame(local, out _);
					lunging = f == 2 || f == 3;
					lunge = HookLunge;
				}
				else {
					JabFrame(local, out bool active);
					lunging = active;
					lunge = JabLunge;
				}
			}
			if (lunging) {
				NPC.velocity.X = NPC.direction * lunge;
			}
			else {
				Brake(0.75f);
			}
			NPC.noGravity = false;
		}

		// --- 2: the slam ---

		private void RunSlam() {
			Brake(0.8f);
			int t = (int)Timer;
			if (IsAuthority && t == SlamImpactTick) {
				Impact(R.Slam + R.SlamImpact);
			}
			if (IsAuthority && t >= SlamTicks) {
				EndAttack(DowntimeTicks);
			}
		}

		/// <summary>Server: the fists hit the ground: a shockwave each way along it, and in his rage soul fire
		/// erupting along the ground towards the target.</summary>
		private void Impact(int frame) {
			Vector2 a = RigPoint(R.FarFistX[frame], R.FarFistY[frame]), b = RigPoint(R.NearFistX[frame], R.NearFistY[frame]);
			Vector2 at = new((a.X + b.X) * 0.5f, NPC.Bottom.Y);
			if (!IsAuthority) {
				return;
			}
			int damage = ExpertStats.HostileProjectile(NPC, ShockwaveDamage);
			int type = ModContent.ProjectileType<HoracioShockwave>();
			for (int side = -1; side <= 1; side += 2) {
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at + new Vector2(side * 10f, -HoracioShockwave.Height * 0.5f),
					new Vector2(side * ShockwaveSpeed, 0f), type, damage, 3f, out _);
			}
			if (rage && TargetPlayer != null) {
				int toward = TargetPlayer.Center.X >= at.X ? 1 : -1;
				int eType = ModContent.ProjectileType<HoracioEruption>();
				int eDamage = ExpertStats.HostileProjectile(NPC, EruptionDamage);
				for (int k = 1; k <= Eruptions; k++) {
					Vector2 spot = FloorUnder(at + new Vector2(toward * k * EruptionSpacing * 16f, -8f));
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), spot - new Vector2(0f, HoracioEruption.Height * 0.5f), Vector2.Zero,
						eType, eDamage, 2f, out _, ai1: (k - 1) * EruptionEvery);
				}
			}
		}

		// --- 3: the leaping slam ---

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
					bool landed = SubTimer > LeapLaunch && NPC.velocity.Y == 0f && leapFall > 0f;
					NPC.velocity.Y = Math.Min(NPC.velocity.Y + LeapGravity, LeapMaxFall);
					leapFall = NPC.velocity.Y;
					if (IsAuthority && (landed || SubTimer >= LeapMaxAir)) {
						Land();
					}
					break;
				}
				default:                                                  // the landing: the slam's impact onwards
					NPC.noGravity = false;
					Brake(0.7f);
					if (IsAuthority && SubTimer == 1) {
						Impact(R.Slam + R.SlamImpact);
					}
					if (IsAuthority && SubTimer >= LandTicks) {
						EndAttack(DowntimeTicks);
					}
					break;
			}
		}

		/// <summary>Server: the jump that lands on the marked spot: a flight of 36-60 ticks under <see cref="LeapGravity"/>.</summary>
		private void Launch() {
			Vector2 from = NPC.Bottom;
			Vector2 to = MathSafety.IsFinite(leapLanding) ? leapLanding : from;
			float dx = to.X - from.X;
			float dy = to.Y - from.Y;                                        // down is positive
			int flight = Math.Clamp((int)(Math.Abs(dx) / 7f), LeapMinFlight, LeapMaxFlight);
			float vx = Math.Clamp(dx / flight, -LeapMaxSpeedX, LeapMaxSpeedX);
			float vy = (dy - 0.5f * LeapGravity * flight * flight) / flight;
			vy = Math.Clamp(vy, -18f, -6f);
			NPC.velocity = new Vector2(vx, vy);
			NPC.noGravity = true;
			leapFall = vy;
			Face(to.X);
			Step = 1f;
			SubTimer = 0f;
			NPC.netUpdate = true;
		}

		private void Land() {
			NPC.velocity = Vector2.Zero;
			NPC.noGravity = false;
			Step = 2f;
			SubTimer = 0f;
			NPC.netUpdate = true;
		}

		/// <summary>The floor under <paramref name="at"/> for his body (a bounded march down, then up out of the rock): where a leap
		/// lands and where eruptions burst.</summary>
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

		// --- 4: the shoulder charge ---

		private void RunCharge() {
			SubTimer++;
			switch ((int)Step) {
				case 0:                                                   // the wind-up: head down, a foot pawing back
					Brake(0.75f);
					NPC.direction = NPC.spriteDirection = chargeDir;
					if (IsAuthority && SubTimer >= ChargePaw + ChargeLow) {
						Step = 1f;
						SubTimer = 0f;
						NPC.netUpdate = true;
					}
					break;
				case 1: {                                                 // the run
					float before = Math.Abs(NPC.velocity.X);
					NPC.velocity.X += Math.Clamp(chargeDir * ChargeSpeed - NPC.velocity.X, -ChargeAccel, ChargeAccel);
					Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
					if (!IsAuthority) {
						break;
					}
					Player target = TargetPlayer;
					bool wall = NPC.collideX && SubTimer > 8 && before > 4f;
					bool past = target != null && (NPC.Center.X - target.Center.X) * chargeDir > ChargeOvershoot;
					if (wall) {
						NPC.velocity.X = -chargeDir * 2f;
						Step = 3f;
						SubTimer = 0f;
						NPC.netUpdate = true;
					}
					else if (past || SubTimer >= ChargeRunMax) {
						Step = 2f;
						SubTimer = 0f;
						NPC.netUpdate = true;
					}
					break;
				}
				case 2:                                                   // the brake
					Brake(0.86f);
					if (IsAuthority && SubTimer >= ChargeBrake) {
						EndAttack(DowntimeTicks);
					}
					break;
				default:                                                  // into a wall: staggered
					Brake(0.8f);
					if (IsAuthority && SubTimer >= ChargeStagger) {
						EndAttack(DowntimeTicks / 2);
					}
					break;
			}
		}

		// --- 5: the soul breath ---

		private void RunBreath() {
			Brake(0.8f);
			int t = (int)Timer;
			if (IsAuthority && t == BreathThrustTick) {
				Breathe();
			}
			if (IsAuthority && t >= BreathTicks) {
				EndAttack(DowntimeTicks);
			}
		}

		/// <summary>Server: a fan of soul fire from the grille at the target (wider in his rage).</summary>
		private void Breathe() {
			int frame = R.Breath + R.BreathThrust;
			Vector2 vent = RigPoint(R.VentX[frame], R.VentY[frame]);
			if (!IsAuthority) {
				return;
			}
			Player target = TargetPlayer;
			Vector2 aim = target != null ? (target.Center - vent).SafeNormalize(new Vector2(NPC.direction, 0f)) : new Vector2(NPC.direction, 0f);
			int shots = rage ? RageBreathShots : BreathShots;
			float spread = rage ? BreathSpread * 1.3f : BreathSpread;
			int damage = ExpertStats.HostileProjectile(NPC, SoulFireDamage);
			int type = ModContent.ProjectileType<HoracioSoulFire>();
			for (int k = 0; k < shots; k++) {
				float a = shots == 1 ? 0f : MathHelper.Lerp(-spread, spread, k / (float)(shots - 1));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), vent, aim.RotatedBy(a) * SoulFireSpeed, type, damage, 2f, out _,
					ai0: target?.whoAmI ?? -1);
			}
		}

		// --- the rage (half life): he roars, untouchable, and fights harder after ---

		private void RunRage() {
			Brake(0.7f);
			NPC.noGravity = false;
			if (IsAuthority && Timer >= RageTicks) {
				EndAttack(RageDowntimeTicks);
			}
		}

		// --- leaving and the death ---

		private void StartLeave() {
			if (!IsAuthority) {
				return;
			}
			NPC.velocity.X = 0f;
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
