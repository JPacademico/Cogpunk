using System;
using Cogpunk.Content.Bosses.TarTyrant.NPCs;
using Cogpunk.Content.Bosses.TarTyrant.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.TarTyrant.TarTyrantRigData;

namespace Cogpunk.Content.Bosses.TarTyrant
{
	/// <summary>
	/// Tar Tyrant's attacks, server-side: the timings here also drive the pose (<see cref="ResolveFrame"/>), so the
	/// wind-ups the players read are the same ticks the attacks fire on.
	/// </summary>
	public partial class TarTyrant
	{
		// burp
		public const int BurpTick = 48, BurpTicks = 84;
		public const int BurpFrame = 5;                    // the frame its jaws are widest
		public const int Bubbles = 3, MaxBubbles = 9;

		// spit
		public const int SpitTick = 36, SpitTicks = 66;
		public const int SpitFrame = 3;
		public const int Globs = 3;
		public const float GlobFlightTicks = 40f;
		public const float GlobSpread = 5f * 16f;

		public const int MeltFrameTicks = 3;
		public const int MeltGoneTick = 18;                // from here it is under the tar
		public const int MeltUnderTick = 24;               // fully under: the spot is picked
		public const int MeltUnderTicks = 60;
		public const int MeltLeadTicks = 60;
		public const float MaxLead = 30f * 16f;
		public const int RiseFrameTicks = 4;
		public const int RiseSolidTick = 12;               // the fourth rise frame: its bones are out, it hurts and can be hurt
		public const int MeltRiseTick = MeltUnderTick + MeltUnderTicks;
		public const int MeltTicks = MeltRiseTick + R.RiseFrames * RiseFrameTicks;

		// summon
		public const int SummonFieldTick = 30, SummonPlungeTick = 72, SummonEruptTick = 78, SummonTicks = 130;
		public const int SpikeHalfCount = 11;              // 23 stretches of 6 bones: 69 tiles each way covers the screen
		public const float SpikeSpacing = TarTyrantBoneSpike.Bones * TarTyrantBoneSpike.BoneSpacing;   // one stretch: 96 px, no gap
		public const float SpikeWaveSpeed = 16f;           // the eruption runs out from the boss a tile a tick (0.22.0)

		// flung bones (automatic, all fight long)
		public const int VentInterval = 210;
		public const int VentTelegraphTicks = 30;
		/// <summary>The burst frames after the bones are out.</summary>
		public const int VentBurstTicks = 12;
		public const int VentBones = 3;
		public const float BoneSpread = 4f * 16f;          // the bones land this far apart, the middle one on the target
		public const float BoneScatter = 16f;              // and up to this far off (server roll)
		/// <summary>Flight time to the target's feet: 1 tick per 6 px, 36-64 ticks (a high lob that comes down on them).</summary>
		public const float BoneFlightPerPx = 1f / 6f;
		public const float BoneMinFlight = 36f, BoneMaxFlight = 64f;

		public const int RageGrowlTicks = 60;
		public const int RageClawStart = RageGrowlTicks + MeltUnderTick;
		public const int RageClaws = 5, ClawEvery = 120;
		public const int RageRiseTick = RageClawStart + RageClaws * ClawEvery;
		public const int RagePickTick = RageRiseTick - 60;  // the spot it comes back at starts boiling a second early
		public const int RageRoarTick = RageRiseTick + R.RiseFrames * RiseFrameTicks;
		public const int RageTicks = RageRoarTick + RoarTicks;
		public const float RageMinDistance = 16f * 16f, RageMaxDistance = 32f * 16f;

		public const int EmergeSolidTick = RiseTicks * 3 / R.RiseFrames;

		/// <summary>Nothing of it is above the ground (the frame is not drawn; the spot it will rise at boils instead).</summary>
		public bool Hidden {
			get {
				int t = (int)Timer;
				return CurrentPhase switch {
					Phase.Melt => t >= MeltUnderTick && t < MeltRiseTick,
					Phase.Rage => t >= RageClawStart && t < RageRiseTick,
					Phase.Retreat => t >= MeltUnderTick,
					_ => false,
				};
			}
		}

