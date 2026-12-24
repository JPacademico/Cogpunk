using System;
using Cogpunk.Content.Secrets.RatFever.Weapons;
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
using R = Cogpunk.Content.Secrets.RatFever.Boss.RatKingRigData;

namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>
	/// The Rat King's looks (clients): his three planes with a small parallax (D4 rule 14), his arms and the gun of a sheet of their own while
	/// he aims (one drawn cell every <see cref="R.AimStep"/> degrees, never turned at runtime), the frame from the fight's own timelines, the
	/// dotted lines that show the lanes of his shot and the slices of his storm before they fly, fading copies behind him at full speed, his
	/// crown on its own when it leaves his head, his little rats carrying him off at the end, sounds, dust, shakes, and the camera locks of
	/// the intro and the death.
	/// </summary>
	public partial class RatKing
	{
		public const float ParallaxShift = 2f, CameraRange = 120f * 16f;
		public const int TitleHold = 110;
		public const float LaneLength = 760f, LaneDot = 16f, RayFrom = 73f, RayLength = 440f, RayDot = 18f;
		private const int CarryingRats = 9, Echoes = 4, EchoEvery = 3;

		private static Asset<Texture2D> farSheet, midSheet, nearSheet, gunSheet, crownSheet, tinySheet, wedgeSheet, bubbleSheet;
		private static LocalizedText epithet;

		private static readonly SoundStyle Squeal = SoundID.NPCHit1 with { Pitch = 0.95f, PitchVariance = 0.12f, Volume = 0.9f, MaxInstances = 6 };
		private static readonly SoundStyle Growl = SoundID.NPCHit1 with { Pitch = 0.1f, PitchVariance = 0.1f, Volume = 1f, MaxInstances = 3 };
		private static readonly SoundStyle Rumble = SoundID.Item22 with { Pitch = -0.6f, Volume = 0.8f, MaxInstances = 3 };
		private static readonly SoundStyle Whoosh = SoundID.Item1 with { Pitch = 0.2f, Volume = 0.8f, MaxInstances = 3 };
		private static readonly SoundStyle WhistleSound = SoundID.Bird with { Pitch = 0.7f, Volume = 1.3f, MaxInstances = 2 };

		// clients
		private Phase prevPhase;
		private int prevTimer = -1, prevStep = -1, prevSub = -1;
		private float runClock;
		private int airTicks;
		private bool wasOnGround = true, titleShown;
		private Vector2 crownAt, crownVelocity;                          // the crown off his head (the intro's fall, the death)
		private float crownTurn;
		private readonly Vector2[] echoAt = new Vector2[Echoes];
		private readonly int[] echoFrame = new int[Echoes];

		private void LoadVisuals() {
			epithet = this.GetLocalization("Epithet");
			if (Main.dedServ) {
				return;
			}
			const string Folder = "Cogpunk/Content/Secrets/RatFever/Boss/";
			midSheet = DepthLayers.RequestOptional(Texture);
			farSheet = DepthLayers.RequestOptional(Texture + "_Far");
			nearSheet = DepthLayers.RequestOptional(Texture + "_Near");
			gunSheet = DepthLayers.RequestOptional(Texture + "_Gun");
			crownSheet = DepthLayers.RequestOptional(Texture + "_Crown");
			tinySheet = DepthLayers.RequestOptional(Texture + "_Court");
			wedgeSheet = DepthLayers.RequestOptional(Folder + "RatCheeseWedge");
			bubbleSheet = DepthLayers.RequestOptional("Cogpunk/Content/Secrets/RatThief/RatThief_Bubble");
		}

		private static void UnloadVisuals() {
			farSheet = midSheet = nearSheet = gunSheet = crownSheet = tinySheet = wedgeSheet = bubbleSheet = null;
			epithet = null;
		}

		/// <summary>True once, on the tick this side's phase timer passes <paramref name="tick"/>.</summary>
		private bool Once(int tick) {
			int before = prevPhase == CurrentPhase ? prevTimer : -1;
			return before < tick && (int)Timer >= tick;
		}

		/// <summary>True once, on the tick the current sub-step passes <paramref name="tick"/>.</summary>
		private bool OnceSub(int tick) {
			int before = prevPhase == CurrentPhase && prevStep == (int)Step ? prevSub : -1;
			return before < tick && (int)SubTimer >= tick;
		}

		// ---- sounds, dust, shakes, the camera ------------------------------------------------------------------------------------

		private void UpdateVisuals() {
			int t = (int)Timer;
			Player me = Main.LocalPlayer;
			bool near = me != null && me.active && Vector2.DistanceSquared(me.Center, NPC.Center) < CameraRange * CameraRange;
			Feet();
			switch (CurrentPhase) {
				case Phase.Intro:
					IntroEffects(t, near);
					break;
				case Phase.Burrow:
					BurrowEffects();
					break;
				case Phase.Gun:
					GunEffects();
					break;
				case Phase.Snack:
					SnackEffects();
					break;
				case Phase.Court:
					if (Once(9)) {
						SoundEngine.PlaySound(WhistleSound, NPC.Center);
						SoundEngine.PlaySound(Squeal, NPC.Center);
					}
					if (t < CourtCallTick && t % 3 == 0) {
						RatGround.Dirt(NPC.Bottom + new Vector2(7f * 16f * (t % 2 == 0 ? 1f : -1f), 0f), 2, 16f, 3f);
					}
					if (Once(CourtCallTick)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.2f, Volume = 0.5f }, NPC.Center);
					}
					break;
				case Phase.Storm:
					StormEffects();
					break;
				case Phase.Wheel:
					if (OnceSub(HeaveLens[0])) {
						SoundEngine.PlaySound(Growl with { Pitch = -0.2f }, NPC.Center);
					}
					if (OnceSub(HeaveTick)) {
						SoundEngine.PlaySound(Whoosh with { Pitch = -0.6f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(Squeal, NPC.Center);
					}
					break;
				case Phase.Rally:
					RallyEffects(t);
					break;
				case Phase.Leave:
					DigEffects(t);
					break;
				case Phase.Dying:
					DeathEffects(t, near);
					break;
			}
			if (Main.GameUpdateCount % EchoEvery == 0) {
				for (int k = Echoes - 1; k > 0; k--) {
					echoAt[k] = echoAt[k - 1];
					echoFrame[k] = echoFrame[k - 1];
				}
				echoAt[0] = NPC.velocity.LengthSquared() > 5.5f * 5.5f && !Hidden && !IsDying ? NPC.Bottom : Vector2.Zero;
				echoFrame[0] = BodyFrame();
			}
			wasOnGround = onGround;
			prevPhase = CurrentPhase;
			prevTimer = t;
			prevStep = (int)Step;
			prevSub = (int)SubTimer;
		}

		/// <summary>His steps, his skids, his jumps and landings, whatever he is doing.</summary>
		private void Feet() {
			if (onGround) {
				airTicks = 0;
			}
			else {
				airTicks++;
			}
			if (Hidden || IsDying) {
				return;
			}
			float vx = Math.Abs(NPC.velocity.X);
			if (CurrentPhase == Phase.Stalk && onGround) {
				float before = runClock;
				runClock = (runClock + vx) % R.RunCycle;
				if (vx > 2f && (int)(before / (R.RunCycle / 2)) != (int)(runClock / (R.RunCycle / 2))) {
					SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.1f, Volume = 0.3f, MaxInstances = 2 }, NPC.Bottom);
					RatGround.Dirt(NPC.Bottom, 2, 12f, 1.8f);
				}
				if (NPC.velocity.X * NPC.direction < -1f && Main.GameUpdateCount % 2 == 0) {
					RatGround.Dirt(NPC.Bottom + new Vector2(Math.Sign(NPC.velocity.X) * 14f, 0f), 2, 8f, 2.4f);
				}
			}
			if (wasOnGround && !onGround && NPC.velocity.Y < -4f && CurrentPhase is Phase.Stalk or Phase.Gun) {
				SoundEngine.PlaySound(vaulting ? Whoosh : Whoosh with { Volume = 0.4f }, NPC.Center);
				if (vaulting) {
					SoundEngine.PlaySound(Squeal with { Volume = 0.6f }, NPC.Center);
				}
				RatGround.Dirt(NPC.Bottom, 6, 18f, 2.6f);
			}
			else if (!wasOnGround && onGround && CurrentPhase != Phase.Intro) {
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = -0.3f, Volume = 0.6f, MaxInstances = 2 }, NPC.Bottom);
				RatGround.Dirt(NPC.Bottom, 8, 22f, 2.4f);
			}
		}

		/// <summary>The intro's crown: thrown off as he lands, up, and back down onto his head.</summary>
		private const int CrownOff = IntroLandTick + 4, CrownAir = IntroPreenTick - CrownOff;
		private const float CrownWeight = 0.42f;
		private const int CrownBox = 24;                                 // the loose crown's box, px

		/// <summary>Where the crown sits, from the ground between his feet.</summary>
		private Vector2 CrownSeat => RigPoint(R.CrownX, R.CrownY);

		private void IntroEffects(int t, bool near) {
			if (near) {
				CinematicCamera.Request(NPC.Bottom - new Vector2(0f, 52f), CinematicCamera.Envelope(t, IntroTicks, 20f, 26f));
			}
			if (t < IntroRumble) {
				if (t % 9 == 1) {
					SoundEngine.PlaySound(Rumble with { Pitch = -0.7f + t / (float)IntroRumble * 0.6f }, NPC.Bottom);
					Punch(NPC.Bottom, 1.5f + t * 0.06f, 10);
				}
				RatGround.Dirt(NPC.Bottom, 1 + t / 9, 10f + t * 0.5f, 3f + t * 0.09f);
			}
			if (Once(IntroRumble)) {
				Erupted(NPC.Bottom);
			}
			if (t > IntroRumble && t < IntroLandTick && (t - IntroRumble) % 24 == 10) {
				SoundEngine.PlaySound(Whoosh, NPC.Center);
			}
			if (Once(IntroLandTick)) {
				Thud(5f);
			}
			if (Once(CrownOff)) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.3f, Volume = 0.5f }, NPC.Top);
			}
			if (Once(IntroPreenTick)) {                                        // plonk
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.7f, Volume = 0.7f }, NPC.Top);
				SoundEngine.PlaySound(Squeal, NPC.Center);
				GoldDust(CrownSeat, 7);
			}
			if (Once(IntroPreenTick + 17)) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.6f, Volume = 0.4f }, NPC.Top);
				GoldDust(CrownSeat, 4);
			}
			if (Once(IntroSwearTick)) {
				SoundEngine.PlaySound(SoundID.Roar with { Pitch = 0.75f, Volume = 0.8f }, NPC.Center);
				SoundEngine.PlaySound(Squeal, NPC.Center);
				Punch(NPC.Center, 5f, 26);
				if (!titleShown && near) {
					titleShown = true;
					BossTitleSystem.Show(this.GetLocalization("TitleName"), epithet, TitleHold);
				}
			}
			if (t > IntroSwearTick && t % 12 == 0) {
				SoundEngine.PlaySound(Squeal with { Volume = 0.5f }, NPC.Center);
			}
		}

		private static void GoldDust(Vector2 at, int count) {
			for (int k = 0; k < count; k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(16f, 8f), 32, 14, DustID.GoldCoin, out Dust d)) {
					d.velocity *= 0.5f;
					d.noGravity = true;
				}
			}
		}

		private void BurrowEffects() {
			switch ((int)Step) {
				case 0:
					if (OnceSub(1)) {
						SoundEngine.PlaySound(Whoosh, NPC.Center);
						SoundEngine.PlaySound(Squeal with { Volume = 0.6f }, NPC.Center);
					}
					break;
				case 1:
					if (OnceSub(1)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.3f, Volume = 0.6f }, NPC.Bottom);
						Chips(NPC.Bottom, 1);
					}
					DigEffects((int)SubTimer);
					break;
				case 2:
					if ((int)SubTimer % 9 == 1) {
						SoundEngine.PlaySound(Rumble, NPC.Bottom);
					}
					RatGround.Dirt(NPC.Bottom, 3, 14f, 4.5f);
					break;
				case 3:
					if ((int)SubTimer % 7 == 1) {
						SoundEngine.PlaySound(Rumble with { Pitch = -0.5f + SubTimer / RumbleTicks * 0.8f }, landing);
						Punch(landing, 2f + SubTimer * 0.1f, 9);
					}
					RatGround.Dirt(landing, 2 + (int)(SubTimer / 7f), 14f + SubTimer * 0.6f, 3.5f + SubTimer * 0.14f);
					break;
				case 4:
					if (OnceSub(1)) {
						Erupted(landing);
					}
					if ((int)SubTimer % 24 == 14) {
						SoundEngine.PlaySound(Whoosh with { Volume = 0.6f }, NPC.Center);
					}
					break;
			}
		}

		private void DigEffects(int t) {
			if (t % 6 == 1) {
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = -0.1f, Volume = 0.9f, MaxInstances = 4 }, NPC.Bottom);
			}
			RatGround.Dirt(NPC.Bottom, 3, 22f, 5.5f);
		}

		private void GunEffects() {
			switch ((int)Step) {
				case 0:
					if (OnceSub(1)) {
						SoundEngine.PlaySound(SoundID.Unlock with { Pitch = 0f, Volume = 0.6f }, NPC.Center);
					}
					break;
				case 1:
				case 3:
					if (OnceSub(1)) {
						SoundEngine.PlaySound(SoundID.Unlock with { Pitch = 0.2f + Step * 0.1f, Volume = 0.9f }, NPC.Center);      // the hammers back
					}
					break;
				case 2:
				case 4:
					if (OnceSub(1)) {
						TheShitgun.Blast(volley.From, volley.Way, 1.15f);
						Punch(volley.From, 4.5f, 14);
					}
					break;
				default:
					if ((int)SubTimer is 2 or 14) {
						SoundEngine.PlaySound(Whoosh with { Pitch = 0.5f, Volume = 0.5f }, NPC.Center);
					}
					if (OnceSub(6)) {
						for (int k = 0; k < 2; k++) {
							TheShitgun.EjectShell(NPC, RigPoint(-17, -29 - k * 5), new Vector2(NPC.direction * (-2.2f - k * 0.7f), -4f - k * 0.6f));
						}
					}
					if (OnceSub(TwirlTicks - 10)) {
						SoundEngine.PlaySound(SoundID.Grab with { Pitch = -0.2f }, NPC.Center);
					}
					break;
			}
		}

		private void SnackEffects() {
			int step = (int)Step, sub = (int)SubTimer;
			if (step == 0) {
				if (OnceSub(2)) {
					SoundEngine.PlaySound(SoundID.Grab with { Pitch = 0.2f }, NPC.Center);
				}
				if (OnceSub(TossTick)) {
					SoundEngine.PlaySound(Whoosh with { Pitch = 0.4f }, NPC.Center);
					SoundEngine.PlaySound(Squeal, NPC.Center);
				}
			}
			else if (step == 1) {
				if (sub % 26 == 8) {
					SoundEngine.PlaySound(Squeal with { Volume = 0.35f }, NPC.Center);
				}
				if (sub % 5 == 0 && SafeSpawn.TryNewDust(RigPoint(R.MouthX, R.MouthY + 6) - new Vector2(5f), 10, 6, DustID.Water, out Dust drool, 0f, 0.4f, 40, default, 0.9f)) {
					drool.velocity *= 0.3f;
				}
			}
			else if (step == 2) {
				if (OnceSub(1)) {
					SoundEngine.PlaySound(SoundID.Item2 with { Pitch = 0.2f, Volume = 1.2f }, NPC.Center);        // munch
					RatCheeseWedge.Crumbs(RigPoint(R.MouthX, R.MouthY) - new Vector2(12f), 24, 14, 14, 3f);
				}
				if (OnceSub(12) || OnceSub(20)) {
					SoundEngine.PlaySound(SoundID.Item2 with { Pitch = 0.4f }, NPC.Center);
				}
				if (OnceSub(HealTick)) {
					SoundEngine.PlaySound(SoundID.Item4 with { Pitch = 0.3f, Volume = 0.7f }, NPC.Center);
					for (int k = 0; k < 18; k++) {
						if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.HealingPlus, out Dust d)) {
							d.velocity = new Vector2(Main.rand.NextFloat(-1f, 1f), -Main.rand.NextFloat(1f, 2.6f));
							d.noGravity = true;
						}
					}
				}
			}
			else if (OnceSub(1)) {
				SoundEngine.PlaySound(Squeal with { Pitch = 0.4f, Volume = 1.1f }, NPC.Center);
				SoundEngine.PlaySound(Growl, NPC.Center);
			}
			if (Snacking && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(NPC.position - new Vector2(8f), NPC.width + 16, NPC.height + 8, DustID.GoldCoin, out Dust shine)) {       // half of every hit lost on him
				shine.velocity = new Vector2(0f, -0.6f);
				shine.noGravity = true;
			}
		}

		private bool Channeling => CurrentPhase == Phase.Storm && (int)Step is >= StormFirst and < StormFallStep && (int)Step % 2 == 0;

		private void StormEffects() {
			int step = (int)Step;
			if (step == 1 && OnceSub(1)) {
				SoundEngine.PlaySound(Whoosh with { Pitch = -0.1f, Volume = 1f }, NPC.Center);
				SoundEngine.PlaySound(Squeal, NPC.Center);
				RatGround.Dirt(NPC.Bottom, 10, 20f, 3f);
			}
			if (Channeling) {
				if (OnceSub(1)) {
					SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.2f + (step - StormFirst) * 0.15f, Volume = 0.9f }, NPC.Center);
				}
				Lighting.AddLight(CrownSeat, 0.9f, 0.7f, 0.25f);
				if (Main.rand.NextBool(2)) {
					GoldDust(CrownSeat, 1);
				}
			}
			else if (step is >= StormFirst and < StormFallStep && OnceSub(1)) {
				SoundEngine.PlaySound(SoundID.Item39 with { Pitch = 0.1f, Volume = 1f }, NPC.Center);
				SoundEngine.PlaySound(Growl with { Pitch = 0.4f }, NPC.Center);
				Punch(NPC.Center, 3.5f, 12);
				RatCheeseWedge.Crumbs(NPC.Center - new Vector2(30f), 60, 60, 10, 4f);
			}
		}

		private void RallyEffects(int t) {
			if (t < SwearTicks && t % 14 == 2) {
				SoundEngine.PlaySound(Squeal with { Pitch = 0.7f + t % 3 * 0.1f }, NPC.Center);
				Punch(NPC.Center, 2f, 8);
			}
			if (Once(SwearTicks + 7)) {
				SoundEngine.PlaySound(WhistleSound with { Volume = 1.6f }, NPC.Center);
				SoundEngine.PlaySound(WhistleSound with { Pitch = 1f }, NPC.Center);
			}
			if (Once(ChariotTick)) {
				SoundEngine.PlaySound(SoundID.DD2_GoblinScream with { Pitch = 0.3f, Volume = 1.2f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.3f, Volume = 1f }, NPC.Center);
				Punch(NPC.Center, 5f, 26);
			}
		}

		private void DeathEffects(int t, bool near) {
			if (near) {
				Vector2 focus = t < DeathGoneTick || crownAt == Vector2.Zero ? NPC.Center + new Vector2(0f, 10f) : crownAt;
				CinematicCamera.Request(focus, CinematicCamera.Envelope(t, DeathTicks, 16f, 24f));
			}
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.Roar with { Pitch = 0.9f, Volume = 0.9f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0f, Volume = 0.9f }, NPC.Center);
				Punch(NPC.Center, 7f, 20);
				crownAt = CrownSeat;
				crownVelocity = new Vector2(NPC.direction * 1.2f, -9.4f);
				crownTurn = 0f;
				GoldDust(CrownSeat, 12);
			}
			LooseCrown();
			if (t > 1 && t < DeathFlight && t % 13 == 0) {
				SoundEngine.PlaySound(Whoosh with { Volume = 0.5f }, NPC.Center);
			}
			if (Once(DeathDownTick)) {
				Thud(8f);
				SoundEngine.PlaySound(SoundID.Item16 with { Pitch = 0.1f, Volume = 0.9f }, NPC.Bottom);
			}
			if (t > DeathDownTick && t < DeathGoneTick && t % 11 == 0) {
				SoundEngine.PlaySound(Squeal with { Volume = 0.4f }, NPC.Bottom);
			}
			if (t >= DeathCarryTick + 10 && t < DeathGoneTick) {
				RatGround.Dirt(NPC.Bottom, 4, 30f, 5f);
				if (t % 8 == 0) {
					SoundEngine.PlaySound(SoundID.Dig with { Pitch = -0.2f, Volume = 0.8f, MaxInstances = 4 }, NPC.Bottom);
				}
			}
			if (Once(DeathGoneTick)) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.2f, Volume = 0.6f }, NPC.Bottom);
				Punch(NPC.Bottom, 4f, 14);
				RatGround.Dirt(NPC.Bottom, 20, 30f, 7f);
			}
			if (Once(DeathGoneTick + LastPick)) {                                  // the last of them has the crown
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.8f, Volume = 0.6f }, crownAt);
				SoundEngine.PlaySound(Squeal, crownAt);
				GoldDust(crownAt, 5);
			}
			if (t >= DeathGoneTick + LastDig) {
				RatGround.Dirt(crownAt + new Vector2(0f, R.CrownCell * 0.32f), 2, 12f, 4f);
			}
		}

		/// <summary>One tick of the crown's own flight: it bounces, rolls and comes to rest the right way up.</summary>
		private void LooseCrown() {
			if (crownAt == Vector2.Zero) {
				return;
			}
			crownVelocity.Y = Math.Min(crownVelocity.Y + 0.32f, 12f);
			Vector2 corner = crownAt - new Vector2(CrownBox * 0.5f);
			Vector2 moved = Collision.TileCollision(corner, crownVelocity, CrownBox, CrownBox);
			if (moved.Y != crownVelocity.Y && crownVelocity.Y > 0f) {
				if (crownVelocity.Y > 2.2f) {
					SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.5f, Volume = 0.35f }, crownAt);
				}
				crownVelocity.Y = crownVelocity.Y > 1.4f ? -crownVelocity.Y * 0.42f : 0f;
				crownVelocity.X *= 0.72f;
			}
			if (moved.X != crownVelocity.X) {
				crownVelocity.X *= -0.5f;
			}
			crownAt += moved;
			float speed = Math.Abs(crownVelocity.X) + Math.Abs(crownVelocity.Y);
			if (speed > 0.8f) {
				crownTurn += (crownVelocity.X >= 0f ? 1f : -1f) * (0.12f + speed * 0.022f);
			}
			else {
				float upright = MathF.Round(crownTurn / MathHelper.TwoPi) * MathHelper.TwoPi;
				crownTurn = MathHelper.Lerp(crownTurn, upright, 0.25f);
			}
		}

		/// <summary>He breaks out of the ground: earth everywhere.</summary>
		private static void Erupted(Vector2 at) {
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0f, Volume = 1f }, at);
			SoundEngine.PlaySound(Growl, at);
			Punch(at, 8f, 22);
			RatGround.Dirt(at, 28, 34f, 9f);
			Chips(at, 2);
		}

		private void Thud(float strength) {
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.3f, Volume = 0.45f + strength * 0.04f }, NPC.Bottom);
			Punch(NPC.Bottom, strength, 20);
			RatGround.Dirt(NPC.Bottom, 10 + (int)strength, 34f, 3.5f);
			Chips(NPC.Bottom, 1);
		}

		/// <summary>Chips of the floor, each tile's own dust, over three tiles each way.</summary>
		private static void Chips(Vector2 at, int perTile) {
			int x0 = (int)(at.X / 16f), y = (int)((at.Y + 4f) / 16f);
			for (int dx = -3; dx <= 3; dx++) {
				for (int k = 0; k < perTile && CogpunkClientConfig.RollEffect(); k++) {
					SafeSpawn.TryTileDust(x0 + dx, y);
				}
			}
		}

		private static void Punch(Vector2 at, float strength, int frames) {
			if (CogpunkClientConfig.Instance?.ScreenShake == false) {
				return;
			}
			Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Main.rand.NextVector2Unit(), strength, 10f, frames, 1200f, "Cogpunk:RatKing"));
		}

		// ---- the frame --------------------------------------------------------------------------------------------------------------

		private static int Seq(int[] lens, int t) {
			for (int f = 0; f < lens.Length; f++) {
				if (t < lens[f]) {
					return f;
				}
				t -= lens[f];
			}
			return lens.Length - 1;
		}

		private static readonly int[] LandLens = { 3, 3, 4 };
		private static readonly int[] PreenLens = { 7, 10, IntroPreen - 17 };
		private static readonly int[] GulpLens = { 8, 14, 12, GulpTicks - 34 };
		private static readonly int[] ShockLens = { 10, 14, ShockTicks - 24 };
		private static readonly int[] CourtLens = { 9, 23, CourtTicks - 32 };
		private static readonly int[] RallyLens = { 6, 20, RallyTicks - SwearTicks - 26 };

		/// <summary>Up, twice over, and down: the somersault by the ticks he has been in the air.</summary>
		private int FlipFrame(int air, bool back = false) {
			if (air < 5) {
				return R.Rise + (air < 3 ? 0 : 1);
			}
			int k = (air - 5) / 2;
			if (k >= R.FlipFrames * 2 || k >= R.FlipFrames && NPC.velocity.Y > 8f && k % R.FlipFrames < 2) {
				return R.Fall + air / 4 % R.FallFrames;
			}
			k %= R.FlipFrames;
			return R.Flip + (back ? (R.FlipFrames - k) % R.FlipFrames : k);
		}

		private int AimFrame() {
			float down = MathHelper.ToDegrees(MathF.Atan2(volley.Way.Y, volley.Way.X * NPC.direction));
			return (down < -28f ? R.AimUp : down > 22f ? R.AimDown : R.Aim) + (int)SubTimer / 7 % R.AimFrames;
		}

		/// <summary>The body's frame for the phase and its timers (the run's legs and the time in the air use this side's own clocks).</summary>
		private int BodyFrame() {
			int t = (int)Timer, sub = (int)SubTimer, step = (int)Step;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroLandTick && !(onGround && t > IntroRumble + 12)) {
						int up = t - IntroRumble;
						return up < 5 ? R.Burst + (up < 3 ? 0 : 1) : FlipFrame(up);
					}
					if (t < CrownOff) {
						return R.Land;
					}
					return t < IntroPreenTick ? R.Preen : t < IntroSwearTick ? R.Preen + 1 + Seq(PreenLens, t - IntroPreenTick) : R.Swear + (t - IntroSwearTick) / 6 % R.SwearFrames;
				case Phase.Burrow:
					switch (step) {
						case 0:
							return R.Dive + (sub < 4 ? 0 : sub < 8 ? 1 : sub < 12 ? 2 : 3);
						case 1:
							return R.Dive + 3 + sub / 3 % 2;
						case 4:
							return sub < 5 ? R.Burst + (sub < 3 ? 0 : 1) : FlipFrame(sub);
						case 5:
							return R.Land + Seq(LandLens, sub);
					}
					return R.Dive + 3;
				case Phase.Gun:
					switch (step) {
						case 0:
							return onGround ? R.Draw + (sub < 7 ? 0 : 1) : airTicks < 27 ? FlipFrame(airTicks, back: true) : R.Draw + 1;
						case 1:
						case 3:
							return AimFrame();
						case 2:
						case 4:
							return R.Fire + (sub < 4 ? 0 : sub < 8 ? 1 : 2);
					}
					return sub < TwirlTicks - 10 ? R.Twirl + sub / 3 % R.TwirlFrames : R.Stow;
				case Phase.Snack:
					return step switch {
						0 => R.Toss + Seq(TossLens, sub),
						1 => R.Gape + sub / 7 % R.GapeFrames,
						2 => R.Gulp + Seq(GulpLens, sub),
						_ => R.Shock + Seq(ShockLens, sub),
					};
				case Phase.Court:
					return R.Whistle + Seq(CourtLens, t);
				case Phase.Storm:
					if (step == 0) {
						return R.Crouch + (sub < 5 ? 0 : 1);
					}
					if (step == 1 && sub < 12) {
						return R.Rise + (sub < 7 ? 0 : 1);
					}
					if (step == StormFallStep) {
						return R.Fall + sub / 4 % R.FallFrames;
					}
					if (step > StormFallStep) {
						return R.Land + Seq(LandLens, sub);
					}
					return step == 1 || step % 2 == 0 ? R.Hover + (int)(Main.GameUpdateCount / 5 % R.HoverFrames) : R.Cast + (sub < 4 ? 0 : 1);
				case Phase.Wheel:
					return R.Heave + Seq(HeaveLens, sub);
				case Phase.Rally:
					return t < SwearTicks ? R.Swear + t / 6 % R.SwearFrames : R.Whistle + Seq(RallyLens, t - SwearTicks);
				case Phase.Leave:
					return R.Dive + (t < 5 ? 0 : t < 9 ? 1 : t < 13 ? 2 : 3 + t / 3 % 2);
				case Phase.Dying:
					if (t < 4) {
						return R.Hurt + t / 2 % R.HurtFrames;
					}
					if (t < DeathDownTick) {
						return R.Tumble + (t - 4) * 15 / (DeathFlight - 4) % R.TumbleFrames;         // once over and a quarter: onto his back
					}
					if (t < DeathCarryTick) {
						int d = t - DeathDownTick;
						return R.Down + (d < 6 ? 0 : d % 15 < 4 ? 2 : 1);                              // a leg still kicks
					}
					return R.Carried + t / 6 % R.CarriedFrames;
			}
			if (!onGround) {
				return vaulting ? FlipFrame(airTicks) : NPC.velocity.Y < 0f ? R.Rise + (airTicks < 5 ? 0 : 1) : R.Fall + airTicks / 4 % R.FallFrames;
			}
			float vx = Math.Abs(NPC.velocity.X);
			if (NPC.velocity.X * NPC.direction < -1f) {
				return R.Skid + (vx > 3.6f ? 0 : 1);
			}
			return vx > 1f ? R.Run + (int)(runClock * R.RunFrames / R.RunCycle) % R.RunFrames : R.Idle + (int)(Main.GameUpdateCount / 8 % R.IdleFrames);
		}

		/// <summary>Off the ground: drawn whole, not cut at the ground line.</summary>
		private static bool Airborne(int frame) {
			return frame is >= R.Rise and < R.Land or >= R.Hover and < R.Heave or >= R.Dive and < R.Preen or >= R.Tumble and < R.Down;
		}

		/// <summary>Px of him under the ground line this tick.</summary>
		private int BuriedPixels() {
			float under = 0f;
			int t = (int)Timer, sub = (int)SubTimer;
			switch (CurrentPhase) {
				case Phase.Burrow when (int)Step == 1:
					under = sub / (float)SinkTicks;
					break;
				case Phase.Leave:
					under = (t - 12f) / (LeaveTicks - 12f);
					break;
				case Phase.Dying when t >= DeathCarryTick:
					under = (t - DeathCarryTick - 12f) / (DeathCarry - 12f) * 0.62f;
					break;
			}
			return (int)(MathHelper.Clamp(under, 0f, 1f) * (R.OriginY - 6)) & ~1;
		}

		// ---- drawing ----------------------------------------------------------------------------------------------------------------

		private static Vector2 Snap(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		private static void Cell(SpriteBatch sb, Asset<Texture2D> sheet, int frame, Vector2 anchor, int buried, bool whole, Color color, bool flip, float scale, int sink) {
			if (sheet?.IsLoaded == true) {
				DepthLayers.DrawCell(sb, sheet.Value, frame, R.Columns, R.CellWidth, R.CellHeight, 2, R.OriginX, R.OriginY, anchor, buried, color, flip, scale, sink, whole);
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			if (!dummy && (Hidden || CurrentPhase == Phase.Dying && Timer >= DeathGoneTick)) {
				if (CurrentPhase == Phase.Dying) {
					DrawLastRat(spriteBatch, screenPos, drawColor);
				}
				return false;
			}
			int frame = dummy ? R.Idle : Math.Clamp(BodyFrame(), 0, R.Frames - 1);
			int buried = dummy ? 0 : BuriedPixels();
			bool whole = Airborne(frame) && buried == 0;
			int sink = GroundContact.Sink(Type, frame);
			float scale = dummy ? NPC.scale : 1f;
			Vector2 anchor = NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY + sink);
			if (Channeling || !dummy && CurrentPhase == Phase.Storm && (int)Step is > StormFirst and < StormFallStep) {
				anchor.Y += MathF.Sin(Main.GameUpdateCount * 0.09f) * 4f;                                // afloat
			}
			anchor = dummy ? new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y)) : Snap(anchor);
			bool flip = NPC.spriteDirection == 1;
			Color lit = NPC.GetAlpha(drawColor);
			Vector2 farShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Far, ParallaxShift).X, 0f);
			Vector2 nearShift = dummy ? Vector2.Zero : new Vector2(DepthLayers.Shift(anchor, DepthLayers.Near, ParallaxShift).X, 0f);
			if (!dummy) {
				DrawEchoes(spriteBatch, screenPos, flip);
				if (CurrentPhase == Phase.Dying && Timer >= DeathDownTick) {
					DrawCarriers(spriteBatch, screenPos, drawColor, front: false);
				}
			}
			Cell(spriteBatch, farSheet, frame, anchor + farShift, buried, whole, DepthLayers.Tint(lit, DepthLayers.Far), flip, scale, sink);
			Cell(spriteBatch, midSheet, frame, anchor, buried, whole, lit, flip, scale, sink);
			Cell(spriteBatch, nearSheet, frame, anchor + nearShift, buried, whole, lit, flip, scale, sink);
			if (dummy) {
				return false;
			}
			switch (CurrentPhase) {
				case Phase.Gun when (int)Step is >= 1 and <= 4:
					if (gunSheet?.IsLoaded == true) {
						float down = MathHelper.ToDegrees(MathF.Atan2(volley.Way.Y, volley.Way.X * NPC.direction));
						Vector2 ride = new(R.RideX[frame] * (flip ? -1 : 1), R.RideY[frame]);
						DepthLayers.DrawCell(spriteBatch, gunSheet.Value, CellOf(down), R.GunColumns, R.GunCellWidth, R.GunCellHeight, 2, R.GunOriginX, R.GunOriginY,
							anchor + nearShift + ride, 0, lit, flip, whole: true);
					}
					DrawLanes(spriteBatch, screenPos);
					break;
				case Phase.Storm when Channeling:
					DrawRing(spriteBatch, screenPos, lit);
					break;
				case Phase.Intro when Timer >= CrownOff && Timer < IntroPreenTick:
					DrawFallingCrown(spriteBatch, screenPos, lit);
					break;
				case Phase.Intro when Timer >= IntroSwearTick:
				case Phase.Rally when Timer < SwearTicks:
					DrawBubble(spriteBatch, screenPos, flip);
					break;
				case Phase.Dying:
					if (crownAt != Vector2.Zero && Timer > 1f) {
						DrawCrown(spriteBatch, crownAt - screenPos, crownTurn, lit);
					}
					if (Timer >= DeathDownTick) {
						DrawCarriers(spriteBatch, screenPos, drawColor, front: true);
					}
					break;
			}
			return false;
		}

		/// <summary>Fading copies of himself behind him, at a run or in a flip.</summary>
		private void DrawEchoes(SpriteBatch sb, Vector2 screenPos, bool flip) {
			for (int k = Echoes - 1; k >= 0; k--) {
				if (echoAt[k] == Vector2.Zero || Vector2.DistanceSquared(echoAt[k], NPC.Bottom) < 64f) {
					continue;
				}
				int frame = Math.Clamp(echoFrame[k], 0, R.Frames - 1), sink = GroundContact.Sink(Type, frame);
				Color ghost = new Color(136, 104, 190, 90) * (0.42f - k * 0.09f);
				Cell(sb, midSheet, frame, Snap(echoAt[k] - screenPos + new Vector2(0f, sink)), 0, Airborne(frame), ghost, flip, 1f, sink);
			}
		}

		/// <summary>The five lanes of the shot he is about to fire, dotted from the muzzle: yellow, then ember in its last quarter; the dots run
		/// the way the shots will.</summary>
		private void DrawLanes(SpriteBatch sb, Vector2 screenPos) {
			if ((int)Step is not (1 or 3)) {
				return;
			}
			float k = MathHelper.Clamp(SubTimer / AimTicks, 0f, 1f);
			Color c = (k > 0.72f ? new Color(255, 120, 48, 0) : new Color(255, 214, 90, 0)) * (0.55f + 0.45f * Math.Min(1f, k * 3f));
			Texture2D px = TextureAssets.MagicPixel.Value;
			float run = SubTimer * 5f % LaneDot, shown = LaneLength * Math.Min(1f, k * 5f);
			for (int lane = 0; lane < LaneVolley.Shots; lane++) {
				for (float along = 10f + run; along < shown; along += LaneDot) {
					Vector2 p = Snap(volley.At(lane, along) - screenPos);
					sb.Draw(px, new Rectangle((int)p.X - 2, (int)p.Y - 2, 4, 4), c * (1f - along / LaneLength * 0.55f));
				}
			}
		}

		/// <summary>The slices gathering round him, points out, and the dotted line each will fly along; none where the gaps are.</summary>
		private void DrawRing(SpriteBatch sb, Vector2 screenPos, Color lit) {
			float k = MathHelper.Clamp(SubTimer / ChannelTicks, 0f, 1f), grown = MathHelper.Clamp(SubTimer / 12f, 0f, 1f);
			Color c = (k > 0.76f ? new Color(255, 120, 48, 0) : new Color(255, 214, 90, 0)) * (0.45f + 0.4f * k);
			Color cheese = Color.Lerp(lit, Color.White, 0.6f) * grown;
			Texture2D px = TextureAssets.MagicPixel.Value;
			float run = SubTimer * 3f % RayDot, shown = RayFrom + RayLength * Math.Min(1f, k * 4f);
			float radius = RingRadius * (0.5f + 0.5f * grown) - (k > 0.8f ? (k - 0.8f) * 40f : 0f);          // drawn back before they fly
			for (int slice = 0; slice < StormRing.Slices; slice++) {
				if (ring.Open(slice)) {
					continue;
				}
				Vector2 way = StormRing.AngleOf(slice).ToRotationVector2();
				for (float along = RayFrom + run; along < shown; along += RayDot) {
					Vector2 p = Snap(NPC.Center + way * along - screenPos);
					sb.Draw(px, new Rectangle((int)p.X - 1, (int)p.Y - 1, 4, 4), c * (1f - (along - RayFrom) / RayLength * 0.75f));
				}
				if (wedgeSheet?.IsLoaded == true) {
					HeadingSprite.Draw(wedgeSheet.Value, NPC.Center + way * radius - screenPos, HeadingSprite.RowOf(way, R.WedgeHeadings), R.WedgeCell, 2, cheese);
				}
			}
		}

		private static void DrawCrown(SpriteBatch sb, Vector2 at, float turn, Color light) {
			if (crownSheet?.IsLoaded != true) {
				return;
			}
			int row = ((int)MathF.Round(turn / MathHelper.TwoPi * R.CrownTurns) % R.CrownTurns + R.CrownTurns) % R.CrownTurns;
			Vector2 p = Snap(at - new Vector2(R.CrownCell * 0.5f));
			sb.Draw(crownSheet.Value, p, new Rectangle(0, row * (R.CrownCell + 2), R.CrownCell, R.CrownCell), Color.Lerp(light, Color.White, 0.35f), 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}

		/// <summary>Up off his head as he lands, once over, and back down onto it.</summary>
		private void DrawFallingCrown(SpriteBatch sb, Vector2 screenPos, Color light) {
			float t = Timer - CrownOff, up = CrownWeight * CrownAir * 0.5f;
			Vector2 at = CrownSeat + new Vector2(0f, -up * t + 0.5f * CrownWeight * t * t);
			DrawCrown(sb, at - screenPos, NPC.direction * MathHelper.TwoPi * MathHelper.Clamp(t / CrownAir, 0f, 1f), light);
		}

		/// <summary>The thief's bubble of grawlix, over the king's head.</summary>
		private void DrawBubble(SpriteBatch sb, Vector2 screenPos, bool flip) {
			const int W = RatThief.RatThief.BubbleW, H = RatThief.RatThief.BubbleH;
			if (bubbleSheet?.IsLoaded != true) {
				return;
			}
			Rectangle source = new(0, (int)Timer / 8 % RatThief.RatThief.BubbleFrames * (H + 2), W, H);
			if (source.Bottom > bubbleSheet.Value.Height) {
				return;
			}
			Vector2 at = Snap(NPC.Bottom - screenPos + new Vector2(flip ? 12f : -12f - W, -98f - H));
			Color light = Color.Lerp(Lighting.GetColor(NPC.Center.ToTileCoordinates()), Color.White, 0.6f);
			sb.Draw(bubbleSheet.Value, at, source, light, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.None : SpriteEffects.FlipHorizontally, 0f);
		}

		private static void Tiny(SpriteBatch sb, Vector2 feet, int coat, int step, int under, bool left, Color light) {
			int visible = R.TinyHeight - under;
			if (tinySheet?.IsLoaded != true || visible <= 0) {
				return;
			}
			int frame = (step % R.TinyFrames + R.TinyFrames) % R.TinyFrames;
			Rectangle source = new(coat * (R.TinyWidth + 2), frame * (R.TinyHeight + 2), R.TinyWidth, visible);
			sb.Draw(tinySheet.Value, Snap(feet + new Vector2(-R.TinyWidth * 0.5f, 2f - visible)), source, light, 0f, Vector2.Zero, 1f,
				left ? SpriteEffects.None : SpriteEffects.FlipHorizontally, 0f);
		}

		/// <summary>His little rats at the end (drawn, not things in the world: a fixed count, each from its own number): they run in from both
		/// sides while he lies there, get under him, and go down with him.</summary>
		private void DrawCarriers(SpriteBatch sb, Vector2 screenPos, Color drawColor, bool front) {
			float t = Timer - DeathDownTick;
			for (int k = 0; k < CarryingRats; k++) {
				if (k % 2 == 0 != front) {
					continue;
				}
				int side = k % 4 < 2 ? 1 : -1;
				float place = -34f + k * 68f / (CarryingRats - 1f), start = side * (340f + k * 53 % 170);
				float run = MathHelper.Clamp((t - k * 2f) / (DeathDown - 10f - k), 0f, 1f);
				float x = MathHelper.Lerp(start, place, run);
				bool arrived = run >= 1f;
				int under = Timer < DeathCarryTick + 12 ? 0 : (int)(MathHelper.Clamp((Timer - DeathCarryTick - 22f) / (DeathCarry - 24f), 0f, 1f) * R.TinyHeight) & ~1;
				float hop = arrived ? (k + (int)(Timer / 5f)) % 3 * 2f : 0f;
				Tiny(sb, NPC.Bottom + new Vector2(x, -hop) - screenPos, k % R.TinyCoats, (int)(arrived ? Timer / 3f + k : x / 9f), under,
					arrived ? k % 2 == 0 : side > 0, NPC.GetAlpha(drawColor));                      // the art runs left
			}
		}

		// the last rat, from the moment the king is gone: it runs in, has the crown on its back, and is off under the ground with it
		private const int LastPick = 18, LastDig = 34;

		private void DrawLastRat(SpriteBatch sb, Vector2 screenPos, Color drawColor) {
			if (crownAt == Vector2.Zero) {
				return;
			}
			float t = Timer - DeathGoneTick;
			Color light = Color.Lerp(Lighting.GetColor(crownAt.ToTileCoordinates()), Color.White, 0.2f);
			Vector2 floor = crownAt + new Vector2(0f, CrownBox * 0.5f);
			int side = crownAt.X >= NPC.Center.X ? 1 : -1;
			float x = t < LastPick ? MathHelper.Lerp(side * 210f, 0f, t / LastPick) : -side * MathHelper.Clamp((t - LastPick - 5f) / (LastDig - LastPick - 5f), 0f, 1f) * 74f;
			int under = t < LastDig ? 0 : (int)(MathHelper.Clamp((t - LastDig) / (DeathCrown - LastDig - 2f), 0f, 1f) * (R.TinyHeight + 30)) & ~1;
			float lift = t < LastPick ? 0f : Math.Min(1f, (t - LastPick) / 5f) * 12f;
			Vector2 feet = floor + new Vector2(x, 0f) - screenPos;
			Tiny(sb, feet, 0, (int)(x / 9f), Math.Min(under, R.TinyHeight), side > 0, light);
			if (crownSheet?.IsLoaded != true) {
				return;
			}
			float ride = t < LastPick ? 0f : x;
			Vector2 at = Snap(crownAt + new Vector2(ride, -lift + under) - screenPos - new Vector2(R.CrownCell * 0.5f));
			int ground = (int)(Snap(floor - screenPos).Y - at.Y) + 2, visible = Math.Clamp(ground & ~1, 0, R.CrownCell);
			if (visible > 0) {
				sb.Draw(crownSheet.Value, at, new Rectangle(0, 0, R.CrownCell, visible), Color.Lerp(light, Color.White, 0.35f), 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			}
		}
	}
}
