using System;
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
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Bezorro.BezorroRigData;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// Bezorro's looks (clients; the slow motions every side). His sheets are packed (<see cref="DepthLayers.DrawFrame"/>, tables in <see cref="R"/>):
	/// the shut wing cases behind him, him, what glows, the light his cuts leave (added to the scene). In the air the cases lift and the hind wings
	/// beat behind whatever pose he strikes, joined where that pose's back is (<see cref="R.BackX"/>) and drawn for its lean (<see
	/// cref="R.BackTilt"/>); the wings are see-through (<see cref="WingOpacity"/>: membranes). Which frame shows when: Bezorro.Frames.cs. Effects: the
	/// rift, the shield, the gleams, the telegraphs and the strokes' trails (lines of light), the dodges' and dashes' afterimages (the Ninja's
	/// shadows), the stun's stars, the sparks and motes of his end; the camera locks for the intro and the death, as for every Cogpunk boss.
	/// </summary>
	public partial class Bezorro
	{
		public const float WingOpacity = 0.62f;
		public const float WingTicks = 6f;
		public const int WingFlapTicks = 2;                         // a rhinoceros beetle's quick buzz: four beats in 8 ticks (4 while he dashes)
		public const int RiftFrames = 11, RiftW = 76, RiftH = 180;
		public const int ShieldFrames = 6, ShieldW = 104, ShieldH = 132, ShieldMiddle = 56;       // 0.71.0: he is 34% smaller, and so is it
		public const int GleamFrames = 4, GleamSize = 22;
		/// <summary>The marked dashes' marks (BezorroMark.png, a vertical strip of <see cref="MarkSize"/> cells): the ring's
		/// stamp-in frames, its steady frame and its hot frame, then the digits 1 to 4.</summary>
		public const int MarkSize = 64, MarkStampFrames = 3, MarkSteadyFrame = 3, MarkHotFrame = 4, MarkDigitFrame = 5, MarkFrames = 9;
		public const int MarkStampTicks = 3;                        // ticks a stamp-in frame
		public const int MarkLineGrow = 6;                          // ticks the line takes to reach a new mark
		public const int Afterimages = 6;
		public const int TrailTicks = 34;
		public const int TitleHold = 100;
		public const float CameraRange = 120f * 16f;

		private static Asset<Texture2D>[] farPages, bodyPages, glowPages, lightPages, wingPages;
		private static Asset<Texture2D> riftTex, shieldTex, gleamTex, markTex;
		private static LocalizedText epithet;

		// every side: the last phase and timer handled (one-shot events)
		private Phase prevPhase = (Phase)255;
		private int prevTimer = -1;

		// clients
		private float walkClock;
		/// <summary>His own animation clock (ticks): one a tick at full speed, and only as fast as the slow motion lets the world run
		/// round him, even while he is exempt from it (0.47.0, user: "he should be affected by the slow motion aswell (not slowing his
		/// attack marking but only his animation)"). Wraps at <see cref="AnimWrap"/>, a multiple of every cycle it drives.</summary>
		private float animClock;
		private float markAnim;                                     // the marking's own: his draw stance, slowed with the world
		public const float AnimWrap = 7200f;
		private float wingsOut;                                      // 0 shut, 1 out: the wing cases swing up and down over WingTicks
		private int trailAge = 999;
		private int flashAge = 999;
		private int shieldHitAge = 999;
		private readonly Vector2[] ghostAt = new Vector2[Afterimages];
		private readonly int[] ghostFrame = new int[Afterimages];
		private readonly sbyte[] ghostDir = new sbyte[Afterimages];
		private readonly byte[] ghostAge = new byte[Afterimages];
		private int ghostNext;
		private bool titleShown;
		private int marksSeen;                                      // the marks this client has stamped in (sound and sparks once each)

		private void LoadVisuals() {
			epithet = this.GetLocalization("Epithet");
			if (Main.dedServ) {
				return;
			}
			bodyPages = DepthLayers.RequestPages(Texture, 1);
			farPages = DepthLayers.RequestPages(Texture + "_Far", 1);
			glowPages = DepthLayers.RequestPages(Texture + "_Glow", 1);
			lightPages = DepthLayers.RequestPages(Texture + "_Light", 1);
			wingPages = DepthLayers.RequestPages(Texture + "_Wings", 1);
			riftTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroRift");
			shieldTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroShield");
			gleamTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroGleam");
			markTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroMark");
		}

		private static void UnloadVisuals() {
			farPages = bodyPages = glowPages = lightPages = wingPages = null;
			riftTex = shieldTex = gleamTex = markTex = null;
			epithet = null;
		}

		/// <summary>True once on the tick the timer of the current phase passes <paramref name="tick"/> (on this side).</summary>
		private bool Once(int tick) {
			int t = (int)Timer;
			int before = prevPhase == CurrentPhase ? prevTimer : -1;
			return before < tick && t >= tick;
		}

		// --- every side: the slow motions (each side starts its own, as the Metal Wrench's parry does) ---

		/// <summary>Called by <see cref="UpdateVisuals"/> on clients and at the end of the server's update: the slow motions the
		/// phases start (the parry's counter, the intro's stroke), then the one-shot clock moves on.</summary>
		private void PhaseEntered() {
			if (CurrentPhase == Phase.Counter && Once(1)) {
				SlowMotion.StartZone(NPC.Center, new Vector2(70f * 16f, 45f * 16f), CounterSlowTicks);
			}
			if (CurrentPhase == Phase.Intro && Once(IntroSlash + 1)) {
				SlowMotion.StartZone(NPC.Center, new Vector2(70f * 16f, 45f * 16f), IntroSlowTicks);
			}
			if (CurrentPhase == Phase.Marking && Once(1)) {
				// "a 1.5 second slow mo": round the whole arena (its interior is 60 tiles wide), forced past any other zone; he keeps
				// full speed in it (RunMarking renews his exemption every tick). A client that first sees the phase late (joining
				// mid-attack) slows only what is left of it.
				int left = MarkSlowTicks - Math.Max(0, (int)Timer - 1);
				if (left > 0) {
					SlowMotion.ForceZone(NPC.Center, new Vector2(MarkZoneHalfX, MarkZoneHalfY), left);
				}
			}
		}

		private void EndSideTick() {
			prevPhase = CurrentPhase;
			prevTimer = (int)Timer;
		}

		public override void PostAI() {
			if (Main.dedServ) {
				PhaseEntered();
				EndSideTick();
			}
		}

		// --- clients: sounds, dust, camera, the title ---

		private void UpdateVisuals() {
			if (prevPhase != CurrentPhase) {
				phaseFrom = shown;
			}
			PhaseEntered();
			int t = (int)Timer;
			float step = AnimStep();
			animClock = (animClock + step) % AnimWrap;
			if (CurrentPhase == Phase.Marking) {
				markAnim = Once(1) ? 0f : markAnim + step;
			}
			trailAge++;
			flashAge++;
			shieldHitAge++;
			for (int k = 0; k < Afterimages; k++) {
				if (ghostAge[k] < 255) {
					ghostAge[k]++;
				}
			}
			if (dodgeTicks > 0 || Dashing) {
				NoteGhost();
			}
			if (!hidden && !flying && NPC.velocity.Y == 0f) {
				// backing away from a target too close he steps backwards: the walk runs the other way
				const float turn = R.WalkStep * R.WalkFrames;
				walkClock = (walkClock + MathHelper.Clamp(NPC.velocity.X * NPC.spriteDirection, -turn, turn) + turn) % turn;
			}
			Player me = Main.LocalPlayer;
			bool near = me != null && me.active && Vector2.DistanceSquared(me.Center, NPC.Center) < CameraRange * CameraRange;
			switch (CurrentPhase) {
				case Phase.Intro:
					IntroEffects(t, near);
					break;
				case Phase.Parry:
					if (Once(2)) {
						SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.5f, Volume = 0.8f }, NPC.Center);
					}
					break;
				case Phase.Counter:
					if (Once(1)) {
						flashAge = 0;
						SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.9f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = 0.4f }, NPC.Center);
						Burst(OnBlade(R.Guard, 0.6f), 18, DustID.SilverFlame, 4f);
						Punch(NPC.Center, 5f, 14);
					}
					if (Once(CounterWindup)) {
						SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = -0.2f, Volume = 1f }, NPC.Center);
					}
					break;
				case Phase.ZCharge:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Center);
					}
					if (t % 3 == 0 && CogpunkClientConfig.RollEffect()) {
						Mote(NPC.Bottom + new Vector2(Main.rand.NextFloat(-16f, 16f), -4f), new Vector2(0f, -1.2f), DustID.PurificationPowder);
					}
					break;
				case Phase.ZCut:
					if (Once(1)) {
						trailAge = 0;
						SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = 0.2f, Volume = 1.1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item71 with { Pitch = -0.3f }, NPC.Center);
						Punch(NPC.Center, 6f, 16);
						PathSparks();
					}
					if (Once(ZHoldTicks + ZSheatheTicks - 5)) {
						Click();
					}
					break;
				case Phase.Flurry:
					if (t >= FlurryDraw && (t - FlurryDraw) % FlurryEvery == FlurryWindup && (t - FlurryDraw) / FlurryEvery < FlurryShots) {
						SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.3f + Main.rand.NextFloat(0.2f), Volume = 0.9f, MaxInstances = 3 }, NPC.Center);
					}
					if (Once(FlurryDraw + FlurryShots * FlurryEvery + FlurryEnd - 5)) {
						Click();
					}
					break;
				case Phase.Shield:
					ShieldEffects(t);
					break;
				case Phase.FinalDash:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.DD2_BetsyScream with { Pitch = 0.6f, Volume = 0.5f }, NPC.Center);
					}
					if (Once(PathTelegraph + FinalDashTicks + FinalHold + FinalSheathe - 5)) {
						Click();
					}
					break;
				case Phase.Stunned:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Shatter with { Pitch = -0.2f }, NPC.Center);
						Burst(NPC.Center, 30, DustID.PurificationPowder, 6f);
						Punch(NPC.Center, 7f, 18);
					}
					if (t % 8 == 0) {
						Mote(NPC.Top + new Vector2(MathF.Cos(t * 0.3f) * 10f, -6f), new Vector2(0f, -0.4f), DustID.GoldFlame);
					}
					break;
				case Phase.Leave:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = -0.3f, Volume = 0.8f }, NPC.Center);
					}
					break;
				case Phase.Dying:
					DeathEffects(t, near);
					break;
				case Phase.Marking:
					MarkingEffects(t);
					break;
				case Phase.MarkDash:
					MarkDashEffects(t);
					break;
			}
			shown = BodyFrame();
			wingsOut = MathHelper.Clamp(wingsOut + (Airborne ? 1f : -1f) / WingTicks, 0f, 1f);
			if (hidden || CurrentPhase == Phase.Intro) {
				EndSideTick();
				return;
			}
			if (Main.rand.NextBool(4) && CogpunkClientConfig.RollEffect()) {
				Lighting.AddLight(NPC.Center, 0.18f, 0.16f, 0.36f);
			}
			EndSideTick();
		}

		private void IntroEffects(int t, bool near) {
			if (near) {
				Vector2 focus = hidden ? Vector2.Lerp(riftPos - new Vector2(0f, 48f), TargetPlayer?.Center ?? riftPos, 0.5f) : NPC.Center;
				CinematicCamera.Request(focus, CinematicCamera.Envelope(t, IntroTicks, 24f, 30f));
			}
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Volume = 1f }, riftPos);
				Punch(riftPos, 4f, 30);
			}
			if (t < IntroRiftClose && t % 2 == 0 && CogpunkClientConfig.RollEffect()) {
				Vector2 at = riftPos + new Vector2(Main.rand.NextFloat(-26f, 26f), -Main.rand.NextFloat(8f, 164f));
				Mote(at, (riftPos - new Vector2(0f, 86f) - at) * 0.04f, Main.rand.NextBool() ? DustID.PurpleTorch : DustID.GemEmerald);
			}
			if (Once(IntroGleam)) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.6f, Volume = 0.7f }, riftPos);
			}
			if (Once(IntroSlash)) {
				trailAge = 0;
				flashAge = 0;
				SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = 0.4f, Volume = 1.2f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.Item71 with { Pitch = 0.2f, Volume = 0.9f }, NPC.Center);
				Punch(NPC.Center, 8f, 24);
				PathSparks();
			}
			if (Once(IntroClick)) {
				SoundEngine.PlaySound(SoundID.Unlock with { Pitch = 0.6f, Volume = 1f }, NPC.Center);
			}
			if (Once(IntroRiftClose)) {
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalDryadTouch with { Pitch = -0.4f, Volume = 0.7f }, riftPos);
			}
			if (Once(IntroTitle) && near && !titleShown) {
				titleShown = true;
				BossTitleSystem.Show(DisplayName, epithet, TitleHold);
			}
		}

		private void ShieldEffects(int t) {
			if (Once(ShieldDraw)) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.5f, Volume = 0.9f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.DD2_DarkMageCastHeal with { Pitch = -0.2f, Volume = 0.9f }, NPC.Center);
			}
			if (t >= ShieldDraw && shieldLife > 0) {
				float charge = MathHelper.Clamp((t - ShieldDraw) / (float)ShieldChargeTicks, 0f, 1f);
				BezorroHaze.Request(NPC.Center, charge);
				int every = Math.Max(1, 6 - (int)(charge * 5f));
				if (t % every == 0 && CogpunkClientConfig.RollEffect()) {
					float a = Main.rand.NextFloat(MathHelper.TwoPi);
					Vector2 from = NPC.Center + new Vector2(MathF.Cos(a), MathF.Sin(a)) * Main.rand.NextFloat(44f, 84f);
					Mote(from, (NPC.Center - from) * 0.06f, Main.rand.NextBool(3) ? DustID.GemAmethyst : DustID.PurpleTorch);
				}
				if (t % 40 == 0) {
					SoundEngine.PlaySound(SoundID.DD2_EtherianPortalIdleLoop with { Pitch = -0.6f + charge * 0.8f, Volume = 0.35f + charge * 0.4f,
						MaxInstances = 2 }, NPC.Center);
				}
			}
		}

		/// <summary>Clients, while he marks: the slowing (a deep chime), then each mark as it arrives from the server (a ting rising with
		/// its number, sparks); motes drifting in to him, slowed with the rest of the world.</summary>
		private void MarkingEffects(int t) {
			if (Once(1)) {
				marksSeen = 0;
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.9f, Volume = 0.9f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalDryadTouch with { Pitch = -0.6f, Volume = 0.8f }, NPC.Center);
			}
			int marks = Math.Max(0, pathCount - 1);
			while (marksSeen < marks && marksSeen < Marks) {
				Vector2 at = path[marksSeen + 1];
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.2f + 0.25f * marksSeen, Volume = 0.9f, MaxInstances = 4 }, at);
				Burst(at, 10, DustID.GoldFlame, 2.6f);
				marksSeen++;
			}
			if (t % 4 == 0 && CogpunkClientConfig.RollEffect()) {
				float a = Main.rand.NextFloat(MathHelper.TwoPi);
				Vector2 from = NPC.Center + new Vector2(MathF.Cos(a), MathF.Sin(a)) * Main.rand.NextFloat(38f, 72f);
				Mote(from, (NPC.Center - from) * 0.05f, Main.rand.NextBool(3) ? DustID.GoldFlame : DustID.PurpleTorch);
			}
			MarkLights();
		}

		/// <summary>Clients, while he strikes the marks: the world back to speed (a heavy swish), then the strokes (<see
		/// cref="MarkStrokeStarted"/>, <see cref="MarkReached"/>, called by the stroke itself), the sheathe's click.</summary>
		private void MarkDashEffects(int t) {
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.Item71 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Center);
			}
			int strokes = pathCount - 1;
			if (strokes >= 1 && Once(MarkDashWindup + MarkDashEnd(strokes) - 5)) {
				Click();
			}
			MarkLights();
		}

		/// <summary>Clients: stroke <paramref name="stroke"/> (0-based) leaves: the blade's boom, rising a little each stroke, and sparks
		/// along its line.</summary>
		private void MarkStrokeStarted(int stroke) {
			SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = -0.3f + 0.15f * stroke, Volume = 1f, MaxInstances = 4 }, NPC.Center);
			if (stroke == pathCount - 2) {
				SoundEngine.PlaySound(SoundID.Item71 with { Pitch = -0.1f, Volume = 0.9f }, NPC.Center);
			}
			Punch(NPC.Center, stroke == pathCount - 2 ? 7f : 4f, 12);
			if (stroke >= 0 && stroke + 1 < pathCount) {
				Vector2 a = path[stroke], b = path[stroke + 1];
				for (int i = 0; i < 8 && CogpunkClientConfig.RollEffect(); i++) {
					Mote(Vector2.Lerp(a, b, Main.rand.NextFloat()), Main.rand.NextVector2Circular(1.5f, 1.5f), i % 2 == 0 ? DustID.SilverFlame : DustID.PurpleTorch);
				}
			}
		}

		/// <summary>Clients: he reached mark <paramref name="mark"/>: it shatters.</summary>
		private void MarkReached(int mark) {
			if (mark < 1 || mark >= pathCount) {
				return;
			}
			Burst(path[mark], 12, DustID.GoldFlame, 3.4f);
			Burst(path[mark], 6, DustID.SilverFlame, 2.2f);
		}

		/// <summary>Clients: the marks not yet reached glow a little in the dark (one light each).</summary>
		private void MarkLights() {
			int t = (int)Timer;
			for (int k = 1; k < pathCount && k <= Marks; k++) {
				if (CurrentPhase == Phase.MarkDash && t >= MarkReachedTick(k)) {
					continue;
				}
				Lighting.AddLight(path[k], 0.55f, 0.32f, 0.1f);
			}
		}

		/// <summary>The marked dash's tick on which he reaches mark <paramref name="mark"/> (1 or more).</summary>
		private static int MarkReachedTick(int mark) => MarkDashWindup + (mark - 1) * MarkDashEvery + MarkDashTicks - 1;

		/// <summary>The marking's tick on which mark <paramref name="mark"/> (1 or more) is set.</summary>
		private static int MarkPlacedTick(int mark) => MarkFirst + (mark - 1) * MarkEvery;

		/// <summary>Clients: the blade is home.</summary>
		private void Click() => SoundEngine.PlaySound(SoundID.Unlock with { Pitch = 0.5f, Volume = 0.8f }, NPC.Center);

		/// <summary>His end, with <see cref="EndTicks"/>' frames: the blow, the sword planted, the knee, the light breaking out of him three times, his
		/// armor lifting off as motes, the helmet striking the floor.</summary>
		private void DeathEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(t, DeathTicks, 24f, 30f));
			}
			if (Once(1)) {
				flashAge = 0;
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.4f, Volume = 1f }, NPC.Center);
				Burst(NPC.Center, 16, DustID.SilverFlame, 5f);
				Punch(NPC.Center, 6f, 16);
			}
			if (Once(DeathPlantTick)) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.6f, Volume = 0.9f }, NPC.Bottom);
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.2f, Volume = 0.6f }, NPC.Bottom);
				Vector2 at = BladeWorld(R.TipX[R.End + 6], -2);
				Burst(at, 10, DustID.Stone, 2.4f);
				Burst(at, 6, DustID.SilverFlame, 2f);
				Punch(NPC.Bottom, 4f, 12);
			}
			if (Once(DeathKneelTick)) {
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.4f, Volume = 0.8f }, NPC.Bottom);
				Punch(NPC.Bottom, 5f, 16);
				Burst(NPC.Bottom, 14, DustID.Stone, 2.5f);
			}
			for (int k = 0; k < R.EndPart - R.EndCrack; k++) {
				if (Once(EndAt(R.EndCrack - R.End + k))) {
					SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.3f + 0.3f * k, Volume = 0.8f }, NPC.Center);
					Burst(NPC.Center + new Vector2(0f, 7f), 8 + 4 * k, DustID.PurpleTorch, 3f + k);
				}
			}
			if (Once(DeathPartTick)) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.7f, Volume = 1f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalDryadTouch with { Pitch = 0.2f }, NPC.Center);
			}
			if (t >= DeathPartTick && t < DeathHelmetTick) {
				for (int k = 0; k < 2 && CogpunkClientConfig.RollEffect(); k++) {
					Vector2 at = NPC.Bottom + new Vector2(Main.rand.NextFloat(-23f, 23f), -Main.rand.NextFloat(6f, 64f));
					Mote(at, new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), -Main.rand.NextFloat(0.8f, 2.4f)), k == 0 ? DustID.PurificationPowder : DustID.GemAmethyst);
				}
				Lighting.AddLight(NPC.Center, 0.5f, 0.42f, 0.9f);
			}
			if (Once(DeathLandTick)) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.3f, Volume = 0.7f }, NPC.Bottom);
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.3f, Volume = 0.7f }, NPC.Bottom);
				Burst(HelmetAt, 8, DustID.Stone, 1.8f);
			}
			if (Once(DeathTicks - HelmetFade)) {
				Burst(HelmetAt, 14, DustID.GoldFlame, 2.6f);             // it is a helmet to wear now, or gone with him
			}
		}

		/// <summary>Where his helmet lies at the end.</summary>
		private Vector2 HelmetAt => BladeWorld(R.EyeX[R.End + R.EndFrames - 1], -11);

		/// <summary>Clients: the shield took a hit (a crack sound; it shatters in the stun's start).</summary>
		private void ShieldStruck(bool broke) {
			shieldHitAge = 0;
			if (!broke) {
				SoundEngine.PlaySound(SoundID.Item27 with { Pitch = 0.4f, Volume = 0.5f, MaxInstances = 4 }, NPC.Center);
			}
		}

		/// <summary>Clients: a hit landed on him: sparks off the plates.</summary>
		private void HitSparks(NPC.HitInfo hit) {
			if (hidden) {
				return;
			}
			for (int k = 0; k < 4 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 2 == 0 ? DustID.Iron : DustID.PurpleTorch, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.noGravity = k % 2 == 1;
				}
			}
		}

		/// <summary>The shooter's client: a shot turned off his blade (the glint and vanilla's reflection sound).</summary>
		private void Flicked(Vector2 at, Vector2 back) {
			SoundEngine.PlaySound(SoundID.Item150 with { Pitch = 0.3f, Volume = 0.8f, MaxInstances = 4 }, at);
			for (int i = 0; i < 7 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, i % 2 == 0 ? DustID.SilverFlame : DustID.PurpleTorch, out Dust d)) {
					d.velocity = back.RotatedByRandom(0.9f) * Main.rand.NextFloat(1.5f, 4f);
					d.noGravity = true;
				}
			}
		}

		private void DodgeStarted() {
			SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.2f, Volume = 0.65f, MaxInstances = 3 }, NPC.Center);
			SoundEngine.PlaySound(SoundID.Item32 with { Pitch = -0.35f, Volume = 0.55f, MaxInstances = 3 }, NPC.Center);
			Burst(NPC.Bottom, 8, DustID.PurpleTorch, 2.2f);
		}

		private void DashStarted() {
			SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = -0.4f, Volume = 0.9f, MaxInstances = 3 }, NPC.Center);
		}

		private void FinalDashStarted() {
			trailAge = 0;
			flashAge = 0;
			SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = -0.6f, Volume = 1.3f }, NPC.Center);
			SoundEngine.PlaySound(SoundID.Item122 with { Pitch = -0.2f, Volume = 0.9f }, NPC.Center);
			Punch(NPC.Center, 10f, 26);
			if (CogpunkClientConfig.Instance?.ReduceFlashing != true) {
				ScreenFlash.Flash(14);
			}
			PathSparks();
		}

		private void PathSparks() {
			for (int k = 1; k < pathCount; k++) {
				Vector2 a = path[k - 1], b = path[k];
				for (int i = 0; i < 6 && CogpunkClientConfig.RollEffect(); i++) {
					Mote(Vector2.Lerp(a, b, Main.rand.NextFloat()), Main.rand.NextVector2Circular(1.5f, 1.5f), i % 2 == 0 ? DustID.SilverFlame : DustID.PurpleTorch);
				}
			}
		}

		private static void Mote(Vector2 at, Vector2 velocity, int type) {
			if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, type, out Dust d)) {
				d.velocity = velocity;
				d.noGravity = true;
				d.scale = 1.1f;
			}
		}

		private static void Burst(Vector2 at, int count, int type, float speed) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				Mote(at, Main.rand.NextVector2Circular(speed, speed), type);
			}
		}

		private static void Punch(Vector2 at, float strength, int frames) {
			if (CogpunkClientConfig.Instance?.ScreenShake == false) {
				return;
			}
			Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Main.rand.NextVector2Unit(), strength, 10f, frames, 1200f, "Cogpunk:Bezorro"));
		}

		/// <summary>A point of his sheets (from the origin, facing left) in the world.</summary>
		private Vector2 BladeWorld(int x, int y) => NPC.Bottom + new Vector2(x * -NPC.spriteDirection, y);

		/// <summary>On frame <paramref name="frame"/>'s blade: <paramref name="share"/> of the way from his eyes to its tip.</summary>
		private Vector2 OnBlade(int frame, float share) => Vector2.Lerp(BladeWorld(R.EyeX[frame], R.EyeY[frame]), BladeWorld(R.TipX[frame], R.TipY[frame]), share);

		private void NoteGhost() {
			if (Main.GameUpdateCount % 2 != 0) {
				return;
			}
			ghostAt[ghostNext] = NPC.Bottom;
			ghostFrame[ghostNext] = BodyFrame();
			ghostDir[ghostNext] = (sbyte)NPC.spriteDirection;
			ghostAge[ghostNext] = 0;
			ghostNext = (ghostNext + 1) % Afterimages;
		}

		/// <summary>How far his animation moves this update: 1, or the slow motion's speed round him while he is exempt from it (when
		/// he isn't, the slow motion already holds his updates back).</summary>
		private float AnimStep() => SlowMotion.IsExemptNPC(NPC.whoAmI) ? SlowMotion.SpeedAt(NPC.Center) : 1f;

		// --- drawing ---

		private static Vector2 Snap(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		/// <summary>One plane of <paramref name="frame"/> with its origin on <paramref name="anchor"/>, which the caller lowered by <paramref
		/// name="sink"/> px (<see cref="GroundContact"/>: his feet 2 px into the ground, 0.63.1).</summary>
		private static void Plane(SpriteBatch sb, Asset<Texture2D>[] pages, short[] table, int frame, Vector2 anchor, Color color, bool flip, int sink) =>
			DepthLayers.DrawFrame(sb, pages, table, frame, anchor, 0, color, flip, 1f, sink);

		/// <summary>Off the ground with his wings out: hovering, dodging, striking in the air, and his three dashes wherever they take him.</summary>
		private bool Airborne {
			get {
				if (CurrentPhase == Phase.Dashes && !flying) {
					return Timer >= ((int)Step == 0 ? DashFirstWindup : DashWindup) && !OnGround();
				}
				return flying && CurrentPhase is not (Phase.Stunned or Phase.Dying or Phase.Intro or Phase.Leave);
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			if (!dummy) {
				DrawRift(spriteBatch, screenPos);
				DrawTelegraphs(spriteBatch, screenPos);
			}
			if (hidden && !dummy) {
				return false;
			}
			int frame = dummy ? R.Idle : Clamp(BodyFrame());
			int sink = GroundContact.Sink(Type, frame);
			Vector2 anchor = Snap(NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY + sink));
			bool flip = NPC.spriteDirection == 1;
			Color lit = NPC.GetAlpha(drawColor), bright = Color.White;
			if (!dummy) {
				DrawGhosts(spriteBatch, screenPos);
				if (IsDying && Timer > DeathTicks - HelmetFade) {
					float left = MathHelper.Clamp((DeathTicks - Timer) / HelmetFade, 0f, 1f);
					lit *= left;
					bright *= left;
				}
			}
			if (!dummy && wingsOut > 0.2f) {
				DrawWings(spriteBatch, frame, anchor, lit, flip);
			}
			else {
				Plane(spriteBatch, farPages, R.FarFrames, frame, anchor, lit, flip, sink);
			}
			Plane(spriteBatch, bodyPages, R.BodyFrames, frame, anchor, lit, flip, sink);
			Plane(spriteBatch, glowPages, R.GlowFrames, frame, anchor, bright, flip, sink);
			if (dummy) {
				return false;
			}
			if (flashAge < 8 && CogpunkClientConfig.Instance?.ReduceFlashing != true) {
				Plane(spriteBatch, bodyPages, R.BodyFrames, frame, anchor, new Color(255, 255, 255, 0) * (1f - flashAge / 8f), flip, sink);
			}
			Plane(spriteBatch, lightPages, R.LightFrames, frame, anchor, new Color(255, 255, 255, 0), flip, sink);
			DrawShield(spriteBatch, screenPos);
			DrawGleams(spriteBatch, screenPos, frame);
			return false;
		}

		/// <summary>The lifted wing cases and the hind wings under them, where this frame's back holds them.</summary>
		private void DrawWings(SpriteBatch sb, int frame, Vector2 anchor, Color lit, bool flip) {
			int tilt = R.BackTilt[frame];
			int beat = (int)(animClock / (dodgeTicks > 0 || Dashing ? 1 : WingFlapTicks)) % R.Beats;
			Vector2 joint = anchor + new Vector2(flip ? -R.BackX[frame] : R.BackX[frame], R.BackY[frame]);
			Color far = DepthLayers.Tint(lit, DepthLayers.Far);
			if (wingsOut < 0.8f) {
				DepthLayers.DrawFrame(sb, wingPages, R.CaseFrames, R.Tilts + tilt, joint, 0, far, flip, whole: true);      // on their way
				return;
			}
			DepthLayers.DrawFrame(sb, wingPages, R.CaseFrames, tilt, joint, 0, far, flip, whole: true);
			DepthLayers.DrawFrame(sb, wingPages, R.WingFrames, tilt * R.Beats + beat, joint, 0, far * WingOpacity, flip, whole: true);
		}

		/// <summary>The last moments of a dodge or a dash: the body's past frames, fading violet shadows (the Ninja armor's look).</summary>
		private void DrawGhosts(SpriteBatch sb, Vector2 screenPos) {
			for (int k = 0; k < Afterimages; k++) {
				int age = ghostAge[k];
				if (age >= 14) {
					continue;
				}
				Color c = new Color(140, 120, 230) * ((1f - age / 14f) * 0.45f);
				int f = Clamp(ghostFrame[k]);
				int sink = GroundContact.Sink(Type, f);
				Plane(sb, bodyPages, R.BodyFrames, f, Snap(ghostAt[k] - screenPos + new Vector2(0f, sink)), c, ghostDir[k] == 1, sink);
			}
		}

		private void DrawRift(SpriteBatch sb, Vector2 screenPos) {
			if (riftTex?.IsLoaded != true) {
				return;
			}
			int t = (int)Timer;
			int frame;
			if (CurrentPhase == Phase.Intro) {
				if (t < IntroRiftOpen) {
					frame = t * 4 / IntroRiftOpen;
				}
				else if (t < IntroRiftClose) {
					frame = 4 + t / 5 % 4;
				}
				else if (t < IntroRiftClose + 15) {
					frame = 8 + (t - IntroRiftClose) / 5;
				}
				else {
					return;
				}
			}
			else if (CurrentPhase == Phase.Leave) {
				frame = t < 20 ? t / 5 : (t < LeaveTicks - 15 ? 4 + t / 5 % 4 : 8 + Math.Min(2, (t - (LeaveTicks - 15)) / 5));
			}
			else {
				return;
			}
			frame = Math.Clamp(frame, 0, RiftFrames - 1);
			Texture2D tex = riftTex.Value;
			Rectangle src = new(0, frame * (RiftH + 2), RiftW, RiftH);
			if (src.Bottom > tex.Height) {
				return;
			}
			Vector2 at = Snap(riftPos - screenPos - new Vector2(RiftW * 0.5f, RiftH - 4f));
			sb.Draw(tex, at, src, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			float pulse = 0.35f + 0.15f * MathF.Sin(t * 0.25f);
			sb.Draw(tex, at, src, new Color(198, 189, 255, 0) * pulse, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			Lighting.AddLight(riftPos - new Vector2(0f, 64f), 0.5f, 0.4f, 0.9f);
		}

		private void DrawShield(SpriteBatch sb, Vector2 screenPos) {
			if (!ShieldUp || shieldTex?.IsLoaded != true || shieldMax <= 0) {
				return;
			}
			int t = (int)Timer;
			float left = shieldLife / (float)shieldMax;
			int frame = left < 0.34f ? 5 : left < 0.67f ? 4 : t / 6 % 4;
			Texture2D tex = shieldTex.Value;
			Rectangle src = new(0, frame * (ShieldH + 2), ShieldW, ShieldH);
			if (src.Bottom > tex.Height) {
				return;
			}
			float pulse = 0.7f + 0.2f * MathF.Sin(t * 0.18f) + (shieldHitAge < 6 ? 0.3f : 0f);
			Vector2 at = Snap(NPC.Bottom - screenPos - new Vector2(ShieldW * 0.5f, ShieldMiddle + ShieldH * 0.5f));
			sb.Draw(tex, at, src, new Color(255, 255, 255, 0) * pulse, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}

		private void DrawGleams(SpriteBatch sb, Vector2 screenPos, int frame) {
			int t = (int)Timer;
			Vector2 eye = BladeWorld(R.EyeX[frame], R.EyeY[frame]) - screenPos, tip = BladeWorld(R.TipX[frame], R.TipY[frame]) - screenPos;
			if (CurrentPhase == Phase.Parry && t >= ParryRaise - 2 && t < ParryRaise - 2 + GleamFrames * 3) {
				Gleam(sb, tip, (t - ParryRaise + 2) / 3);
			}
			else if (CurrentPhase == Phase.ZCharge && t >= 2 && t < 2 + GleamFrames * 3) {
				Gleam(sb, eye, (t - 2) / 3);
			}
			else if (CurrentPhase == Phase.Shield && t >= ShieldDraw - 4 && t < ShieldDraw - 4 + GleamFrames * 3) {
				Gleam(sb, tip, (t - ShieldDraw + 4) / 3);
			}
			else if (CurrentPhase == Phase.Marking) {
				// his eye flashes as the world slows, and again with every mark he sets
				int local = t < MarkFirst ? t : (t - MarkFirst) % MarkEvery;
				if (local < GleamFrames * 3 && (t < MarkFirst || (t - MarkFirst) / MarkEvery < Marks)) {
					Gleam(sb, eye, local / 3);
				}
			}
		}

		private static void Gleam(SpriteBatch sb, Vector2 centre, int frame) {
			if (gleamTex?.IsLoaded != true) {
				return;
			}
			frame = Math.Clamp(frame, 0, GleamFrames - 1);
			Rectangle src = new(0, frame * (GleamSize + 2), GleamSize, GleamSize);
			if (src.Bottom > gleamTex.Value.Height) {
				return;
			}
			sb.Draw(gleamTex.Value, Snap(centre - new Vector2(GleamSize * 0.5f)), src, new Color(255, 255, 255, 0), 0f, Vector2.Zero, 1f,
				SpriteEffects.None, 0f);
		}

		/// <summary>The telegraphs (ember: a hostile warning, D3) and the cuts' trails (white, fading), and the intro's stroke.</summary>
		private void DrawTelegraphs(SpriteBatch sb, Vector2 screenPos) {
			if (pathCount < 2) {
				return;
			}
			int t = (int)Timer;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			switch (CurrentPhase) {
				case Phase.ZCharge: {
					float grow = MathHelper.Clamp(t / 12f, 0f, 1f);
					float hot = MathHelper.Clamp((t - 12f) / (ZChargeTicks - 12f), 0f, 1f);
					float pulse = calm ? 0.8f : 0.6f + 0.4f * MathF.Sin(t * (0.3f + hot * 0.6f));
					Polyline(sb, screenPos, grow, 2f + hot * 2f, new Color(236, 113, 40, 0) * (0.5f + 0.5f * hot) * pulse);
					Polyline(sb, screenPos, grow, ZHalfWidth * 2f, new Color(163, 48, 26, 0) * (0.08f + 0.14f * hot));
					break;
				}
				case Phase.ZCut:
					Trail(sb, screenPos);
					break;
				case Phase.FinalDash:
					if (t < PathTelegraph) {
						float pulse = calm ? 0.85f : 0.55f + 0.45f * MathF.Sin(t * 0.9f);
						Polyline(sb, screenPos, 1f, 4f, new Color(255, 199, 90, 0) * pulse);
						Polyline(sb, screenPos, 1f, ZHalfWidth * 2f, new Color(163, 48, 26, 0) * 0.16f * pulse);
					}
					else {
						Trail(sb, screenPos);
					}
					break;
				case Phase.Intro:
					if (!hidden && t < IntroKill + 14) {
						Trail(sb, screenPos);
					}
					break;
				case Phase.Marking:
				case Phase.MarkDash:
					DrawMarks(sb, screenPos, t, calm);
					break;
			}
		}

		/// <summary>
		/// The marked dashes (a hostile warning in ember, D3): each leg drawn in ember from its start to its mark over the faint band his
		/// body will sweep along it (what the stroke cuts), growing as the mark is set, hotter (towards gold, pulsing faster) as its
		/// stroke comes near, then the cut's white and violet trail once struck;
		/// over them the marks: a brush ring stamped in, numbered 1 to 4 in its middle, until he reaches it. Unlit (they must read
		/// in the dark), on the 2 px grid; the legs are one quad each (MagicPixel), the marks one cell each.
		/// </summary>
		private void DrawMarks(SpriteBatch sb, Vector2 screenPos, int t, bool calm) {
			int marks = Math.Min(pathCount - 1, Marks);
			bool striking = CurrentPhase == Phase.MarkDash;
			Color ember = new(236, 113, 40, 0), gold = new(255, 199, 90, 0), band = new(163, 48, 26, 0);
			for (int k = 1; k <= marks; k++) {
				Vector2 a = path[k - 1], b = path[k];
				if (!striking) {
					float grow = MathHelper.Clamp((t - MarkPlacedTick(k) + 1f) / MarkLineGrow, 0f, 1f);
					float pulse = calm ? 0.8f : 0.62f + 0.38f * MathF.Sin(t * 0.22f + k * 1.7f);
					SweepBand(sb, screenPos, a, b, grow, band * 0.12f);
					Leg(sb, screenPos, a, b, grow, 2f, ember * pulse);
					continue;
				}
				int age = t - (MarkDashWindup + (k - 1) * MarkDashEvery);
				if (age < 0) {
					float hot = MathHelper.Clamp(1f + age / (2f * MarkDashEvery), 0f, 1f);
					float pulse = calm ? 0.85f : 0.6f + 0.4f * MathF.Sin(t * (0.25f + 0.65f * hot) + k * 1.7f);
					SweepBand(sb, screenPos, a, b, 1f, band * (0.1f + 0.12f * hot));
					Leg(sb, screenPos, a, b, 1f, 2f + 2f * hot, Color.Lerp(ember, gold, hot) * pulse);
				}
				else if (age < TrailTicks) {
					float f = 1f - age / (float)TrailTicks;
					Leg(sb, screenPos, a, b, 1f, 10f * f + 2f, new Color(124, 107, 224, 0) * (0.6f * f));
					Leg(sb, screenPos, a, b, 1f, 2f + 2f * f, new Color(255, 255, 255, 0) * f);
				}
			}
			if (markTex?.IsLoaded != true) {
				return;
			}
			Texture2D tex = markTex.Value;
			for (int k = 1; k <= marks; k++) {
				int ring;
				float glow;
				if (!striking) {
					int age = Math.Max(0, t - MarkPlacedTick(k));
					ring = age < MarkStampFrames * MarkStampTicks ? age / MarkStampTicks : MarkSteadyFrame;
					glow = age < MarkStampFrames * MarkStampTicks ? 0.6f : (calm ? 0.25f : 0.2f + 0.12f * MathF.Sin(t * 0.22f + k * 1.7f));
				}
				else {
					int left = MarkReachedTick(k) - t;
					if (left < 0) {
						continue;                                           // reached: it shattered
					}
					bool hot = left <= MarkDashEvery && (calm || t / 3 % 2 == 0);
					ring = hot ? MarkHotFrame : MarkSteadyFrame;
					glow = hot ? 0.45f : 0.25f;
				}
				Vector2 at = Snap(path[k] - screenPos - new Vector2(MarkSize * 0.5f));
				Rectangle src = MarkCell(ring);
				if (src.Bottom > tex.Height) {
					return;
				}
				sb.Draw(tex, at, src, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
				sb.Draw(tex, at, src, gold * glow, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
				if (ring >= 1) {
					Rectangle digit = MarkCell(MarkDigitFrame + k - 1);
					if (digit.Bottom <= tex.Height) {
						sb.Draw(tex, at, digit, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
					}
				}
			}
		}

		/// <summary>The faint band his body sweeps along the leg from <paramref name="a"/> to <paramref name="b"/> (its first
		/// <paramref name="share"/>): as wide as his body across the leg and running past its ends by his body's reach along it, so
		/// it covers everything a stroke cuts (<see cref="Projectiles.BezorroCut.SweepHits"/>). One quad.</summary>
		private void SweepBand(SpriteBatch sb, Vector2 screenPos, Vector2 a, Vector2 b, float share, Color colour) {
			float len = Vector2.Distance(a, b);
			if (len < 1f || share <= 0f || !float.IsFinite(len)) {
				return;
			}
			Vector2 d = (b - a) / len;
			float hx = NPC.width * 0.5f, hy = NPC.height * 0.5f;
			float across = hx * Math.Abs(d.Y) + hy * Math.Abs(d.X);
			float along = hx * Math.Abs(d.X) + hy * Math.Abs(d.Y);
			sb.Draw(TextureAssets.MagicPixel.Value, Snap(a - d * along - screenPos), new Rectangle(0, 0, 1, 1), colour, d.ToRotation(),
				new Vector2(0f, 0.5f), new Vector2(len * share + along * (1f + share), across * 2f), SpriteEffects.None, 0f);
		}

		private static Rectangle MarkCell(int frame) => new(0, Math.Clamp(frame, 0, MarkFrames - 1) * (MarkSize + 2), MarkSize, MarkSize);

		/// <summary>The first <paramref name="share"/> of the leg from <paramref name="a"/> to <paramref name="b"/> as a line of
		/// <paramref name="width"/> px (one quad).</summary>
		private static void Leg(SpriteBatch sb, Vector2 screenPos, Vector2 a, Vector2 b, float share, float width, Color colour) {
			float len = Vector2.Distance(a, b);
			if (len < 1f || share <= 0f || !float.IsFinite(len)) {
				return;
			}
			Vector2 d = (b - a) / len;
			sb.Draw(TextureAssets.MagicPixel.Value, Snap(a - screenPos), new Rectangle(0, 0, 1, 1), colour, d.ToRotation(), new Vector2(0f, 0.5f),
				new Vector2(len * share, width), SpriteEffects.None, 0f);
		}

		/// <summary>The stroke that just cut: a white core and a violet glow along the path, thinning and fading.</summary>
		private void Trail(SpriteBatch sb, Vector2 screenPos) {
			if (trailAge >= TrailTicks) {
				return;
			}
			float k = 1f - trailAge / (float)TrailTicks;
			Polyline(sb, screenPos, 1f, 10f * k + 2f, new Color(124, 107, 224, 0) * (0.6f * k));
			Polyline(sb, screenPos, 1f, 2f + 2f * k, new Color(255, 255, 255, 0) * k);
		}

		/// <summary>The path's first <paramref name="share"/> drawn as lines of <paramref name="width"/> px (one quad a leg).</summary>
		private void Polyline(SpriteBatch sb, Vector2 screenPos, float share, float width, Color colour) {
			float total = PathLength() * share;
			Texture2D px = TextureAssets.MagicPixel.Value;
			for (int k = 1; k < pathCount && total > 0f; k++) {
				Vector2 a = path[k - 1], b = path[k];
				float len = Vector2.Distance(a, b);
				if (len < 1f) {
					continue;
				}
				float take = Math.Min(len, total);
				total -= take;
				Vector2 d = (b - a) / len;
				Vector2 start = a - screenPos;
				sb.Draw(px, Snap(start), new Rectangle(0, 0, 1, 1), colour, d.ToRotation(), new Vector2(0f, 0.5f), new Vector2(take, width),
					SpriteEffects.None, 0f);
			}
		}

		/// <summary>Leaving, he fades into the rift behind him.</summary>
		public override Color? GetAlpha(Color drawColor) {
			if (CurrentPhase == Phase.Leave && Timer > 24f) {
				return drawColor * MathHelper.Clamp(1f - (Timer - 24f) / (LeaveTicks - 30f), 0f, 1f);
			}
			return null;
		}

		public override void FindFrame(int frameHeight) {
			NPC.frame = new Rectangle(0, 0, 1, 1);
		}
	}
}
