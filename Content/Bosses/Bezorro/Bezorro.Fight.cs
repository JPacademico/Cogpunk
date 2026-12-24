using System;
using Cogpunk.Content.Bosses.Bezorro.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Bezorro.BezorroRigData;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>Bezorro's fight: the downtime between attacks (walking, hovering, dodging) and his attacks.</summary>
	public partial class Bezorro
	{
		/// <summary>His attacks, as <see cref="lastAttack"/> counts them (the counter is the parry's, the stun the shield's).</summary>
		private const int ParryAttack = 0, ZAttack = 1, DashesAttack = 2, FlurryAttack = 3, ShieldAttack = 4, MarksAttack = 5, AttackCount = 6;

		private bool fallThrough;
		private readonly int[] turnOrder = new int[Main.maxPlayers];
		private int turnCount;

		public bool Flying => flying;

		/// <summary>He hurts with his dash's force: the dashes' strokes, the final dash and the marked dashes' strokes.</summary>
		public bool Dashing {
			get {
				if (CurrentPhase == Phase.Dashes) {
					int windup = (int)Step == 0 ? DashFirstWindup : DashWindup;
					return Timer >= windup && Timer < windup + DashTicks;
				}
				if (CurrentPhase == Phase.MarkDash) {
					return MarkStroke((int)Timer, out _, out _);
				}
				return CurrentPhase == Phase.FinalDash && Timer >= PathTelegraph && Timer < PathTelegraph + FinalDashTicks;
			}
		}

		/// <summary>Down through platforms only to follow a target below; a hover that comes down on one lands on it.</summary>
		public override bool? CanFallThroughPlatforms() => fallThrough;

		// --- moving ---

		/// <summary>Something solid (or a platform) under his feet.</summary>
		private bool OnGround() {
			if (NPC.velocity.Y < 0f) {
				return false;
			}
			int y = (int)((NPC.position.Y + NPC.height + 2f) / 16f);
			int x0 = (int)((NPC.position.X + 2f) / 16f), x1 = (int)((NPC.position.X + NPC.width - 2f) / 16f);
			for (int x = x0; x <= x1; x++) {
				if (TileSafety.TryGetTile(x, y, out Tile t) && t.HasTile && !t.IsActuated
					&& (Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType] && !fallThrough)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The walk: towards <paramref name="dir"/> at <paramref name="speed"/>, up one-tile steps, a jump at a wall.</summary>
		private void Walk(int dir, float speed) {
			NPC.noGravity = false;
			float want = dir * speed;
			if (NPC.velocity.X < want) {
				NPC.velocity.X = Math.Min(want, NPC.velocity.X + WalkAccel);
			}
			else if (NPC.velocity.X > want) {
				NPC.velocity.X = Math.Max(want, NPC.velocity.X - WalkAccel);
			}
			Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
			if (IsAuthority && dir != 0 && NPC.collideX && NPC.velocity.Y == 0f) {
				NPC.velocity.Y = -7.5f;
				NPC.netUpdate = true;
			}
		}

		/// <summary>The hover: steered towards <paramref name="spot"/>, a lag and a slow sway (the floaty bosses' feel).</summary>
		private void HoverTo(Vector2 spot, float speed) {
			NPC.noGravity = true;
			Vector2 to = spot - NPC.Center;
			float d = to.Length();
			Vector2 want = d > 1f && float.IsFinite(d) ? to / d * Math.Min(speed, d * 0.06f) : Vector2.Zero;
			NPC.velocity += (want - NPC.velocity) * HoverAccel;
		}

		/// <summary>Stands (or hangs) where he is: the walk slows to a stop, the hover to a hold.</summary>
		private void HoldStill() {
			if (flying) {
				NPC.noGravity = true;
				NPC.velocity *= 0.86f;
			}
			else {
				NPC.noGravity = false;
				NPC.velocity.X *= 0.8f;
			}
		}

		private void Face(Vector2 at) {
			if (Math.Abs(at.X - NPC.Center.X) > 2f) {
				NPC.direction = NPC.spriteDirection = at.X > NPC.Center.X ? 1 : -1;
			}
		}

		/// <summary>After an attack: in the air he keeps flying on his hind wings, on the ground (or a platform) he walks.</summary>
		private void Settle() {
			flying = !OnGround();
			NPC.noGravity = flying;
		}

		// --- the downtime ---

		private void RunIdle() {
			int t = (int)Timer;
			if (IsAuthority && !EnsureTarget()) {
				StartLeave();
				return;
			}
			Player target = TargetPlayer;
			if (target == null) {
				HoldStill();
				return;
			}
			if (dodgeTicks > 0) {
				Dodge();
			}
			else {
				Face(target.Center);
				if (flying) {
					IdleHover(target);
				}
				else {
					IdleWalk(target, t);
				}
				if (IsAuthority) {
					TryDodge();
				}
			}
			if (IsAuthority && t >= DowntimeTicks && dodgeTicks <= 0) {
				StartNextAttack(target);
			}
		}

		private void IdleWalk(Player target, int t) {
			float dx = target.Center.X - NPC.Center.X;
			float dist = Math.Abs(dx);
			int toward = dx >= 0f ? 1 : -1;
			int dir = dist > KeepDistance ? toward : dist < TooClose ? -toward : 0;
			fallThrough = target.Bottom.Y > NPC.Bottom.Y + 32f;
			Walk(dir, dir == -toward ? WalkSpeed * 0.6f : WalkSpeed);
			if (IsAuthority && t > 10 && NPC.velocity.Y == 0f && target.Bottom.Y < NPC.Bottom.Y - TakeoffRise) {
				flying = true;                                      // the target is up high: he takes to the air
				NPC.noGravity = true;
				NPC.velocity.Y = -TakeoffSpeed;
				NPC.netUpdate = true;
			}
		}

		/// <summary>The hover: level with the target, <see cref="KeepDistance"/> off to his own side, swaying; a hover that brings
		/// his feet down on a floor or a platform lands him (he walks again).</summary>
		private void IdleHover(Player target) {
			fallThrough = false;
			int side = NPC.Center.X < target.Center.X ? -1 : 1;
			Vector2 spot = new(target.Center.X + side * KeepDistance + DriftSway * 24f, target.Center.Y - 8f + DriftBob * 10f);
			HoverTo(spot, HoverSpeed);
			if (IsAuthority && Timer > 6f && NPC.velocity.Y >= 0f && OnGround()) {
				flying = false;
				NPC.noGravity = false;
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server, during the downtime: a player's shot that will pass through him within <see cref="DodgeLookAhead"/> ticks
		/// makes him dash aside (away from its line; on the ground a hop to one side), at most once every <see
		/// cref="DodgeCooldown"/> ticks. The players' shots reach the server by vanilla's own sync.</summary>
		private void TryDodge() {
			if (dodgeCooldown > 0) {
				dodgeCooldown--;
				return;
			}
			if (Timer < 8f) {
				return;
			}
			Vector2 centre = NPC.Center;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (!p.friendly || p.hostile || p.damage <= 0 || p.minion || p.sentry || p.npcProj || p.trap || p.ownerHitCheck
					|| p.owner < 0 || p.owner >= Main.maxPlayers || ProjectileID.Sets.IsAWhip[p.type]) {
					continue;
				}
				Vector2 rel = p.Center - centre;
				Vector2 v = p.velocity * (1 + p.extraUpdates) - NPC.velocity;
				float vv = v.LengthSquared();
				if (vv < 9f || rel.LengthSquared() > 900f * 900f) {
					continue;
				}
				float tc = -Vector2.Dot(rel, v) / vv;
				if (tc < 0f || tc > DodgeLookAhead) {
					continue;
				}
				Vector2 closest = rel + v * tc;
				if (closest.LengthSquared() > DodgeRadius * DodgeRadius) {
					continue;
				}
				Vector2 away = -closest;
				if (away.LengthSquared() < 16f) {
					away = new Vector2(-v.Y, v.X);                // dead on: either side of its line
				}
				Vector2 dir = away.SafeNormalize(-Vector2.UnitY);
				if (!flying || OnGround() || dir.Y > -0.35f) {
					float sx = Math.Abs(dir.X) > 0.25f ? Math.Sign(dir.X) : (v.X >= 0f ? -1f : 1f);
					dir = new Vector2(sx * 0.82f, -0.57f);        // launches up into a true winged flying dash, never a ground hop
				}
				flying = true;
				NPC.noGravity = true;
				dodgeVelocity = dir * DodgeSpeed;
				dodgeTicks = DodgeTicks;
				dodgeCooldown = DodgeCooldown;
				NPC.netUpdate = true;
				return;
			}
		}

		/// <summary>Every side: the dodge's winged flying dash (the hind-wings buzz and the violet afterimages trail behind him).</summary>
		private void Dodge() {
			flying = true;
			NPC.noGravity = true;
			float k = Math.Max(0.38f, dodgeTicks / (float)DodgeTicks);
			NPC.velocity = dodgeVelocity * k;
			if (NPC.collideX) {
				dodgeVelocity.X = 0f;
			}
			if (NPC.collideY) {
				dodgeVelocity.Y = 0f;
			}
			if (Math.Abs(dodgeVelocity.X) > 0.5f) {
				NPC.direction = NPC.spriteDirection = dodgeVelocity.X > 0f ? 1 : -1;
			}
			if (!Main.dedServ && dodgeTicks == DodgeTicks) {
				DodgeStarted();
			}
			dodgeTicks--;
		}

		// --- choosing ---

		/// <summary>Server: the next attack, by weight (the shielded charge only after three others), never the one he just used
		/// (user, 2026-12-16: "He also should never use the same attack twice in sequence"): the last one weighs nothing and only
		/// an attack with weight can be picked, so a roll that float rounding leaves unspent keeps the last candidate, never the
		/// last attack (the old roll fell back to the parry there, even after a parry).</summary>
		private void StartNextAttack(Player target) {
			Span<float> weight = stackalloc float[AttackCount];
			float sum = 0f;
			for (int k = 0; k < AttackCount; k++) {
				float w = k == ShieldAttack ? (attacksSinceShield >= 3 ? 0.9f : 0f) : 1f;   // the shielded charge, now and then
				weight[k] = k == lastAttack ? 0f : w;
				sum += weight[k];
			}
			float roll = Main.rand.NextFloat() * sum;
			int pick = -1;
			for (int k = 0; k < AttackCount; k++) {
				if (weight[k] <= 0f) {
					continue;
				}
				pick = k;
				roll -= weight[k];
				if (roll < 0f) {
					break;
				}
			}
			if (pick < 0) {
				pick = lastAttack == ParryAttack ? ZAttack : ParryAttack;   // never reached: four attacks always weigh 1
			}
			lastAttack = (byte)pick;
			attacksSinceShield = pick == ShieldAttack ? (byte)0 : (byte)Math.Min(255, attacksSinceShield + 1);
			Step = 0f;
			dodgeTicks = 0;
			fallThrough = false;
			Face(target.Center);
			switch (pick) {
				case ParryAttack:
					ChangeState((int)Phase.Parry);
					break;
				case ZAttack:
					ChangeState((int)Phase.ZCharge);
					break;
				case DashesAttack:
					ChangeState((int)Phase.Dashes);
					break;
				case FlurryAttack:
					BuildTurnOrder();
					ChangeState((int)Phase.Flurry);
					break;
				case MarksAttack:
					BuildTurnOrder();
					pathCount = 1;                                      // the old path's points never show as marks
					path[0] = NPC.Center;
					ChangeState((int)Phase.Marking);
					break;
				default:
					ChangeState((int)Phase.Shield);
					break;
			}
		}

		private void EndAttack() {
			shieldLife = 0;
			dodgeTicks = 0;
			Settle();
			if (IsAuthority) {
				NPC.netUpdate = true;
			}
			ChangeState((int)Phase.Idle);
		}

		// --- 1: the parry ---

		private void RunParry() {
			int t = (int)Timer;
			HoldStill();
			if (t < ParryRaise && TargetPlayer != null) {
				Face(TargetPlayer.Center);
			}
			if (IsAuthority && t >= ParryRaise + ParryWindow + ParryLower) {
				EndAttack();
			}
		}

		/// <summary>The counter: a quick draw and a heavy slash wave at whoever struck the guard (the slow motion and the clang
		/// play on every side as it starts: <see cref="PhaseEntered"/>).</summary>
		private void RunCounter() {
			int t = (int)Timer;
			HoldStill();
			Player striker = counterTarget < Main.maxPlayers && Main.player[counterTarget].active && !Main.player[counterTarget].dead
				? Main.player[counterTarget] : TargetPlayer;
			if (striker != null && t <= CounterWindup) {
				Face(striker.Center);
			}
			if (IsAuthority && t == CounterWindup && striker != null) {
				SpawnSlash(striker.Center, CounterDamage, CounterSlashSpeed, BezorroSlash.Counter, R.Steep + 1);
			}
			if (IsAuthority && t >= CounterWindup + CounterRecover) {
				EndAttack();
			}
		}

		// --- 2: the Z ---

		private void RunZCharge() {
			int t = (int)Timer;
			HoldStill();
			Player target = TargetPlayer;
			if (IsAuthority && t == 1) {
				BuildZPath(target);
				NPC.netUpdate = true;
			}
			if (target != null && t < 4) {
				Face(target.Center);
			}
			if (t >= ZChargeTicks) {
				if (pathCount >= 2) {
					Blink(path[pathCount - 1], path[pathCount - 2]);    // every side, from the synced path: no lag to see it
				}
				if (IsAuthority) {
					SpawnCut(ZDamage, ZCutTicks);
					ChangeState((int)Phase.ZCut);
				}
			}
		}

		private void RunZCut() {
			int t = (int)Timer;
			HoldStill();
			if (IsAuthority && t >= ZHoldTicks + ZSheatheTicks) {
				EndAttack();
			}
		}

		/// <summary>Server: a Z from where he stands, its middle stroke through the target: the top stroke past the target, the
		/// diagonal back down (or up) through it, the bottom stroke past it again, each stroke clipped where he would meet a wall.</summary>
		private void BuildZPath(Player target) {
			Vector2 b = NPC.Center;
			Vector2 tc = target?.Center ?? b + new Vector2(NPC.direction * 160f, 0f);
			float dx = tc.X - b.X;
			int dir = dx >= 0f ? 1 : -1;
			float w = MathHelper.Clamp(Math.Abs(dx) * 2f, ZWidthMin, ZWidthMax);
			float dy = tc.Y - b.Y;
			float h;
			if (Math.Abs(dy) > 48f) {
				h = Math.Sign(dy) * MathHelper.Clamp(Math.Abs(dy) * 2f, ZHeightMin, ZHeightMax);
			}
			else {
				float down = Vector2.Distance(b, Clip(b, b + new Vector2(0f, ZHeightMin)));
				h = down >= ZHeightMin - 8f ? ZHeightMin : -ZHeightMin;
			}
			path[0] = b;
			path[1] = Clip(path[0], b + new Vector2(dir * w, 0f));
			path[2] = Clip(path[1], new Vector2(b.X, b.Y + h));
			path[3] = Clip(path[2], path[2] + new Vector2(dir * w, 0f));
			pathCount = 4;
		}

		/// <summary>Server: the farthest point on the way from <paramref name="from"/> to <paramref name="to"/> where his body fits
		/// (vanilla's solid collision: blocks, not platforms), in 4 px steps (a bounded march) inside the world.</summary>
		private Vector2 Clip(Vector2 from, Vector2 to) {
			Vector2 d = to - from;
			float len = d.Length();
			if (!(len > 1f) || !float.IsFinite(len)) {
				return from;
			}
			Vector2 step = d / len * 4f;
			int steps = Math.Min(400, (int)(len / 4f));
			Vector2 half = new(NPC.width * 0.5f, NPC.height * 0.5f);
			Vector2 last = from;
			float minX = 41f * 16f, minY = 41f * 16f, maxX = (Main.maxTilesX - 42) * 16f, maxY = (Main.maxTilesY - 42) * 16f;
			for (int k = 1; k <= steps; k++) {
				Vector2 p = from + step * k;
				if (p.X < minX || p.Y < minY || p.X > maxX || p.Y > maxY || Collision.SolidCollision(p - half, NPC.width, NPC.height)) {
					return last;
				}
				last = p;
			}
			return Collision.SolidCollision(to - half, NPC.width, NPC.height) ? last : to;
		}

		/// <summary>He is at <paramref name="end"/> in an instant, his back to where he came from (every side; the server syncs).</summary>
		private void Blink(Vector2 end, Vector2 from) {
			NPC.Center = end;
			NPC.velocity = Vector2.Zero;
			NPC.direction = NPC.spriteDirection = end.X >= from.X ? 1 : -1;
			if (IsAuthority) {
				NPC.netUpdate = true;
			}
		}

		// --- 3: three dashes ---

		private void RunDashes() {
			int k = (int)Step;
			int windup = k == 0 ? DashFirstWindup : DashWindup;
			int t = (int)Timer;
			Player target = TargetPlayer;
			if (t < windup) {
				HoldStill();
				if (target != null) {
					Face(target.Center);
				}
				if (IsAuthority && t == windup - 6 && target != null) {
					dashDir = (target.Center + target.velocity * 6f - NPC.Center).SafeNormalize(new Vector2(NPC.direction, 0f));
					NPC.netUpdate = true;
				}
				return;
			}
			if (t < windup + DashTicks) {
				NPC.noGravity = true;
				if (t == windup) {
					// 0.72.0 (user: "also fix bezorro slow ground dashes"): his middle is higher than a player's, so on a floor he aimed down
					// at them and the floor braked the stroke to 4 px a tick; a stroke from a floor now runs along it
					bool level = dashDir.Y > 0f && OnGround();
					NPC.velocity = level ? new Vector2(dashDir.X >= 0f ? DashSpeed : -DashSpeed, 0f) : dashDir * DashSpeed;
					Face(NPC.Center + dashDir * 16f);
					if (!Main.dedServ) {
						DashStarted();
					}
				}
				else if (NPC.collideY && NPC.oldVelocity.Y > 0f && Math.Abs(dashDir.X) > DashSlide) {
					NPC.velocity = new Vector2(Math.Sign(dashDir.X) * DashSpeed, 0f);   // down onto a floor: on along it
				}
				else if (NPC.collideX || NPC.collideY) {
					NPC.velocity *= 0.3f;                            // a wall, a ceiling or a stroke straight down: it stops there
				}
				if (NPC.velocity.Y == 0f) {
					Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
				}
				return;
			}
			NPC.noGravity = true;
			NPC.velocity *= 0.8f;
			if (!IsAuthority || t < windup + DashTicks + DashRecover) {
				return;
			}
			if (k + 1 < Dashes) {
				ChangeState((int)Phase.Dashes);
				Step = k + 1;
			}
			else {
				EndAttack();
			}
		}

		// --- 4: the flurry ---

		/// <summary>Server: the players in the fight in a shuffled order, so each slash (or mark) goes at another one ("each
		/// targeting a different player if possible").</summary>
		private void BuildTurnOrder() {
			turnCount = 0;
			foreach (Player p in Main.ActivePlayers) {
				if (CanTarget(p) && turnCount < turnOrder.Length) {
					turnOrder[turnCount++] = p.whoAmI;
				}
			}
			for (int i = turnCount - 1; i > 0; i--) {
				int j = Main.rand.Next(i + 1);
				(turnOrder[i], turnOrder[j]) = (turnOrder[j], turnOrder[i]);
			}
		}

		/// <summary>Server: the player whose turn <paramref name="turn"/> is (round the shuffled order; the target when none is left).</summary>
		private Player TurnTarget(int turn) {
			if (turnCount > 0) {
				int who = turnOrder[turn % turnCount];
				if (who >= 0 && who < Main.maxPlayers && Main.player[who].active && !Main.player[who].dead) {
					return Main.player[who];
				}
			}
			return TargetPlayer;
		}

		private void RunFlurry() {
			int t = (int)Timer;
			HoldStill();
			if (t < FlurryDraw) {
				if (TargetPlayer != null) {
					Face(TargetPlayer.Center);
				}
				return;
			}
			int local = t - FlurryDraw;
			int shot = local / FlurryEvery;
			int phase = local % FlurryEvery;
			if (shot < FlurryShots) {
				if (IsAuthority) {
					Step = shot;
					Player aim = TurnTarget(shot);
					if (aim != null && phase <= FlurryWindup) {
						Face(aim.Center);
					}
					if (phase == FlurryWindup && aim != null) {
						SpawnSlash(aim.Center, SlashDamage, FlurrySlashSpeed, BezorroSlash.Flurry, (shot % 2 == 0 ? R.Steep : R.Flat) + 1);
					}
				}
				return;
			}
			if (IsAuthority && local >= FlurryShots * FlurryEvery + FlurryEnd) {
				EndAttack();
			}
		}

		/// <summary>Server: a slash wave from the tip of the blade in <paramref name="frame"/> of his sheets (his middle when the tip is in a
		/// wall) at <paramref name="at"/>.</summary>
		private void SpawnSlash(Vector2 at, int expertDamage, float speed, float kind, int frame) {
			Vector2 origin = NPC.Bottom + new Vector2(R.TipX[frame] * -NPC.spriteDirection, R.TipY[frame] + 2f);
			if (!Collision.CanHitLine(NPC.Center, 1, 1, origin, 1, 1)) {
				origin = NPC.Center;
			}
			Vector2 v = (at - origin).SafeNormalize(new Vector2(NPC.spriteDirection, 0f)) * speed;
			int damage = ExpertStats.HostileProjectile(NPC, expertDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), origin, v, ModContent.ProjectileType<BezorroSlash>(), damage, 3f, out _,
				ai0: kind);
		}

		// --- 6: the shield and the final dash ---

		private void RunShield() {
			int t = (int)Timer;
			HoldStill();
			if (TargetPlayer != null && t < ShieldDraw) {
				Face(TargetPlayer.Center);
			}
			if (IsAuthority && t == ShieldDraw) {
				shieldMax = shieldLife = Math.Max(1, (int)(NPC.lifeMax * ShieldFraction));
				NPC.netUpdate = true;
			}
			if (IsAuthority && t >= ShieldDraw + ShieldChargeTicks && shieldLife > 0) {
				shieldLife = 0;
				BuildDashPath();
				if (pathCount < 2) {
					EndAttack();
					return;
				}
				ChangeState((int)Phase.FinalDash);
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server: the shield broke ("if the shield is broken then he gets stuned for 2 seconds and cancels the
		/// attack"): he drops out of the charge.</summary>
		private void BreakShield() {
			shieldLife = 0;
			flying = false;
			NPC.noGravity = false;
			ChangeState((int)Phase.Stunned);
		}

		private void RunStunned() {
			flying = false;
			NPC.noGravity = false;
			NPC.velocity.X *= 0.88f;
			if (IsAuthority && Timer >= StunTicks) {
				EndAttack();
			}
		}

		/// <summary>Server: "a almost instant dash that goes trhough all player on the fight (dinamic pathing)": from him to the
		/// nearest player in the fight, then the nearest of those left, and so on, then on past the last by <see
		/// cref="PathOvershoot"/>, each leg clipped at walls (so he never passes through one); his body runs through theirs, his
		/// feet level with theirs.</summary>
		private void BuildDashPath() {
			pathCount = 0;
			path[pathCount++] = NPC.Center;
			Span<bool> used = stackalloc bool[Main.maxPlayers];
			Vector2 cur = NPC.Center;
			while (pathCount < MaxPathPoints - 1) {
				int best = -1;
				float bestD = float.MaxValue;
				foreach (Player p in Main.ActivePlayers) {
					if (used[p.whoAmI] || !CanTarget(p)) {
						continue;
					}
					float d = Vector2.DistanceSquared(cur, p.Center);
					if (d < bestD) {
						bestD = d;
						best = p.whoAmI;
					}
				}
				if (best < 0) {
					break;
				}
				used[best] = true;
				Player hit = Main.player[best];
				// his body through theirs, his feet level with theirs (aimed at their middle, his taller body would dip into the
				// floor under a player standing on it and the clip would stop him there)
				Vector2 next = Clip(cur, new Vector2(hit.Center.X, hit.Bottom.Y - NPC.height * 0.5f));
				if (Vector2.DistanceSquared(next, cur) > 16f) {
					path[pathCount++] = next;
					cur = next;
				}
			}
			if (pathCount >= 2) {
				Vector2 dir = (path[pathCount - 1] - path[pathCount - 2]).SafeNormalize(new Vector2(NPC.direction, 0f));
				Vector2 end = Clip(cur, cur + dir * PathOvershoot);
				if (Vector2.DistanceSquared(end, cur) > 16f) {
					path[pathCount++] = end;
				}
			}
		}

		private float PathLength() {
			float len = 0f;
			for (int k = 1; k < pathCount; k++) {
				len += Vector2.Distance(path[k - 1], path[k]);
			}
			return len;
		}

		/// <summary>The point <paramref name="distance"/> px along the path (its end past the end).</summary>
		private Vector2 PointAlong(float distance) {
			for (int k = 1; k < pathCount; k++) {
				float seg = Vector2.Distance(path[k - 1], path[k]);
				if (distance <= seg && seg > 0f) {
					return Vector2.Lerp(path[k - 1], path[k], distance / seg);
				}
				distance -= seg;
			}
			return pathCount > 0 ? path[pathCount - 1] : NPC.Center;
		}

		private void RunFinalDash() {
			int t = (int)Timer;
			if (t < PathTelegraph) {
				HoldStill();
				return;
			}
			if (t < PathTelegraph + FinalDashTicks) {
				NPC.noGravity = true;
				NPC.velocity = Vector2.Zero;
				if (pathCount >= 2) {
					float along = PathLength() * (t - PathTelegraph + 1) / FinalDashTicks;
					Vector2 at = PointAlong(along);
					Vector2 prev = NPC.Center;
					NPC.Center = at;
					Face(at + (at - prev));
				}
				if (t == PathTelegraph) {
					if (IsAuthority) {
						SpawnCut(FinalDamage, FinalDashTicks + 4);
					}
					if (!Main.dedServ) {
						FinalDashStarted();
					}
				}
				return;
			}
			HoldStill();
			if (IsAuthority && t >= PathTelegraph + FinalDashTicks + FinalHold + FinalSheathe) {
				EndAttack();
			}
		}

		/// <summary>Server: the cut along the path (the Z or the final dash), <paramref name="ticks"/> long; with a <paramref
		/// name="segment"/> (1 or more) only along that leg, from point <c>segment - 1</c> to point <c>segment</c> (a marked
		/// stroke).</summary>
		private void SpawnCut(int expertDamage, int ticks, int segment = 0) {
			if (pathCount < 2 || segment < 0 || segment >= pathCount) {
				return;
			}
			int damage = ExpertStats.HostileProjectile(NPC, expertDamage);
			Vector2 at = segment > 0 ? path[segment - 1] : path[0];
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at, Vector2.Zero, ModContent.ProjectileType<BezorroCut>(), damage, 6f, out _,
				ai0: NPC.whoAmI, ai1: ticks, ai2: segment);
		}

		// --- 7: the marked dashes ---

		/// <summary>
		/// Every side: the slow motion's <see cref="MarkSlowTicks"/> (it starts with the phase, <see cref="PhaseEntered"/>, round the
		/// whole arena). He keeps full speed in it, being the one who slowed it (<see cref="SlowMotion.ExemptNPC"/>, renewed every
		/// tick), and holds his draw stance where he stands; the server sets a numbered mark next to a player every <see
		/// cref="MarkEvery"/> ticks from <see cref="MarkFirst"/> (<see cref="PlaceMark"/>), so the players watch the four strokes
		/// being laid out in the slowed moment. The path holds his spot, then the marks (synced with each one).
		/// </summary>
		private void RunMarking() {
			int t = (int)Timer;
			SlowMotion.ExemptNPC(NPC.whoAmI, 2);
			NPC.velocity = Vector2.Zero;
			NPC.noGravity = true;
			if (IsAuthority && t == 1) {
				flying = !OnGround();                                   // stopped in the air: his wings hold him there
				pathCount = 1;
				path[0] = NPC.Center;
				NPC.netUpdate = true;
			}
			int local = t - MarkFirst;
			if (IsAuthority && local >= 0 && local % MarkEvery == 0 && local / MarkEvery < Marks) {
				PlaceMark(local / MarkEvery);
			}
			if (pathCount >= 2) {
				FaceAlong(path[0], path[1]);                          // his first stroke
			}
			else if (TargetPlayer != null) {
				Face(TargetPlayer.Center);
			}
			if (IsAuthority && t > MarkSlowTicks) {
				if (pathCount < 2) {
					EndAttack();                                       // nobody to mark (everyone left or died)
					return;
				}
				ChangeState((int)Phase.MarkDash);
			}
		}

		/// <summary>
		/// Server: mark <paramref name="index"/> (0-3) "next to players": round the next player in the shuffled order (round them
		/// all with more players), <see cref="MarkCandidates"/> spots evenly round the spot his body would stand beside them (his feet
		/// level with theirs, as the final dash aims), each <see cref="MarkNearMin"/>-<see cref="MarkNearMax"/> away and clipped where
		/// his body would meet a block. The best spot is spread from every earlier point (up to <see cref="MarkSpacing"/>: the numbers
		/// never pile up), its stroke cuts the player where they stand (his body passes through them: <see
		/// cref="BezorroCut.SweepHits"/>), it isn't cut short by a wall and doesn't double back along the last stroke; a little
		/// randomness breaks ties, so the shape changes every time (stars, zigzags, triangles round them). The marks follow the
		/// players as they move in the slow motion. A bounded search: 12 clipped marches.
		/// </summary>
		private void PlaceMark(int index) {
			if (pathCount < 1 || pathCount >= MaxPathPoints) {
				return;
			}
			Player p = TurnTarget(index);
			if (p == null) {
				return;
			}
			Vector2 from = path[pathCount - 1];
			Vector2 spot = new(p.Center.X, p.Bottom.Y - NPC.height * 0.5f);
			Vector2 half = new(NPC.width * 0.5f, NPC.height * 0.5f);
			Rectangle body = p.Hitbox;
			Vector2 back = pathCount >= 2 ? (path[pathCount - 2] - from).SafeNormalize(Vector2.Zero) : Vector2.Zero;
			float start = Main.rand.NextFloat(MathHelper.TwoPi);
			bool found = false;
			Vector2 best = from;
			float bestScore = float.MinValue;
			for (int c = 0; c < MarkCandidates; c++) {
				float angle = start + c * MathHelper.TwoPi / MarkCandidates;
				float reach = Main.rand.NextFloat(MarkNearMin, MarkNearMax);
				Vector2 want = spot + new Vector2(MathF.Cos(angle), MathF.Sin(angle)) * reach;
				Vector2 at = Clip(from, want);
				float stroke = Vector2.Distance(from, at);
				if (!(stroke >= MarkMinStroke) || !MathSafety.IsFinite(at)) {
					continue;
				}
				float spread = MarkSpacing;
				for (int k = 0; k < pathCount; k++) {
					spread = Math.Min(spread, Vector2.Distance(at, path[k]));
				}
				float score = spread - 0.5f * Vector2.Distance(at, want) + Main.rand.NextFloat(10f);
				if (BezorroCut.SweepHits(from, at, body, half)) {
					score += 60f;                                     // it cuts them where they stand
				}
				if (Vector2.Dot((at - from) / stroke, back) > 0.9f) {
					score -= 40f;                                     // straight back along the last stroke
				}
				if (score > bestScore) {
					bestScore = score;
					best = at;
					found = true;
				}
			}
			if (!found) {
				return;                                               // nowhere to go from here (walled in): one stroke less
			}
			path[pathCount++] = best;
			NPC.netUpdate = true;
		}

		/// <summary>Is the marked dash's timer <paramref name="t"/> inside a stroke? Then <paramref name="stroke"/> is its number
		/// (0-based: from point <c>stroke</c> to point <c>stroke + 1</c>) and <paramref name="into"/> its tick.</summary>
		private bool MarkStroke(int t, out int stroke, out int into) {
			int local = t - MarkDashWindup;
			stroke = local >= 0 ? local / MarkDashEvery : -1;
			into = local >= 0 ? local % MarkDashEvery : -1;
			return local >= 0 && stroke < pathCount - 1 && into < MarkDashTicks;
		}

		/// <summary>
		/// Every side, from the synced path and timer: <see cref="MarkDashWindup"/> ticks after the world is back to speed he
		/// crosses to mark 1 in <see cref="MarkDashTicks"/> ticks, then to each next mark <see cref="MarkDashEvery"/> ticks after
		/// the last stroke began ("0.3 seconds between dashes"), in straight lines; each stroke's cut (the server's) hurts every
		/// player on its leg. Between strokes he hangs at the mark he reached (his wings out when it is in the air), turning to the
		/// next one just before it; after the last he holds the cut, then sheathes.
		/// </summary>
		private void RunMarkDash() {
			int t = (int)Timer;
			if (t < 12) {
				SlowMotion.ExemptNPC(NPC.whoAmI, 2);                   // a client's slow motion may end a tick or two after the server's
			}
			NPC.velocity = Vector2.Zero;
			NPC.noGravity = true;
			int strokes = pathCount - 1;
			if (strokes < 1) {
				if (IsAuthority) {
					EndAttack();
				}
				return;
			}
			if (MarkStroke(t, out int k, out int into)) {
				Vector2 a = path[k], b = path[k + 1];
				NPC.Center = Vector2.Lerp(a, b, (into + 1f) / MarkDashTicks);
				FaceAlong(a, b);
				if (into == 0) {
					if (IsAuthority) {
						SpawnCut(MarkDamage, MarkDashTicks + MarkCutLinger, k + 1);
					}
					if (!Main.dedServ) {
						MarkStrokeStarted(k);
					}
				}
				if (into == MarkDashTicks - 1) {
					flying = !OnGround();                              // a mark in the air: he hangs there on his wings
					if (!Main.dedServ) {
						MarkReached(k + 1);
					}
				}
				return;
			}
			int local = t - MarkDashWindup;
			if (local < 0) {
				FaceAlong(path[0], path[1]);
				return;
			}
			if (k + 1 < strokes && into >= MarkDashEvery - 3) {
				FaceAlong(path[k + 1], path[k + 2]);                  // turning to the next mark
			}
			if (IsAuthority && local >= MarkDashEnd(strokes)) {
				EndAttack();
			}
		}

		/// <summary>The marked dash's last tick (counted from its first stroke) for <paramref name="strokes"/> strokes.</summary>
		private static int MarkDashEnd(int strokes) => (strokes - 1) * MarkDashEvery + MarkDashTicks + MarkHold + MarkSheathe;

		/// <summary>Faces along the line from <paramref name="a"/> to <paramref name="b"/> (unchanged for a vertical one).</summary>
		private void FaceAlong(Vector2 a, Vector2 b) {
			if (Math.Abs(b.X - a.X) > 2f) {
				NPC.direction = NPC.spriteDirection = b.X > a.X ? 1 : -1;
			}
		}

		/// <summary>The path's points for its cut and its drawing (the Z, the final dash, the intro's stroke).</summary>
		internal int CopyPath(Span<Vector2> into) {
			int n = Math.Min(pathCount, into.Length);
			for (int k = 0; k < n; k++) {
				into[k] = path[k];
			}
			return n;
		}

		internal int PathCount => pathCount;

		/// <summary>His body's half-size (game px): what a marked stroke sweeps along its leg.</summary>
		internal Vector2 BodyHalf => new(NPC.width * 0.5f, NPC.height * 0.5f);

		internal Vector2 PathPoint(int k) => k >= 0 && k < pathCount ? path[k] : NPC.Center;
	}
}
