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
	/// hurting fists agree. Effects: the leap's landing marker (<c>HoracioMark</c>), the soul that leaves the empty armour
	/// (<c>HoracioSoul</c>), footfalls, the slam's and the charge's dust and shakes, the breath's roar, and the camera locks of
	/// the awakening and the death (every Cogpunk boss).
	/// </summary>
	public partial class Horacio
	{
		public const float ParallaxShift = 2f;
		public const int MarkFrames = 4, MarkW = 64, MarkH = 20;
		public const int SoulFrames = 6, SoulW = 32, SoulH = 48, SoulFrameTicks = 6;
		public const int TitleHold = 110;
		public const float CameraRange = 120f * 16f;

		private static Asset<Texture2D> farSheet, midSheet, nearSheet, glowSheet, markTex, soulTex;
		private static LocalizedText epithet;

		// every side: the one-shot clock
		private Phase prevPhase = (Phase)255;
		private int prevTimer = -1, prevStep = -1, prevSub = -1;

		// clients
		private float walkClock, runClock, animClock;
		private bool titleShown;

		// synced (SendExtraAI): the rage's roar has played
		private bool roared;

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
		}

		private static void UnloadVisuals() {
			farSheet = midSheet = nearSheet = glowSheet = markTex = soulTex = null;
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

		// --- clients: sounds, dust, camera, the title ---

		private void UpdateVisuals() {
			int t = (int)Timer;
			animClock = (animClock + 1f) % 7200f;
			if (Grounded) {
				if (CurrentPhase == Phase.Idle) {
					walkClock += Math.Abs(NPC.velocity.X);
				}
				if (Charging) {
					runClock += Math.Min(Math.Abs(NPC.velocity.X), R.RunStep / 3f);   // at most a frame every 3 ticks: a charge this fast
				}                                                                       // would flicker its legs (its feet slide a little)
			}
			Player me = Main.LocalPlayer;
			bool near = me != null && me.active && Vector2.DistanceSquared(me.Center, NPC.Center) < CameraRange * CameraRange;
			switch (CurrentPhase) {
				case Phase.Intro:
					IntroEffects(t, near);
					break;
				case Phase.Idle:
					WalkEffects();
					break;
				case Phase.Combo:
					ComboEffects(t);
					break;
				case Phase.Slam:
					if (Once(SlamCrouch + SlamRaise)) {
						SoundEngine.PlaySound(SoundID.Item45 with { Pitch = -0.5f, Volume = 0.9f }, NPC.Center);
					}
					if (t >= SlamCrouch + SlamRaise && t < SlamImpactTick) {
						FistMotes(R.Slam + R.SlamApex);
					}
					if (Once(SlamImpactTick)) {
						SlamEffects(ImpactPoint());
					}
					break;
				case Phase.Leap:
					LeapEffects();
					break;
				case Phase.Charge:
					ChargeEffects();
					break;
				case Phase.Breath:
					if (Once(BreathRear)) {
						SoundEngine.PlaySound(SoundID.Roar with { Pitch = -0.6f, Volume = 0.7f }, NPC.Center);
					}
					if (t >= BreathRear && t < BreathThrustTick && t % 3 == 0) {
						int f = R.Breath + 1;
						Mote(RigPoint(R.VentX[f], R.VentY[f]), Main.rand.NextVector2Circular(1.2f, 1.2f) - Vector2.UnitY, DustID.CursedTorch);
					}
					if (Once(BreathThrustTick)) {
						int f = R.Breath + R.BreathThrust;
						BreathEffects(RigPoint(R.VentX[f], R.VentY[f]));
					}
					break;
				case Phase.Rage:
					if (Once(RageGather)) {
						SoundEngine.PlaySound(SoundID.Roar with { Pitch = -0.4f, Volume = 1.1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.3f }, NPC.Center);
						Punch(NPC.Center, 9f, 40);
						Burst(NPC.Top + new Vector2(0f, 24f), 30, DustID.CursedTorch, 6f);
					}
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
			if (CurrentPhase != Phase.Dying && CurrentPhase != Phase.Leave && !(CurrentPhase == Phase.Intro && t < IntroDark)) {
				Vector2 face = RigPoint(R.FaceX[R.Idle], R.FaceY[R.Idle]);
				Lighting.AddLight(face, 0.12f, rage ? 0.42f : 0.32f, 0.1f);
			}
			EndSideTick();
		}

		private void IntroEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(t, IntroTicks, 24f, 30f));
			}
			if (Once(IntroDark)) {
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Center);
				Burst(RigPoint(R.FaceX[R.Intro + 1], R.FaceY[R.Intro + 1]), 10, DustID.CursedTorch, 1.5f);
			}
			if (Once(IntroDark + IntroSpark + IntroLift)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.6f, Volume = 0.7f }, NPC.Bottom);
				Burst(NPC.Bottom, 10, DustID.Smoke, 2f);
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

		/// <summary>Footfalls: a clank and a puff each time a foot plants (the walk's frames 0 and 4).</summary>
		private void WalkEffects() {
			if (!Grounded || Math.Abs(NPC.velocity.X) < 0.3f) {
				return;
			}
			int frame = (int)(walkClock / R.WalkStep) % R.WalkFrames;
			int last = (int)((walkClock - Math.Abs(NPC.velocity.X)) / R.WalkStep) % R.WalkFrames;
			if (frame != last && (frame == 0 || frame == 4)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.9f, Volume = 0.25f, MaxInstances = 2 }, NPC.Bottom);
				for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
					Mote(NPC.Bottom + new Vector2(Main.rand.NextFloat(-20f, 20f), -2f), new Vector2(Main.rand.NextFloat(-1f, 1f), -0.6f), DustID.Smoke);
				}
			}
		}

		private void ComboEffects(int t) {
			ComboAt(t, out int punch, out int local);
			if (punch < 0 || punch >= Punches) {
				return;
			}
			if (IsHook(punch)) {
				if (local == HookCock) {
					SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.6f, Volume = 0.6f }, NPC.Center);
				}
				if (local == HookCock + HookDeep) {
					SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.6f, Volume = 1f }, NPC.Center);
				}
				if (local >= HookCock && local < HookCock + HookDeep) {
					FistMotes(R.Hook + 1, near: true);
				}
			}
			else if (local == JabWind) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.3f, Volume = 0.8f, MaxInstances = 3 }, NPC.Center);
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
			if (OnceSub(2, 1)) {
				SlamEffects(ImpactPoint());
			}
		}

		/// <summary>Where the slam's fists meet the ground (the impact frame's fists, on his floor).</summary>
		private Vector2 ImpactPoint() {
			int f = R.Slam + R.SlamImpact;
			Vector2 a = RigPoint(R.FarFistX[f], R.FarFistY[f]), b = RigPoint(R.NearFistX[f], R.NearFistY[f]);
			return new Vector2((a.X + b.X) * 0.5f, NPC.Bottom.Y);
		}

		private void ChargeEffects() {
			if (OnceSub(0, 1)) {
				SoundEngine.PlaySound(SoundID.Roar with { Pitch = -0.2f, Volume = 0.6f }, NPC.Center);
			}
			if ((int)Step == 0 && (int)SubTimer % 7 == 0) {
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = -0.4f, Volume = 0.5f, MaxInstances = 2 }, NPC.Bottom);
				Mote(NPC.Bottom + new Vector2(NPC.direction * -18f, -2f), new Vector2(NPC.direction * -2.2f, -1.2f), DustID.Smoke);
			}
			if ((int)Step == 1 && Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				Mote(NPC.Bottom + new Vector2(NPC.direction * -14f, -2f), new Vector2(-NPC.velocity.X * 0.2f, -0.8f), DustID.Smoke);
			}
			if (OnceSub(3, 1)) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.3f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.5f }, NPC.Center);
				Punch(NPC.Center, 8f, 24);
				Burst(NPC.Center + new Vector2(NPC.direction * 30f, 0f), 18, DustID.Stone, 4f);
			}
		}

		/// <summary>The slam's (or the landing's) impact: the quake, the shake and the dust.</summary>
		private void SlamEffects(Vector2 at) {
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.4f, Volume = 1.1f }, at);
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.7f }, at);
			Punch(at, 9f, 26);
			Burst(at + new Vector2(0f, -6f), 24, DustID.Smoke, 4.5f);
			Burst(at + new Vector2(0f, -6f), 14, DustID.CursedTorch, 4f);
		}

		/// <summary>The breath leaves the grille.</summary>
		private void BreathEffects(Vector2 vent) {
			SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.4f, Volume = 1f }, vent);
			SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.6f, Volume = 0.7f }, vent);
			Burst(vent, 16, DustID.CursedTorch, 3.5f);
		}

		private void DeathEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(t, DeathTicks, 24f, 30f));
			}
			int knee = DeathStagger + DeathReel;
			int outTick = knee + DeathKnee + DeathSlump;
			int fall = outTick + DeathOut;
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.4f, Volume = 1f }, NPC.Center);
			}
			if (Once(knee)) {
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Bottom);
				Punch(NPC.Bottom, 5f, 16);
				Burst(NPC.Bottom, 12, DustID.Smoke, 2.5f);
			}
			if (Once(outTick)) {
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.9f, Volume = 0.9f }, NPC.Center);
			}
			if (Once(fall) || Once(fall + DeathFall1)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.2f - Main.rand.NextFloat(0.4f), Volume = 0.9f, MaxInstances = 3 }, NPC.Bottom);
				Punch(NPC.Bottom, 4f, 12);
				Burst(NPC.Bottom, 10, DustID.Smoke, 3f);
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

		private void FistMotes(int frame, bool near = false) {
			if (!CogpunkClientConfig.RollEffect() || !Main.rand.NextBool(2)) {
				return;
			}
			frame = Math.Clamp(frame, 0, R.Frames - 1);
			Vector2 p = near ? RigPoint(R.NearFistX[frame], R.NearFistY[frame]) : RigPoint(R.FarFistX[frame], R.FarFistY[frame]);
			Mote(p + Main.rand.NextVector2Circular(8f, 8f), Main.rand.NextVector2Circular(0.6f, 0.6f) - Vector2.UnitY * 0.8f, DustID.CursedTorch);
		}

		private void HitSparks() {
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 2 == 0 ? DustID.Iron : DustID.CursedTorch, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.noGravity = k % 2 == 1;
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

		private static readonly int[] IntroLens = { IntroDark, IntroSpark, IntroLift, IntroRising, IntroUp, IntroGather, IntroRoar, IntroSettle };
		private static readonly int[] DeathLens = { DeathStagger, DeathReel, DeathKnee, DeathSlump, DeathOut, DeathFall1, DeathFall2, DeathHeap };
		private static readonly int[] RageLens = { RageGather, RageRoar, RageSettle };

		private int BodyFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					return R.Intro + Seq(IntroLens, t);
				case Phase.Idle:
					if (!Grounded) {
						return R.Leap + (NPC.velocity.Y < 0f ? 2 : 3);
					}
					return Math.Abs(NPC.velocity.X) > 0.3f ? R.Walk + (int)(walkClock / R.WalkStep) % R.WalkFrames : IdleFrameAt(animClock);
				case Phase.Combo: {
					ComboAt(t, out int punch, out int local);
					if (punch < 0) {
						return R.Jab;
					}
					if (punch >= Punches) {
						return R.Idle;
					}
					return IsHook(punch) ? R.Hook + HookFrame(local, out _) : R.Jab + JabFrame(local, out _);
				}
				case Phase.Slam:
					return R.Slam + SlamFrameAt(t);
				case Phase.Leap:
					switch ((int)Step) {
						case 0:
							return R.Leap;
						case 1:
							return SubTimer < LeapLaunch ? R.Leap + 1 : R.Leap + (NPC.velocity.Y < 0f ? 2 : 3);
						default:
							return R.Slam + LandFrameAt((int)SubTimer);
					}
				case Phase.Charge:
					switch ((int)Step) {
						case 0:
							return R.Charge + (SubTimer < ChargePaw ? 0 : 1);
						case 1:
							return R.Charge + R.ChargeRun + (int)(runClock / R.RunStep) % (R.ChargeFrames - R.ChargeRun);
						case 2:
							return SubTimer < ChargeBrake / 2 ? R.Charge + R.ChargeRun : IdleFrameAt(animClock);
						default:
							return SubTimer < ChargeStagger * 2 / 3 ? R.Death : R.Death + 1;
					}
				case Phase.Breath:
					return R.Breath + Seq(BreathLens, t);
				case Phase.Rage:
					return R.Intro + 5 + Seq(RageLens, t);
				case Phase.Leave:
					return R.Death + (t < 20 ? 2 : t < 40 ? 3 : 4);
				case Phase.Dying:
					return R.Death + Seq(DeathLens, t);
			}
			return R.Idle;
		}

		/// <summary>The soul fire's strength in the glow layer: dark while the armour sleeps, out when it dies or leaves.</summary>
		private float GlowStrength() {
			int t = (int)Timer;
			float pulse = 0.88f + 0.12f * MathF.Sin(Main.GlobalTimeWrappedHourly * 4.2f);
			switch (CurrentPhase) {
				case Phase.Intro:
					return t < IntroDark ? 0f : MathHelper.Clamp((t - IntroDark) / (float)IntroSpark, 0f, 1f) * pulse;
				case Phase.Leave:
					return MathHelper.Clamp(1f - t / 45f, 0f, 1f) * pulse;
				case Phase.Dying:
					return MathHelper.Clamp(1f - (t - (DeathStagger + DeathReel + DeathKnee)) / (float)(DeathSlump + DeathOut), 0f, 1f) * pulse;
				case Phase.Slam when t >= SlamCrouch && t < SlamImpactTick:
				case Phase.Breath when t >= BreathRear && t < BreathThrustTick + BreathThrust:
				case Phase.Rage:
					return 1f;
			}
			return rage ? Math.Min(1f, pulse + 0.1f) : pulse;
		}

		// --- drawing ---

		private static Vector2 Snap(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		private static void Cell(SpriteBatch sb, Asset<Texture2D> sheet, int frame, Vector2 anchor, Color color, bool flip) {
			if (sheet?.IsLoaded != true) {
				return;
			}
			DepthLayers.DrawCell(sb, sheet.Value, frame, R.Columns, R.CellWidth, R.CellHeight, R.Padding, R.OriginX, R.OriginY, anchor, 0, color, flip);
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			if (!dummy) {
				DrawLandingMark(spriteBatch, screenPos);
			}
			Vector2 anchor = Snap(NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY));
			bool flip = NPC.spriteDirection == 1;
			int frame = dummy ? R.Idle : Math.Clamp(BodyFrame(), 0, R.Frames - 1);
			Color lit = NPC.GetAlpha(drawColor);
			Vector2 farShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Far, ParallaxShift).X, 0f);
			Vector2 nearShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Near, ParallaxShift).X, 0f);
			Cell(spriteBatch, farSheet, frame, anchor + farShift, DepthLayers.Tint(lit, DepthLayers.Far), flip);
			Cell(spriteBatch, midSheet, frame, anchor, lit, flip);
			float glow = dummy ? 1f : GlowStrength();
			if (glow > 0.01f) {
				float fade = NPC.GetAlpha(Color.White).A / 255f;
				Cell(spriteBatch, glowSheet, frame, anchor, Color.White * glow * fade, flip);
			}
			Cell(spriteBatch, nearSheet, frame, anchor + nearShift, lit, flip);
			if (!dummy && CurrentPhase == Phase.Dying && Timer >= DeathHeapTick) {
				DrawSoul(spriteBatch, screenPos);
			}
			return false;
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