		/// <summary>The spot boiling before it rises there (clients draw it), if any.</summary>
		public bool TryGetRisingSpot(out Vector2 spot) {
			spot = destination;
			int t = (int)Timer;
			bool boiling = CurrentPhase == Phase.Melt ? t >= MeltUnderTick && t < MeltRiseTick : CurrentPhase == Phase.Rage && t >= RagePickTick && t < RageRiseTick;
			return boiling && destination != Vector2.Zero;
		}

		private static int CountAlive(int type) {
			int count = 0;
			foreach (NPC other in Main.ActiveNPCs) {
				if (other.type == type) {
					count++;
				}
			}
			return count;
		}

		// burp

		private void DoBurp() {
			if (Timer == BurpTick && IsAuthority) {
				Vector2 mouth = RigPoint(R.Mouth, R.Burp0 + BurpFrame);
				int type = ModContent.NPCType<TarTyrantBubble>();
				int alive = CountAlive(type);
				for (int i = 0; i < Bubbles && alive < MaxBubbles; i++) {
					if (!SafeSpawn.TryNewNPC(NPC.GetSource_FromAI(), (int)mouth.X, (int)mouth.Y + 12, type, out NPC bubble)) {
						break;
					}
					alive++;
					bubble.velocity = new Vector2(NPC.spriteDirection * (1.5f + 2.2f * i), -2.5f - 1.8f * (Bubbles - 1 - i));   // a fan out of its maw
					bubble.target = NPC.target;
					bubble.netUpdate = true;
				}
			}
			if (Timer >= BurpTicks) {
				EndAttack();
			}
		}

		// spit

		private void DoSpit() {
			if (Timer == SpitTick && IsAuthority) {
				Player target = TargetPlayer;
				if (target != null) {
					Vector2 from = RigPoint(R.Mouth, R.Spit0 + SpitFrame);
					int type = ModContent.ProjectileType<TarTyrantGlob>();
					int damage = ExpertStats.HostileProjectile(NPC, GlobDamage);
					for (int i = 0; i < Globs; i++) {
						float offset = (i - (Globs - 1) * 0.5f) * GlobSpread;
						Vector2 at = new(target.Center.X + offset, target.Bottom.Y);
						SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, TarTyrantGlob.LobVelocity(from, at, GlobFlightTicks), type, damage, 2f, out _);
					}
				}
			}
			if (Timer >= SpitTicks) {
				EndAttack();
			}
		}

		// melt

		private bool TeleportBehind => NPC.ai[2] == 1f;

		private void DoMelt() {
			int t = (int)Timer;
			if (t == MeltUnderTick && IsAuthority) {
				destination = TeleportBehind ? BehindSpot(TargetPlayer) : PredictSpot(TargetPlayer);
				NPC.netUpdate = true;
			}
			if (ShouldRiseAt(t, MeltRiseTick)) {
				RiseAt(destination);
			}
			if (t >= MeltTicks) {
				EndAttack();
			}
		}

		/// <summary>0.23.0 (user: "make so tar tyrant teleports (melt and regrow animation that he already has) behind the
		/// targeted player after 3 attacks. so theres more motion to the fight"): lands <see cref="TeleportBehindDistance"/>
		/// behind the target's facing direction, flipping to the opposite side if already standing there so every teleport moves.</summary>
		private Vector2 BehindSpot(Player target) {
			if (target == null) {
				return RigOrigin;
			}
			int facing = target.direction == -1 ? -1 : 1;
			float minX = 60f * 16f, maxX = (Main.maxTilesX - 60) * 16f;
			float behindX = target.Center.X - facing * TeleportBehindDistance;
			if (Math.Abs(behindX - RigOrigin.X) < 8f * 16f) {
				behindX = target.Center.X + facing * TeleportBehindDistance;
			}
			behindX = MathHelper.Clamp(behindX, minX, maxX);
			if (TryGround(behindX, target.Bottom.Y, out Vector2 ground)) {
				return ground;
			}
			float altX = MathHelper.Clamp(target.Center.X + facing * TeleportBehindDistance, minX, maxX);
			if (TryGround(altX, target.Bottom.Y, out ground)) {
				return ground;
			}
			return PredictSpot(target);
		}

		/// <summary>Server: the ground the target will be standing on in <see cref="MeltLeadTicks"/> at its current speed (at
		/// most <see cref="MaxLead"/> ahead), or under it, or where it stands.</summary>
		private Vector2 PredictSpot(Player target) {
			if (target == null) {
				return RigOrigin;
			}
			float lead = MathHelper.Clamp(target.velocity.X * MeltLeadTicks, -MaxLead, MaxLead);
			if (TryGround(target.Center.X + lead, target.Bottom.Y, out Vector2 ground) || TryGround(target.Center.X, target.Bottom.Y, out ground)) {
				return ground;
			}
			return target.Bottom;
		}

