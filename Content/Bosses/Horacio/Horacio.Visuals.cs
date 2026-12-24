using System;
using Cogpunk.Content.Bosses.Horacio.Projectiles;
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
using R = Cogpunk.Content.Bosses.Horacio.HoracioRigData;

namespace Cogpunk.Content.Bosses.Horacio
{
	/// <summary>
	/// Horacio's looks (clients). Four grid sheets from the generator: the far arm and the cog pauldron (far), the body (middle),
	/// the near arm under the spiked pauldron (near) and the soul fire (glow, drawn full-bright with a slow pulse), the far and near
	/// planes shifted by a small parallax (D4 rule 14). The frame comes from the same timelines the fight uses, so the art and the
	/// hurting fists agree. Effects: the leap's landing mark (<c>HoracioMark</c>), the fel orb gathering in his palms, the dash
	/// punches' telegraphed line and fel afterimages, a fel sheen while his shield holds, the soul that leaves the empty armour
	/// (<c>HoracioSoul</c>), footfalls, dust, shakes, and the camera locks of the awakening and the death (every Cogpunk boss).
	/// </summary>
	public partial class Horacio
	{
		public const float ParallaxShift = 2f;
		public const int MarkFrames = 4, MarkW = 64, MarkH = 20;
		public const int SoulFrames = 6, SoulW = 32, SoulH = 48, SoulFrameTicks = 6;
		public const int TitleHold = 110;
		public const float CameraRange = 120f * 16f;
		public const int Afterimages = 5, AfterimageLife = 12;
		// the intro's portal (art/bosses/horacio/make_horacio_portal.py): 4 opening frames (closing: backwards), 6 turning
		public const int PortalFrames = 10, PortalOpenFrames = 4, PortalW = 96, PortalH = 176, PortalLoopTicks = 4;

		private static Asset<Texture2D> farSheet, midSheet, nearSheet, glowSheet, markTex, soulTex, portalTex;
		private static LocalizedText epithet;

		// every side: the one-shot clock
		private Phase prevPhase = (Phase)255;
		private int prevTimer = -1, prevStep = -1, prevSub = -1;

		// clients
		private float runClock, animClock;
		private bool titleShown;
		private int shieldFlash;
		private readonly Vector2[] ghostAt = new Vector2[Afterimages];
		private readonly int[] ghostFrame = new int[Afterimages];
		private readonly sbyte[] ghostDir = new sbyte[Afterimages];
		private readonly int[] ghostAge = { AfterimageLife, AfterimageLife, AfterimageLife, AfterimageLife, AfterimageLife };
		private int ghostNext;

		private void LoadVisuals() {
			epithet = this.GetLocalization("Epithet");
			if (Main.dedServ) {
				return;
			}
			midSheet = DepthLayers.RequestOptional(Texture);
			farSheet = DepthLayers.RequestOptional(Texture + "_Far");
			nearSheet = DepthLayers.RequestOptional(Texture + "_Near");
			glowSheet = DepthLayers.RequestOptional(Texture + "_Glow");
			markTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Horacio/HoracioMark");
			soulTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Horacio/HoracioSoul");
			portalTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Horacio/HoracioPortal");
		}

		private static void UnloadVisuals() {
			farSheet = midSheet = nearSheet = glowSheet = markTex = soulTex = portalTex = null;
			epithet = null;
		}

		/// <summary>True once, on the tick this side's phase timer passes <paramref name="tick"/>.</summary>
		private bool Once(int tick) {
			int t = (int)Timer;
			int before = prevPhase == CurrentPhase ? prevTimer : -1;
			return before < tick && t >= tick;
		}

		/// <summary>True once, on the tick this side's sub-step <paramref name="step"/> passes <paramref name="tick"/>.</summary>
		private bool OnceSub(int step, int tick) {
			if ((int)Step != step) {
				return false;
			}
			int before = prevPhase == CurrentPhase && prevStep == step ? prevSub : -1;
			return before < tick && (int)SubTimer >= tick;
		}

		private void EndSideTick() {
			prevPhase = CurrentPhase;
			prevTimer = (int)Timer;
			prevStep = (int)Step;
			prevSub = (int)SubTimer;
		}

		// --- clients: sounds, dust, camera, the title, the held player's slam ---

