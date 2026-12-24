using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.UI;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Mechactus.MechactusRigData;

namespace Cogpunk.Content.Bosses.Mechactus
{
	/// <summary>
	/// Mechactus's look (0.24.0): frame choice from the synced state, the two Cak-ti minigun aims (eased, the same on every
	/// side because they follow synced state, and used both to draw the guns and to place the spikes), the back nuke's
	/// reload, the barrels' spin and heat, muzzle flashes, a fixed pool of pixel-art exhaust puffs, and the layered draw
	/// (far, nuke, far gun, middle + glow, near, near gun; nothing turned at runtime: every aim is a pre-rendered frame).
	/// </summary>
	public partial class Mechactus
	{
		private const string BasePath = "Cogpunk/Content/Bosses/Mechactus/Mechactus";
		private static Asset<Texture2D> farSheet, midSheet, nearSheet, glowSheet, nukeSheet, shieldTexture;
		private static Asset<Texture2D> gunFar, gunFarGlow, gunFarHeat, gunNear, gunNearGlow, gunNearHeat;
		private static Asset<Texture2D> smokeSheet, flashSheet, blastSheet;
		private static LocalizedText epithet;

		/// <summary>Degrees a gun turns at most per tick while easing to its aim (the barrage snaps per shot).</summary>
		public const float AimTurn = 7f;
		public const int SmokeFrames = 6, SmokeFrameTicks = 6, FlashFrames = 3, BlastFrames = 6, BlastFrameTicks = 5;
		public const int MaxPuffs = 24;
		public const float ParallaxShift = 4f;

		// Client-only presentation state
		private bool titleShown;
		private bool goresSpawned;
		private int lastOnce = -1;
		private int spinPhase;
		private float spinAccum;
		private float heat;
		private int flashFar, flashNear;
		private int blastAge = -1;
		private SmokePuff[] puffs;

		private struct SmokePuff
		{
			public Vector2 Position, Velocity;
			public int Age, Life;
		}

		/// <summary>The far (long) gun's aim, pitch-down degrees in the facing frame.</summary>
		public float FarAim { get; private set; }

		/// <summary>The near (hip) gun's aim, pitch-down degrees in the facing frame.</summary>
		public float NearAim { get; private set; }

		private void LoadVisuals() {
			epithet = this.GetLocalization("Epithet");
			if (Main.dedServ) {
				return;
			}
			farSheet = DepthLayers.RequestOptional(BasePath + "_Far");
			midSheet = DepthLayers.RequestOptional(BasePath);
			nearSheet = DepthLayers.RequestOptional(BasePath + "_Near");
			glowSheet = DepthLayers.RequestOptional(BasePath + "_Glow");
			nukeSheet = DepthLayers.RequestOptional(BasePath + "_Nuke");
			shieldTexture = DepthLayers.RequestOptional(BasePath + "_Shield");
			gunFar = DepthLayers.RequestOptional(BasePath + "_GunFar");
			gunFarGlow = DepthLayers.RequestOptional(BasePath + "_GunFar_Glow");
			gunFarHeat = DepthLayers.RequestOptional(BasePath + "_GunFar_Heat");
			gunNear = DepthLayers.RequestOptional(BasePath + "_GunNear");
			gunNearGlow = DepthLayers.RequestOptional(BasePath + "_GunNear_Glow");
			gunNearHeat = DepthLayers.RequestOptional(BasePath + "_GunNear_Heat");
			smokeSheet = DepthLayers.RequestOptional(BasePath + "_Smoke");
			flashSheet = DepthLayers.RequestOptional(BasePath + "_Flash");
			blastSheet = DepthLayers.RequestOptional(BasePath + "_Blast");
		}

		private static void UnloadVisuals() {
			epithet = null;
			farSheet = midSheet = nearSheet = glowSheet = nukeSheet = shieldTexture = null;
			gunFar = gunFarGlow = gunFarHeat = gunNear = gunNearGlow = gunNearHeat = null;
			smokeSheet = flashSheet = blastSheet = null;
		}

		// =========================================================================
		// Rig points
		// =========================================================================
		private int ClampFrame(int frame) => Math.Clamp(frame, 0, R.Frames - 1);

		/// <summary>A gun's shoulder pivot in the world for the current frame.</summary>
		private Vector2 PivotWorld(bool near) {
			int f = ClampFrame(BodyFrame());
			return near ? RigToWorld(R.NearPivotX[f], R.NearPivotY[f]) : RigToWorld(R.FarPivotX[f], R.FarPivotY[f]);
		}

		private static int AimIndex(bool near, float aim) {
			int min = near ? R.NearMin : R.GunMin;
			int count = near ? R.NearGunAngles : R.FarGunAngles;
			return Math.Clamp((int)MathF.Round((aim - min) / R.GunStep), 0, count - 1);
		}

		/// <summary>The drawn muzzle of a gun at its current aim (spikes leave from here on the server).</summary>
		private Vector2 MuzzleWorld(bool near) {
			int i = AimIndex(near, near ? NearAim : FarAim);
			Vector2 pivot = PivotWorld(near);
			float mx = near ? R.NearMuzzleX[i] : R.FarMuzzleX[i];
			float my = near ? R.NearMuzzleY[i] : R.FarMuzzleY[i];
			return pivot + new Vector2(mx * -NPC.spriteDirection, my);
		}

