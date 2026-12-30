using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Nagas.NagaRigData;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// Naga Mage (0.37.0, user: "no contact damage, can target from afar and behind walls like dungeon skeleton mages) that when
	/// the player is far it conjures lightning orbs that shoot a sequence of 3 lightning rays ... after a small delay, conjures
	/// barriers (can be destroied with damage, or vanish after 8 seconds) to block players when they get close (30 blocks
	/// distance), shield other enemies (can only be used one) with a lightning shield that adds 80 contact damage to the enemy and
	/// a 700 health shield").
	/// <para>It keeps its distance: it walks back while its target is within <see cref="BarrierRange"/> and nothing stands
	/// between them, closes in past <see cref="ApproachRange"/>, and stops between. It needs no line of sight (the dungeon's
	/// casters don't). Its casts, all <see cref="CastTicks"/> long with the conjuring at <see cref="ConjureTick"/>:</para>
	/// <list type="bullet">
	/// <item><b>Lightning orb</b> (target beyond <see cref="BarrierRange"/>, within <see cref="SightRange"/>; at most <see
	/// cref="MaxOrbs"/> of its orbs at once, <see cref="OrbCooldown"/> apart): <see cref="NagaLightningOrb"/> charges, then fires
	/// three rays through walls, each after a 20-tick aim line.</item>
	/// <item><b>Barrier</b> (target within <see cref="BarrierRange"/>, one at a time, <see cref="BarrierCooldown"/> after it
	/// falls): <see cref="NagaBarrier"/>, floor to ceiling, between it and its target.</item>
	/// <item><b>Lightning shield</b>, once in its life ("can only be used one", read as once): <see cref="NagaShield"/> round the
	/// nearest other Naga within <see cref="BarrierRange"/> (any enemy until 0.38.0: the others are the Nagas' rivals now),
	/// never itself, a boss or a body part.</item>
	/// </list>
	/// <para>The feud (0.38.0, <see cref="NagaFeud"/>): with no player near it fights the nearest other enemy, keeping <see
	/// cref="RivalKeepAway"/> to <see cref="RivalApproach"/> from it and casting orbs at it at any range in sight (the barrier is for
	/// players only); its rays hurt every rival they pass through.</para>
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the shield spent, <c>ai[3]</c> the rival (synced); the server
	/// targets, decides and conjures (through <see cref="SafeSpawn"/>); every side walks from the synced state.</para>
	/// </summary>
	public class NagaMage : NagaBase
	{
		private enum Phase { Walk, CastOrb, CastBarrier, CastShield }

		// Expert. 0.94.0 (user: "buff the enemies of the area ... to match the progression level", the ruins opening after all four mechanical bosses): between what an eclipse brings at that stage (the Reaper, the
		// Vampire: 1400-1500 life, 22-24 defense, 160 by touch) and the Dungeon after Plantera (Bone Lee: 2000, 42, 180). 1280 / 34, rays of 112 until then
		public const int Life = 1650, Defense = 38;
		public const float KnockbackResist = 0.45f;
		public const float WalkSpeed = 1.3f, WalkAccel = 0.08f, JumpSpeed = 7.5f;
		public const float BarrierRange = 30f * 16f;                     // "when they get close (30 blocks distance)"
		public const float ApproachRange = 46f * 16f;
		public const float SightRange = 70f * 16f;
		public const int CastTicks = 36, ConjureTick = 15;
		public const int OrbCooldown = 200, MaxOrbs = 2;
		public const int BarrierCooldown = 420;
		public const int ShieldCheckTicks = 30;
		public const int RayDamage = 130;                                 // Expert, per ray
		public const float OrbAhead = 30f, OrbAbove = 44f;              // the orb, from the casting hand: clear of the snout
		public const float RivalKeepAway = 12f * 16f, RivalApproach = 25f * 16f;   // my calls: its spacing from a rival enemy (the feud)
		public const float SpawnWeightRuins = 0.6f;

		private static Asset<Texture2D> far, near, glow;
		private int orbCooldown = 60, barrierCooldown;                   // the server's clocks
		private int barrier = -1;

		protected override ref Asset<Texture2D> FarField => ref far;
		protected override ref Asset<Texture2D> NearField => ref near;
		protected override ref Asset<Texture2D> GlowField => ref glow;
		protected override float SpawnWeight => SpawnWeightRuins;

		private Phase CurrentPhase => (Phase)State;
		private ref float ShieldSpent => ref NPC.ai[2];

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			// Terraria otherwise skips Expert and Master scaling for NPCs with no contact damage.
			NPCID.Sets.NeedsExpertScaling[Type] = true;
		}

		public override void SetDefaults() {
			BaseDefaults(Life, 0, Defense, KnockbackResist);
			NPC.value = 1300f;
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;   // "no contact damage"

		protected override void UpdateState() {
			TickAge();
			Retarget();
			AimTarget target = ChooseAim();                               // a player near, else a rival enemy (the feud), else its player
			float dx = target.Valid ? target.Center.X - NPC.Center.X : 0f;
			int dir = target.Valid ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			float dist = target.Valid ? Vector2.Distance(target.Center, NPC.Center) : float.MaxValue;
			if (IsAuthority) {
				if (orbCooldown > 0) {
					orbCooldown--;
				}
				if (barrier >= 0 && !NagaBarrier.Alive(barrier, NPC.whoAmI)) {
					barrier = -1;
					barrierCooldown = BarrierCooldown;
				}
				if (barrier < 0 && barrierCooldown > 0) {
					barrierCooldown--;
				}
			}
			switch (CurrentPhase) {
				case Phase.CastOrb:
				case Phase.CastBarrier:
				case Phase.CastShield:
					Run(0, 0f, WalkAccel * 3f, JumpSpeed);
					Face(dir);
					if (Timer == ConjureTick) {
						Conjure(target, dir, dist);
					}
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item8 with { Pitch = 0.2f, Volume = 0.6f, MaxInstances = 3 }, NPC.Center);
					}
					if (IsAuthority && Timer >= CastTicks) {
						ChangeState((int)Phase.Walk);
					}
					break;
				default:
					int move = 0;
					if (target.Valid) {
						if (dist < (target.IsPlayer ? BarrierRange : RivalKeepAway) && !(barrier >= 0)) {
							move = -dir;                                  // too close and nothing between: back off
						}
						else if (dist > (target.IsPlayer ? ApproachRange : RivalApproach)) {
							move = dir;
						}
					}
					Run(move, WalkSpeed, WalkAccel, JumpSpeed);
					if (Math.Abs(NPC.velocity.X) > 0.2f && move != 0) {
						Face(move);
					}
					else {
						Face(dir);
					}
					if (IsAuthority && target.Valid && Grounded && Timer > 20f) {
						Decide(target, dist);
					}
					break;
			}
		}

		/// <summary>Server: the next cast, if one is due: the shield (once), a barrier (close: players only), an orb (far; at a rival
		/// enemy at any range within sight: <see cref="NagaFeud"/>).</summary>
		private void Decide(AimTarget target, float dist) {
			if (ShieldSpent == 0f && Timer % ShieldCheckTicks == 0f && FindAlly() >= 0) {
				ChangeState((int)Phase.CastShield);
				return;
			}
			if (target.IsPlayer && dist < BarrierRange && barrier < 0 && barrierCooldown <= 0) {
				ChangeState((int)Phase.CastBarrier);
				return;
			}
			if ((!target.IsPlayer || dist >= BarrierRange) && dist <= SightRange && orbCooldown <= 0 && OrbsAlive() < MaxOrbs) {
				ChangeState((int)Phase.CastOrb);
			}
		}

		/// <summary>The cast's moment (every side for the looks; the server conjures).</summary>
		private void Conjure(AimTarget target, int dir, float dist) {
			Vector2 hand = CastHand(dir);
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item94 with { Pitch = 0.3f, Volume = 0.6f, MaxInstances = 4 }, hand);
				NagaEffects.Sparks(hand, 8, 3f);
			}
			if (!IsAuthority) {
				return;
			}
			switch (CurrentPhase) {
				case Phase.CastOrb:
					if (target.Valid) {
						Vector2 at = hand + new Vector2(dir * OrbAhead, -OrbAbove);
						SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at, Vector2.Zero, ModContent.ProjectileType<NagaLightningOrb>(),
							ExpertStats.HostileProjectile(NPC, RayDamage), 0f, out _, Main.myPlayer, NagaLightningOrb.EncodeTarget(target),
							NagaLightningOrb.NoAim);
						orbCooldown = OrbCooldown;
					}
					break;
				case Phase.CastBarrier:
					if (target.IsPlayer) {
						float gap = Math.Clamp(Math.Abs(target.Center.X - NPC.Center.X) * 0.5f, 3f * 16f, 7f * 16f);
						if (NagaBarrier.TryRaise(NPC, NPC.Center.X + dir * gap, out int index)) {
							barrier = index;
						}
						else {
							barrierCooldown = 60;                         // nowhere to stand it: try again soon
						}
					}
					break;
				case Phase.CastShield:
					int ally = FindAlly();
					if (ally >= 0 && NagaShield.TryRaise(NPC, Main.npc[ally])) {
						ShieldSpent = 1f;
						NPC.netUpdate = true;
					}
					break;
			}
		}

		/// <summary>The casting hand in world space (rig data, mirrored when it faces right).</summary>
		private Vector2 CastHand(int dir) => NPC.Bottom + new Vector2(R.CastHandX * -dir, R.CastHandY);   // the art faces left

		private int OrbsAlive() {
			int type = ModContent.ProjectileType<NagaLightningOrb>(), count = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == type && Vector2.DistanceSquared(p.Center, NPC.Center) < 30f * 16f * 30f * 16f) {
					count++;
				}
			}
			return count;
		}

		/// <summary>Server: the nearest other Naga within <see cref="BarrierRange"/> to shield, or -1. Nagas only since 0.38.0: the
		/// other enemies are their rivals now (<see cref="NagaFeud"/>), and a shield on one would guard it from the Nagas.</summary>
		private int FindAlly() {
			int best = -1;
			float bestD = BarrierRange * BarrierRange;
			foreach (NPC other in Main.ActiveNPCs) {
				if (!NagaSystem.IsNaga(other.type) || other.whoAmI == NPC.whoAmI || !NagaShield.CanGuard(other)) {
					continue;
				}
				float d = Vector2.DistanceSquared(other.Center, NPC.Center);
				if (d <= bestD) {
					bestD = d;
					best = other.whoAmI;
				}
			}
			return best;
		}

		protected override int PickFrame() {
			if (CurrentPhase != Phase.Walk) {
				return R.Action + Math.Clamp((int)(Timer * R.ActionFrames / (float)CastTicks), 0, R.ActionFrames - 1);
			}
			return WalkFrame();
		}
	}
}