		// summon

		private void DoSummon() {
			if (Timer == SummonFieldTick && IsAuthority) {
				Player target = TargetPlayer;
				if (target != null) {
					SpawnSpikes(target);
				}
			}
			if (Timer >= SummonTicks) {
				EndAttack();
			}
		}

		/// <summary>
		/// Server: a row of bones across the screen with no gap (0.22.0, user: "should cover all the ground (no free spaces)
		/// to force the player to dodge by jumping"): <see cref="SpikeHalfCount"/> stretches each way of the target, each
		/// <see cref="TarTyrantBoneSpike.Bones"/> bones on <see cref="TarTyrantBoneSpike.BoneSpacing"/> (one per tile
		/// column), all boiling from now and erupting as a wave from the boss at <see cref="SpikeWaveSpeed"/> once
		/// <see cref="SummonEruptTick"/> comes (48 ticks of warning at the least). A stretch with no ground near the
		/// target's height in any of its columns is skipped; the bones of the others find their own ground.
		/// </summary>
		private void SpawnSpikes(Player target) {
			int type = ModContent.ProjectileType<TarTyrantBoneSpike>();
			int damage = ExpertStats.HostileProjectile(NPC, SpikeDamage);
			float boss = RigOrigin.X;
			float feet = target.Bottom.Y;
			float centre = MathF.Round(target.Center.X / 16f) * 16f;          // a tile edge: every bone stands on a column's middle
			for (int k = -SpikeHalfCount; k <= SpikeHalfCount; k++) {
				float x = centre + k * SpikeSpacing;
				if (!AnyGround(x, feet)) {
					continue;
				}
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), new Vector2(x, feet - TarTyrantBoneSpike.HitboxHeight * 0.5f), Vector2.Zero, type,
					damage, 2f, out _, ai0: SummonEruptTick - SummonFieldTick, ai1: feet, ai2: boss);
			}
		}

		/// <summary>Any of a stretch's columns has ground near <paramref name="feet"/> (the bones' own search).</summary>
		private static bool AnyGround(float centreX, float feet) {
			for (int b = 0; b < TarTyrantBoneSpike.Bones; b++) {
				float x = centreX + (b - (TarTyrantBoneSpike.Bones - 1) * 0.5f) * TarTyrantBoneSpike.BoneSpacing;
				if (FindSurface(x, feet, TarTyrantBoneSpike.SearchUp, TarTyrantBoneSpike.SearchDown, out _) != float.MaxValue) {
					return true;
				}
			}
			return false;
		}

		// flung bones

		private int ventTimer;                             // every side counts it; the server's is sent in ExtraAI
		private int ventBurst;                             // clients: ticks of the burst frames left

		/// <summary>The volley runs while it stands and fights (between attacks and during the burp, the spit and the
		/// summon); the intro, the melt, the rage, the retreat and the death stop it and start the count again.</summary>
		private bool VentActive => CurrentPhase is Phase.Idle or Phase.Burp or Phase.Spit or Phase.Summon;

		/// <summary>Every side: count towards the next volley. The server throws the bones; every client plays the
		/// telegraph and the burst.</summary>
		private void UpdateVent() {
			if (ventBurst > 0) {
				ventBurst--;
			}
			if (!VentActive) {
				ventTimer = 0;
				ventBurst = 0;
				return;
			}
			ventTimer++;
			if (!Main.dedServ && ventTimer >= VentInterval - VentTelegraphTicks && ventTimer < VentInterval) {
				VentTelegraph(ventTimer - (VentInterval - VentTelegraphTicks));
			}
			if (ventTimer < VentInterval) {
				return;
			}
			ventTimer = 0;
			ventBurst = VentBurstTicks;
			if (!Main.dedServ) {
				VentLaunchEffects();
			}
			if (IsAuthority) {
				SpawnBackBones(TargetPlayer);
			}
		}

		/// <summary>The vent overlay's frame now (clients draw it over the body at its <see cref="R.Vent"/> point); -1: none.</summary>
		public int VentFrame {
			get {
				if (!VentActive) {
					return -1;
				}
				if (ventBurst > 0) {
					int k = (VentBurstTicks - ventBurst) * R.VentBurstFrames / VentBurstTicks;
					return R.VentBurst0 + Math.Clamp(k, 0, R.VentBurstFrames - 1);
				}
				int t = ventTimer - (VentInterval - VentTelegraphTicks);
				return t < 0 ? -1 : R.VentSwell0 + Math.Clamp(t * R.VentSwellFrames / VentTelegraphTicks, 0, R.VentSwellFrames - 1);
			}
		}

		/// <summary>Server: <see cref="VentBones"/> bones out of the vent, lobbed high at the target's feet, one on them and the
		/// others <see cref="BoneSpread"/> either side (bone kinds alternate). Nobody to throw at: the volley is skipped.</summary>
		private void SpawnBackBones(Player target) {
			if (target == null) {
				return;
			}
			Vector2 from = RigPoint(R.Vent, ResolveFrame(false));
			int type = ModContent.ProjectileType<TarTyrantBackBone>();
			int damage = ExpertStats.HostileProjectile(NPC, BackBoneDamage);
			for (int i = 0; i < VentBones; i++) {
				float offset = (i - (VentBones - 1) * 0.5f) * BoneSpread + Main.rand.NextFloat(-BoneScatter, BoneScatter);
				Vector2 at = new(target.Center.X + offset, target.Bottom.Y - 8f);
				float ticks = MathHelper.Clamp(Math.Abs(at.X - from.X) * BoneFlightPerPx, BoneMinFlight, BoneMaxFlight);
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, TarTyrantBackBone.LobVelocity(from, at, ticks), type, damage, 2f, out _,
					ai1: i % R.BoneKinds);
			}
		}

		// rage

		private void DoRage() {
			int t = (int)Timer;
			if (ShouldRiseAt(t, RageRiseTick)) {
				RiseAt(destination);
			}
			if (!IsAuthority) {
				return;
			}
			if (t >= RageClawStart && t < RageRiseTick && (t - RageClawStart) % ClawEvery == 0 && Retarget()) {
				SpawnClaw(TargetPlayer);
			}
			if (t == RagePickTick) {
				destination = OppositeSpot(TargetPlayer);
				NPC.netUpdate = true;
			}
			if (t >= RageTicks && Retarget()) {
				StartIdle();
			}
		}

		/// <summary>The tick it comes up at <see cref="destination"/>: exactly <paramref name="tick"/> on the server; a client moves
		/// its copy itself within a few ticks of it (the server's position follows), so it never rises at the old spot first.</summary>
		private bool ShouldRiseAt(int t, int tick) {
			if (destination == Vector2.Zero) {
				return false;
			}
			if (IsAuthority) {
				return t == tick;
			}
			return t >= tick && t < tick + 4 && Vector2.DistanceSquared(RigOrigin, destination) > 64f;
		}

		/// <summary>Every side: it faces its target from <paramref name="spot"/> and stands there.</summary>
		private void RiseAt(Vector2 spot) {
			Player target = TargetPlayer;
			if (target != null) {
				NPC.direction = NPC.spriteDirection = target.Center.X >= spot.X ? 1 : -1;
			}
			MoveTo(spot);
		}

		/// <summary>Server: a claw out of the ground under the target (or a few tiles under it over a pit).</summary>
		private void SpawnClaw(Player target) {
			if (target == null) {
				return;
			}
			Vector2 ground = TryGround(target.Center.X, target.Bottom.Y, out Vector2 g) ? g : target.Bottom + new Vector2(0f, 4f * 16f);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), ground - new Vector2(0f, TarTyrantClaw.HitboxHeight * 0.5f), Vector2.Zero,
				ModContent.ProjectileType<TarTyrantClaw>(), ExpertStats.HostileProjectile(NPC, ClawDamage), 6f, out _);
		}

		/// <summary>Server: the far side of the target from where the rage began, as far from it as it was then.</summary>
		private Vector2 OppositeSpot(Player target) {
			if (target == null) {
				return RigOrigin;
			}
			float x = target.Center.X - rageSide * rageDistance;
			if (TryGround(x, target.Bottom.Y, out Vector2 ground)) {
				return ground;
			}
			return TryGround(target.Center.X, target.Bottom.Y, out ground) ? ground : RigOrigin;
		}
	}
}