		/// <summary>The rack's nuke axis (rig space, facing left): up, turned back by the rack and the frame's lean.</summary>
		private static Vector2 NukeAxis(int frame) {
			float deg = R.RackAngle + R.NukeLeanDeg[Math.Clamp((int)R.NukeLean[frame], 0, R.NukeAngles - 1)];
			float rad = MathHelper.ToRadians(deg);
			return new Vector2(MathF.Sin(rad), -MathF.Cos(rad));
		}

		/// <summary>Where a launched nuke leaves the back: its middle while mounted.</summary>
		private Vector2 NukeLaunchWorld(int frame) {
			int f = ClampFrame(frame);
			Vector2 axis = NukeAxis(f);
			return RigToWorld(R.NukeX[f] + axis.X * 44f, R.NukeY[f] + axis.Y * 44f);
		}

		/// <summary>How far (game px) the reloading nuke still sits down inside the rack: 0 when it is ready.</summary>
		public float NukeSlide {
			get {
				if (missileClock >= NukeReloadTicks) {
					return 0f;
				}
				float u = missileClock / (float)NukeReloadTicks;
				float eased = 1f - (1f - u) * (1f - u) * (1f - u);
				return DepthLayers.Snap(MathHelper.Lerp(48f, 0f, eased));
			}
		}

		// =========================================================================
		// Aims (every side, from synced state: the phase, the timer, the target, the barrage seed)
		// =========================================================================
		private void TargetAims(out float far, out float near, out bool snap) {
			int frame = ClampFrame(BodyFrame());
			far = R.RestAimFar[frame];
			near = R.RestAimNear[frame];
			snap = false;
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.MinigunArcs:
					if (t < ArcFireEnd) {
						far = near = SweepAngle(t);
					}
					break;
				case Phase.MinigunBarrage:
					if (t >= BarrageChargeTicks && t < BarrageFireEnd) {
						int fireT = t - BarrageChargeTicks;
						far = BarrageAngle(fireT, 1);
						near = BarrageAngle(fireT, 0);
						snap = true;
					}
					else if (t < BarrageChargeTicks) {
						far = -4f;
						near = 2f;
					}
					break;
				case Phase.ShoulderSniper:
					far = SniperPitch();
					break;
				case Phase.ShieldHover:
					if (t >= HoverRiseTicks) {
						int hoverT = (t - HoverRiseTicks) % 26;
						far = hoverT >= 10 ? HoverTargetPitch() : 10f;
						near = 10f;
					}
					break;
			}
			near = MathHelper.Clamp(near, R.NearMin, R.NearMax);
			far = MathHelper.Clamp(far, R.GunMin, R.GunMax);
		}

		private void UpdateAims() {
			TargetAims(out float far, out float near, out bool snap);
			int t = (int)Timer;
			if (snap || (CurrentPhase == Phase.Intro && (t <= 1 || t == IntroFallTicks))) {
				FarAim = far;
				NearAim = near;
				return;
			}
			float turn = CurrentPhase == Phase.ShoulderSniper ? AimTurn * 1.6f : (CurrentPhase == Phase.Intro ? 2.5f : AimTurn);
			FarAim = Approach(FarAim, far, turn);
			NearAim = Approach(NearAim, near, turn);
		}

		private static float Approach(float from, float to, float step) {
			if (!float.IsFinite(from)) {
				return to;
			}
			float d = to - from;
			return MathF.Abs(d) <= step ? to : from + MathF.Sign(d) * step;
		}

		// =========================================================================
		// Frames
		// =========================================================================
		/// <summary>Is a minigun attack firing now (the guns spin fast, the body braces when it is not walking)?</summary>
		private bool Firing {
			get {
				int t = (int)Timer;
				return CurrentPhase switch {
					Phase.MinigunArcs => t >= ArcWindupTicks && t < ArcFireEnd,
					Phase.MinigunBarrage => t >= BarrageChargeTicks && t < BarrageFireEnd,
					Phase.ShieldHover => t >= HoverRiseTicks,
					_ => false,
				};
			}
		}

		private bool Venting {
			get {
				int t = (int)Timer;
				return (CurrentPhase == Phase.MinigunArcs && t >= ArcFireEnd) || (CurrentPhase == Phase.MinigunBarrage && t >= BarrageFireEnd);
			}
		}