		private void UpdateVisuals() {
			int t = (int)Timer;
			animClock = (animClock + 1f) % 7200f;
			if (Grounded && (CurrentPhase == Phase.Idle || CurrentPhase == Phase.Intro && t >= PortalOpen && t < IntroSkidStart)) {
				runClock += Math.Min(Math.Abs(NPC.velocity.X), R.RunStep / 2f);     // at most a frame every 2 ticks (no flickering legs)
			}
			for (int k = 0; k < Afterimages; k++) {
				if (ghostAge[k] < AfterimageLife) {
					ghostAge[k]++;
				}
			}
			if (shieldFlash > 0) {
				shieldFlash--;
			}
			Player me = Main.LocalPlayer;
			bool near = me != null && me.active && Vector2.DistanceSquared(me.Center, NPC.Center) < CameraRange * CameraRange;
			switch (CurrentPhase) {
				case Phase.Intro:
					IntroEffects(t, near);
					break;
				case Phase.Idle:
					RunEffects();
					break;
				case Phase.Summon:
					SummonEffects(t);
					break;
				case Phase.Leap:
					LeapEffects();
					break;
				case Phase.Hadouken:
					OrbEffects(t);
					break;
				case Phase.DashPunch:
					DashEffects();
					break;
				case Phase.Burst:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item23 with { Pitch = -0.6f, Volume = 0.7f }, NPC.Center);
					}
					if (t < BurstFireTick && t % 3 == 0) {
						int f = R.Burst + 1;
						Mote(RigPoint(R.VentX[f], R.VentY[f]), Main.rand.NextVector2Circular(1.2f, 1.2f) - Vector2.UnitY, DustID.CursedTorch);
					}
					if (Once(BurstFireTick)) {
						int f = R.Burst + R.BurstThrust;
						Vector2 vent = RigPoint(R.VentX[f], R.VentY[f]);
						SoundEngine.PlaySound(SoundID.Item38 with { Pitch = -0.3f, Volume = 0.9f }, vent);
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.2f, Volume = 0.6f }, vent);
						Punch(vent, 5f, 16);
						Burst(vent, 12, DustID.Copper, 3.5f);
						Burst(vent, 10, DustID.CursedTorch, 3f);
					}
					break;
				case Phase.Flurry:
					FlurryEffects(t);
					break;
				case Phase.Leave:
					if (Once(40)) {
						SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.8f, Volume = 0.6f }, NPC.Center);
					}
					break;
				case Phase.Dying:
					DeathEffects(t, near);
					break;
			}
			if (CurrentPhase != Phase.Dying && CurrentPhase != Phase.Leave && !(CurrentPhase == Phase.Intro && t < PortalOpen)) {
				Vector2 face = RigPoint(R.FaceX[R.Idle], R.FaceY[R.Idle]);
				Lighting.AddLight(face, 0.12f, 0.36f, 0.1f);
			}
			if (shield > 0 && CogpunkClientConfig.RollEffect() && Main.rand.NextBool(7)) {
				Mote(NPC.Center + Main.rand.NextVector2Circular(NPC.width * 0.6f, NPC.height * 0.5f), new Vector2(0f, -0.6f), DustID.CursedTorch);
			}
			EndSideTick();
		}

		/// <summary>The intro (0.62.0): the portal's hum and its fel light, the burst as he leaves it, his footfalls, the skid's
		/// scrape and dust, the portal closing behind him, the roar and the title.</summary>
		private void IntroEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(t, IntroTicks, 24f, 30f));
			}
			Vector2 heart = portalAt - new Vector2(0f, PortalH * 0.5f);
			if (t < PortalCloseAt + PortalCloseTicks) {
				float open = t < PortalOpen ? t / (float)PortalOpen : t < PortalCloseAt ? 1f : 1f - (t - PortalCloseAt) / (float)PortalCloseTicks;
				Lighting.AddLight(heart, 0.25f * open, 0.85f * open, 0.3f * open);
				if (CogpunkClientConfig.RollEffect() && Main.rand.NextBool(3)) {
					float a = Main.rand.NextFloat(MathHelper.TwoPi);
					Vector2 rim = heart + new Vector2(MathF.Cos(a) * PortalW * 0.45f * open, MathF.Sin(a) * PortalH * 0.48f);
					Mote(rim, (heart - rim) * 0.02f, DustID.CursedTorch);
				}
			}
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.75f, Volume = 0.9f }, heart);
				SoundEngine.PlaySound(SoundID.Item45 with { Pitch = -0.6f, Volume = 0.5f }, heart);
			}
			if (Once(PortalOpen)) {
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.4f, Volume = 0.9f }, NPC.Center);
				Burst(NPC.Center, 18, DustID.CursedTorch, 3.5f);
			}
			if (t >= PortalOpen && t < IntroSkidStart) {
				RunEffects();
			}
			if (Once(IntroSkidStart)) {
				SoundEngine.PlaySound(SoundID.Item52 with { Pitch = -0.7f, Volume = 0.8f }, NPC.Bottom);
			}
			if (t >= IntroSkidStart && t < IntroSkidStart + IntroSkidTicks && t % 2 == 0) {
				Burst(NPC.Bottom + new Vector2(NPC.direction * 18f, -4f), 2, DustID.Smoke, 1.5f);
			}
			if (Once(PortalCloseAt)) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.2f, Volume = 0.6f }, heart);
			}
			if (Once(PortalCloseAt + PortalCloseTicks - 1)) {
				Burst(heart, 10, DustID.CursedTorch, 2f);
			}
			if (Once(IntroRoarTick)) {
				SoundEngine.PlaySound(SoundID.Roar with { Pitch = -0.4f, Volume = 1.1f }, NPC.Center);
				Punch(NPC.Center, 7f, 34);
				Burst(NPC.Top + new Vector2(0f, 24f), 24, DustID.CursedTorch, 5f);
				if (!titleShown && near) {
					titleShown = true;
					BossTitleSystem.Show(this.GetLocalization("TitleName"), epithet, TitleHold);
				}
			}
		}

		/// <summary>Footfalls: a clank and a puff each time a foot plants (the run's two contact frames).</summary>
		private void RunEffects() {
			if (!Grounded || Math.Abs(NPC.velocity.X) < 0.5f) {
				return;
			}
			int frame = (int)(runClock / R.RunStep) % R.RunFrames;
			int last = (int)((runClock - Math.Min(Math.Abs(NPC.velocity.X), R.RunStep / 2f)) / R.RunStep) % R.RunFrames;
			if (frame != last && (frame == R.RunFootfallA || frame == R.RunFootfallB)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -1f, Volume = 0.32f, MaxInstances = 2 }, NPC.Bottom);
				for (int k = 0; k < 4 && CogpunkClientConfig.RollEffect(); k++) {
					Mote(NPC.Bottom + new Vector2(Main.rand.NextFloat(-20f, 20f), -2f), new Vector2(-NPC.velocity.X * 0.2f, -0.6f), DustID.Smoke);
				}
			}
		}

		private void SummonEffects(int t) {
			int rise = SummonLens[0];
			if (Once(rise)) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Center);
			}
			int frame = R.Summon + R.SummonHold;
			Vector2 hand = RigPoint(R.NearFistX[frame], R.NearFistY[frame]);
			if (t >= rise && t < SummonCogTick + 10 && t % 2 == 0) {
				Vector2 into = hand - new Vector2(0f, CogRise);
				Vector2 from = into + Main.rand.NextVector2CircularEdge(40f, 40f);
				Mote(from, (into - from) * 0.08f, DustID.CursedTorch);
			}
			if (Once(SummonCogTick)) {
				SoundEngine.PlaySound(SoundID.Item117 with { Pitch = -0.4f, Volume = 0.9f }, hand);
				Burst(hand - new Vector2(0f, CogRise), 18, DustID.CursedTorch, 3.2f);
			}
		}

		private void LeapEffects() {
			if (OnceSub(0, 1)) {
				SoundEngine.PlaySound(SoundID.Item45 with { Pitch = -0.7f, Volume = 0.7f }, NPC.Center);
			}
			if ((int)Step == 0 && (int)SubTimer % 4 == 0 && CogpunkClientConfig.RollEffect()) {
				Vector2 at = leapLanding + new Vector2(Main.rand.NextFloat(-28f, 28f), -4f);
				Mote(at, new Vector2(0f, -Main.rand.NextFloat(1f, 2.4f)), DustID.CursedTorch);
			}
			if (OnceSub(1, 1)) {
				SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Center);
				Burst(NPC.Bottom, 12, DustID.Smoke, 2.5f);
			}
			if ((int)Step == 1 && grabbed != NoGrab && OnceSub(1, grabbedAt)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.2f, Volume = 1f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.5f, Volume = 0.7f }, NPC.Center);
				Burst(HandsAt(R.Grab + R.GrabClutch), 10, DustID.CursedTorch, 2.5f);
			}
			if (OnceSub(2, 1) || OnceSub(3, 1)) {
				SlamEffects(NPC.Bottom);                                   // the landing: its shockwaves leave (the server's)
			}
			if (OnceSub(2, GrabSwingTick)) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.85f, Volume = 1f }, NPC.Center);   // the swing down
			}
			if (OnceSub(2, GrabImpactTick)) {
				SlamHeld();                                                // the held player's client strikes itself
				Vector2 ground = new(HandsAt(R.Slam + R.SlamImpact).X, NPC.Bottom.Y);
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.75f, Volume = 1.3f }, ground);
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.9f, Volume = 1f }, ground);
				Punch(ground, 15f, 40);
				Burst(ground + new Vector2(0f, -6f), 26, DustID.Smoke, 5.5f);
				Burst(ground + new Vector2(0f, -6f), 18, DustID.CursedTorch, 5f);
				Debris(ground, 3);
			}
		}

		/// <summary>The landing's impact: the quake, the shake, the dust and chips of the floor.</summary>
		private void SlamEffects(Vector2 at) {
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.5f, Volume = 1.2f }, at);
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.8f }, at);
			Punch(at, 11f, 30);
			Burst(at + new Vector2(0f, -6f), 24, DustID.Smoke, 4.5f);
			Burst(at + new Vector2(0f, -6f), 14, DustID.CursedTorch, 4f);
			Debris(at, 2);
		}

		/// <summary>Chips of the floor thrown up round <paramref name="at"/> (each tile's own dust, vanilla's pick for that tile),
		/// <paramref name="perTile"/> a tile over five tiles each way: a fixed, small count.</summary>
		private static void Debris(Vector2 at, int perTile) {
			int x0 = (int)(at.X / 16f), y = (int)((at.Y + 4f) / 16f);
			for (int dx = -5; dx <= 5; dx++) {
				for (int k = 0; k < perTile && CogpunkClientConfig.RollEffect(); k++) {
					SafeSpawn.TryTileDust(x0 + dx, y);
				}
			}
		}

		private void OrbEffects(int t) {
			if (Once(OrbChargeStart)) {
				SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.6f, Volume = 0.8f }, NPC.Center);
			}
			if (t >= OrbChargeStart && t < OrbThrowTick && t % 2 == 0 && CogpunkClientConfig.RollEffect()) {
				Vector2 palms = HandsAt(R.Hadouken + R.HadoukenCharge);
				Vector2 from = palms + Main.rand.NextVector2CircularEdge(34f, 34f);
				Mote(from, (palms - from) * 0.09f, DustID.CursedTorch);
			}
			if (Once(OrbThrowTick)) {
				Vector2 palms = HandsAt(R.Hadouken + R.HadoukenThrust);
				SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.2f, Volume = 1f }, palms);
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.4f, Volume = 0.8f }, palms);
				Punch(palms, 4f, 14);
				Burst(palms, 14, DustID.CursedTorch, 4f);
			}
		}

		private void DashEffects() {
			DashStage part = DashPart(out int local);
			if (OnceSub(Dashes + 1, 0)) {
				SlamEffects(NPC.Bottom);
			}
			bool far = DashFar;
			int coil = R.DashPunch + (far ? R.DashCoilFar : R.DashCoilNear);
			if (part == DashStage.Coil && local == 1) {
				SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.3f, Volume = 0.6f, MaxInstances = 3 }, NPC.Center);
			}
			if (part == DashStage.Coil && local % 2 == 0) {
				Vector2 fist = far ? RigPoint(R.FarFistX[coil], R.FarFistY[coil]) : RigPoint(R.NearFistX[coil], R.NearFistY[coil]);
				Mote(fist + Main.rand.NextVector2Circular(6f, 6f), Main.rand.NextVector2Circular(0.8f, 0.8f) - Vector2.UnitY * 0.6f, DustID.CursedTorch);
			}
			if (part == DashStage.Lunge) {
				if (local == 0) {
					SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.6f, Volume = 1f, MaxInstances = 3 }, NPC.Center);
					SoundEngine.PlaySound(SoundID.Item74 with { Pitch = 0.2f, Volume = 0.6f, MaxInstances = 3 }, NPC.Center);
				}
				if (local % 2 == 0) {
					NoteAfterimage();
				}
				if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
					Mote(NPC.Bottom + new Vector2(-NPC.direction * 16f, -2f), new Vector2(-NPC.velocity.X * 0.15f, -0.8f), DustID.Smoke);
				}
			}
		}

		private void FlurryEffects(int t) {
			FlurryAt(t, out int punch, out int local);
			if (punch < 0 || punch >= FlurryPunches || local != 0) {
				return;
			}
			bool far = punch % 2 == 0;
			int frame = R.Flurry + (far ? R.FlurryFar : R.FlurryNear);
			Vector2 fist = far ? RigPoint(R.FarFistX[frame], R.FarFistY[frame]) : RigPoint(R.NearFistX[frame], R.NearFistY[frame]);
			SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.2f + 0.05f * (punch % 3), Volume = 0.8f, MaxInstances = 4 }, fist);
			Burst(fist, 4, DustID.Copper, 2f);
		}

		private void DeathEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(t, DeathTicks, 24f, 30f));
			}
			int knee = DeathStagger + DeathReel;
			int kneeDown = knee + DeathBuckle + DeathDrop;                  // the kneeling frame: his knee meets the floor
			int outTick = knee + DeathKnee + DeathSlump;
			int fall = outTick + DeathOut;
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.4f, Volume = 1f }, NPC.Center);
			}
			if (Once(kneeDown)) {
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Bottom);
				Punch(NPC.Bottom, 5f, 16);
				Burst(NPC.Bottom, 12, DustID.Smoke, 2.5f);
			}
			if (Once(outTick)) {
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.9f, Volume = 0.9f }, NPC.Center);
			}
			if (Once(fall + DeathTip)) {                                    // off his knees: the armour grinds as he topples
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.3f, Volume = 0.7f, MaxInstances = 3 }, NPC.Bottom);
				Burst(NPC.Bottom, 6, DustID.Smoke, 2f);
			}
			if (Once(DeathHeapTick)) {                                      // the heap lands: the heaviest blow of the death
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.7f, Volume = 0.9f }, NPC.Bottom);
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.5f, Volume = 1f, MaxInstances = 3 }, NPC.Bottom);
				Punch(NPC.Bottom, 6f, 18);
				Burst(NPC.Bottom, 16, DustID.Smoke, 3.5f);
				Debris(NPC.Bottom, 1);
			}
			if (Once(DeathHeapTick + DeathLand)) {                          // the loose pauldron and cog clatter down
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = 0.2f, Volume = 0.55f, MaxInstances = 3 }, NPC.Bottom);
			}
			if (Once(DeathHeapTick + 6)) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.6f, Volume = 0.9f }, NPC.Center);
			}
			if (t >= DeathHeapTick && t < DeathTicks - 20 && t % 3 == 0) {
				Vector2 soul = SoulAt(t);
				Mote(soul + Main.rand.NextVector2Circular(8f, 10f), new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), -1.2f), DustID.CursedTorch);
			}
		}

		/// <summary>The soul over the heap, <paramref name="t"/> ticks into the death: it rises and sways (eased: a glide, not a step).</summary>
		private Vector2 SoulAt(float t) {
			float u = MathHelper.Clamp((t - DeathHeapTick) / DeathHeap, 0f, 1f);
			float rise = u * u * (3f - 2f * u) * 150f;
			return NPC.Bottom + new Vector2(MathF.Sin(u * 9f) * 8f * NPC.direction, -30f - rise);
		}

		private void HitSparks() {
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 2 == 0 ? DustID.Iron : DustID.CursedTorch, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.noGravity = k % 2 == 1;
				}
			}
		}

		/// <summary>A hit his shield took: a fel flash over him, and a crack when it breaks.</summary>
		private void ShieldStruck(bool broken) {
			shieldFlash = 8;
			if (broken) {
				SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.3f, Volume = 0.9f }, NPC.Center);
				Burst(NPC.Center, 18, DustID.CursedTorch, 4.5f);
			}
			else {
				SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.4f, Volume = 0.5f, MaxInstances = 3 }, NPC.Center);
			}
		}

		private void NoteAfterimage() {
			ghostAt[ghostNext] = NPC.Bottom;
			ghostFrame[ghostNext] = BodyFrame();
			ghostDir[ghostNext] = (sbyte)NPC.direction;
			ghostAge[ghostNext] = 0;
			ghostNext = (ghostNext + 1) % Afterimages;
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
			Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Main.rand.NextVector2Unit(), strength, 10f, frames, 1200f, "Cogpunk:Horacio"));
		}

		// --- the frame (the same timelines as the fight) ---

		private static int IdleFrameAt(float clock) => R.Idle + (int)(clock / 9f) % R.IdleFrames;

		private static int Seq(int[] lens, int t) {
			for (int f = 0; f < lens.Length; f++) {
				if (t < lens[f]) {
					return f;
				}
				t -= lens[f];
			}
			return lens.Length - 1;
		}

		private static readonly int[] IntroLens = { SkidBrace, SkidSlide, SkidPlant, IntroRise, IntroGather, IntroSwing, IntroRoar, IntroSettle };
		private static readonly int[] DeathLens = {
			DeathRecoil, DeathStagger - DeathRecoil,                                   // the killing blow's recoil, the stagger
			DeathReelIn, DeathReel - DeathReelIn,                                      // easing into the reel
			DeathBuckle, DeathDrop, DeathKnee - DeathBuckle - DeathDrop,               // the knees buckle and drop: the kneel
			DeathSag, DeathSlump - DeathSag,                                           // the sag into the slump
			DeathGutter, DeathOut - DeathGutter,                                       // the flame gutters, then goes out
			DeathTip, DeathTopple, DeathTumble, DeathFall1 + DeathFall2 - DeathTip - DeathTopple - DeathTumble,   // the fall
			DeathLand, DeathSettle, DeathHeap - DeathLand - DeathSettle,               // the heap lands and its armour settles
		};
		/// <summary>Leaving (no defeat): from the death's buckle to the flame out, over <see cref="LeaveTicks"/> (the fade).</summary>
		private static readonly int[] LeaveLens = { 8, 5, 11, 8, 12, 8, 28 };

		/// <summary>The body's frame for the phase and its timers (every side the same, from the synced state; the run's legs and the
		/// idle's breath use this side's clocks).</summary>
		private int BodyFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroSkidStart) {
						return R.Run + (int)(runClock / R.RunStep) % R.RunFrames;     // out of the portal on his run cycle
					}
					return R.Intro + Seq(IntroLens, t - IntroSkidStart);
				case Phase.Idle:
					if (!Grounded) {
						return R.Leap + (NPC.velocity.Y < 0f ? 2 : R.LeapFall);
					}
					return Math.Abs(NPC.velocity.X) > 0.5f ? R.Run + (int)(runClock / R.RunStep) % R.RunFrames : IdleFrameAt(animClock);
				case Phase.Summon:
					return R.Summon + Seq(SummonLens, t);
				case Phase.Leap:
					switch ((int)Step) {
						case 0:
							return R.Leap;
						case 1:
							if (SubTimer < LeapLaunchTicks) {
								return R.Leap + R.LeapLaunch;
							}
							if (grabbed != NoGrab) {
								return SubTimer < grabbedAt + ClutchTicks ? R.Grab + R.GrabClutch : R.Slam + R.SlamApex;   // the catch, then overhead
							}
							return NPC.velocity.Y < 3f ? R.Grab + R.GrabReach : R.Leap + R.LeapFall;
						case 2:
							return R.Slam + R.SlamApex + Seq(GrabSlamLens, (int)SubTimer);
						default:
							return R.Slam + R.SlamImpact + Seq(LandLens, (int)SubTimer);
					}
				case Phase.Hadouken: {
					int f = Seq(OrbLens, t);
					if (f == 1) {
						return R.Hadouken + 1 + (t - OrbChargeStart) / 6 % 2;            // the charge breathes between its two frames
					}
					return R.Hadouken + (f == 0 ? 0 : f + 1);
				}
				case Phase.DashPunch: {
					DashStage part = DashPart(out int local);
					bool far = DashFar;
					return part switch {
						DashStage.Coil => R.DashPunch + (far ? R.DashCoilFar : R.DashCoilNear),
						DashStage.Lunge => R.DashPunch + (far ? R.DashLungeFar : R.DashLungeNear),
						DashStage.SlamWindup => R.Slam + (local < 6 ? 1 : local < 14 ? R.SlamApex : R.SlamWindup),
						DashStage.SlamFall => R.Slam + (local <= DashSlamWindup + 3 ? R.SlamSwing : R.SlamSwing2),
						DashStage.SlamImpact => R.Slam + R.SlamImpact + Seq(LandLens, local),
						_ => R.DashPunch + R.DashRecover,
					};
				}
				case Phase.Burst:
					return R.Burst + Seq(BurstLens, t);
				case Phase.Flurry: {
					FlurryAt(t, out int punch, out int local);
					if (punch < 0) {
						return R.Flurry + R.FlurryGuard;
					}
					if (punch >= FlurryPunches) {
						return R.Flurry + R.FlurryEnd;
					}
					bool far = punch % 2 == 0;
					if (local < FlurryOut) {
						return R.Flurry + (far ? R.FlurryFar : R.FlurryNear);
					}
					return R.Flurry + (far ? R.FlurryMid : R.FlurryMid2);
				}
				case Phase.Leave:
					return R.Death + R.DeathBuckleAt + Seq(LeaveLens, t);
				case Phase.Dying:
					return R.Death + Seq(DeathLens, t);
			}
			return R.Idle;
		}

		/// <summary>The soul fire's strength in the glow layer: dark while the armour sleeps, out when it dies or leaves, blazing as he
		/// summons, charges the orb or coils a dash.</summary>
		private float GlowStrength() {
			int t = (int)Timer;
			float pulse = 0.88f + 0.12f * MathF.Sin(Main.GlobalTimeWrappedHourly * 4.2f);
			switch (CurrentPhase) {
				case Phase.Intro:
					return t < PortalOpen ? 0f : t >= IntroRoarTick && t < IntroRoarTick + IntroRoar ? 1f : pulse;
				case Phase.Leave:
					return MathHelper.Clamp(1f - t / 45f, 0f, 1f) * pulse;
				case Phase.Dying:
					return MathHelper.Clamp(1f - (t - (DeathStagger + DeathReel + DeathKnee)) / (float)(DeathSlump + DeathOut), 0f, 1f) * pulse;
				case Phase.Summon when t >= SummonLens[0]:
				case Phase.Hadouken when t >= OrbChargeStart && t < OrbThrowTick + 6:
				case Phase.Burst when t < BurstFireTick + 6:
					return 1f;
			}
			return pulse;
		}

		// --- drawing ---

		private static Vector2 Snap(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		/// <summary>One plane of <paramref name="frame"/> with its rig origin on <paramref name="anchor"/>, which the caller lowered by
		/// <paramref name="sink"/> px (<see cref="GroundContact"/>: his boots 2 px into the ground, 0.63.1).</summary>
		private static void Cell(SpriteBatch sb, Asset<Texture2D> sheet, int frame, Vector2 anchor, Color color, bool flip, int sink) {
			if (sheet?.IsLoaded != true) {
				return;
			}
			DepthLayers.DrawCell(sb, sheet.Value, frame, R.Columns, R.CellWidth, R.CellHeight, R.Padding, R.OriginX, R.OriginY, anchor, 0, color, flip,
				1f, sink);
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			if (!dummy) {
				DrawLandingMark(spriteBatch, screenPos);
				DrawDashLine(spriteBatch, screenPos);
				DrawAfterimages(spriteBatch, screenPos);
			}
			float emerge = 1f;
			if (!dummy && CurrentPhase == Phase.Intro) {
				DrawPortal(spriteBatch, screenPos);
				if (Timer < PortalOpen) {
					return false;                                                // still in the portal
				}
				emerge = MathHelper.Clamp((Timer - PortalOpen) / EmergeTicks, 0f, 1f);
			}
			int frame = dummy ? R.Idle : Math.Clamp(BodyFrame(), 0, R.Frames - 1);
			int sink = GroundContact.Sink(Type, frame);
			Vector2 anchor = Snap(NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY + sink));
			bool flip = NPC.spriteDirection == 1;
			Color lit = NPC.GetAlpha(drawColor) * emerge;
			Vector2 farShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Far, ParallaxShift).X, 0f);
			Vector2 nearShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Near, ParallaxShift).X, 0f);
			Cell(spriteBatch, farSheet, frame, anchor + farShift, DepthLayers.Tint(lit, DepthLayers.Far), flip, sink);
			Cell(spriteBatch, midSheet, frame, anchor, lit, flip, sink);
			float glow = dummy ? 1f : GlowStrength();
			if (glow > 0.01f) {
				float fade = NPC.GetAlpha(Color.White).A / 255f;
				Cell(spriteBatch, glowSheet, frame, anchor, Color.White * glow * fade, flip, sink);
			}
			Cell(spriteBatch, nearSheet, frame, anchor + nearShift, lit, flip, sink);
			if (dummy) {
				return false;
			}
			if (shield > 0 || shieldFlash > 0) {
				// his shield: a fel sheen over the armour (an alpha-0 colour adds light; brighter for a beat when it takes a hit)
				float k = (shield > 0 ? 0.16f + 0.06f * MathF.Sin(Main.GlobalTimeWrappedHourly * 5f) : 0f) + shieldFlash * 0.05f;
				Color sheen = new Color(90, 255, 110, 0) * MathHelper.Clamp(k, 0f, 0.6f);
				Cell(spriteBatch, midSheet, frame, anchor, sheen, flip, sink);
				Cell(spriteBatch, nearSheet, frame, anchor + nearShift, sheen, flip, sink);
			}
			Color held = GrabSheen;
			if (held.R > 0) {
				// holding a player: nothing hurts him
				Cell(spriteBatch, farSheet, frame, anchor + farShift, held, flip, sink);
				Cell(spriteBatch, midSheet, frame, anchor, held, flip, sink);
				Cell(spriteBatch, nearSheet, frame, anchor + nearShift, held, flip, sink);
			}
			if (emerge < 1f) {
				// leaving the portal: his fel silhouette, fading into his colours (an alpha-0 colour adds light)
				Color fel = new Color(90, 255, 110, 0) * (0.9f * (1f - emerge));
				Cell(spriteBatch, farSheet, frame, anchor + farShift, fel, flip, sink);
				Cell(spriteBatch, midSheet, frame, anchor, fel, flip, sink);
				Cell(spriteBatch, nearSheet, frame, anchor + nearShift, fel, flip, sink);
			}
			DrawChargingOrb(spriteBatch, screenPos);
			if (CurrentPhase == Phase.Dying && Timer >= DeathHeapTick) {
				DrawSoul(spriteBatch, screenPos);
			}
			return false;
		}

		/// <summary>The intro's fel portal at <see cref="portalAt"/>, standing on the ground: opening, turning while open, closing once he
		/// is clear of it (the opening frames backwards). Full-bright (it is fire).</summary>
		private void DrawPortal(SpriteBatch sb, Vector2 screenPos) {
			if (portalTex?.IsLoaded != true) {
				return;
			}
			int t = (int)Timer;
			int frame;
			if (t < PortalOpen) {
				frame = Math.Min(PortalOpenFrames - 1, t * PortalOpenFrames / PortalOpen);
			}
			else if (t < PortalCloseAt) {
				frame = PortalOpenFrames + t / PortalLoopTicks % (PortalFrames - PortalOpenFrames);
			}
			else if (t < PortalCloseAt + PortalCloseTicks) {
				frame = PortalOpenFrames - 1 - Math.Min(PortalOpenFrames - 1, (t - PortalCloseAt) * PortalOpenFrames / PortalCloseTicks);
			}
			else {
				return;
			}
			Vector2 at = Snap(portalAt - screenPos - new Vector2(PortalW * 0.5f, PortalH));
			sb.Draw(portalTex.Value, at, new Rectangle(0, frame * (PortalH + 2), PortalW, PortalH), Color.White, 0f, Vector2.Zero, 1f,
				SpriteEffects.None, 0f);
		}

		/// <summary>The leap's landing spot, marked in soul fire while he crouches (D3: the telegraph shows where it lands).</summary>
		private void DrawLandingMark(SpriteBatch sb, Vector2 screenPos) {
			if (CurrentPhase != Phase.Leap || Step > 1f || markTex?.IsLoaded != true) {
				return;
			}
			float age = Step == 0f ? SubTimer : LeapCrouch + SubTimer;
			int frame = Math.Min(MarkFrames - 1, (int)(age / 5f) % MarkFrames);
			float alpha = MathHelper.Clamp(age / 10f, 0f, 1f);
			Vector2 at = Snap(leapLanding - screenPos - new Vector2(MarkW * 0.5f, MarkH - 4f));
			Rectangle src = new(0, frame * (MarkH + 2), MarkW, MarkH);
			sb.Draw(markTex.Value, at, src, Color.White * alpha, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}

		/// <summary>The locked line his fist will cross, telegraphed and brightening as the dash nears.</summary>
		private void DrawDashLine(SpriteBatch sb, Vector2 screenPos) {
			if (CurrentPhase != Phase.DashPunch || DashPart(out int local) != DashStage.Coil) {
				return;
			}
			bool far = DashFar;
			int frame = R.DashPunch + (far ? R.DashLungeFar : R.DashLungeNear);
			Vector2 fist = far ? RigPoint(R.FarFistX[frame], R.FarFistY[frame]) : RigPoint(R.NearFistX[frame], R.NearFistY[frame]);
			float k = MathHelper.Clamp(local / (float)DashCoil, 0f, 1f);
			Color c = new Color(120, 255, 90, 0) * (0.25f + 0.55f * k);
			Texture2D px = TextureAssets.MagicPixel.Value;
			int step = 16;
			int count = (int)(DashLine / step);
			for (int i = 0; i < count; i++) {
				if ((i + (int)(Main.GameUpdateCount / 3)) % 3 == 0) {
					continue;                                               // a marching dash pattern
				}
				Vector2 p = Snap(fist + dashDirection * (i * step) - screenPos);
				sb.Draw(px, new Rectangle((int)p.X, (int)p.Y, 4, 4), c);
			}
		}

		/// <summary>The dash punches' fel afterimages: the body's past frames in fading fel green (the middle and near planes).</summary>
		private void DrawAfterimages(SpriteBatch sb, Vector2 screenPos) {
			for (int k = 0; k < Afterimages; k++) {
				int age = ghostAge[k];
				if (age >= AfterimageLife) {
					continue;
				}
				float fade = (1f - age / (float)AfterimageLife) * 0.5f;
				Color c = new Color(80, 255, 100, 0) * fade;
				int f = Math.Clamp(ghostFrame[k], 0, R.Frames - 1);
				int sink = GroundContact.Sink(Type, f);
				Vector2 at = Snap(ghostAt[k] - screenPos + new Vector2(0f, sink));
				bool flip = ghostDir[k] == 1;
				Cell(sb, midSheet, f, at, c, flip, sink);
				Cell(sb, nearSheet, f, at, c, flip, sink);
			}
		}

		/// <summary>The fel orb gathering between his cupped hands while he charges it (its own sheet's smaller sizes, growing:
		/// the telegraph of the throw).</summary>
		private void DrawChargingOrb(SpriteBatch sb, Vector2 screenPos) {
			if (CurrentPhase != Phase.Hadouken) {
				return;
			}
			int t = (int)Timer;
			if (t < OrbChargeStart || t >= OrbThrowTick) {
				return;
			}
			float u = (t - OrbChargeStart) / (float)(OrbThrowTick - OrbChargeStart);
			int size = Math.Clamp((int)(u * 4f), 0, 3);
			Vector2 palms = HandsAt(t < OrbThrowTick - 4 ? R.Hadouken + R.HadoukenCharge : R.Hadouken + 3);
			HoracioFelOrb.DrawOrb(sb, palms - screenPos, size, t / 4 % HoracioFelOrb.SwirlFrames, 0.35f + 0.65f * u);
		}

		/// <summary>The soul leaving the heap: a green wisp rising and fading (its own sheet; it glides, D4 smooth motion).</summary>
		private void DrawSoul(SpriteBatch sb, Vector2 screenPos) {
			if (soulTex?.IsLoaded != true) {
				return;
			}
			float t = Timer;
			float u = MathHelper.Clamp((t - DeathHeapTick) / DeathHeap, 0f, 1f);
			float alpha = u < 0.15f ? u / 0.15f : 1f - MathHelper.Clamp((u - 0.6f) / 0.4f, 0f, 1f);
			int frame = (int)(t / SoulFrameTicks) % SoulFrames;
			Vector2 at = SoulAt(t) - screenPos - new Vector2(SoulW * 0.5f, SoulH * 0.5f);
			Rectangle src = new(0, frame * (SoulH + 2), SoulW, SoulH);
			sb.Draw(soulTex.Value, at, src, Color.White * alpha, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}

		/// <summary>Leaving, the armour fades as the flame goes out.</summary>
		public override Color? GetAlpha(Color drawColor) {
			if (CurrentPhase == Phase.Leave && Timer > 40f) {
				return drawColor * MathHelper.Clamp(1f - (Timer - 40f) / (LeaveTicks - 40f), 0f, 1f);
			}
			return null;
		}

		public override void FindFrame(int frameHeight) {
			NPC.frame = new Rectangle(0, 0, 1, 1);
		}
	}
}
