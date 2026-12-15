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
	/// Bezorro's looks (clients; the slow motions every side). Six grid sheets from the generator: the lifted shell (far), the
	/// hind wings (drawn see-through, <see cref="WingOpacity"/>: membranes), the closed shell, the body, the drawn sword's arm
	/// (near) and the eye's glow. In the air the shell lifts and the wings beat under whatever pose he strikes: the flight's
	/// layers are shifted by the pose's body offset (<see cref="R.BodyX"/>). Effects: the rift, the shield, the gleams, the
	/// telegraphs and the cuts' trails (lines of light), the dodges' and dashes' afterimages (the Ninja's shadows), the stun's
	/// stars and the death's motes; the camera locks for the intro and the death, as for every Cogpunk boss.
	/// </summary>
	public partial class Bezorro
	{
		public const float ParallaxShift = 2f;
		public const float WingOpacity = 0.62f;                     // the generator's WING_OPACITY
		public const int RiftFrames = 11, RiftW = 52, RiftH = 128;
		public const int ShieldFrames = 6, ShieldW = 68, ShieldH = 96;
		public const int GleamFrames = 4, GleamSize = 22;
		public const int Afterimages = 6;
		public const int TrailTicks = 34;
		public const int TitleHold = 100;
		public const float CameraRange = 120f * 16f;

		private static Asset<Texture2D> farSheet, wingSheet, shellSheet, midSheet, nearSheet, glowSheet, riftTex, shieldTex, gleamTex;
		private static LocalizedText epithet;

		// every side: the last phase and timer handled (one-shot events)
		private Phase prevPhase = (Phase)255;
		private int prevTimer = -1;

		// clients
		private float walkClock;
		private int trailAge = 999;
		private int flashAge = 999;
		private int shieldHitAge = 999;
		private readonly Vector2[] ghostAt = new Vector2[Afterimages];
		private readonly int[] ghostFrame = new int[Afterimages];
		private readonly sbyte[] ghostDir = new sbyte[Afterimages];
		private readonly byte[] ghostAge = new byte[Afterimages];
		private int ghostNext;
		private bool titleShown;

		private void LoadVisuals() {
			epithet = this.GetLocalization("Epithet");
			if (Main.dedServ) {
				return;
			}
			midSheet = DepthLayers.RequestOptional(Texture);
			farSheet = DepthLayers.RequestOptional(Texture + "_Far");
			wingSheet = DepthLayers.RequestOptional(Texture + "_Wings");
			shellSheet = DepthLayers.RequestOptional(Texture + "_Shell");
			nearSheet = DepthLayers.RequestOptional(Texture + "_Near");
			glowSheet = DepthLayers.RequestOptional(Texture + "_Glow");
			riftTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroRift");
			shieldTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroShield");
			gleamTex = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/BezorroGleam");
		}

		private static void UnloadVisuals() {
			farSheet = wingSheet = shellSheet = midSheet = nearSheet = glowSheet = riftTex = shieldTex = gleamTex = null;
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
			PhaseEntered();
			int t = (int)Timer;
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
				walkClock += Math.Abs(NPC.velocity.X);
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
						Burst(BladeWorld(R.GuardTipX, R.GuardTipY), 18, DustID.SilverFlame, 4f);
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
						Mote(NPC.Bottom + new Vector2(Main.rand.NextFloat(-24f, 24f), -4f), new Vector2(0f, -1.2f), DustID.PurificationPowder);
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
					if (Once(ZHoldTicks + 6)) {
						SoundEngine.PlaySound(SoundID.Unlock with { Pitch = 0.5f, Volume = 0.8f }, NPC.Center);
					}
					break;
				case Phase.Flurry:
					if (t >= FlurryDraw && (t - FlurryDraw) % FlurryEvery == FlurryWindup && (t - FlurryDraw) / FlurryEvery < FlurryShots) {
						SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.3f + Main.rand.NextFloat(0.2f), Volume = 0.9f, MaxInstances = 3 }, NPC.Center);
					}
					break;
				case Phase.Shield:
					ShieldEffects(t);
					break;
				case Phase.FinalDash:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.DD2_BetsyScream with { Pitch = 0.6f, Volume = 0.5f }, NPC.Center);
					}
					break;
				case Phase.Stunned:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Shatter with { Pitch = -0.2f }, NPC.Center);
						Burst(NPC.Center, 30, DustID.PurificationPowder, 6f);
						Punch(NPC.Center, 7f, 18);
					}
					if (t % 8 == 0) {
						Mote(NPC.Top + new Vector2(MathF.Cos(t * 0.3f) * 14f, -6f), new Vector2(0f, -0.4f), DustID.GoldFlame);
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
			}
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
				Vector2 at = riftPos + new Vector2(Main.rand.NextFloat(-18f, 18f), -Main.rand.NextFloat(8f, 110f));
				Mote(at, (riftPos - new Vector2(0f, 60f) - at) * 0.04f, Main.rand.NextBool() ? DustID.PurpleTorch : DustID.GemEmerald);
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
					Vector2 from = NPC.Center + new Vector2(MathF.Cos(a), MathF.Sin(a)) * Main.rand.NextFloat(60f, 110f);
					Mote(from, (NPC.Center - from) * 0.06f, Main.rand.NextBool(3) ? DustID.GemAmethyst : DustID.PurpleTorch);
				}
				if (t % 40 == 0) {
					SoundEngine.PlaySound(SoundID.DD2_EtherianPortalIdleLoop with { Pitch = -0.6f + charge * 0.8f, Volume = 0.35f + charge * 0.4f,
						MaxInstances = 2 }, NPC.Center);
				}
			}
		}

		private void DeathEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(t, DeathTicks, 24f, 30f));
			}
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.4f, Volume = 1f }, NPC.Center);
			}
			if (Once(DeathKneelTick)) {
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.4f, Volume = 0.8f }, NPC.Bottom);
				Punch(NPC.Bottom, 5f, 16);
				Burst(NPC.Bottom, 14, DustID.Stone, 2.5f);
			}
			if (Once(DeathDissolveTick)) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.7f, Volume = 1f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalDryadTouch with { Pitch = 0.2f }, NPC.Center);
			}
			if (t >= DeathDissolveTick && t < DeathDissolveTick + 72 && CogpunkClientConfig.RollEffect()) {
				for (int k = 0; k < 2; k++) {
					Vector2 at = NPC.position + new Vector2(Main.rand.NextFloat(NPC.width), Main.rand.NextFloat(NPC.height));
					Mote(at, new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), -Main.rand.NextFloat(0.8f, 2.2f)),
						k == 0 ? DustID.PurificationPowder : DustID.GemAmethyst);
				}
			}
		}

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
			SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.3f, Volume = 0.6f, MaxInstances = 3 }, NPC.Center);
			Burst(NPC.Bottom, 6, DustID.Smoke, 1.5f);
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

		private Vector2 BladeWorld(int x, int y) => NPC.Bottom + new Vector2(x * -NPC.spriteDirection, y);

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

		// --- frames ---

		private int IdleFrame() => R.Idle + (int)(Main.GameUpdateCount / 8 % R.IdleFrames);

		private int HoverFrame() => R.Hover + (int)(Main.GameUpdateCount / 3 % R.HoverFrames);

		private int WalkFrame() => R.Walk + (int)(walkClock / R.WalkStep) % R.WalkFrames;

		/// <summary>The body's frame for the phase and its timer (every client the same, from the synced state).</summary>
		private int BodyFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroSheathe) {
						return R.PostSlash;
					}
					if (t < IntroSheathe + 8) {
						return R.Sheathe;
					}
					return t < IntroSheathe + 16 ? R.Sheathe + 1 : IdleFrame();
				case Phase.Idle:
					if (dodgeTicks > 0) {
						return R.Crouch;
					}
					if (flying) {
						return HoverFrame();
					}
					if (NPC.velocity.Y != 0f) {
						return R.Walk + 2;
					}
					return Math.Abs(NPC.velocity.X) > 0.3f ? WalkFrame() : IdleFrame();
				case Phase.Parry:
					if (t < ParryRaise) {
						return R.Guard;
					}
					if (t < ParryRaise + ParryWindow) {
						return R.Guard + t / 8 % 2;
					}
					return t < ParryRaise + ParryWindow + ParryLower / 2 ? R.Sheathe : R.Sheathe + 1;
				case Phase.Counter:
					if (t < CounterWindup) {
						return R.Windup;
					}
					if (t < CounterWindup + 8) {
						return R.Strike;
					}
					return t < CounterWindup + CounterRecover - 8 ? R.Follow : R.Sheathe;
				case Phase.ZCharge:
					return R.Crouch + t / 6 % 2;
				case Phase.ZCut:
					if (t < ZHoldTicks) {
						return R.PostSlash;
					}
					return t < ZHoldTicks + ZSheatheTicks / 2 ? R.Sheathe : R.Sheathe + 1;
				case Phase.Dashes: {
					int windup = (int)Step == 0 ? DashFirstWindup : DashWindup;
					if (t < windup) {
						return R.Windup;
					}
					if (t < windup + DashTicks) {
						return R.Dash;
					}
					return t < windup + DashTicks + DashRecover / 2 ? R.Strike : R.Follow;
				}
				case Phase.Flurry: {
					if (t < FlurryDraw) {
						return R.Windup;
					}
					int local = t - FlurryDraw;
					int shot = local / FlurryEvery, ph = local % FlurryEvery;
					if (shot >= FlurryShots) {
						return local < FlurryShots * FlurryEvery + FlurryEnd / 2 ? R.Follow : R.Sheathe;
					}
					bool rising = shot % 2 == 1;
					if (ph < FlurryWindup) {
						return rising ? R.Follow : R.Windup;
					}
					if (ph < FlurryWindup + 5) {
						return rising ? R.Rising : R.Strike;
					}
					return rising ? R.Rising : R.Follow;
				}
				case Phase.Shield:
					if (t < ShieldDraw / 2) {
						return R.Windup;
					}
					return t < ShieldDraw ? R.Charge : R.Charge + t / 10 % 2;
				case Phase.FinalDash:
					if (t < PathTelegraph) {
						return R.Charge + 1;
					}
					if (t < PathTelegraph + FinalDashTicks) {
						return R.Dash;
					}
					if (t < PathTelegraph + FinalDashTicks + FinalHold) {
						return R.PostSlash;
					}
					return t < PathTelegraph + FinalDashTicks + FinalHold + FinalSheathe / 2 ? R.Sheathe : R.Sheathe + 1;
				case Phase.Stunned:
					return R.Stun + t / 12 % 2;
				case Phase.Leave:
					return t < 10 ? R.Sheathe + 1 : IdleFrame();
				case Phase.Dying:
					if (t < DeathKneelTick) {
						return R.Stun + t / 10 % 2;
					}
					if (t < DeathDissolveTick) {
						return R.Kneel;
					}
					return R.Dissolve + Math.Clamp((t - DeathDissolveTick) / 12, 0, R.DissolveFrames - 1);
			}
			return IdleFrame();
		}

		private static int Clamp(int frame) => Math.Clamp(frame, 0, R.Frames - 1);

		// --- drawing ---

		private static Vector2 Snap(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		private static void Cell(SpriteBatch sb, Asset<Texture2D> sheet, int frame, Vector2 anchor, Color color, bool flip) {
			if (sheet?.IsLoaded != true) {
				return;
			}
			DepthLayers.DrawCell(sb, sheet.Value, frame, R.Columns, R.Cell, R.Cell, R.Padding, R.OriginX, R.OriginY, anchor, 0, color, flip);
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
			Vector2 anchor = Snap(NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY));
			bool flip = NPC.spriteDirection == 1;
			int frame = dummy ? R.Idle : Clamp(BodyFrame());
			Color lit = NPC.GetAlpha(drawColor);
			Vector2 farShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Far, ParallaxShift).X, 0f);
			Vector2 nearShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Near, ParallaxShift).X, 0f);
			if (!dummy) {
				DrawGhosts(spriteBatch, screenPos, lit);
			}
			bool airborne = !dummy && flying && CurrentPhase is not (Phase.Stunned or Phase.Dying or Phase.Intro or Phase.Leave);
			if (airborne) {
				int wf = frame >= R.Hover && frame < R.Hover + R.HoverFrames ? frame : HoverFrame();
				float sx = flip ? -1f : 1f;
				Vector2 delta = new((R.BodyX[frame] - R.BodyX[wf]) * sx, R.BodyY[frame] - R.BodyY[wf]);
				Cell(spriteBatch, farSheet, wf, anchor + farShift + delta, DepthLayers.Tint(lit, DepthLayers.Far), flip);
				Cell(spriteBatch, wingSheet, wf, anchor + farShift + delta, DepthLayers.Tint(lit, DepthLayers.Far) * WingOpacity, flip);
			}
			else {
				Cell(spriteBatch, shellSheet, frame, anchor, lit, flip);
				if (frame >= R.Dissolve) {
					Cell(spriteBatch, farSheet, frame, anchor + farShift, DepthLayers.Tint(lit, DepthLayers.Far), flip);
				}
			}
			Cell(spriteBatch, midSheet, frame, anchor, lit, flip);
			bool dissolving = frame >= R.Dissolve;
			Cell(spriteBatch, glowSheet, frame, anchor, Color.White, flip);
			Cell(spriteBatch, nearSheet, frame, anchor + nearShift, lit, flip);
			if (dummy) {
				return false;
			}
			if (flashAge < 8 && CogpunkClientConfig.Instance?.ReduceFlashing != true && !dissolving) {
				Color white = new Color(255, 255, 255, 0) * (1f - flashAge / 8f);
				Cell(spriteBatch, midSheet, frame, anchor, white, flip);
				Cell(spriteBatch, nearSheet, frame, anchor + nearShift, white, flip);
			}
			DrawShield(spriteBatch, screenPos);
			DrawGleams(spriteBatch, screenPos);
			return false;
		}

		/// <summary>The last moments of a dodge or a dash: the body's past frames, fading violet shadows (the Ninja armor's look).</summary>
		private void DrawGhosts(SpriteBatch sb, Vector2 screenPos, Color lit) {
			for (int k = 0; k < Afterimages; k++) {
				int age = ghostAge[k];
				if (age >= 14) {
					continue;
				}
				float fade = (1f - age / 14f) * 0.45f;
				Color c = new Color(140, 120, 230) * fade;
				Vector2 at = Snap(ghostAt[k] - screenPos);
				int f = Clamp(ghostFrame[k]);
				bool flip = ghostDir[k] == 1;
				Cell(sb, midSheet, f, at, c, flip);
				Cell(sb, nearSheet, f, at, c, flip);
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
			Vector2 at = Snap(NPC.Center - screenPos - new Vector2(ShieldW * 0.5f, ShieldH * 0.5f));
			sb.Draw(tex, at, src, new Color(255, 255, 255, 0) * pulse, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}

		private void DrawGleams(SpriteBatch sb, Vector2 screenPos) {
			int t = (int)Timer;
			if (CurrentPhase == Phase.Parry && t >= 2 && t < 2 + GleamFrames * 3) {
				Gleam(sb, BladeWorld(R.GuardTipX, R.GuardTipY) - screenPos, (t - 2) / 3);
			}
			else if (CurrentPhase == Phase.ZCharge && t >= 2 && t < 2 + GleamFrames * 3) {
				Gleam(sb, BladeWorld(R.EyeX, R.EyeY + 4) - screenPos, (t - 2) / 3);
			}
			else if (CurrentPhase == Phase.Shield && t >= ShieldDraw - 4 && t < ShieldDraw - 4 + GleamFrames * 3) {
				Gleam(sb, BladeWorld(R.ChargeTipX, R.ChargeTipY) - screenPos, (t - ShieldDraw + 4) / 3);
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
						Polyline(sb, screenPos, 1f, 40f, new Color(163, 48, 26, 0) * 0.16f * pulse);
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
			}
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
