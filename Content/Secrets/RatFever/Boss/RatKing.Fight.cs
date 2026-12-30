using System;
using Cogpunk.Content.Elites;
using Cogpunk.Content.Secrets.RatFever.NPCs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.Boss.RatKingRigData;

namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>
	/// The Rat King's fight. Every side runs the same code from the synced state (the phase and its timer, the sub-step and its timer, the
	/// target, his facing, the shot's lanes, the storm's ring); only the server decides and spawns, and sends it (<c>netUpdate</c>). The
	/// drawing reads the same timelines (<see cref="RatKing"/>.Visuals), so a shot leaves the gun as it kicks and a cheese the paw that
	/// throws it. His weight is his own (<see cref="Fall"/>), not vanilla's, so that every side flies the same arcs.
	/// </summary>
	public partial class RatKing
	{
		private enum Attack : byte { Burrow, Gun, Snack, Court, Storm, Wheel }

		private const int Attacks = 6;

		private static int Total(int[] lens) {
			int sum = 0;
			for (int k = 0; k < lens.Length; k++) {
				sum += lens[k];
			}
			return sum;
		}

		/// <summary>A rig point (game px from the ground between his feet, facing left) in the world, for his facing.</summary>
		private Vector2 RigPoint(int x, int y) => NPC.Bottom + new Vector2(x * -NPC.direction, y);

		private void NextStep(int step) {
			Step = step;
			SubTimer = 0f;
			NPC.netUpdate = true;
		}

		private void StartPhase(Phase phase) {
			Step = 0f;
			SubTimer = 0f;
			vaulting = false;
			ChangeState((int)phase);
		}

		/// <summary>Server: back to running about, with a while before the next attack.</summary>
		private void EndAttack(int extra = 0) {
			if (!IsAuthority) {
				return;
			}
			NPC.noTileCollide = false;
			downtime = (rallied ? HalfLifeDowntime : Downtime) + extra;
			StartPhase(Phase.Stalk);
		}

		private void Brake(float k) {
			NPC.velocity.X *= k;
			if (Math.Abs(NPC.velocity.X) < 0.05f) {
				NPC.velocity.X = 0f;
			}
		}

		/// <summary>His weight, once a tick; the ground stops it (vanilla's collision runs after this).</summary>
		private void Fall(float gravity = Gravity) {
			NPC.velocity.Y = Math.Min(NPC.velocity.Y + gravity, MaxFall);
			fell = NPC.velocity.Y;
		}

		/// <summary>Server: off the ground at these speeds.</summary>
		private void Leap(float x, float y) {
			NPC.velocity = new Vector2(x, -y);
			fell = -y;
			onGround = false;
			NPC.netUpdate = true;
		}

		/// <summary>Server: turns to <paramref name="x"/> (with a dead zone, so a player on his head doesn't spin him).</summary>
		private void Face(float x) {
			if (!IsAuthority || Math.Abs(x - NPC.Center.X) < 10f) {
				return;
			}
			TurnTo(x > NPC.Center.X ? 1 : -1);
		}

		private void TurnTo(int dir) {
			if (dir != NPC.direction) {
				NPC.direction = NPC.spriteDirection = dir;
				NPC.netUpdate = true;
			}
		}

		// ---- the intro ----------------------------------------------------------------------------------------------------------

		private void RunIntro() {
			int t = (int)Timer;
			if (t < IntroRumble) {
				NPC.velocity = Vector2.Zero;
				fell = 0f;
				return;
			}
			if (t == IntroRumble) {
				NPC.velocity = new Vector2(0f, -IntroHopSpeed);
				fell = -IntroHopSpeed;
			}
			NPC.velocity.X = 0f;
			Fall();
			if (IsAuthority && t >= IntroTicks) {
				downtime = 16;
				StartPhase(Phase.Stalk);
			}
		}

		// ---- running about ---------------------------------------------------------------------------------------------------------

		private void RunStalk() {
			NPC.noTileCollide = false;
			if (IsAuthority) {
				if (!EnsureTarget()) {
					if (++noTarget >= NoTargetTicks && onGround) {
						StartPhase(Phase.Leave);
					}
					Brake(0.86f);
					Fall();
					return;
				}
				noTarget = 0;
				TickCooldowns();
				if (!rallied && NPC.life <= NPC.lifeMax * RallyAt && onGround) {
					rallied = true;                                       // once: whatever he eats after this
					StartPhase(Phase.Rally);
					return;
				}
			}
			Player target = TargetPlayer;
			if (target == null) {
				Brake(0.86f);
				Fall();
				return;
			}
			if (IsAuthority) {
				Steer(target);
				if (CurrentPhase != Phase.Stalk) {
					return;
				}
			}
			if (onGround) {
				float want = NPC.direction * (rallied ? HalfLifeRunSpeed : RunSpeed);
				float step = NPC.velocity.X * NPC.direction < -1f ? SkidAccel : RunAccel;
				NPC.velocity.X += Math.Clamp(want - NPC.velocity.X, -step, step);
				Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
			}
			Fall();
		}

		private void TickCooldowns() {
			if (courtCooldown > 0) {
				courtCooldown--;
			}
			if (snackCooldown > 0) {
				snackCooldown--;
			}
			if (wheelCooldown > 0) {
				wheelCooldown--;
			}
		}

		/// <summary>Server, on the ground: past his target he turns round and comes back; on the way he somersaults over its head, hops, jumps
		/// walls and up at a target over him; when his pause is over he picks an attack.</summary>
		private void Steer(Player target) {
			if (!onGround) {
				downtime--;
				return;
			}
			if (vaulting) {
				vaulting = false;
				NPC.netUpdate = true;
			}
			float dx = target.Center.X - NPC.Center.X, ahead = dx * NPC.direction, away = Math.Abs(dx);
			float above = NPC.Bottom.Y - target.Bottom.Y;
			stuck = Math.Abs(NPC.velocity.X) < 0.5f ? stuck + 1 : 0;
			if (ahead < -Overshoot || ahead < 0f && (NPC.collideX || stuck > 12)) {
				TurnTo(-NPC.direction);
				vaultThisPass = Main.rand.NextBool(3, 5);
				stuck = 0;
			}
			if (--downtime <= 0) {
				PickAttack(target);
				return;
			}
			if (hopCooldown > 0) {
				hopCooldown--;
				return;
			}
			if (NPC.collideX) {
				Leap(NPC.direction * RunSpeed * 0.6f, WallHopSpeed);
			}
			else if (above > 5f * 16f && away < 14f * 16f) {               // up at it: high enough to reach it, no higher than he can
				float up = Math.Min(MaxLeap, MathF.Sqrt(2f * Gravity * (above + 40f)));
				Leap(MathHelper.Clamp(dx / (up / Gravity), -RunSpeed, RunSpeed), up);
				vaulting = true;
			}
			else if (vaultThisPass && ahead > 6f * 16f && ahead < VaultRange) {
				Leap(NPC.direction * VaultSpeedX, VaultSpeedY);
				vaulting = true;
				vaultThisPass = false;
			}
			else if (Main.rand.NextBool(64)) {
				Leap(NPC.velocity.X, HopSpeed);
			}
			else {
				return;
			}
			hopCooldown = HopCooldown;
		}

		/// <summary>Server: the next attack, weighted by where the target is and what is out already, never the last one. A target far off, or a
		/// wall he can't pass: he goes under.</summary>
		private void PickAttack(Player target) {
			float dx = Math.Abs(target.Center.X - NPC.Center.X) / 16f;
			float above = (NPC.Bottom.Y - target.Bottom.Y) / 16f;
			Span<float> w = stackalloc float[Attacks];
			w[(int)Attack.Burrow] = 1.1f + (dx > 30f ? 0.8f : 0f);
			w[(int)Attack.Gun] = above < 34f ? 1.7f : 0f;
			w[(int)Attack.Snack] = snackCooldown <= 0 && NPC.life < NPC.lifeMax * SnackBelow ? 1.5f : 0f;
			w[(int)Attack.Court] = courtCooldown <= 0 && CourtSize() < CourtRats ? 1.3f : 0f;
			w[(int)Attack.Storm] = above > -20f && dx < 45f ? 1.2f : 0f;
			w[(int)Attack.Wheel] = wheelCooldown <= 0 && !NPC.AnyNPCs(ModContent.NPCType<RatCheeseWheel>()) ? 1.2f : 0f;
			if (stuck >= StuckTicks || above > 30f || dx > 56f) {
				w.Clear();
				w[(int)Attack.Burrow] = 1f;
			}
			else if (lastAttack < Attacks) {
				w[lastAttack] = 0f;                                      // never the same twice (the gun and the storm are always there)
			}
			float sum = 0f;
			for (int k = 0; k < Attacks; k++) {
				sum += w[k];
			}
			float roll = Main.rand.NextFloat(Math.Max(0.01f, sum));
			int pick = (int)Attack.Burrow;
			for (int k = 0; k < Attacks; k++) {
				if (w[k] <= 0f) {
					continue;
				}
				pick = k;
				if (roll < w[k]) {
					break;
				}
				roll -= w[k];
			}
			lastAttack = (byte)pick;
			stuck = 0;
			Begin((Attack)pick, target);
		}

		/// <summary>Server.</summary>
		private void Begin(Attack attack, Player target) {
			Face(target.Center.X);
			switch (attack) {
				case Attack.Gun:
					StartPhase(Phase.Gun);
					if (Math.Abs(target.Center.X - NPC.Center.X) < SpringBackRange) {
						Leap(-NPC.direction * SpringBackX, SpringBackY);     // room to shoot
					}
					break;
				case Attack.Snack:
					snackCooldown = SnackCooldown;
					snackState = 0;
					StartPhase(Phase.Snack);
					break;
				case Attack.Court:
					StartPhase(Phase.Court);
					break;
				case Attack.Storm:
					StartPhase(Phase.Storm);
					break;
				case Attack.Wheel:
					StartPhase(Phase.Wheel);
					break;
				default:
					StartPhase(Phase.Burrow);
					break;
			}
		}

		// ---- the burrow ------------------------------------------------------------------------------------------------------------

		/// <summary>0 hops and dives head first, 1 sinks, 2 runs under the ground to his target, 3 rumbles where he will come up, 4 comes up
		/// through it and over, 5 lands.</summary>
		private void RunBurrow() {
			SubTimer++;
			switch ((int)Step) {
				case 0:
					NPC.noTileCollide = false;
					if (SubTimer == 1f) {
						NPC.velocity = new Vector2(NPC.direction * 3f, -DiveHop);
						fell = -DiveHop;
						onGround = false;
					}
					Fall(DiveGravity);
					if (IsAuthority && (SubTimer > DiveMin && onGround || SubTimer >= DiveMax)) {
						landing = NPC.Bottom;
						NextStep(1);
					}
					break;
				case 1:
					NPC.velocity = Vector2.Zero;
					fell = 0f;
					if (IsAuthority && SubTimer >= SinkTicks) {
						NextStep(2);
					}
					break;
				case 2: {
					NPC.noTileCollide = true;
					NPC.velocity = Vector2.Zero;
					fell = 0f;
					Player target = TargetPlayer;
					if (target != null) {
						float dx = target.Center.X - NPC.Center.X;
						float x = NPC.Center.X + Math.Clamp(dx, -UnderSpeed, UnderSpeed);
						Vector2 from = new(x, Math.Min(NPC.Bottom.Y, target.Bottom.Y) - 64f);
						float y = RatGround.TryFloor(from, 2, 2, out Vector2 floor) ? floor.Y : NPC.Bottom.Y;
						NPC.Bottom = new Vector2(x, MathHelper.Lerp(NPC.Bottom.Y, y, 0.4f));
						if (IsAuthority && (SubTimer >= UnderMax || SubTimer >= UnderMin && Math.Abs(dx) < 40f)) {
							ComeUpUnder(target);
						}
					}
					else if (IsAuthority) {
						ComeUpUnder(null);
					}
					break;
				}
				case 3:
					NPC.noTileCollide = true;
					NPC.velocity = Vector2.Zero;
					fell = 0f;
					NPC.Bottom = landing;
					if (IsAuthority && SubTimer >= RumbleTicks) {
						if (TargetPlayer != null) {
							Face(TargetPlayer.Center.X);
						}
						Clod(landing);
						NextStep(4);
					}
					break;
				case 4:
					NPC.noTileCollide = false;
					if (SubTimer == 1f) {
						NPC.velocity = new Vector2(0f, -EruptSpeed);
						fell = -EruptSpeed;
						onGround = false;
					}
					else if (TargetPlayer is Player over) {
						float want = Math.Clamp((over.Center.X - NPC.Center.X) * 0.05f, -EruptDrift, EruptDrift);
						NPC.velocity.X += Math.Clamp(want - NPC.velocity.X, -0.16f, 0.16f);
					}
					Fall();
					if (IsAuthority && (SubTimer > 6f && onGround || SubTimer >= EruptMaxAir)) {
						NextStep(5);
					}
					break;
				default:
					Land();
					break;
			}
		}

		/// <summary>The last step of an attack that ends in the air: down on both feet, then on.</summary>
		private void Land() {
			NPC.noTileCollide = false;
			Brake(0.75f);
			Fall();
			if (IsAuthority && SubTimer >= LandTicks) {
				EndAttack();
			}
		}

		/// <summary>Server: picks the floor he comes up through, by the target's feet (a few columns either way), else where he went in, and
		/// starts the rumble there.</summary>
		private void ComeUpUnder(Player target) {
			if (target != null) {
				for (int k = 0; k <= 12; k++) {
					int column = k % 2 == 0 ? k / 2 : -(k / 2 + 1);
					if (RatGround.TryFloor(target.Bottom + new Vector2(column * 16f, -48f), HitboxWidth, HitboxHeight, out Vector2 floor)) {
						landing = floor;
						break;
					}
				}
			}
			NPC.Bottom = landing;
			NextStep(3);
		}

		/// <summary>Server: what the ground throws up as he breaks it: droppings that rise and rain down round the hole.</summary>
		private void Clod(Vector2 at) {
			int damage = ExpertStats.HostileProjectile(NPC, ClodDamage), count = rallied ? HalfLifeClods : Clods;
			for (int k = 0; k < count; k++) {
				float u = k / (count - 1f) * 2f - 1f;
				Vector2 v = new(u * 7.1f + Main.rand.NextFloat(-0.46f, 0.46f), -10.9f - (1f - Math.Abs(u)) * 2.3f + Main.rand.NextFloat(-0.7f, 0.7f));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at + new Vector2(u * 20f, -16f), v, ModContent.ProjectileType<RatKingClod>(), damage, 0f,
					out _, Main.myPlayer);
			}
		}

		// ---- the double barrel -------------------------------------------------------------------------------------------------------

		/// <summary>0 springs back and draws, 1 aims, 2 fires, 3 aims again (another pattern), 4 fires, 5 twirls it and puts it away: the
		/// moment to hit him.</summary>
		private void RunGun() {
			SubTimer++;
			NPC.noTileCollide = false;
			if (onGround) {
				Brake((int)Step is 2 or 4 ? 0.9f : 0.8f);
			}
			Fall();
			if (!IsAuthority) {
				return;
			}
			switch ((int)Step) {
				case 0:
					if (SubTimer >= DrawTicks && onGround || SubTimer >= DrawMax) {
						TakeAim();
					}
					break;
				case 1:
				case 3:
					if (SubTimer >= AimTicks) {
						FireVolley();
						NextStep((int)Step + 1);
					}
					break;
				case 2:
				case 4:
					if (SubTimer >= FireTicks) {
						if ((int)Step < Volleys * 2) {
							TakeAim();
						}
						else {
							NextStep(5);
						}
					}
					break;
				default:
					if (SubTimer >= TwirlTicks) {
						EndAttack();
					}
					break;
			}
		}

		/// <summary>Server: at his target, a new pattern; it stays where it is from now to the shot (<see cref="AimTicks"/>).</summary>
		private void TakeAim() {
			Player target = TargetPlayer;
			if (target == null) {
				EndAttack();
				return;
			}
			Face(target.Center.X);
			float down = DegreesDown(target.Center - RigPoint(R.ShoulderX, R.ShoulderY));
			Vector2 muzzle = MuzzleAt(CellOf(down));                      // the sheet's nearest angle: the shot leaves the barrels drawn
			down = DegreesDown(target.Center - muzzle);
			float rad = MathHelper.ToRadians(down);
			Vector2 way = new(MathF.Cos(rad) * NPC.direction, MathF.Sin(rad));
			volley = LaneVolley.Aim(muzzle, way.ToRotation(), target, volley, Main.rand);
			NextStep((int)Step + 1);
		}

		/// <summary>Degrees down from level the way he faces, inside what his arms can do.</summary>
		private float DegreesDown(Vector2 to) {
			float down = MathHelper.ToDegrees(MathF.Atan2(to.Y, Math.Max(8f, to.X * NPC.direction)));
			return float.IsFinite(down) ? Math.Clamp(down, R.AimMin, R.AimMax) : 0f;
		}

		/// <summary>The cell of the gun sheet for an angle.</summary>
		private static int CellOf(float down) => Math.Clamp((int)MathF.Round((down - R.AimMin) / R.AimStep), 0, R.Aims - 1);

		/// <summary>The barrels' mouths in the world for a cell of the gun sheet.</summary>
		private Vector2 MuzzleAt(int cell) => RigPoint(R.MuzzleX[cell] + R.RideX[R.Aim], R.MuzzleY[cell] + R.RideY[R.Aim]);

		/// <summary>Server: five droppings, one down each lane.</summary>
		private void FireVolley() {
			int damage = ExpertStats.HostileProjectile(NPC, ShotDamage);
			for (int k = 0; k < LaneVolley.Shots; k++) {
				float lane = volley.Lane(k);
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), volley.From, LaneVolley.VelocityAt(volley.Angle, lane, volley.Spread, 0f),
					ModContent.ProjectileType<RatKingDropping>(), damage, 0f, out _, Main.myPlayer, volley.Angle, lane, volley.Spread);
			}
			NPC.velocity.X = -volley.Way.X * Recoil;                      // the kick
			NPC.netUpdate = true;
		}

		// ---- the snack -------------------------------------------------------------------------------------------------------------

		/// <summary>0 throws the slice up, 1 waits under it with his mouth open, 2 has eaten it, 3 has lost it.</summary>
		private void RunSnack() {
			SubTimer++;
			NPC.noTileCollide = false;
			Brake(0.7f);
			Fall();
			if (!IsAuthority) {
				return;
			}
			switch ((int)Step) {
				case 0:
					if (SubTimer == TossTick) {
						Vector2 paw = RigPoint(R.TossX, R.TossY), mouth = RigPoint(R.MouthX, R.MouthY);
						if (!SafeSpawn.TryNewNPC(NPC.GetSource_FromAI(), (int)paw.X, (int)paw.Y + RatCheeseSlice.Size / 2, ModContent.NPCType<RatCheeseSlice>(), out _,
							ai0: NPC.whoAmI, ai2: mouth.X, ai3: mouth.Y, target: NPC.target, critical: true)) {
							EndAttack();                                       // no room in the world for it: no snack
							return;
						}
					}
					if (SubTimer >= Total(TossLens)) {
						NextStep(1);
					}
					break;
				case 1:
					if (snackState != 0) {
						NextStep(snackState == 1 ? 2 : 3);
					}
					else if (SubTimer >= SnackMaxWait) {
						EndAttack();
					}
					break;
				case 2:
					if (SubTimer == HealTick) {
						int heal = Math.Min((int)(NPC.lifeMax * SnackHeal), NPC.lifeMax - NPC.life);
						if (heal > 0) {
							NPC.life += heal;
							NPC.HealEffect(heal);
							NPC.netUpdate = true;
						}
					}
					if (SubTimer >= GulpTicks) {
						EndAttack();
					}
					break;
				default:
					if (SubTimer >= ShockTicks) {
						EndAttack();
					}
					break;
			}
		}

		/// <summary>Server, from the slice (<see cref="RatCheeseSlice"/>): it reached his mouth, or it was shot to crumbs.</summary>
		internal void SnackOver(bool eaten) {
			if (CurrentPhase == Phase.Snack && (int)Step <= 1 && snackState == 0) {
				snackState = eaten ? 1 : 2;
			}
		}

		// ---- the court --------------------------------------------------------------------------------------------------------------

		private static int CourtSize() {
			int living = 0;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.ModNPC is RatFeverRat) {
					living++;
				}
			}
			return living;
		}

		private void RunCourt() {
			Brake(0.8f);
			Fall();
			if (!IsAuthority) {
				return;
			}
			if (Timer == CourtCallTick) {
				courtCooldown = CourtCooldown;
				for (int k = 0; k < CourtRats; k++) {
					int side = k % 2 == 0 ? NPC.direction : -NPC.direction;
					for (int at = 0; at < 4; at++) {
						if (CallElite(RandomRat(), EliteTier.Bronze, NPC.Bottom + new Vector2(side * (7f + at * 2f) * 16f, -7f * 16f), new Vector2(side * 1.5f, -5f))) {
							break;
						}
					}
				}
			}
			if (Timer >= CourtTicks) {
				EndAttack();
			}
		}

		private static int RandomRat() => Main.rand.Next(4) switch {
			0 => ModContent.NPCType<RabiesRonnie>(),
			1 => ModContent.NPCType<PlagueRat>(),
			2 => ModContent.NPCType<RatTunneler>(),
			_ => ModContent.NPCType<RatChariot>(),
		};

		/// <summary>Server: one of the horde's with this rank, on the first floor under a point where its whole body fits (or, for one that must
		/// come, <paramref name="anywhere"/>: right there).</summary>
		private bool CallElite(int type, EliteTier tier, Vector2 from, Vector2 velocity, bool anywhere = false) {
			Vector2 floor = from;
			if (!ContentSamples.NpcsByNetId.TryGetValue(type, out NPC sample)
				|| !anywhere && !RatGround.TryFloor(from, sample.width, sample.height, out floor, raise: 2)
				|| !SafeSpawn.TryNewNPC(new EliteRankSource(NPC, tier), (int)floor.X, (int)floor.Y, type, out NPC rat, target: NPC.target)) {
				return false;
			}
			rat.velocity = velocity;
			rat.direction = rat.spriteDirection = velocity.X >= 0f ? 1 : -1;
			rat.netUpdate = true;
			return true;
		}

		// ---- the storm --------------------------------------------------------------------------------------------------------------

		private const int StormFirst = 2, StormFallStep = StormFirst + StormBursts * 2;

		/// <summary>0 crouches, 1 goes up, then for each burst: gathers the slices (the ring is shown), lets them go; then falls and lands.</summary>
		private void RunStorm() {
			SubTimer++;
			NPC.noTileCollide = false;
			int step = (int)Step;
			if (step == 0) {
				Brake(0.7f);
				Fall();
				if (IsAuthority && SubTimer >= StormCrouch) {
					landing = HoverSpot();
					NextStep(1);
				}
				return;
			}
			if (step == StormFallStep) {
				Fall();
				Brake(0.97f);
				if (IsAuthority && (SubTimer > 4f && onGround || SubTimer >= StormMaxFall)) {
					NextStep(step + 1);
				}
				return;
			}
			if (step > StormFallStep) {
				Land();
				return;
			}
			Vector2 to = landing - NPC.Center;                            // up there: held on nothing
			float distance = to.Length();
			NPC.velocity = step == 1 ? (distance > 1f ? to / distance * Math.Min(20f, distance * 0.17f) : Vector2.Zero) : NPC.velocity * 0.85f + to * 0.012f;
			fell = -1f;
			if (!IsAuthority) {
				return;
			}
			if (step == 1) {
				if (SubTimer >= StormRise) {
					ring = StormRing.Roll(Main.rand, ring, first: true);
					NextStep(StormFirst);
				}
			}
			else if (step % 2 == 0) {
				if (SubTimer >= ChannelTicks) {
					BurstRing();
					NextStep(step + 1);
				}
			}
			else if (SubTimer >= CastTicks) {
				ring = StormRing.Roll(Main.rand, ring, first: false);
				if (TargetPlayer != null) {
					Face(TargetPlayer.Center.X);
				}
				NextStep(step + 1);
			}
		}

		/// <summary>Server: over and beside his target, on the side he is on, where he fits; else straight up.</summary>
		private Vector2 HoverSpot() {
			Player target = TargetPlayer;
			Vector2 half = new(HitboxWidth * 0.5f, HitboxHeight * 0.5f);
			if (target != null) {
				int side = NPC.Center.X >= target.Center.X ? 1 : -1;
				for (int k = 0; k < 10; k++) {
					Vector2 at = target.Center + new Vector2((k < 5 ? side : -side) * StormAside, -StormHeight + k % 5 * 32f);
					at.X = MathHelper.Clamp(at.X, NPC.Center.X - 440f, NPC.Center.X + 440f);
					if (!Collision.SolidCollision(at - half, HitboxWidth, HitboxHeight) && Collision.CanHitLine(NPC.position, NPC.width, NPC.height, at - half, HitboxWidth, HitboxHeight)) {
						return at;
					}
				}
			}
			return NPC.Center - new Vector2(0f, StormHeight * 0.7f);
		}

		/// <summary>Px from his middle where the slices gather and leave from.</summary>
		public const float RingRadius = 54f;

		/// <summary>Server: every slice of the ring straight out.</summary>
		private void BurstRing() {
			int damage = ExpertStats.HostileProjectile(NPC, WedgeDamage);
			for (int k = 0; k < StormRing.Slices; k++) {
				if (ring.Open(k)) {
					continue;
				}
				Vector2 way = StormRing.AngleOf(k).ToRotationVector2();
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center + way * RingRadius, way * RatCheeseWedge.StormSpeed, ModContent.ProjectileType<RatCheeseWedge>(),
					damage, 0f, out _, Main.myPlayer);
			}
		}

		// ---- the wheel --------------------------------------------------------------------------------------------------------------

		private void RunWheel() {
			SubTimer++;
			NPC.noTileCollide = false;
			Brake(0.8f);
			Fall();
			if (!IsAuthority) {
				return;
			}
			if (SubTimer < HeaveTick - 8 && TargetPlayer != null) {
				Face(TargetPlayer.Center.X);
			}
			if (SubTimer == HeaveTick) {
				wheelCooldown = WheelCooldown;
				Vector2 at = RigPoint(R.WheelX, R.WheelY);
				if (SafeSpawn.TryNewNPC(NPC.GetSource_FromAI(), (int)at.X, (int)at.Y + RatCheeseWheel.Size / 2, ModContent.NPCType<RatCheeseWheel>(), out NPC wheel,
					target: NPC.target)) {
					wheel.velocity = new Vector2(NPC.direction * 6.9f, -4f);
					wheel.netUpdate = true;
				}
			}
			if (SubTimer >= Total(HeaveLens)) {
				EndAttack();
			}
		}

		// ---- half life, leaving, the end ----------------------------------------------------------------------------------------------

		/// <summary>He swears, whistles, and two silver chariots come in from both sides.</summary>
		private void RunRally() {
			Brake(0.75f);
			Fall();
			if (!IsAuthority) {
				return;
			}
			if (Timer == 1f && TargetPlayer != null) {
				Face(TargetPlayer.Center.X);
			}
			if (Timer == ChariotTick) {
				Vector2 middle = (TargetPlayer?.Center ?? NPC.Center) - new Vector2(0f, 10f * 16f);
				for (int side = -1; side <= 1; side += 2) {
					bool came = false;
					for (int k = 0; k < 16 && !came; k++) {                    // from as far as it can on its side; else from the other
						float tiles = ChariotTiles - k % 8 * 5f;
						came = CallElite(ModContent.NPCType<RatChariot>(), EliteTier.Silver, middle + new Vector2((k < 8 ? side : -side) * tiles * 16f, 0f), new Vector2(-side * 5f, 0f));
					}
					if (!came) {                                               // no room anywhere: over his own head
						CallElite(ModContent.NPCType<RatChariot>(), EliteTier.Silver, NPC.Center, new Vector2(-side * 3f, -6f), anywhere: true);
					}
				}
			}
			if (Timer >= RallyTicks) {
				EndAttack(-HalfLifeDowntime / 2);
			}
		}

		/// <summary>He digs himself in and is gone (not killed: no loot). The event calls him back while the night lasts.</summary>
		private void RunLeave() {
			Brake(0.7f);
			Fall();
			if (IsAuthority && Timer >= LeaveTicks) {
				Vanish();
			}
		}

		/// <summary>Head over heels through the air, then flat on his back.</summary>
		private void RunDeath() {
			NPC.noTileCollide = false;
			if (onGround) {
				Brake(0.7f);
			}
			Fall(Timer < DeathFlight ? FlungGravity : Gravity);
		}

		private void Vanish() {
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}
	}
}
