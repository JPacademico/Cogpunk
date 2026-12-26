using System;
using Cogpunk.Content.DisposalFacility.Boss.Projectiles;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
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
using Terraria.ModLoader;
using R = Cogpunk.Content.DisposalFacility.Boss.SalamancerRigData;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer's looks and sounds (clients): her three planes and her light from the rig's sheets; what her weight does to the floor and her roar to the
	/// air (<see cref="Mark"/>s: dust, cracks, waves; a handful, reused); what warns of each attack; the intro and the death, for which the camera is held (<see
	/// cref="CinematicCamera"/>).
	/// <list type="bullet">
	/// <item><b>Her plates</b> (0.77.0): each is laid over her as it burns, the newest with a flash and a note of its own (<see cref="DrawPlates"/>, <see
	/// cref="PlateMoment"/>); full, the light runs all over her and a shell of light closes round her: her shield (<see cref="DrawShield"/>).</item>
	/// <item><b>Her breath</b>: the line it will take runs once along its whole sweep, then stands where the beam begins; as time stops the hall goes dark round
	/// her (<see cref="Dark"/>).</item>
	/// <item><b>The fan off her tail, her lunge</b>: the six ways of the one, the lane of the other, just before (<see cref="DrawWarnings"/>).</item>
	/// <item><b>Her last charge</b>: <see cref="Salamancer"/>.CriticalVisuals.</item>
	/// <item><b>Intro</b>: the vessel lights up, what is in it opens its eyes; two blows from inside, each with a crack and a shake; the glass goes, and she steps
	/// out and roars under her name.</item>
	/// <item><b>Death</b>: she totters, her plates flaring and going out; she goes down on her knees; one last breath, straight at the ceiling; then what she is made
	/// of lets go, and she runs away to sludge.</item>
	/// </list>
	/// </summary>
	public partial class Salamancer
	{
		private const float MaxShift = 3f, CinematicRange = 130f * 16f;
		private static readonly Color Glow = new(178, 240, 0);
		private static readonly SoundStyle Roar = SoundID.Zombie105 with { Pitch = -0.55f, Volume = 1.0f }, Tread = SoundID.DD2_OgreGroundPound with { Pitch = -0.2f, Volume = 0.45f, MaxInstances = 2 };
		private static Asset<Texture2D>[] far, body, near, glow, hot, plates;
		private static Asset<Texture2D> mark, halo, puff, puffSmall, crack, wave, shell;
		private int lastPhase = -1, lastTick = -1;
		private float lastStep;

		/// <summary>Something she leaves for a moment: 0 a footfall's dust, 1 a landing's, 2 the floor cracked under her, 3 the air before her roar.</summary>
		private struct Mark
		{
			public Vector2 At;
			public short Age;
			public sbyte Way;
			public byte Kind;
		}

		private const int Footfall = 0, Landing = 1, Cracks = 2, RoarWaves = 3;
		private readonly Mark[] marks = new Mark[10];
		private int nextMark;
		private readonly Vector2[] eyes = new Vector2[9];           // where her eye was, the newest first
		private int newest = -1, newestAge, shellAge, shellHit;     // the plate that lit last and since when; how long her shield has been up; since it was last struck

		private static void LoadVisuals() {
			const string path = "Cogpunk/Content/DisposalFacility/Boss/Salamancer";
			far = DepthLayers.RequestPages(path + "_Far", R.FarPages);
			body = DepthLayers.RequestPages(path, R.BodyPages);
			near = DepthLayers.RequestPages(path + "_Near", R.NearPages);
			glow = DepthLayers.RequestPages(path + "_Glow", R.GlowPages);
			hot = DepthLayers.RequestPages(path + "_Hot", R.HotPages);
			plates = DepthLayers.RequestPages(path + "_Plates", R.PlatePages);
			const string shots = "Cogpunk/Content/DisposalFacility/Boss/Projectiles/";
			mark = DepthLayers.RequestOptional(shots + "LandingMark");
			puff = DepthLayers.RequestOptional(shots + "GroundPuff");
			puffSmall = DepthLayers.RequestOptional(shots + "GroundPuffSmall");
			crack = DepthLayers.RequestOptional(shots + "FloorCrack");
			wave = DepthLayers.RequestOptional(shots + "RoarWave");
			shell = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/Boss/ShieldShell");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
			LoadCritical();
		}

		private static void UnloadVisuals() {
			far = body = near = glow = hot = plates = null;
			mark = halo = puff = puffSmall = crack = wave = shell = null;
			UnloadCritical();
		}

		/// <summary>How far its vessel jumps aside now (px): it is beating at the glass.</summary>
		public float Rattle {
			get {
				if (CurrentPhase != Phase.Intro) {
					return 0f;
				}
				int t = (int)Timer;
				bool blow = t >= IntroCrack && t < IntroCrack + 9 || t >= IntroCrack2 && t < IntroBreak;
				return blow ? t % 6 < 3 ? 2f : -2f : 0f;
			}
		}

		private bool Watched => Vector2.DistanceSquared(Main.LocalPlayer.Center, NPC.Center) < CinematicRange * CinematicRange;

		private void Shake(float strength, int ticks) {
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Watched) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Feet, Vector2.UnitY, strength, 7f, ticks, CinematicRange, "Cogpunk:Salamancer"));
			}
		}

		private static void Motes(Vector2 at, int count, float speed, float spread = 6f) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(at + Main.rand.NextVector2Circular(spread, spread), Main.rand.NextVector2Circular(speed, speed));
			}
		}

		private void Splash(Vector2 at, int count) {
			SoundEngine.PlaySound(SoundID.Splash with { Pitch = -0.5f, Volume = 1f }, at);
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				Dust.NewDustPerfect(at + new Vector2(Main.rand.NextFloat(-70f, 70f), 0f), ModContent.DustType<SludgeSplash>(), new Vector2(Main.rand.NextFloat(-3f, 3f), Main.rand.NextFloat(-9f, -2f)), 0, default, 1.6f);
				SludgeSystem.Mote(at + new Vector2(Main.rand.NextFloat(-80f, 80f), 0f), new Vector2(Main.rand.NextFloat(-2f, 2f), Main.rand.NextFloat(-5f, -1f)));
			}
		}

		private void HitSpray(NPC.HitInfo hit) {
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 at = Feet - new Vector2(Main.rand.NextFloat(-50f, 50f), Main.rand.NextFloat(20f, 160f));
				SludgeSystem.Mote(at, new Vector2(hit.HitDirection * Main.rand.NextFloat(1f, 3.5f), Main.rand.NextFloat(-2.5f, 0.5f)));
			}
		}

		private void Leave(int kind, Vector2 at) {
			marks[nextMark] = new Mark { At = at, Kind = (byte)kind, Way = (sbyte)NPC.direction, Age = 1 };
			nextMark = (nextMark + 1) % marks.Length;
		}

		private static int Lasts(int kind) => kind switch { Footfall => 28, Landing => 40, Cracks => 130, _ => 20 };

		/// <summary>Her weight on one foot (<paramref name="side"/> 0 the near one).</summary>
		private void Tramp(int side) {
			Vector2 at = Feet + new Vector2(NPC.direction * (side == 0 ? 46f : 34f), 0f);
			SoundEngine.PlaySound(Tread with { Pitch = side == 0 ? -0.45f : -0.55f, Volume = 0.75f }, at);
			Shake(meltdown ? 4f : 3.4f, 13);
			Leave(Footfall, at);
			Grit(at, 30f, 6, 3f);
		}

		/// <summary>Bits of the floor thrown up.</summary>
		private static void Grit(Vector2 at, float half, int count, float speed) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(half, 8f), (int)(half * 2f), 6, DustID.Lead, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-speed, speed), -Main.rand.NextFloat(0.5f, 1f) * speed);
					d.scale = Main.rand.NextFloat(0.9f, 1.4f);
				}
			}
		}

		/// <summary>A roar, <paramref name="t"/> ticks into its frames (<see cref="RoarFrame"/>).</summary>
		private void RoarMoments(int t, float strength) {
			if (t == 2) {
				SoundEngine.PlaySound(SoundID.NPCHit56 with { Pitch = -0.8f, Volume = 0.6f }, Feet);          // the breath before it
			}
			else if (t == RoarOut) {
				SoundEngine.PlaySound(Roar, Feet);
				Shake(strength, 54);
			}
			if (t >= RoarOut && t < RoarOut + 46 && (t - RoarOut) % 9 == 0) {
				Leave(RoarWaves, Mouth);
				Grit(Feet + new Vector2(NPC.direction * 60f, 0f), 90f, 3, 2.4f);
			}
		}

		/// <summary>Clients, once a tick: the sounds, sparks and shakes of the moment, each on its tick (a phase that arrives late plays from where it is).</summary>
		private void UpdateVisuals() {
			int t = (int)Timer;
			bool fresh = State != lastPhase;
			bool tick = t != lastTick;
			lastPhase = State;
			lastTick = t;
			for (int k = 0; k < marks.Length; k++) {
				if (marks[k].Age > 0 && ++marks[k].Age > Lasts(marks[k].Kind)) {
					marks[k].Age = 0;
				}
			}
			for (int k = eyes.Length - 1; k > 0; k--) {
				eyes[k] = eyes[k - 1];
			}
			eyes[0] = Eye;
			if (fresh && CurrentPhase is Phase.Dive or Phase.Intro) {
				Array.Fill(eyes, Eye);
			}
			newestAge++;
			shellHit++;
			shellAge = shield > 0 ? shellAge + 1 : 0;
			if (!hidden && !Sunk) {
				float heat = Math.Max(meltdown ? 0.6f : 0.35f, 0.3f + 0.8f * Burning / R.Plates);
				Lighting.AddLight(Feet - new Vector2(0f, 110f), 0.26f * heat, 0.72f * heat, 0.12f * heat);
				Lighting.AddLight(Feet - new Vector2(NPC.direction * 90f, 50f), 0.12f * heat, 0.36f * heat, 0.05f * heat);
				if (meltdown && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
					SludgeSystem.Mote(Feet - new Vector2(NPC.direction * Main.rand.NextFloat(0f, 110f), Main.rand.NextFloat(60f, 160f)), new Vector2(0f, -Main.rand.NextFloat(0.8f, 2f)));
				}
			}
			if (!tick) {
				return;
			}
			if (CurrentPhase != Phase.Walk) {
				lastStep = 0f;
			}
			switch (CurrentPhase) {
				case Phase.Intro:
					IntroMoments(t);
					break;
				case Phase.Walk:
					if (Step != lastStep) {                                // a foot comes down as a step begins, and as the last one ends
						Tramp(((int)Math.Max(Step, lastStep + 1f) - 1) % 2);
						lastStep = Step;
					}
					break;
				case Phase.Sweep: {
					if (fresh) {
						SoundEngine.PlaySound(SoundID.Zombie103 with { Pitch = -0.7f, Volume = 0.7f }, Feet);
					}
					int part = Part(SweepLens, t, out int into);
					if (part == 4 && into == 0) {
						SoundEngine.PlaySound(SoundID.DD2_MonkStaffSwing with { Pitch = -0.7f, Volume = 1f }, Feet);
						SoundEngine.PlaySound(SoundID.DD2_OgreAttack with { Pitch = -0.3f, Volume = 0.9f }, Feet);
					}
					else if (part is 5 or 6 && into == 0) {              // it scours the floor
						Shake(part == 6 ? 7f : 4f, 16);
						Grit(Feet + new Vector2(NPC.direction * TailReach[part] * 0.5f, 0f), TailReach[part] * 0.5f, part == 6 ? 18 : 8, 5f);
					}
					else if (part == 6 && into == 1) {
						SoundEngine.PlaySound(Tread, Feet);
						Leave(Footfall, Feet + new Vector2(NPC.direction * 150f, 0f));
					}
					break;
				}
				case Phase.Bite:
					BiteMoments();
					break;
				case Phase.Burp:
					BurpMoments(t);
					break;
				case Phase.Breath:
					BreathMoments(t);
					break;
				case Phase.Dive:
					JumpMoments();
					break;
				case Phase.Shout:
					ShoutMoments(t);
					break;
				case Phase.Critical:
					CriticalMoments(t);
					break;
				case Phase.Shift:
					if (t == 4) {
						SoundEngine.PlaySound(SoundID.NPCHit56 with { Pitch = -0.9f, Volume = 1f }, Feet);
					}
					RoarMoments(t - StaggerTicks, 10f);
					if (t > StaggerTicks) {
						Motes(Feet - new Vector2(NPC.direction * 40f, 100f), 2, 6f, 50f);
					}
					break;
				case Phase.Dying:
					DyingMoments(t);
					break;
				case Phase.Leave:
					if (t == 20) {
						Splash(Feet, 20);
					}
					break;
			}
		}

		/// <summary>One more of her plates burns: a flash on it, and a note a step higher than the last one's; the last brings her shield.</summary>
		private void PlateMoment(int count) {
			newest = count - 1;
			newestAge = 0;
			if (!Watched) {
				return;
			}
			float p = count / (float)R.Plates;
			Vector2 at = PlateAt(newest);
			SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.85f + 1.25f * p, Volume = 0.30f + 0.30f * p, MaxInstances = 3 }, at);
			Motes(at, 3 + count / 4, 2.4f, 5f);
			if (count < R.Plates) {
				return;
			}
			SoundEngine.PlaySound(SoundID.DD2_EtherianPortalSpawnEnemy with { Pitch = -0.3f, Volume = 1f }, Feet);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.5f, Volume = 0.8f }, Feet);
			Shake(5f, 20);
			for (int k = 0; k < R.Plates; k++) {
				Motes(PlateAt(k), 3, 4.5f, 6f);
			}
		}

		/// <summary>A hit her shield took: it rings where it was struck; the last one breaks it.</summary>
		private void ShieldStruck(bool broken) {
			shellHit = 0;
			if (!broken) {
				SoundEngine.PlaySound(SoundID.NPCHit34 with { Pitch = 0.1f, Volume = 0.5f, MaxInstances = 3 }, Feet);
				return;
			}
			SoundEngine.PlaySound(SoundID.Shatter with { Pitch = 0.1f, Volume = 1f }, Feet);
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.4f, Volume = 1f }, Feet);
			Shake(6f, 18);
			for (int k = 0; k < 60 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 way = Main.rand.NextVector2CircularEdge(1f, 1f);
				SludgeSystem.Mote(Feet + new Vector2(0f, -112f) + way * new Vector2(160f, 118f), way * Main.rand.NextFloat(1f, 5f));
			}
		}

		private void BiteMoments() {
			int step = (int)Step, at = StepTimer;
			bool leaps = aim == Leaping;
			if (leaps && step is 2 or 5 && thud == 1) {                  // all of her, out of the air
				SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.7f, Volume = 0.9f }, Feet);
				SoundEngine.PlaySound(Tread with { Pitch = -0.7f, Volume = 1f }, Feet);
				Shake(12f, 30);
				Leave(Cracks, Feet);
				Leave(Landing, Feet);
				Grit(Feet, 100f, 22, 5.5f);
			}
			switch (step) {
				case 0:
					if (at == 1) {
						SoundEngine.PlaySound(SoundID.Zombie103 with { Pitch = -0.9f, Volume = 0.9f }, Feet);
					}
					break;
				case 1:
					if (at == 1) {
						SoundEngine.PlaySound(SoundID.DD2_OgreAttack with { Pitch = -0.1f, Volume = 1f }, Feet);
						SoundEngine.PlaySound(SoundID.DD2_MonkStaffSwing with { Pitch = -0.6f, Volume = 1f }, Feet);
						Leave(Landing, leaps ? new Vector2(Feet.X, LeapFloor) : Feet - new Vector2(NPC.direction * 40f, 0f));       // she kicks off
						Shake(leaps ? 9f : 6f, leaps ? 22 : 16);
						if (leaps) {
							Grit(new Vector2(Feet.X, LeapFloor), 80f, 18, 5f);
						}
					}
					if (at % 3 == 0 && !leaps) {
						Grit(Feet, 40f, 5, 4f);
					}
					break;
				case 2:
					if (at == 1) {                                     // she has them
						SoundEngine.PlaySound(SoundID.NPCHit18 with { Pitch = -0.4f, Volume = 1f }, Grip);
						SoundEngine.PlaySound(SoundID.Item2 with { Pitch = -0.9f, Volume = 1f }, Grip);
						Shake(9f, 14);
						Blood(16, 4f);
					}
					break;
				case 3:
					if (at % 9 == 1) {
						SoundEngine.PlaySound(SoundID.DD2_MonkStaffSwing with { Pitch = -0.2f, Volume = 0.8f, MaxInstances = 3 }, Grip);
						Shake(5f, 9);
						Blood(6, 5f);
					}
					break;
				case 4:
					if (at == ThrowAt) {
						SoundEngine.PlaySound(SoundID.DD2_JavelinThrowersAttack with { Pitch = -0.6f, Volume = 1f }, Grip);
						SoundEngine.PlaySound(SoundID.DD2_OgreAttack with { Pitch = -0.3f, Volume = 0.8f }, Feet);
						Shake(5f, 12);
					}
					break;
				default:
					if (at == 1) {
						SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.5f, Volume = 0.9f }, Grip);       // teeth on teeth
						if (!leaps) {
							SoundEngine.PlaySound(Tread, Feet);
							Leave(Footfall, Feet + new Vector2(NPC.direction * 60f, 0f));
							Shake(4f, 12);
						}
					}
					break;
			}
		}

		/// <summary>From between her teeth.</summary>
		private void Blood(int count, float speed) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Grip - new Vector2(12f), 24, 24, DustID.Blood, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(speed, speed) - new Vector2(0f, 1f);
					d.scale = Main.rand.NextFloat(1f, 1.6f);
				}
			}
		}

		/// <summary>Whoever she threw goes into the sludge (<see cref="SalamancerVictim"/> says when).</summary>
		internal void SplashFrom(Vector2 at) => Splash(at + new Vector2(0f, 14f), 34);

		private void BurpMoments(int t) {
			if (t is 4 or 18 or 30) {
				SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -1f + t * 0.012f, Volume = 0.8f }, Feet);          // it comes up
			}
			else if (t == BurpOpen) {
				SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = -0.95f, Volume = 1f }, Mouth);
				SoundEngine.PlaySound(SoundID.Zombie103 with { Pitch = -1f, Volume = 0.7f }, Mouth);
				Shake(4f, 24);
				Motes(Mouth, 14, 3f);
			}
			if (t < BurpOpen) {
				Gather(Rig(R.MouthX[Frame] * 0.6f, R.MouthY[Frame] + 34f), 60f + t);
			}
			else if (t < BurpOpen + BurpGrow && t % 3 == 0) {
				Motes(Mouth, 2, 2f);
			}
		}

		private void ShoutMoments(int t) {
			RoarMoments(t, 8f);
			int f = t - ShoutWarn;
			if (f < 0) {
				Gather(Heart, 170f);
				return;
			}
			if (f >= ShoutParts * ShoutPart) {
				return;
			}
			if (f % ShoutPart == 0) {
				SoundEngine.PlaySound(SoundID.Item122 with { Pitch = -0.45f + 0.12f * (f / ShoutPart), Volume = 0.9f }, Heart);
				if (f > 0) {
					SoundEngine.PlaySound(Roar with { Volume = 0.55f, Pitch = -0.45f + 0.05f * (f / ShoutPart), MaxInstances = 2 }, Feet);
				}
				Motes(Heart, 24, 8f);
				Shake(6f, 24);
			}
			if (f % 9 == 0) {
				Leave(RoarWaves, Mouth);
				Shake(2.4f, 10);
			}
		}

		/// <summary>Specks drawn in to a point.</summary>
		private static void Gather(Vector2 at, float range) {
			for (int k = 0; k < 2 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 off = Main.rand.NextVector2CircularEdge(range, range) * Main.rand.NextFloat(0.6f, 1f);
				SludgeSystem.Mote(at + off, -off * 0.05f);
			}
		}

		private void BreathMoments(int t) {
			int fire = t - ChargeTicks;
			if (fire < 0) {
				int slow = ChargeTicks - SlowLead;
				if (t < slow && t % 7 == 1) {                        // it climbs her, belly, chest and throat
					SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.7f + 1.2f * t / slow, Volume = 0.8f, MaxInstances = 4 }, Feet);
				}
				else if (t == slow) {                                // time stops
					SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = -0.7f, Volume = 1f }, Feet);
				}
				for (int k = t < slow ? 1 : 3; k > 0; k--) {
					Gather(Mouth, 90f + 90f * t / ChargeTicks);
				}
				return;
			}
			if (fire == 0) {
				SoundEngine.PlaySound(SoundID.Zombie104 with { Pitch = -0.25f, Volume = 1f }, Feet);
				SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.8f, Volume = 1f }, Feet);
				Shake(15f, 40);
				Leave(Landing, Feet + new Vector2(-NPC.direction * 20f, 0f));       // braced against it
				Leave(RoarWaves, Mouth);
				Grit(Feet, 90f, 16, 5f);
				if (Watched && FacilitySystem.InHall(Main.LocalPlayer.Center, 8)) {
					ScreenFlash.Flash(9);
				}
			}
			else if (fire < FireTicks) {
				if (fire % 12 == 0) {
					Shake(4.5f, 14);
				}
			}
			else if (fire % 3 == 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Mouth - new Vector2(8f, 6f), 16, 8, DustID.Smoke, out Dust d)) {
				d.velocity = new Vector2(NPC.direction * Main.rand.NextFloat(0.3f, 1.2f), -Main.rand.NextFloat(0.8f, 2f));      // it has taken everything out of her
				d.scale = Main.rand.NextFloat(1.2f, 1.9f);
				d.noGravity = true;
			}
		}

		private void JumpMoments() {
			int step = (int)Step, at = StepTimer;
			if (at == 1 && step is 1 or 4) {
				SoundEngine.PlaySound(SoundID.DD2_OgreAttack with { Pitch = -0.6f, Volume = 0.9f }, Feet);
				if (step == 4) {
					Splash(Feet, 46);
				}
				else {
					Leave(Landing, Feet);                            // she kicks off
					Grit(Feet, 70f, 14, 4f);
				}
				Shake(6f, 18);
			}
			else if (at == 1 && step == 5) {
				SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.6f, Volume = 1f }, Feet);
				SoundEngine.PlaySound(Tread with { Pitch = -0.7f, Volume = 1f }, Feet);
				Shake(16f, 38);
				Leave(Cracks, Feet);
				Leave(Landing, Feet);
				Grit(Feet, 110f, 30, 6.5f);
			}
			else if (at == 1 && step == 2) {
				Splash(Feet, 40);
				Shake(4f, 16);
			}
			if (Bubbling(out Vector2 basin, out float near)) {
				if (at % 11 == 0) {
					SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.8f + 0.6f * near, Volume = 0.5f + 0.5f * near, MaxInstances = 3 }, basin);
				}
				for (int k = 0; k < 1 + (int)(near * 5f) && CogpunkClientConfig.RollEffect(); k++) {
					Dust.NewDustPerfect(basin + new Vector2(Main.rand.NextFloat(-80f, 80f), 0f), ModContent.DustType<SludgeSplash>(), new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), -Main.rand.NextFloat(1f, 3f + near * 5f)), 0, default, 1.5f);
				}
				Lighting.AddLight(basin - new Vector2(0f, 20f), 0.4f * near, 1f * near, 0.2f * near);
			}
		}

		// --- the cinematics ---

		private void IntroMoments(int t) {
			Rectangle box = SalamancerSystem.Vessel;
			Vector2 glass = new(box.X * 16f + box.Width * 8f, box.Y * 16f + 122f);
			if (Watched) {
				CinematicCamera.Request(Vector2.Lerp(glass, Feet - new Vector2(0f, 110f), MathHelper.Clamp((t - IntroBreak) / 40f, 0f, 1f)), CinematicCamera.Envelope(t, IntroTicks, 34f, 26f));
			}
			if (t == 2) {
				SoundEngine.PlaySound(SoundID.Item94 with { Pitch = -0.6f, Volume = 0.8f }, glass);
			}
			if (t is IntroEyes or IntroEyes + 1) {
				Motes(glass + new Vector2(-24f, -30f), 5, 0.6f);
			}
			if (t is > 6 and < IntroBreak && t % 32 == 8) {
				SoundEngine.PlaySound(SoundID.Item113 with { Pitch = 0.2f, Volume = 0.55f }, glass);       // the hall's alarm
			}
			if (t is IntroCrack or IntroCrack2) {
				SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.7f, Volume = 1f }, glass);
				SoundEngine.PlaySound(Tread, glass);
				Shake(t == IntroCrack ? 4f : 7f, 16);
				Shards(glass, 10);
			}
			if (t == IntroBreak) {
				SoundEngine.PlaySound(SoundID.Shatter with { Pitch = -0.5f, Volume = 1.2f }, glass);
				SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.4f }, glass);
				Shake(12f, 34);
				Shards(glass, 70);
				Splash(Feet - new Vector2(0f, 10f), 60);
				Motes(glass, 50, 8f, 60f);
			}
			if (t == IntroBreak + 1) {
				Leave(Landing, Feet);
				Leave(Cracks, Feet);
			}
			RoarMoments(t - IntroRoar, 10f);
			if (t == IntroRoar + RoarOut && Watched) {
				BossTitleSystem.Show(this.GetLocalization("TitleName"), this.GetLocalization("Epithet"), 100);
			}
		}

		private static void Shards(Vector2 at, int count) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(62f, 80f), 124, 160, DustID.Glass, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(6f, 6f) + new Vector2(0f, -1.5f);
					d.scale = Main.rand.NextFloat(1f, 1.6f);
				}
			}
		}

		private void DyingMoments(int t) {
			if (Watched) {
				CinematicCamera.Request(Feet - new Vector2(0f, t < MeltTick ? 104f : 44f), CinematicCamera.Envelope(t, DeathTicks, 30f, 40f));
			}
			if (t is 2 or 34 or 60) {
				SoundEngine.PlaySound(SoundID.NPCHit56 with { Pitch = -0.9f, Volume = 0.9f }, Feet);
				Motes(Feet - new Vector2(0f, 80f), 16, 5f, 40f);
			}
			else if (t == 70) {                                      // her knees
				SoundEngine.PlaySound(Tread with { Volume = 0.9f }, Feet);
				Shake(8f, 20);
				Leave(Landing, Feet);
				Grit(Feet, 80f, 14, 4f);
			}
			else if (t == CryTick) {
				SoundEngine.PlaySound(Roar with { Pitch = -0.8f }, Feet);
				SoundEngine.PlaySound(SoundID.Zombie104 with { Pitch = -0.4f, Volume = 1f }, Feet);
				Shake(9f, CryTicks);
			}
			else if (t == MeltTick) {
				SoundEngine.PlaySound(SoundID.NPCDeath10 with { Pitch = -0.6f, Volume = 0.9f }, Feet);
				SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = -0.8f, Volume = 1f }, Feet);
			}
			if (t > MeltTick && t < MeltTick + 70 && t % 3 == 0) {
				Motes(Feet - new Vector2(Main.rand.NextFloat(-90f, 90f), Main.rand.NextFloat(0f, 60f)), 3, 1.6f);
			}
			if (Crying(out Vector2 from, out Vector2 way, out float reach, out _)) {
				for (float d = 0f; d < reach; d += 60f) {
					Lighting.AddLight(from + way * d, 0.42f, 0.95f, 0.22f);
				}
				Motes(from + way * reach, 4, 5f, 14f);
			}
		}

		/// <summary>Its last breath, straight up out of its mouth.</summary>
		private bool Crying(out Vector2 from, out Vector2 way, out float reach, out int clock) {
			clock = IsDying ? (int)Timer - CryTick : -1;
			from = Mouth;
			float a = MathHelper.ToRadians(R.MouthAngle[Frame] + 8f);
			way = new Vector2(NPC.direction * MathF.Cos(a), -MathF.Sin(a));
			reach = 0f;
			if (clock < 0 || clock >= CryTicks) {
				return false;
			}
			reach = AtomicBreath.Reach(from, way);
			return true;
		}

		// --- drawing ---

		/// <summary>Her clock for what is drawn from it: in a slow motion her own ticks are far apart, and it goes on evenly between two of them.</summary>
		private float Clock => Timer + SlowMotion.HeldFraction(NPC.Center);

		private Vector2 Eye => Rig(R.EyeX[Frame], R.EyeY[Frame]);

		/// <summary>How dark the hall goes round her (0-1): as time stops before her breath, until it is out; and all through her last charge.</summary>
		private float Dark {
			get {
				if (CurrentPhase == Phase.Critical) {
					return CriticalDark;
				}
				if (CurrentPhase != Phase.Breath) {
					return 0f;
				}
				float t = Clock - (ChargeTicks - SlowLead);
				return 0.52f * (t < -10f ? 0f : t < 6f ? (t + 10f) / 16f : MathHelper.Clamp((SlowLead + 16f - t) / 14f, 0f, 1f));
			}
		}

		/// <summary>What she has left: `front`, over her (the dust, the waves), or under her (the cracks).</summary>
		private void DrawMarks(SpriteBatch sb, Vector2 screenPos, bool front) {
			for (int k = 0; k < marks.Length; k++) {
				ref Mark m = ref marks[k];
				if (m.Age <= 0 || front == (m.Kind == Cracks)) {
					continue;
				}
				Vector2 at = m.At - screenPos;
				at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y));
				if (m.Kind == Cracks) {
					if (crack?.IsLoaded == true) {
						int f = Math.Min(4, m.Age / 22);
						float fade = Math.Min(1f, (Lasts(Cracks) - m.Age) / 30f);
						sb.Draw(crack.Value, at + new Vector2(0f, -2f), new Rectangle(0, f * 20, crack.Width(), 18), Color.White * fade, 0f, new Vector2(crack.Width() / 2f, 0f), 1f, SpriteEffects.None, 0f);
					}
				}
				else if (m.Kind == RoarWaves) {
					if (wave?.IsLoaded == true) {
						bool left = m.Way < 0;
						Rectangle source = new(0, Math.Min(4, m.Age / 4) * 158, wave.Width(), 156);
						at.X += m.Way * m.Age * 4f;
						sb.Draw(wave.Value, at, source, Color.White * Math.Min(1f, (Lasts(RoarWaves) - m.Age + 4) / 12f), 0f, new Vector2(left ? wave.Width() : 0f, 78f), 1f,
							left ? SpriteEffects.None : SpriteEffects.FlipHorizontally, 0f);
					}
				}
				else {
					Asset<Texture2D> sheet = m.Kind == Landing ? puff : puffSmall;
					if (sheet?.IsLoaded == true) {
						int high = sheet.Height() / 8, f = Math.Min(7, m.Age * 8 / (Lasts(m.Kind) + 1));
						Color light = Color.Lerp(Lighting.GetColor((int)(m.At.X / 16f), (int)(m.At.Y / 16f) - 1), Color.White, 0.12f);
						sb.Draw(sheet.Value, at + new Vector2(0f, 2f), new Rectangle(0, f * high, sheet.Width(), high - 2), light, 0f, new Vector2(sheet.Width() / 2f, high - 2), 1f, SpriteEffects.None, 0f);
					}
				}
			}
		}

		private bool EyeShut => IsDying && Timer >= MeltTick || CurrentPhase == Phase.Leave || CurrentPhase == Phase.Dive && Step == 2f;

		/// <summary>The line her eye draws on the dark as she moves; under her, so that it never crosses her.</summary>
		private void DrawEyeTrail(SpriteBatch sb, Vector2 screenPos) {
			if (EyeShut) {
				return;
			}
			Texture2D px = TextureAssets.MagicPixel.Value;
			for (int k = eyes.Length - 1; k > 0; k--) {
				Vector2 a = eyes[k], b = eyes[k - 1];
				float d = Vector2.Distance(a, b);
				if (d is < 2.5f or > 90f) {
					continue;
				}
				float fade = 1f - k / (float)eyes.Length;
				sb.Draw(px, a - screenPos, new Rectangle(0, 0, 1, 1), new Color(150, 240, 0, 0) * (0.75f * fade), (b - a).ToRotation(), new Vector2(0f, 0.5f), new Vector2(d + 1f, 2f + 4f * fade), SpriteEffects.None, 0f);
			}
		}

		/// <summary>And its own light, over her.</summary>
		private void DrawEye(SpriteBatch sb, Vector2 screenPos, float beat) {
			if (!EyeShut && halo?.IsLoaded == true) {
				float size = (meltdown || CurrentPhase == Phase.Breath ? 78f : 54f) * beat * (CurrentPhase == Phase.Bite && Step == 0f ? 1f + 0.9f * StepTimer / CoilLength : 1f);
				sb.Draw(halo.Value, Eye - screenPos, null, new Color(130, 230, 0, 0) * 0.42f, 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None, 0f);
			}
		}

		/// <summary>The light her skin is drawn in.</summary>
		internal Color SkinLight => Color.Lerp(Lighting.GetColor((int)(Feet.X / 16f), (int)((Feet.Y - 80f) / 16f)), Color.White, 0.28f);

		/// <summary>The middle of one of her plates in this frame, in the world.</summary>
		private Vector2 PlateAt(int plate) {
			int i = (Math.Clamp(Frame, 0, R.Frames - 1) * R.Plates + Math.Clamp(plate, 0, R.Plates - 1)) * DepthLayers.FrameFields;
			return R.PlateParts[i + 3] > 0 ? Rig(R.PlateParts[i + 3] * 0.5f - R.PlateParts[i + 5], R.PlateParts[i + 4] * 0.5f - R.PlateParts[i + 6]) : Feet - new Vector2(NPC.direction * 60f, 90f);
		}

		/// <summary>Those of her plates that burn, each over her as it comes, and their light on the air; the newest flashes.</summary>
		private void DrawPlates(SpriteBatch sb, Vector2 anchor, int frame, int sunk, bool flip, float scale, bool whole, bool page) {
			float burning = Burning;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			for (int k = 0; k < R.Plates; k++) {
				float a = MathHelper.Clamp(burning - k, 0f, 1f);
				if (a <= 0f) {
					break;
				}
				int row = frame * R.Plates + k;
				DepthLayers.DrawFrame(sb, plates, R.PlateParts, row, anchor, sunk, Color.White * a, flip, scale, whole: whole, piece: true);
				if (page) {
					continue;
				}
				if (k == newest && newestAge < 14 && Filling) {       // it has just caught
					float f = 1f - newestAge / 14f;
					DepthLayers.DrawFrame(sb, plates, R.PlateParts, row, anchor, sunk, new Color(200, 255, 120, 0) * (calm ? 0.35f * f : 0.9f * f), flip, scale, whole: whole);
				}
				if (halo?.IsLoaded == true && !(sunk > 0)) {
					int i = row * DepthLayers.FrameFields;
					float size = Math.Max(R.PlateParts[i + 3], R.PlateParts[i + 4]);
					if (size > 0f) {
						sb.Draw(halo.Value, PlateAt(k) - Main.screenPosition, null, new Color(80, 210, 10, 0) * (0.20f * a), 0f, halo.Size() * 0.5f, (size + 46f) / halo.Width(), SpriteEffects.None, 0f);
					}
				}
			}
		}

		/// <summary>The shell of light her full plates give her: it closes round her, breathes, rings when it is struck, and thins as it is spent.</summary>
		private void DrawShield(SpriteBatch sb, Vector2 screenPos) {
			if (shield <= 0 || shell?.IsLoaded != true || Sunk) {
				return;
			}
			float come = Math.Min(1f, shellAge / 16f), struck = shellHit < 10 ? 1f - shellHit / 10f : 0f, full = MathHelper.Clamp(shield / Math.Max(1f, NPC.lifeMax * ShieldShare), 0f, 1f);
			if (CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				struck *= 0.4f;
			}
			Vector2 at = Feet + new Vector2(NPC.direction * 14f, -112f) - screenPos;
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			float strength = come * (0.38f + 0.34f * full + 0.08f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)) + 0.5f * struck;
			sb.Draw(shell.Value, at, null, new Color(255, 255, 255, 0) * strength, 0f, shell.Size() * 0.5f, 1f, SpriteEffects.None, 0f);
			int wide = shell.Width(), band = 34, x = (int)(Main.GlobalTimeWrappedHourly * 150f) % (wide + 220) - band;      // a gleam that goes over it
			Rectangle strip = new(Math.Clamp(x, 0, wide), 0, Math.Clamp(x + band, 0, wide) - Math.Clamp(x, 0, wide), shell.Height());
			if (strip.Width > 0) {
				sb.Draw(shell.Value, at + new Vector2(strip.X - wide * 0.5f, 0f), strip, new Color(255, 255, 255, 0) * (0.7f * come), 0f, new Vector2(0f, shell.Height() * 0.5f), 1f, SpriteEffects.None, 0f);
			}
		}

		/// <summary>Her three planes in one colour.</summary>
		private void DrawBody(SpriteBatch sb, Vector2 anchor, int frame, int sunk, Color light, bool flip, float scale, bool whole, float shift) {
			DepthLayers.DrawParts(sb, far, R.FarAt, R.FarParts, frame, anchor + new Vector2(DepthLayers.Shift(anchor, DepthLayers.Far, shift).X, 0f), sunk, DepthLayers.Tint(light, DepthLayers.Far), flip, scale, whole: whole);
			DepthLayers.DrawParts(sb, body, R.BodyAt, R.BodyParts, frame, anchor, sunk, light, flip, scale, whole: whole);
			DepthLayers.DrawParts(sb, near, R.NearAt, R.NearParts, frame, anchor + new Vector2(DepthLayers.Shift(anchor, DepthLayers.Near, shift).X, 0f), sunk, light, flip, scale, whole: whole);
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool page = NPC.IsABestiaryIconDummy;
			if (!page) {
				if (!Watched) {
					return false;                                    // somewhere else in the world: she is always asked to be drawn (NPCID.Sets.MustAlwaysDraw)
				}
				if (hidden || Sunk) {
					DrawMarks(spriteBatch, screenPos, front: false);
					DrawMarks(spriteBatch, screenPos, front: true);
					return false;
				}
			}
			int frame = Frame;
			bool flip = !page && NPC.direction > 0;
			Vector2 anchor = Feet - screenPos;
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			Color light = page ? Color.White : SkinLight;
			float shift = page ? 0f : MaxShift, scale = page ? NPC.scale : 1f;
			bool cut = CurrentPhase == Phase.Dive && Step == 2f;            // the surface hides what is under it
			int sunk = cut ? Math.Min(40, StepTimer * 40 / SwimTicks) : 0;
			bool last = CurrentPhase == Phase.Critical && !page;
			if (!page) {
				float dark = Dark * (CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f);
				if (dark > 0.01f) {                                   // everything drawn so far: the hall, not her nor anybody in it
					spriteBatch.Draw(TextureAssets.MagicPixel.Value, new Rectangle(-Main.screenWidth / 2, -Main.screenHeight / 2, Main.screenWidth * 2, Main.screenHeight * 2), new Rectangle(0, 0, 1, 1), new Color(2, 12, 4) * dark);
				}
				DrawMarks(spriteBatch, screenPos, front: false);
				if (last) {
					DrawCriticalBehind(spriteBatch, screenPos);
				}
				DrawWarnings(spriteBatch, screenPos);
				DrawEyeTrail(spriteBatch, screenPos);
				if (Falling || CurrentPhase == Phase.Bite && Step == 1f) {      // her lights trail behind her
					for (int k = 3; k > 0; k--) {
						DepthLayers.DrawParts(spriteBatch, glow, R.GlowAt, R.GlowParts, frame, anchor - NPC.velocity * (k * 1.6f), 0, new Color(110, 220, 20, 0) * (0.42f - 0.10f * k), flip, scale, whole: true);
					}
				}
			}
			DrawBody(spriteBatch, anchor, frame, sunk, light, flip, scale, !cut, shift);
			float beat = 0.86f + 0.14f * MathF.Sin(Main.GlobalTimeWrappedHourly * (meltdown ? 7f : 2.6f));
			float out0 = last ? CriticalGlow : 1f;                       // as her last charge begins everything in her goes out
			DepthLayers.DrawParts(spriteBatch, glow, R.GlowAt, R.GlowParts, frame, anchor, sunk, Color.White * (beat * out0), flip, scale, whole: !cut);
			float heat = page ? 0f : Math.Max(meltdown && !last ? 0.55f : 0f, Burning / R.Plates) * (CurrentPhase == Phase.Dying ? 0f : 1f);
			if (heat > 0f) {                                           // the more of her plates burn, the hotter the cracks in her
				DepthLayers.DrawParts(spriteBatch, hot, R.HotAt, R.HotParts, frame, anchor, sunk, Color.White * (heat * (0.80f + 0.20f * beat)), flip, scale, whole: !cut);
			}
			DrawPlates(spriteBatch, anchor, frame, sunk, flip, scale, !cut, page);
			if (page) {
				return false;
			}
			Color sheen = GrabSheen;
			if (sheen != Color.Transparent) {
				DrawBody(spriteBatch, anchor, frame, 0, sheen, flip, scale, true, shift);
			}
			DrawEye(spriteBatch, screenPos, beat * out0);
			DrawShield(spriteBatch, screenPos);
			DrawMarks(spriteBatch, screenPos, front: true);
			if (last) {
				DrawCriticalFront(spriteBatch, screenPos);
			}
			if (Crying(out Vector2 from, out Vector2 way, out float reach, out int clock)) {
				float wide = Math.Min(1f, Math.Min((clock + 1) / 8f, (CryTicks - clock) / 12f));
				Main.instance.LoadProjectile(ModContent.ProjectileType<AtomicBreath>());
				AtomicBreath.DrawBeam(TextureAssets.Projectile[ModContent.ProjectileType<AtomicBreath>()].Value, from, way, reach, wide, clock);
			}
			return false;
		}

		/// <summary>Dots that run along a line: it will go this way.</summary>
		private static void Dots(SpriteBatch sb, Vector2 from, Vector2 way, float reach, float strength, int thick, float every = 36f, int size = 18) {
			float run = Main.GameUpdateCount * 5 % every, turn = way.ToRotation();
			for (float d = 30f + run; d < reach; d += every) {
				Vector2 at = from + way * d;
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle((int)at.X, (int)at.Y, size, thick), new Rectangle(0, 0, 1, 1), Glow * strength, turn, new Vector2(0.5f, 0.5f), SpriteEffects.None, 0f);
			}
		}

		/// <summary>She is going to leap: dots up the way her jaws will go, and two rows of teeth that close on where they will be: on her target, until she has made up her
		/// mind.</summary>
		private void DrawLeapWarning(SpriteBatch sb, Vector2 screenPos, float soon) {
			Vector2 from = Grip - screenPos, to = (StepTimer < CoilLength - AimLock && TargetPlayer is Player target ? target.Center : leapAt) - screenPos;
			Texture2D px = TextureAssets.MagicPixel.Value;
			Rectangle dot = new(0, 0, 1, 1);
			const int Count = 11;
			float run = Main.GameUpdateCount % 12 / 12f, strength = 0.20f + 0.55f * soon;
			for (int k = 0; k < Count; k++) {
				float p = (k + run) / Count * 0.92f, down = (1f - p) * (1f - p);      // straight on, and up like something thrown
				Vector2 at = new(MathHelper.Lerp(from.X, to.X, p), MathHelper.Lerp(to.Y, from.Y, down)), way = new(to.X - from.X, 2f * (1f - p) * (to.Y - from.Y));
				sb.Draw(px, new Rectangle((int)at.X, (int)at.Y, 16, 6), dot, Glow * (strength * (0.4f + 0.6f * p)), way.ToRotation(), new Vector2(0.5f, 0.5f), SpriteEffects.None, 0f);
			}
			to = Even(to);
			int gap = (int)MathHelper.Lerp(34f, 13f, soon * soon) * 2;
			for (int side = -1; side <= 1; side += 2) {
				for (int n = -2; n <= 2; n++) {
					int x = (int)to.X + n * 18, y = (int)to.Y + side * (gap - Math.Abs(n) * 4), big = n == 0 ? 1 : 0;
					for (int row = 0; row < 4 + big; row++) {               // a tooth, its point to the middle
						int wide = Math.Max(2, 10 + big * 2 - row * 3 / 2 * 2), at = y - side * row * 4;
						sb.Draw(px, new Rectangle(x - wide / 2, side < 0 ? at : at - 4, wide, 4), dot, Glow * strength);
					}
				}
			}
		}

		/// <summary>Under her: where she will come down; the six ways of what her tail will throw; how far her jaws will come; the line her breath will start along
		/// and the light that gathers in her mouth.</summary>
		private void DrawWarnings(SpriteBatch spriteBatch, Vector2 screenPos) {
			if (CurrentPhase == Phase.Dive && Step == 4f && mark?.IsLoaded == true) {
				Ground(out _, out _, out float floor);
				Rectangle source = new(0, (int)(Main.GameUpdateCount / 5 % 4) * 20, mark.Width(), 18);
				spriteBatch.Draw(mark.Value, new Vector2(leapX, floor - 2f) - screenPos, source, Color.White, 0f, new Vector2(source.Width / 2f, 9f), new Vector2(1.9f, 1f), SpriteEffects.None, 0f);
			}
			if (CurrentPhase == Phase.Sweep && Timer >= FanTick - FanWarn && Timer < FanTick + 4) {
				float soon = MathHelper.Clamp((Timer - FanTick + FanWarn) / FanWarn, 0f, 1f);
				for (int n = 0; n < FanShots; n++) {
					FanLine(n, out Vector2 start, out Vector2 to);
					Dots(spriteBatch, start - screenPos, to, 90f + 260f * soon, 0.55f * soon, 4, 30f, 14);
				}
			}
			if (CurrentPhase == Phase.Bite && Step == 0f && aim == Leaping) {
				DrawLeapWarning(spriteBatch, screenPos, Math.Min(1f, StepTimer / (float)CoilLength));
			}
			else if (CurrentPhase == Phase.Bite && Step == 0f) {
				float soon = StepTimer / (float)CoilLength;
				Ground(out _, out _, out float ground);
				Dots(spriteBatch, new Vector2(Feet.X + NPC.direction * 60f, ground - 4f) - screenPos, new Vector2(NPC.direction, 0f), 330f * Math.Min(1f, soon * 1.6f), 0.20f + 0.5f * soon, 6, 34f, 20);
			}
			int charge = CurrentPhase == Phase.Breath ? (int)Timer : -1;
			if (charge < 0 || charge >= ChargeTicks) {
				return;
			}
			float k = charge / (float)ChargeTicks;
			if (halo?.IsLoaded == true) {
				spriteBatch.Draw(halo.Value, Mouth - screenPos, null, new Color(118, 228, 0, 0) * (0.80f * k), 0f, halo.Size() * 0.5f, (0.35f + 0.85f * k * k) * 210f / halo.Width(), SpriteEffects.None, 0f);
			}
			// the line it will take: along its whole sweep once, faint, while her plates light; then still, where the beam begins
			int slow = ChargeTicks - SlowLead;
			float sweep = charge < 8 ? 0f : MathHelper.Clamp((charge - 8f) / (slow - 12f), 0f, 1f);
			bool stands = charge >= slow - 4;
			BreathLine(stands ? 0 : (int)(sweep * FireTicks * (meltdown ? 0.5f : 1f)), out Vector2 from, out Vector2 way);
			Dots(spriteBatch, from - screenPos, way, AtomicBreath.Reach(from, way), stands ? 0.85f : Math.Min(1f, charge / 8f) * 0.38f, stands ? 6 : 4);
		}
	}
}