		public int BodyFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroFallTicks) {
						return R.Intro;
					}
					if (t < IntroCrouchEnd) {
						int ct = t - IntroFallTicks;
						return R.Intro + 1 + Math.Clamp(ct * 2 / Math.Max(1, IntroCrouchEnd - IntroFallTicks), 0, 1);
					}
					if (t < IntroEyesOnTick) {
						int rt = t - IntroCrouchEnd;
						return R.Intro + 3 + Math.Clamp(rt * 4 / Math.Max(1, IntroEyesOnTick - IntroCrouchEnd), 0, 3);
					}
					{
						int et = t - IntroEyesOnTick;
						if (et < 16) {
							return R.Intro + 7 + Math.Clamp(et / 8, 0, 1);
						}
						return R.Idle + (((et - 16) / 8) % R.IdleFrames);
					}

				case Phase.JumpCacti:
					if (t < JumpCrouchTicks) {
						return t < JumpCrouchTicks / 2 ? R.Crouch + 1 : R.Crouch;
					}
					if (t < JumpCrouchTicks + JumpAirTicks) {
						return t < JumpCrouchTicks + JumpAirTicks / 2 ? R.Air : R.Air + 1;
					}
					return t < JumpCrouchTicks + JumpAirTicks + 8 ? R.Crouch : R.Crouch + 1;

				case Phase.MinigunArcs:
				case Phase.MinigunBarrage:
					if (Venting) {
						return R.Vent + ((t / 6) % R.VentFrames);
					}
					if (walking) {
						return WalkFrame();
					}
					if (Firing) {
						return R.Brace + ((t / 3) & 1);
					}
					return CurrentPhase == Phase.MinigunBarrage ? R.Brace : R.BraceIn;

				case Phase.SteamDash:
					if (t < DashChargeTicks) {
						return R.DashCharge + ((t / 3) & 1);
					}
					if (t < DashChargeTicks + DashRamTicks) {
						return R.Ram + ((t / 3) & 1);
					}
					return R.Brake;

				case Phase.ShieldHover:
				case Phase.Retreat:
					return R.Hover + ((t / 3) & 1);

				case Phase.ShieldStun:
					if (stunLandTick < 0) {
						return R.Air + 1;
					}
					return t - stunLandTick < 8 ? R.Crouch : R.Stun + (((t - stunLandTick) / 14) & 1);

				case Phase.Dying:
					if (t < DeathBlastTick) {
						int stage = Math.Clamp(t * 6 / Math.Max(1, DeathBlastTick), 0, 5);
						return R.Death + stage;
					}
					{
						int bt = t - DeathBlastTick;
						if (bt < 24) {
							return R.Death + 6 + Math.Clamp(bt / 8, 0, 2);
						}
						return R.Wreck;
					}

				case Phase.ShoulderSniper:
					if (t >= SniperTrackTicks) {
						return R.Brace + (t >= SniperFireTick && t < SniperFireTick + 6 ? 1 : 0);
					}
					return walking ? WalkFrame() : IdleFrame();

				default:
					return walking ? WalkFrame() : IdleFrame();
			}
		}

		private static int IdleFrame() => R.Idle + (int)(Main.GameUpdateCount / 12 % R.IdleFrames);

		private int WalkFrame() => R.Walk + WalkFrameAt(stepClock);

		// =========================================================================
		// Client effects
		// =========================================================================
		private void Flash(bool near) {
			if (Main.dedServ) {
				return;
			}
			if (near) {
				flashNear = FlashFrames * 2;
			}
			else {
				flashFar = FlashFrames * 2;
			}
		}

		private bool Once(int tick) {
			int key = State * 10000 + tick;
			if ((int)Timer != tick || lastOnce == key) {
				return false;
			}
			lastOnce = key;
			return true;
		}

		private float CameraLock(Player viewer) {
			if (viewer == null || !viewer.active || Vector2.DistanceSquared(viewer.Center, NPC.Center) > CameraLockRange * CameraLockRange) {
				return 0f;
			}
			if (CurrentPhase == Phase.Intro && Timer >= IntroFallTicks - 12) {
				return CinematicCamera.Envelope(Timer - (IntroFallTicks - 12), IntroTicks - (IntroFallTicks - 12), 16f, CameraEaseTicks);
			}
			if (CurrentPhase == Phase.Dying) {
				return CinematicCamera.Envelope(Timer, DeathTicks, CameraEaseTicks, 24f);
			}
			return 0f;
		}

		private static void Punch(Vector2 at, float strength, int frames) {
			if (Main.dedServ || CogpunkClientConfig.Instance?.ScreenShake == false) {
				return;
			}
			Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Vector2.UnitY, strength, 6f, frames, 1200f, "Cogpunk:Mechactus"));
		}

		private void Stomp(bool near) {
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.65f, Volume = 0.28f, MaxInstances = 2 }, NPC.Bottom);
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			float side = near ? -14f : 14f;
			for (int i = 0; i < 4; i++) {
				if (SafeSpawn.TryNewDust(NPC.Bottom + new Vector2(side * -NPC.spriteDirection - 10f, -4f), 20, 4, DustID.Sand, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-1.6f, 1.6f), -1.1f);
				}
			}
		}

		private void LandingDust(int count) {
			if (!CogpunkClientConfig.RollEffect()) {
				count /= 3;
			}
			for (int i = 0; i < count; i++) {
				if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(40f, 8f), 80, 8, DustID.Sand, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-6f, 6f), Main.rand.NextFloat(-3.5f, -0.5f));
					d.scale = 1.3f;
				}
			}
		}

		/// <summary>An exhaust puff from the back vent or a gun's muzzle (pooled: the oldest is reused when full).</summary>
		private void Puff(Vector2 at, Vector2 velocity, int life) {
			puffs ??= new SmokePuff[MaxPuffs];
			int slot = 0, oldest = -1;
			for (int i = 0; i < puffs.Length; i++) {
				if (puffs[i].Life <= 0) {
					slot = i;
					oldest = -2;
					break;
				}
				if (oldest == -1 || puffs[i].Age > puffs[Math.Max(0, oldest)].Age) {
					oldest = i;
				}
			}
			if (oldest >= 0) {
				slot = oldest;
			}
			puffs[slot] = new SmokePuff { Position = at, Velocity = velocity, Age = 0, Life = life };
		}

		private void TickPuffs() {
			if (puffs == null) {
				return;
			}
			for (int i = 0; i < puffs.Length; i++) {
				ref SmokePuff p = ref puffs[i];
				if (p.Life <= 0) {
					continue;
				}
				p.Age++;
				p.Position += p.Velocity;
				p.Velocity *= 0.95f;
				p.Velocity.Y -= 0.02f;
				if (p.Age >= p.Life) {
					p.Life = 0;
				}
			}
		}

		private Vector2 VentWorld() {
			int f = ClampFrame(BodyFrame());
			return RigToWorld(R.VentX[f], R.VentY[f]);
		}

		private void RunVisualEffects(int t) {
			Lighting.AddLight(NPC.Center, 0.24f, 0.44f, 0.16f);
			TickPuffs();
			if (flashFar > 0) {
				flashFar--;
			}
			if (flashNear > 0) {
				flashNear--;
			}
			if (blastAge >= 0 && ++blastAge >= BlastFrames * BlastFrameTicks) {
				blastAge = -1;
			}

			// The barrels spin while a minigun attack runs (faster as it spins up), heat while firing, cool after.
			float spinRate = 0f;
			if (CurrentPhase == Phase.MinigunBarrage && t < BarrageChargeTicks) {
				spinRate = 0.08f + 0.42f * (t / (float)BarrageChargeTicks);
				heat = Math.Min(0.45f, heat + 0.008f);
			}
			else if (Firing) {
				spinRate = 0.5f;
				heat = Math.Min(1f, heat + 0.025f);
			}
			else {
				heat = Math.Max(0f, heat - 0.012f);
				spinRate = heat > 0.3f ? 0.12f : 0f;
			}
			spinAccum += spinRate;
			if (spinAccum >= 1f) {
				spinAccum -= 1f;
				spinPhase = (spinPhase + 1) % R.Spins;
			}

			// The reference's idle: a puff from the back at the top of each breath; a vent of the muzzles after firing.
			bool idleish = CurrentPhase == Phase.Idle && !walking;
			if (idleish && Main.GameUpdateCount % (uint)(12 * R.IdleFrames) == 0 && CogpunkClientConfig.RollEffect()) {
				Puff(VentWorld(), new Vector2(0.5f * -NPC.spriteDirection, -0.7f), SmokeFrames * SmokeFrameTicks);
			}
			if (Venting && t % 5 == 0) {
				Puff(MuzzleWorld(false), new Vector2(0f, -0.6f), SmokeFrames * SmokeFrameTicks);
				if (t % 10 == 0) {
					Puff(MuzzleWorld(true), new Vector2(0.2f * NPC.spriteDirection, -0.5f), SmokeFrames * SmokeFrameTicks);
				}
				if (t % 15 == 0) {
					Puff(VentWorld(), new Vector2(0.6f * -NPC.spriteDirection, -0.8f), SmokeFrames * SmokeFrameTicks);
				}
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(PivotWorld(true) - new Vector2(10f), 20, 20, DustID.Electric, out Dust spark)) {
					spark.velocity = Main.rand.NextVector2Circular(1.5f, 1.5f);
					spark.noGravity = true;
					spark.scale = 0.6f;
				}
			}
			if (missileClock == 1 && CurrentPhase != Phase.Intro) {
				Vector2 at = NukeLaunchWorld(BodyFrame());
				SoundEngine.PlaySound(SoundID.Item61 with { Pitch = -0.25f, Volume = 0.85f }, at);
				for (int k = 0; k < 3; k++) {
					Puff(VentWorld(), new Vector2((0.4f + k * 0.3f) * -NPC.spriteDirection, -0.4f - k * 0.2f), SmokeFrames * SmokeFrameTicks);
				}
			}

			switch (CurrentPhase) {
				case Phase.Intro: {
					float lockAmt = CameraLock(Main.LocalPlayer);
					if (lockAmt > 0f) {
						CinematicCamera.Request(NPC.Center, lockAmt);
					}
					if (t < IntroFallTicks) {
						for (int i = 0; i < 3; i++) {
							int dtype = i == 0 ? DustID.Meteorite : (i == 1 ? DustID.Torch : DustID.Smoke);
							if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, dtype, out Dust d)) {
								d.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), -Main.rand.NextFloat(3f, 6f));
								d.noGravity = dtype != DustID.Meteorite;
								d.scale = 1.4f;
							}
						}
					}
					if (Once(IntroFallTicks)) {
						SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.3f, Volume = 1.1f }, NPC.Bottom);
						Punch(NPC.Bottom, 11f, 30);
						LandingDust(40);
					}
					if (Once(IntroCrouchEnd)) {
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.4f, Volume = 0.8f }, NPC.Center);
						Puff(VentWorld(), new Vector2(0.6f * -NPC.spriteDirection, -0.8f), SmokeFrames * SmokeFrameTicks);
					}
					if (Once(IntroEyesOnTick)) {
						SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.35f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Roar with { Pitch = -0.25f, Volume = 0.9f }, NPC.Center);
						Punch(NPC.Center, 4.5f, 16);
						if (!titleShown && lockAmt > 0f) {
							titleShown = true;
							BossTitleSystem.Show(DisplayName, epithet, TitleHoldTicks);
						}
					}
					break;
				}

				case Phase.JumpCacti:
					if (Once(JumpCrouchTicks)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.1f, Volume = 0.85f }, NPC.Bottom);
						Punch(NPC.Bottom, 5f, 14);
						LandingDust(12);
					}
					if (Once(JumpCrouchTicks + JumpAirTicks)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.45f, Volume = 1f }, NPC.Bottom);
						Punch(NPC.Bottom, 8f, 22);
						LandingDust(30);
					}
					break;

				case Phase.MinigunBarrage:
					if (t < BarrageChargeTicks && t % 8 == 0) {
						float pitch = -0.4f + 0.9f * (t / (float)BarrageChargeTicks);
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = pitch, Volume = 0.55f, MaxInstances = 3 }, NPC.Center);
						Puff(VentWorld(), new Vector2(0.5f * -NPC.spriteDirection, -0.7f), SmokeFrames * SmokeFrameTicks);
					}
					break;

				case Phase.SteamDash:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = 0.2f, Volume = 0.85f }, NPC.Center);
					}
					if (t < DashChargeTicks && t % 6 == 0) {
						Puff(VentWorld(), new Vector2(1.2f * -dashDir, -0.3f), SmokeFrames * SmokeFrameTicks);
					}
					if (Once(DashChargeTicks)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.1f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.DD2_BetsyFireballShot with { Pitch = -0.2f, Volume = 0.9f }, NPC.Center);
						Punch(NPC.Center, 7.5f, 20);
					}
					if (t >= DashChargeTicks && t < DashChargeTicks + DashRamTicks && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(16f, 10f), 32, 10, DustID.Sand, out Dust d)) {
							d.velocity = new Vector2(-dashDir * 5f, Main.rand.NextFloat(-2f, 0.5f));
							d.noGravity = true;
						}
					}
					if (t >= DashChargeTicks + DashRamTicks && t % 3 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(24f, 6f), 48, 6, DustID.Sand, out Dust skid)) {
							skid.velocity = new Vector2(dashDir * Main.rand.NextFloat(1f, 3f), -1.2f);
						}
					}
					break;

				case Phase.ShoulderSniper:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item23 with { Pitch = 0.35f, Volume = 0.75f }, PivotWorld(false));
					}
					if (t >= SniperTrackTicks && t < SniperFireTick && t % 4 == 0) {
						SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = 0.65f, Volume = 0.65f, MaxInstances = 3 }, PivotWorld(false));
					}
					break;

				case Phase.ShieldHover:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.25f, Volume = 0.95f }, NPC.Center);
					}
					Lighting.AddLight(NPC.Center, 0.38f, 0.78f, 0.24f);
					if (t % 2 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(24f, 0f), 48, 8, DustID.Torch, out Dust rocket)) {
							rocket.velocity = new Vector2(Main.rand.NextFloat(-1f, 1f), Main.rand.NextFloat(3.5f, 6.5f));
							rocket.noGravity = true;
							rocket.scale = 1.2f;
						}
					}
					break;

				case Phase.ShieldStun:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.35f, Volume = 1.1f }, NPC.Center);
						int shards = CogpunkClientConfig.RollEffect() ? 32 : 12;
						for (int i = 0; i < shards; i++) {
							if (SafeSpawn.TryNewDust(NPC.Center - new Vector2(40f), 80, 80, DustID.GreenTorch, out Dust sh)) {
								sh.velocity = Main.rand.NextVector2Circular(7f, 7f);
								sh.noGravity = true;
								sh.scale = 1.3f;
							}
						}
					}
					if (stunLandTick >= 0 && t % 6 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Top + new Vector2(Main.rand.NextFloat(-20f, 20f), 4f), 6, 6, DustID.Electric, out Dust sp)) {
							sp.velocity = Main.rand.NextVector2Circular(2f, 2f);
							sp.noGravity = true;
							sp.scale = 0.8f;
						}
					}
					break;

				case Phase.Dying: {
					float lockAmt = CameraLock(Main.LocalPlayer);
					if (lockAmt > 0f) {
						CinematicCamera.Request(NPC.Center, lockAmt);
					}
					if (t < DeathBlastTick && t % 4 == 0) {
						// Progressive hydraulic buckling & circuit overload: green sparks, smoke, pops
						Vector2 popAt = NPC.Center + Main.rand.NextVector2Circular(30f, 40f);
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.25f, Volume = 0.5f, MaxInstances = 4 }, popAt);
						for (int i = 0; i < 5; i++) {
							if (SafeSpawn.TryNewDust(popAt, 6, 6, i % 2 == 0 ? DustID.GreenTorch : DustID.Electric, out Dust d)) {
								d.velocity = Main.rand.NextVector2Circular(4f, 4f);
								d.noGravity = true;
							}
						}
						if (t % 12 == 0) {
							Puff(VentWorld(), new Vector2(0.5f * -NPC.spriteDirection, -0.9f), SmokeFrames * SmokeFrameTicks);
						}
					}
					if (Once(DeathBlastTick)) {
						// the nuke on its back goes off: rings, fire, the gores
						blastAge = 0;
						SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.35f, Volume = 1.2f }, NPC.Center);
						Punch(NPC.Center, 12f, 32);
						if (!goresSpawned) {
							goresSpawned = true;
							foreach (string goreName in GoreNames) {
								if (Mod.TryFind(goreName, out ModGore gore)) {
									SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Center + Main.rand.NextVector2Circular(20f, 24f),
										Main.rand.NextVector2Circular(6f, 6f) - new Vector2(0f, 3.5f), gore.Type, out _);
								}
							}
						}
						int count = CogpunkClientConfig.RollEffect() ? 50 : 20;
						for (int i = 0; i < count; i++) {
							int dtype = i % 3 == 0 ? DustID.OasisCactus : (i % 2 == 0 ? DustID.Torch : DustID.Smoke);
							if (SafeSpawn.TryNewDust(NPC.Center - new Vector2(40f), 80, 80, dtype, out Dust d)) {
								d.velocity = Main.rand.NextVector2Circular(8f, 8f);
								d.scale = 1.5f;
							}
						}
					}
					if (t >= DeathBlastTick && t % 6 == 0) {
						Puff(NPC.Center + new Vector2(Main.rand.NextFloat(-24f, 24f), Main.rand.NextFloat(-10f, 10f)), new Vector2(0f, -0.9f),
							SmokeFrames * SmokeFrameTicks);
					}
					break;
				}
			}
		}

		private static readonly string[] GoreNames = {
			"Mechactus_GoreHead",
			"Mechactus_GoreMinigun",
			"Mechactus_GorePod",
			"Mechactus_GoreLeg",
		};

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 3; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i == 0 ? DustID.OasisCactus : DustID.Iron, out _);
			}
		}

		// =========================================================================
		// Drawing
		// =========================================================================
		private static Rectangle CellRect(int frame, int cols, int cw, int ch) {
			int col = frame % cols;
			int row = frame / cols;
			return new Rectangle(col * (cw + 2), row * (ch + 2), cw, ch);
		}

		/// <summary>One cell of a grid sheet with its origin on <paramref name="anchor"/> (no ground clip: the guns turn
		/// about the middle of their cells and the hover's flames hang under the feet). <paramref name="rows"/>: only the cell's
		/// first px rows.</summary>
		private static void DrawGrid(SpriteBatch sb, Asset<Texture2D> sheet, int frame, int cols, int cw, int ch, int ox, int oy,
			Vector2 anchor, Color color, bool flip, int rows = int.MaxValue) {
			if (sheet?.IsLoaded != true || frame < 0) {
				return;
			}
			Texture2D tex = sheet.Value;
			Rectangle src = CellRect(frame, cols, cw, ch);
			if (src.Right > tex.Width || src.Bottom > tex.Height || rows <= 0) {
				return;
			}
			src.Height = Math.Min(src.Height, rows);
			float left = flip ? anchor.X - (cw - ox) : anchor.X - ox;
			sb.Draw(tex, new Vector2(left, anchor.Y - oy), src, color, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
		}

		private static Vector2 Snap(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			Vector2 anchor = Snap((dummy ? NPC.Bottom : RigOrigin) - screenPos + new Vector2(0f, NPC.gfxOffY));
			bool flip = NPC.spriteDirection == 1;       // the sheets face left
			int frame = dummy ? R.Idle : ClampFrame(BodyFrame());
			int t = (int)Timer;
			float sx = flip ? -1f : 1f;
			Vector2 shake = Vector2.Zero;
			if (!dummy && CurrentPhase == Phase.Dying && t < DeathBlastTick) {
				shake.X = (t / 2 & 1) * 2f;             // 0 / 1 art px, never -1 / +1 (D4 rule 17)
			}
			anchor += shake;
			Vector2 farShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Far, ParallaxShift).X, 0f);
			Vector2 nearShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Near, ParallaxShift).X, 0f);
			Color lit = NPC.GetAlpha(drawColor);
			Color farLit = DepthLayers.Tint(lit, DepthLayers.Far);
			bool lightsOn = dummy || !(CurrentPhase == Phase.Intro && t < IntroEyesOnTick) && !(CurrentPhase == Phase.Dying && t >= DeathBlastTick);
			bool gunLightsOn = lightsOn && !(CurrentPhase == Phase.Dying && ((t / 5) % 3 == 1));
			bool baked = R.GunsBaked[frame] != 0;

			// The meteor's glow while it falls in the intro.
			if (!dummy && CurrentPhase == Phase.Intro && t < IntroFallTicks && midSheet?.IsLoaded == true) {
				Color halo = new Color(255, 120, 40, 0) * 0.6f;
				for (int k = 1; k <= 2; k++) {
					DrawGrid(spriteBatch, midSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY,
						anchor + new Vector2(0f, -k * 8f), halo * (1f - k * 0.35f), flip);
				}
			}

			if (!dummy) {
				DrawPuffs(spriteBatch, screenPos, behind: true);
			}

			DrawGrid(spriteBatch, farSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY, anchor + farShift, farLit, flip);

			// The cactus nuke on the back rack (drawn behind the rack and the back plate, so a reloading one rises out of it).
			bool nukeShown = !baked && !(CurrentPhase == Phase.Dying && t >= DeathBlastTick);
			if (nukeShown) {
				Vector2 axis = NukeAxis(frame);
				Vector2 mouth = anchor + new Vector2(R.NukeX[frame] * sx, R.NukeY[frame]);
				float slide = dummy ? 0f : NukeSlide;
				Vector2 at = Snap(mouth - new Vector2(axis.X * sx, axis.Y) * slide);
				int lean = Math.Clamp((int)R.NukeLean[frame], 0, R.NukeAngles - 1);
				// A rising missile shows only above the rack's foot: its tail never hangs between the legs (0.65.1).
				int rows = slide > 0f ? R.NukeOriginY + R.RackFloor - (int)(at.Y - Snap(mouth).Y) : R.NukeCellH;
				DrawGrid(spriteBatch, nukeSheet, lean, R.NukeAngles, R.NukeCellW, R.NukeCellH, R.NukeOriginX, R.NukeOriginY, at, lit, flip, rows);
			}

			if (!baked) {
				DrawGun(spriteBatch, false, anchor + new Vector2(R.FarPivotX[frame] * sx, R.FarPivotY[frame]), farLit, flip, dummy, gunLightsOn);
			}

			DrawGrid(spriteBatch, midSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY, anchor, lit, flip);
			if (lightsOn) {
				DrawGrid(spriteBatch, glowSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY, anchor, Color.White, flip);
			}
			DrawGrid(spriteBatch, nearSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY, anchor + nearShift, lit, flip);

			if (!baked) {
				DrawGun(spriteBatch, true, anchor + nearShift + new Vector2(R.NearPivotX[frame] * sx, R.NearPivotY[frame]), lit, flip, dummy, gunLightsOn);
			}

			if (dummy) {
				return false;
			}

			// Circuit overload lime-green surge flashes while Mechactus buckles before the back missile detonates.
			if (CurrentPhase == Phase.Dying && t < DeathBlastTick && t % 14 < 2 && CogpunkClientConfig.Instance?.ReduceFlashing != true) {
				Color limeSurge = new(140, 236, 72, 0);
				DrawGrid(spriteBatch, midSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY, anchor, limeSurge, flip);
				DrawGrid(spriteBatch, nearSheet, frame, R.Columns, R.CellWidth, R.CellHeight, R.OriginX, R.OriginY, anchor + nearShift, limeSurge, flip);
			}

			if (CurrentPhase == Phase.ShoulderSniper) {
				DrawSight(spriteBatch, screenPos, t);
			}
			DrawFlash(spriteBatch, screenPos, false, flashFar);
			DrawFlash(spriteBatch, screenPos, true, flashNear);
			DrawPuffs(spriteBatch, screenPos, behind: false);

			if (CurrentPhase == Phase.ShieldHover && shieldTexture?.IsLoaded == true) {
				Texture2D sh = shieldTexture.Value;
				float pulse = 0.65f + 0.25f * MathF.Sin(t * 0.2f);
				Color shCol = new Color(160, 246, 96, 0) * pulse;
				Vector2 shPos = Snap(NPC.Center - screenPos);
				spriteBatch.Draw(sh, shPos, null, shCol, 0f, sh.Size() * 0.5f, 1f, SpriteEffects.None, 0f);
			}

			if (blastAge >= 0 && blastSheet?.IsLoaded == true) {
				Texture2D bt = blastSheet.Value;
				int bf = Math.Clamp(blastAge / BlastFrameTicks, 0, BlastFrames - 1);
				int fh = (bt.Height - 2 * (BlastFrames - 1)) / BlastFrames;
				Rectangle src = new(0, bf * (fh + 2), bt.Width, fh);
				Vector2 at = Snap(NPC.Center - screenPos + new Vector2(0f, -8f));
				spriteBatch.Draw(bt, at, src, Color.White, 0f, new Vector2(bt.Width * 0.5f, fh * 0.5f), 1f, SpriteEffects.None, 0f);
			}
			return false;
		}

		private void DrawGun(SpriteBatch sb, bool near, Vector2 pivot, Color light, bool flip, bool dummy, bool lightsOn) {
			float aim = dummy ? (near ? R.RestAimNear[R.Idle] : R.RestAimFar[R.Idle]) : (near ? NearAim : FarAim);
			int index = AimIndex(near, aim);
			int frame = index * R.Spins + (dummy ? 0 : spinPhase);
			pivot = Snap(pivot);
			if (near) {
				DrawGrid(sb, gunNear, frame, R.NearGunColumns, R.NearGunCellW, R.NearGunCellH, R.NearGunOriginX, R.NearGunOriginY, pivot, light, flip);
				if (lightsOn) {
					DrawGrid(sb, gunNearGlow, frame, R.NearGunColumns, R.NearGunCellW, R.NearGunCellH, R.NearGunOriginX, R.NearGunOriginY, pivot, Color.White, flip);
				}
				if (!dummy && heat > 0.02f) {
					DrawGrid(sb, gunNearHeat, frame, R.NearGunColumns, R.NearGunCellW, R.NearGunCellH, R.NearGunOriginX, R.NearGunOriginY, pivot,
						new Color(255, 255, 255, 0) * heat, flip);
				}
			}
			else {
				DrawGrid(sb, gunFar, frame, R.FarGunColumns, R.FarGunCellW, R.FarGunCellH, R.FarGunOriginX, R.FarGunOriginY, pivot, light, flip);
				if (lightsOn) {
					DrawGrid(sb, gunFarGlow, frame, R.FarGunColumns, R.FarGunCellW, R.FarGunCellH, R.FarGunOriginX, R.FarGunOriginY, pivot, Color.White, flip);
				}
				if (!dummy && heat > 0.02f) {
					DrawGrid(sb, gunFarHeat, frame, R.FarGunColumns, R.FarGunCellW, R.FarGunCellH, R.FarGunOriginX, R.FarGunOriginY, pivot,
						new Color(255, 255, 255, 0) * heat, flip);
				}
			}
		}

		/// <summary>The far arm's laser sight while it tracks (red) and locks (blinking gold), from its drawn muzzle.</summary>
		private void DrawSight(SpriteBatch sb, Vector2 screenPos, int t) {
			if (t >= SniperFireTick) {
				return;
			}
			bool locked = t >= SniperTrackTicks;
			if (locked && ((t / 2) & 1) == 1) {
				return;
			}
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Color beam = locked ? new Color(255, 240, 140, 0) * 0.95f : new Color(255, 96, 48, 0) * 0.72f;   // hostile: ember (D3)
			int thickness = locked ? 4 : 2;
			Vector2 dir = SniperShotDirection();
			Vector2 start = Snap(MuzzleWorld(false) - screenPos);
			sb.Draw(pixel, start, new Rectangle(0, 0, 1800, thickness), beam, dir.ToRotation(), new Vector2(0f, thickness * 0.5f), 1f, SpriteEffects.None, 0f);
		}

		private void DrawFlash(SpriteBatch sb, Vector2 screenPos, bool near, int timer) {
			if (timer <= 0 || flashSheet?.IsLoaded != true) {
				return;
			}
			Texture2D tex = flashSheet.Value;
			int f = Math.Clamp(FlashFrames - 1 - (timer - 1) / 2, 0, FlashFrames - 1);
			int fh = (tex.Height - 2 * (FlashFrames - 1)) / FlashFrames;
			Rectangle src = new(0, f * (fh + 2), tex.Width, fh);
			Vector2 at = Snap(MuzzleWorld(near) - screenPos);
			sb.Draw(tex, at, src, new Color(255, 255, 255, 0), 0f, new Vector2(tex.Width * 0.5f, fh * 0.5f), 1f, SpriteEffects.None, 0f);
			Lighting.AddLight(MuzzleWorld(near), 0.75f, 0.85f, 0.28f);
		}

		/// <summary>The pooled puffs: the reference's exhaust, curls that open up and break into dashes before they go.</summary>
		private void DrawPuffs(SpriteBatch sb, Vector2 screenPos, bool behind) {
			if (puffs == null || smokeSheet?.IsLoaded != true) {
				return;
			}
			Texture2D tex = smokeSheet.Value;
			int fh = (tex.Height - 2 * (SmokeFrames - 1)) / SmokeFrames;
			for (int i = 0; i < puffs.Length; i++) {
				SmokePuff p = puffs[i];
				if (p.Life <= 0 || (i & 1) == 0 != behind) {
					continue;
				}
				int f = Math.Clamp(p.Age * SmokeFrames / Math.Max(1, p.Life), 0, SmokeFrames - 1);
				Rectangle src = new(0, f * (fh + 2), tex.Width, fh);
				Color light = Lighting.GetColor(p.Position.ToTileCoordinates());
				Color c = Color.Lerp(light, Color.White, 0.25f);
				sb.Draw(tex, Snap(p.Position - screenPos), src, c, 0f, new Vector2(tex.Width * 0.5f, fh * 0.5f), 1f,
					(i % 3 == 0) ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
			}
		}
	}
}
