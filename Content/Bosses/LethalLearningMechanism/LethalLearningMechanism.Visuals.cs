using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.UI;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's looks and sounds (clients): what his eye says at every moment (<see cref="FaceNow"/>: one plain function of the fight's state, so the test bed can ask it too), his
	/// tentacles' errands, the state of his skin, what warns of each attack and trick, his coming and his end.
	/// </summary>
	public partial class LethalLearningMechanism
	{
		public const float CinematicRange = 130f * 16f;
		private const string Sounds = "Cogpunk/Assets/Sounds/Bosses/";
		private static readonly SoundStyle Boot = new(Sounds + "MindBoot") { Volume = 0.8f }, Static = new(Sounds + "MindGlitch") { Volume = 0.75f, PitchVariance = 0.12f, MaxInstances = 3 },
			Laugh = new(Sounds + "MindLaugh") { Volume = 0.85f, PitchVariance = 0.06f, MaxInstances = 2 }, Charge = new(Sounds + "MindCharge") { Volume = 0.8f, MaxInstances = 2 },
			Shutdown = new(Sounds + "MindShutdown") { Volume = 0.95f }, Roar = new(Sounds + "MindRoar") { Volume = 1f, MaxInstances = 2 };
		private static readonly string[] Rags = { "Mind_Skin0", "Mind_Skin1", "Mind_Skin2", "Mind_Skin3", "Mind_Skin4", "Mind_Skin5" };
		private static readonly string[] Wreck = { "Mind_Plate0", "Mind_Plate1", "Mind_Plate2", "Mind_Plate3", "Mind_Plate4", "Mind_Plate5", "Mind_Barrel", "Mind_Barrel", "Mind_RimLeft", "Mind_RimRight" };
		private static readonly Color Red = new(232, 60, 80), Violet = new(228, 112, 230), Green = new(110, 230, 92), Volt = new(70, 180, 255);

		private static LocalizedText epithet;

		// clients
		private MindEye eye;
		private MindWires wires;
		private readonly MindWires.Way[] errand = new MindWires.Way[MindWires.Count];
		private readonly Vector2[] errandAt = new Vector2[MindWires.Count];
		private readonly float[] errandWay = new float[MindWires.Count];
		private readonly uint[] errandSince = new uint[MindWires.Count];
		private Vector2 lastCentre;
		private Phase shownPhase;
		private byte shownKind;
		private int shownTick = -1;
		private int clock, wince, gloat, deadBefore;
		private float jolt;
		private bool titled;
		private Trick shownTrick;
		private int shownTrickTick = -1;
		private readonly Vector2[] trail = new Vector2[8];                      // where his eye was, in the dark
		private int trailAt;

		private static void UnloadVisuals() => epithet = null;

		public override void Load() => epithet = this.GetLocalization("Epithet");

		/// <summary>Whose attack his face and his gestures show: his own (the duplicate of somebody alone makes his).</summary>
		internal virtual LethalLearningMechanism Model => this;

		/// <summary>What his eye does now.</summary>
		public struct Face
		{
			public Mood Mood;
			public int Tone, Sign;
			public Vector2 Look;
			public float Quick;
		}

		private Vector2 LookAtTarget() {
			Vector2 to = CurrentTarget is Player target ? (target.Center - NPC.Center) / 300f : new Vector2(0f, 0.3f);
			return to.LengthSquared() > 1f ? Vector2.Normalize(to) : to;
		}

		/// <summary>In the dark: he has fixed on somebody and is on his way.</summary>
		public bool ComesNow => CurrentPhase == Phase.Blackout && RamClock >= 0 && RamClock < Rams * RamTicks && RamClock % RamTicks >= RamLock && RamClock % RamTicks < RamAim + RamRush && !StaysAway;

		/// <summary>The duplicate, which looks at somebody in the dark but does not come this time.</summary>
		private bool StaysAway => IsCopy && dash == Vector2.Zero;

		/// <summary>From the synced state alone (and, on a client, whether he has just been hurt or has reason to laugh).</summary>
		public Face FaceNow() {
			int t = (int)Timer;
			Vector2 to = LookAtTarget();
			LethalLearningMechanism model = Model;
			if (model != this) {
				Face theirs = model.FaceNow();
				theirs.Look = to;
				return theirs;
			}
			Face f = new() { Mood = Second ? Mood.Angry : Mood.Rest, Tone = R.ColourRed, Sign = -1, Look = to, Quick = 1f };
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroWake) {
						(f.Mood, f.Tone, f.Look) = (Mood.Shut, R.ColourOff, Vector2.Zero);
					}
					else if (t < IntroLook) {                                       // something is loading
						(f.Mood, f.Tone, f.Sign, f.Look, f.Quick) = (Mood.Bored, R.ColourAmber, R.SignDots1 + (t - IntroWake) / 9 % 3, Vector2.Zero, 0.6f);
					}
					else if (t < IntroFound) {
						(f.Mood, f.Tone, f.Look) = (Mood.Curious, R.ColourAmber, new Vector2(t < (IntroLook + IntroFound) / 2 ? -1f : 1f, 0f));
					}
					else {
						f.Mood = t < IntroRoar ? Mood.Sly : t < IntroTicks - 22 ? Mood.Furious : Mood.Rest;
					}
					break;
				case Phase.Hover:
					if (gloat > 0) {
						f.Mood = Mood.Laugh;
					}
					else if (Last) {
						f.Mood = Mood.Furious;
					}
					break;
				case Phase.Sentence: {
					int s = t - SentenceLead, row = s < 0 ? 0 : s / SentenceEvery;
					bool typing = s >= 0 && row < SentenceRows && s % SentenceEvery < 44;
					f.Tone = R.ColourAmber;
					if (typing || s < 0) {
						(f.Mood, f.Look) = (Mood.Curious, new Vector2(to.X * 0.5f, -1f));
						f.Sign = typing ? R.SignDots1 + s / 7 % 3 : -1;
					}
					else {
						f.Mood = Mood.Sly;
					}
					break;
				}
				case Phase.Grab:
					if (kind == 0) {
						int s = GrabClock;
						(f.Mood, f.Tone) = (s < 0 ? Mood.Sly : s < GrabDelay - 8 ? Mood.Aim : Mood.Furious, R.ColourOrange);
					}
					else {
						(f.Mood, f.Tone) = t < ReelTicks ? (Mood.Sly, R.ColourOrange) : t < JoltAt ? (Mood.Wide, R.ColourCyan) : t < ThrowAt + 12 ? (Mood.Laugh, R.ColourCyan) : (Mood.Sly, R.ColourRed);
						f.Quick = 1.4f;
					}
					break;
				case Phase.Net:
					(f.Mood, f.Tone) = (t < NetLead ? Mood.Wide : Mood.Aim, R.ColourCyan);
					break;
				case Phase.Beam:
					f.Tone = t < 14 ? R.ColourRed : R.ColourWhite;
					if (kind == Snipe) {
						int u = SnipeClock < 0 ? 0 : SnipeClock % SnipeTicks;
						f.Mood = SnipeClock < 0 || SnipeClock >= Snipes * SnipeTicks ? Mood.Sly : u < SnipeOut ? Mood.Shut : u < SnipeLock ? Mood.Aim : Mood.Furious;
						f.Look = u >= SnipeLock && dash != Vector2.Zero ? dash : to;
						f.Quick = 1.9f;
						break;
					}
					f.Mood = t < BeamCharge - 10 ? Mood.Wide : t < BeamCharge + Projectiles.AttentionBeam.FollowLife ? Mood.Furious : Mood.Bored;
					f.Look = dash != Vector2.Zero && t < BeamCharge ? dash : to;
					break;
				case Phase.Invert:
					f.Tone = R.ColourBlue;
					(f.Mood, f.Sign) = t < InvertAt + 24 ? (Mood.Wide, R.SignFlip) : t < InvertAt + 74 ? (Mood.Laugh, -1) : (Mood.Sly, -1);
					break;
				case Phase.Blackout: {
					int r = RamClock, u = r % RamTicks;
					f.Tone = R.ColourWhite;
					if (r < 0) {
						f.Mood = Mood.Wide;
					}
					else if (r >= Rams * RamTicks) {
						(f.Mood, f.Tone) = (Mood.Laugh, R.ColourRed);
					}
					else {
						f.Mood = u < RamOpen - 3 || u >= RamAim + RamRush ? Mood.Shut : u < RamLock || StaysAway ? Mood.Rest : Mood.Furious;
						f.Tone = u < RamLock || StaysAway ? R.ColourWhite : R.ColourRed;
						f.Look = u >= RamLock && dash != Vector2.Zero ? dash : to;
						f.Quick = 2.1f;
					}
					break;
				}
				case Phase.Tear:
					f.Mood = t < TearCrack ? Mood.Wide : t < TearBurst ? t / 9 % 2 == 0 ? Mood.Pain : Mood.Wide : Mood.Furious;
					f.Tone = t < TearBurst ? R.ColourWhite : R.ColourRed;
					f.Look = t < TearBurst ? new Vector2(MathF.Sin(t * 0.7f), MathF.Cos(t * 0.5f)) * 0.6f : to;
					break;
				case Phase.Split:
					(f.Mood, f.Quick) = (t < SplitApart ? Mood.Wide : t < SplitTicks - 16 ? Mood.Sly : Mood.Furious, 1.5f);
					f.Look = t < SplitApart ? new Vector2(IsCopy ? 1f : -1f, 0f) * side : to;                          // they look at each other
					break;
				case Phase.Dying:
					if (IsCopy) {
						(f.Mood, f.Tone, f.Look) = (t < 12 ? Mood.Pain : Mood.Shut, t < 16 ? R.ColourRed : R.ColourOff, Vector2.Zero);
					}
					else if (t < DeathPanic) {                                          // every program he has, one after the other
						f.Tone = t / 9 % (R.Colours - 1);
						f.Mood = (t / 13 % 3) switch { 0 => Mood.Wide, 1 => Mood.Pain, _ => Mood.Sad };
						f.Look = new Vector2(MathF.Sin(t * 0.9f), MathF.Sin(t * 0.63f));
						f.Quick = 1.6f;
					}
					else if (t < DeathBlue) {
						(f.Mood, f.Tone, f.Sign, f.Look) = (Mood.Wide, R.ColourBlue, R.SignFrown, Vector2.Zero);
					}
					else {
						(f.Mood, f.Tone, f.Look, f.Quick) = (Mood.Shut, R.ColourOff, Vector2.Zero, 0.3f);
					}
					break;
				case Phase.Leaving:
					(f.Mood, f.Look) = (t < 34 ? Mood.Bored : Mood.Shut, new Vector2(0f, 0.4f));
					break;
			}
			if (Fighting && !(CurrentPhase == Phase.Blackout && f.Mood is Mood.Furious or Mood.Shut)) {      // an idle trick has its own colour and sign, whatever else he does; but not over the warning that he comes
				if (trick == Trick.Swap) {
					(f.Mood, f.Tone, f.Sign) = trickTimer < SwapTell ? (Mood.Wide, R.ColourViolet, R.SignSwap) : (Mood.Laugh, R.ColourViolet, -1);
				}
				else if (trick == Trick.Hand) {
					(f.Mood, f.Tone, f.Sign) = trickTimer < HandTell ? (Mood.Curious, R.ColourGreen, R.SignWhich) : (Mood.Laugh, R.ColourGreen, -1);
				}
			}
			if (wince > 0 && CurrentPhase is Phase.Hover or Phase.Sentence or Phase.Net) {
				f.Mood = Mood.Pain;
			}
			return f;
		}

		/// <summary>0 whole skin .. 4 none.</summary>
		private int Skin {
			get {
				if (CurrentPhase == Phase.Tear && Timer < TearBurst) {
					return Timer < TearMore ? 1 : Timer < TearMost ? 2 : 3;
				}
				return Second ? 4 : NPC.life < NPC.lifeMax * 0.76f ? 1 : 0;
			}
		}

		private bool Watched => Vector2.DistanceSquared(Main.LocalPlayer.Center, NPC.Center) < CinematicRange * CinematicRange;

		/// <summary>From a claw of his that is out or about to go (clients, every tick): tentacle <paramref name="wire"/>'s claw is there and points along <paramref name="heading"/>.</summary>
		public void Reach(int wire, MindWires.Way way, Vector2 at, float heading) {
			if (wire >= 0 && wire < MindWires.Count && MathSafety.IsFinite(at) && float.IsFinite(heading)) {
				(errand[wire], errandAt[wire], errandWay[wire], errandSince[wire]) = (way, at, heading, Main.GameUpdateCount);
			}
		}

		/// <summary>Where tentacle <paramref name="wire"/>'s claw points, for whoever draws it a second time.</summary>
		public float ClawAim(int wire) => wires != null && wire >= 0 && wire < MindWires.Count ? wires.Aim(wire) : 0f;

		/// <summary>Did this phase just pass <paramref name="tick"/>?</summary>
		private bool Now(int tick) => shownTick < tick && (int)Timer >= tick;

		private bool NowTrick(int tick) => shownTrickTick < tick && trickTimer >= tick;

		private void Shake(float strength, int ticks) {
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Watched) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(NPC.Center, Main.rand.NextVector2Unit(), strength, 8f, ticks, CinematicRange, "Cogpunk:Mind"));
			}
		}

		private void Sparks(Vector2 at, int count, float speed, int type = DustID.Electric) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at + Main.rand.NextVector2Circular(8f, 8f), 0, 0, type, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(speed, speed);
					d.noGravity = type == DustID.Electric;
					d.scale = Main.rand.NextFloat(0.6f, 1.2f);
				}
			}
		}

		private void Throw(string[] pieces, float speed) {
			foreach (string name in pieces) {
				if (Mod.TryFind(name, out ModGore gore)) {
					Vector2 way = Main.rand.NextVector2Unit();
					SafeSpawn.TryNewGore(NPC.GetSource_FromAI(), NPC.Center + way * new Vector2(80f, 70f) - new Vector2(16f), way * speed * Main.rand.NextFloat(0.6f, 1.2f) - new Vector2(0f, 2f), gore.Type, out _);
				}
			}
		}

		private void Struck(NPC.HitInfo hit) {
			if (hit.Damage > NPC.lifeMax / 130) {
				wince = 7;
				jolt = Math.Max(jolt, 5f);
			}
			if (CurrentPhase != Phase.Blackout) {
				Sparks(NPC.Center + Main.rand.NextVector2Circular(80f, 70f), 2, 3f, Second ? DustID.Electric : DustID.Blood);
			}
		}

		private void UpdateVisuals() {
			eye ??= new MindEye();
			wires ??= new MindWires();
			MindSparks.Tick();
			clock++;
			if (CurrentPhase != shownPhase || kind != shownKind) {
				shownPhase = CurrentPhase;
				shownKind = kind;
				shownTick = -1;
			}
			if (trick != shownTrick) {
				shownTrick = trick;
				shownTrickTick = -1;
			}
			Moments();
			TrickMoments();
			shownTick = (int)Timer;
			shownTrickTick = trickTimer;
			wince = Math.Max(0, wince - 1);
			gloat = Math.Max(0, gloat - 1);
			jolt = jolt < 1f ? 0f : jolt * 0.8f;
			if (clock % 10 == 0) {
				CountTheDead();
			}
			Face f = FaceNow();
			eye.Tick(f.Mood, f.Tone, f.Look, f.Sign, f.Quick);
			Leapt();
			lastCentre = NPC.Center;
			SendWires();
			wires.Tick(NPC.Center);
			trailAt = (trailAt + 1) % trail.Length;
			trail[trailAt] = NPC.Center;
			if (!Vanished && CurrentPhase != Phase.Blackout) {
				Vector3 light = eye.Tint.ToVector3() * (0.35f + 0.95f * eye.Openness) * Presence;
				Lighting.AddLight(NPC.Center, light);
				Lighting.AddLight(NPC.Center + new Vector2(-90f, -40f), light * 0.45f + new Vector3(0.12f));
				Lighting.AddLight(NPC.Center + new Vector2(90f, -40f), light * 0.45f + new Vector3(0.12f));
				Lighting.AddLight(NPC.Center + new Vector2(0f, 90f), light * 0.4f + new Vector3(0.10f));
			}
			HoldSparks();
			AskTheScreen();
			if (!IsCopy) {
				Cinematics();
			}
		}

		/// <summary>He was there a tick ago and is here now: his tentacles come with him, and bits of him run after.</summary>
		private void Leapt() {
			if (lastCentre == Vector2.Zero || Vector2.DistanceSquared(NPC.Center, lastCentre) < 110f * 110f) {
				return;
			}
			wires.Move(NPC.Center - lastCentre);
			if (CurrentPhase == Phase.Blackout) {                              // nobody is to know: it was shut, and it opens there, white
				eye.Snap(Mood.Shut, R.ColourWhite);
				return;
			}
			MindSparks.Send(lastCentre, NPC.Center, 90, 11, eye.Tint);
			SoundEngine.PlaySound(Static with { Pitch = 0.25f, Volume = 0.55f, MaxInstances = 4 }, NPC.Center);
			jolt = Math.Max(jolt, 14f);
		}

		/// <summary>He laughs when somebody falls.</summary>
		private void CountTheDead() {
			int dead = 0;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead && Vector2.DistanceSquared(player.Center, NPC.Center) < FightRange * FightRange) {
					dead++;
				}
			}
			if (dead > deadBefore && !IsDying) {
				gloat = 110;
				SoundEngine.PlaySound(Laugh, NPC.Center);
			}
			deadBefore = dead;
		}

		private void SendWires() {
			LethalLearningMechanism m = Model;
			int t = (int)m.Timer;
			wires.Missing = 0;
			bool raised = m.CurrentPhase == Phase.Grab || m.CurrentPhase == Phase.Intro && t >= IntroRoar - 10 || m.CurrentPhase == Phase.Tear && t >= TearBurst || m.CurrentPhase == Phase.Beam && t > 12
				|| m.CurrentPhase == Phase.Split && t < SplitFirst;
			bool limp = CurrentPhase == Phase.Dying && t >= (IsCopy ? 0 : DeathPanic) || CurrentPhase == Phase.Intro && t < IntroWake || CurrentPhase == Phase.Leaving;
			for (int i = 0; i < MindWires.Count; i++) {
				if (Lacks(i)) {
					wires.Missing |= 1 << i;
				}
				MindWires.Way way = MindWires.Way.Hang;
				Vector2 goal = Vector2.Zero;
				int one = HeldWith(i);
				if (one >= 0 && CurrentPhase == Phase.Grab && TryGetHold(held[one], out Vector2 at, out _, out _)) {
					(way, goal) = (MindWires.Way.Hold, at);
				}
				else if (SlowMotion.Lately(errandSince[i], 2) && errand[i] != MindWires.Way.Hang) {
					(way, goal) = (errand[i], errandAt[i]);
					wires.Headings[i] = errandWay[i];
				}
				else if (raised) {
					way = MindWires.Way.Cock;                                         // all of them up, round his head
					goal = CurrentTarget?.Center ?? NPC.Center + new Vector2(0f, 400f);
				}
				else if (limp) {
					way = MindWires.Way.Limp;
				}
				wires.Ways[i] = way;
				wires.Goals[i] = goal;
			}
		}

		/// <summary>The current at work on those he has.</summary>
		private void HoldSparks() {
			if (!Holding || Current <= 0f) {
				return;
			}
			for (int k = 0; k < MostHeld; k++) {
				if (held[k] >= Main.maxPlayers || !TryGetHold(held[k], out Vector2 at, out _, out int ticks)) {
					continue;
				}
				Lighting.AddLight(at, 0.35f * Current, 0.75f * Current, 1.3f * Current);
				if (ticks >= JoltAt) {
					MindSparks.Burst(at + Main.rand.NextVector2Circular(12f, 22f), 2, 5f, Volt);
				}
			}
		}

		/// <summary>One-off things, each as the timer passes it: sounds, debris, shakes, and what happens to the player here.</summary>
		private void Moments() {
			switch (CurrentPhase) {
				case Phase.Intro:
					if (Now(4) || Now(34)) {
						SoundEngine.PlaySound(Static, NPC.Center);
						MindScreen.Blow(0.35f);
					}
					if (Now(IntroWake)) {
						SoundEngine.PlaySound(Boot, NPC.Center);
					}
					if (Now(IntroRoar)) {
						SoundEngine.PlaySound(Roar, NPC.Center);
						MindScreen.Blow(0.9f);
						Shake(9f, 34);
						if (!titled && Watched) {
							titled = true;
							BossTitleSystem.Show(DisplayName, epithet, 100);
						}
					}
					break;
				case Phase.Grab:
					if (kind == 0) {
						if (Now(3)) {
							SoundEngine.PlaySound(SoundID.Item23 with { Pitch = -0.35f, Volume = 0.8f }, NPC.Center);
						}
						break;
					}
					if (Now(1)) {
						SoundEngine.PlaySound(SoundID.Item23 with { Pitch = -0.6f, Volume = 0.9f }, NPC.Center);
						SoundEngine.PlaySound(Laugh with { Volume = 0.5f }, NPC.Center);
					}
					if (Now(ReelTicks)) {
						SoundEngine.PlaySound(Charge with { Pitch = 0.3f }, NPC.Center);
					}
					for (int k = 0; k < Jolts; k++) {
						if (Now(JoltAt + k * JoltEvery) && HeldCount() > 0) {
							SoundEngine.PlaySound(SoundID.Item122 with { Pitch = 0.1f + 0.15f * k, Volume = 0.9f, MaxInstances = 3 }, NPC.Center);
							SoundEngine.PlaySound(SoundID.Thunder with { Pitch = 0.5f, Volume = 0.45f, Type = SoundType.Sound, MaxInstances = 2 }, NPC.Center);
							jolt = 10f;
							Shake(6f, 14);
							if (HasHold(Main.myPlayer)) {
								MindScreen.Blow(0.55f);
							}
						}
					}
					if (Now(ThrowAt)) {
						SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.6f, Volume = 1f }, NPC.Center);
					}
					break;
				case Phase.Beam:
					if (kind == Snipe) {
						for (int k = 0; k < Snipes; k++) {
							int from = 12 + k * SnipeTicks;
							if (Now(from + SnipeAim)) {
								SoundEngine.PlaySound(SoundID.Item15 with { Pitch = 0.55f, Volume = 0.8f, MaxInstances = 3 }, NPC.Center);
							}
							if (Now(from + SnipeFire)) {
								Shake(4f, 10);
								jolt = Math.Max(jolt, 7f);
							}
						}
						break;
					}
					if (Now(10)) {
						SoundEngine.PlaySound(Charge, NPC.Center);
					}
					if (Now(BeamCharge)) {
						Shake(7f, 24);
						jolt = 9f;
						MindScreen.Blow(0.25f);
						MindSparks.Burst(NPC.Center, 40, 8f, Red);
					}
					break;
				case Phase.Invert:
					if (Now(3)) {
						SoundEngine.PlaySound(Charge with { Pitch = -0.2f, Volume = 0.7f }, NPC.Center);
					}
					if (Now(InvertAt)) {
						SoundEngine.PlaySound(Static with { Pitch = -0.3f }, Main.LocalPlayer.Center);
						Shake(7f, 22);
						if (LocalFights) {
							Main.LocalPlayer.GetModPlayer<MindPlayer>().Arrive(cast, attack: true);
							MindScreen.HandShuffled(Main.LocalPlayer);
						}
						foreach (Player player in Main.ActivePlayers) {
							if (!player.dead) {
								MindSparks.Burst(player.Center, 22, 6f, new Color(96, 150, 255));
							}
						}
					}
					if (Now(InvertAt + 26)) {
						SoundEngine.PlaySound(Laugh, NPC.Center);
					}
					if (Now(InvertEnd)) {
						SoundEngine.PlaySound(Static with { Pitch = 0.1f, Volume = 0.6f }, Main.LocalPlayer.Center);
					}
					break;
				case Phase.Blackout:
					if (Now(4) && !IsCopy) {
						SoundEngine.PlaySound(Charge with { Pitch = -0.5f, Volume = 0.7f }, NPC.Center);
					}
					if (Now(BlackTell) && !IsCopy) {
						SoundEngine.PlaySound(Shutdown with { Volume = 0.7f, Pitch = 0.2f }, Main.LocalPlayer.Center);
					}
					for (int k = 0; k < Rams; k++) {
						int from = BlackTell + BlackShut + RamLag + k * RamTicks;
						if (Now(from + RamOpen - 3)) {
							SoundEngine.PlaySound(SoundID.Item35 with { Pitch = -0.5f, Volume = 0.7f }, NPC.Center);          // where from, for the ears
						}
						if (StaysAway) {
							continue;
						}
						if (Now(from + RamLock)) {
							SoundEngine.PlaySound(SoundID.Item15 with { Pitch = 0.7f, Volume = 1f }, NPC.Center);
						}
						if (Now(from + RamAim)) {
							SoundEngine.PlaySound(SoundID.ForceRoar with { Pitch = 0.2f, Volume = 0.9f }, NPC.Center);
							Shake(5f, 12);
						}
					}
					break;
				case Phase.Tear:
					if (Now(2) || Now(TearCrack) || Now(TearMore) || Now(TearMost)) {
						SoundEngine.PlaySound(SoundID.NPCHit1 with { Pitch = -0.4f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(Static with { Volume = 0.5f }, NPC.Center);
						Sparks(NPC.Center + Main.rand.NextVector2Circular(90f, 70f), 16, 5f, DustID.Blood);
						jolt = 8f;
						Shake(4f, 12);
					}
					if (Now(TearBurst)) {
						SoundEngine.PlaySound(SoundID.NPCDeath1 with { Pitch = -0.5f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.NPCDeath14 with { Volume = 0.8f }, NPC.Center);
						SoundEngine.PlaySound(Roar with { Pitch = -0.1f }, NPC.Center);
						Throw(Rags, 9f);
						Sparks(NPC.Center, 60, 11f, DustID.Blood);
						Sparks(NPC.Center, 30, 9f);
						MindScreen.Blow(1f);
						Shake(11f, 40);
						jolt = 16f;
					}
					break;
				case Phase.Split:
					if (Now(3)) {
						SoundEngine.PlaySound(Static with { Pitch = -0.4f, Volume = 0.9f }, NPC.Center);
						MindScreen.Blow(0.8f);
						jolt = 22f;
					}
					if (!IsCopy && Now(SplitTicks - 14)) {
						SoundEngine.PlaySound(Laugh, NPC.Center);
					}
					break;
				case Phase.Dying when IsCopy: {
					if (Now(1)) {
						SoundEngine.PlaySound(Shutdown with { Pitch = 0.35f, Volume = 0.8f }, NPC.Center);
						SoundEngine.PlaySound(Static, NPC.Center);
						MindSparks.Burst(NPC.Center, 120, 11f, Red, falls: false, size: 4f);
						jolt = 24f;
						Shake(7f, 24);
					}
					if ((int)Timer % 6 == 0 && shownTick != (int)Timer) {
						MindSparks.Burst(NPC.Center + Main.rand.NextVector2Circular(90f, 80f), 12, 5f, Red, new Vector2(0f, -2f), falls: false, size: 4f);
					}
					break;
				}
				case Phase.Dying: {
					int t = (int)Timer;
					if (Now(1)) {
						SoundEngine.PlaySound(Static, NPC.Center);
						SoundEngine.PlaySound(SoundID.NPCDeath14 with { Volume = 0.7f }, NPC.Center);
					}
					if (t < DeathPanic && t % 11 == 0 && shownTick != t) {
						Vector2 at = NPC.Center + Main.rand.NextVector2Circular(96f, 80f);
						Sparks(at, 12, 5f);
						SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.45f, Pitch = 0.2f, MaxInstances = 4 }, at);
						jolt = 12f;
						MindScreen.Blow(0.3f);
						Shake(4f, 10);
					}
					if (Now(DeathPanic)) {
						SoundEngine.PlaySound(SoundID.Item35 with { Pitch = -0.8f, Volume = 1f }, NPC.Center);
						MindScreen.Blow(0.8f);
					}
					if (Now(DeathBlue)) {
						SoundEngine.PlaySound(Shutdown, NPC.Center);
					}
					if (Now(DeathBlast)) {
						SoundEngine.PlaySound(SoundID.NPCDeath14 with { Pitch = -0.3f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.2f }, NPC.Center);
						Throw(Wreck, 11f);
						Sparks(NPC.Center, 90, 14f);
						Sparks(NPC.Center, 50, 10f, DustID.Smoke);
						ScreenFlash.Flash(26);
						Shake(15f, 50);
					}
					break;
				}
				case Phase.Leaving:
					if (Now(IsCopy ? 2 : 30)) {
						SoundEngine.PlaySound(Shutdown with { Volume = 0.6f, Pitch = 0.3f }, NPC.Center);
					}
					break;
			}
		}

		/// <summary>The same for his idle tricks, by their own clock.</summary>
		private void TrickMoments() {
			switch (trick) {
				case Trick.Blink or Trick.Trade:
					if (NowTrick(1)) {
						SoundEngine.PlaySound(Static with { Pitch = -0.1f, Volume = 0.45f }, NPC.Center);
					}
					break;
				case Trick.Swap:
					if (NowTrick(1)) {
						SoundEngine.PlaySound(Charge with { Pitch = 0.35f, Volume = 0.6f }, NPC.Center);
					}
					if (NowTrick(SwapTell)) {
						if (Partner(Main.myPlayer, out _)) {
							Main.LocalPlayer.GetModPlayer<MindPlayer>().Arrive(trickCast, attack: false);
							MindScreen.HandShuffled(Main.LocalPlayer);
							MindScreen.Blow(0.8f);
						}
						SoundEngine.PlaySound(Static, Main.LocalPlayer.Center);
						SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.4f }, Main.LocalPlayer.Center);
						for (int k = 0; k + 1 < pair.Length; k += 2) {
							if (PlaceOf(pair[k], out Vector2 a) && PlaceOf(pair[k + 1], out Vector2 b)) {
								MindSparks.Send(a, b, 26, 13, Violet, 26f);
								MindSparks.Send(b, a, 26, 13, Violet, 26f);
							}
						}
						jolt = Math.Max(jolt, 12f);
					}
					if (NowTrick(SwapTell + 8)) {
						SoundEngine.PlaySound(Laugh with { Volume = 0.6f }, NPC.Center);
					}
					break;
				case Trick.Hand:
					if (NowTrick(1)) {
						SoundEngine.PlaySound(Charge with { Pitch = 0.6f, Volume = 0.5f }, NPC.Center);
					}
					if (NowTrick(HandTell)) {
						SoundEngine.PlaySound(Static with { Pitch = 0.3f }, NPC.Center);
						if (LocalFights) {
							Main.LocalPlayer.GetModPlayer<MindPlayer>().Inject(trickCast);
						}
					}
					if (NowTrick(HandTell + 12)) {
						SoundEngine.PlaySound(Laugh, NPC.Center);
					}
					break;
			}
		}

		/// <summary>The player here is in his fight.</summary>
		private bool LocalFights => Main.LocalPlayer.active && !Main.LocalPlayer.dead && !Main.LocalPlayer.ghost
			&& Vector2.DistanceSquared(Main.LocalPlayer.Center, NPC.Center) < FightRange * FightRange;

		private void AskTheScreen() {
			if (!LocalFights) {
				return;
			}
			float calm = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f, broke = 0f, here = Math.Max(jolt / 16f, 0.9f * (1f - Presence));
			if (IsCopy) {
				if (CurrentPhase != Phase.Blackout) {                            // nothing of it is to be seen in the dark, either
					MindScreen.Break(NPC.Center, 210f, Math.Min(1f, here) * calm);
				}
				return;
			}
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					here = t < IntroWake ? 1f - t / (float)IntroWake : t is >= IntroRoar and < IntroRoar + 26 ? 0.8f : here;
					break;
				case Phase.Invert:
					broke = t > InvertAt - 14 && t < InvertAt ? 0.35f : 0f;
					break;
				case Phase.Blackout:
					broke = t > BlackTell - 12 && t < BlackTell + BlackShut ? 0.4f : 0f;
					here = 0f;                                                   // nothing of him is to be seen
					break;
				case Phase.Tear:
					here = Math.Max(here, t < TearBurst ? 0.35f : 0f);
					break;
				case Phase.Dying:
					here = t < DeathPanic ? 0.7f : t < DeathBlue ? 0.18f : t < DeathBlast ? 0.5f * (t - DeathBlue) / (DeathBlast - DeathBlue) : 0f;
					break;
				case Phase.Leaving:
					here = t / (float)LeaveTicks * 0.7f;
					break;
			}
			if (trick == Trick.Swap && trickTimer > SwapTell - 14 && trickTimer < SwapTell && Partner(Main.myPlayer, out _) || trick == Trick.Hand && trickTimer > HandTell - 14 && trickTimer < HandTell) {
				broke = Math.Max(broke, 0.24f);
			}
			MindScreen.Ask(Upside, Darkness, broke * calm, new Vector4(NPC.Center, 210f, Math.Min(1f, here) * calm));
		}

		private void Cinematics() {
			if (!Watched) {
				return;
			}
			if (CurrentPhase == Phase.Intro) {
				CinematicCamera.Request(NPC.Center + new Vector2(0f, 60f), CinematicCamera.Envelope(Timer, IntroTicks, 26f, 28f) * 0.9f);
			}
			else if (CurrentPhase == Phase.Dying) {
				CinematicCamera.Request(NPC.Center, CinematicCamera.Envelope(Timer, DeathTicks, 24f, 30f));
			}
		}

		// --- drawing ---

		/// <summary>How much of him is there, and how far his bands stand aside.</summary>
		private void SetBands() {
			int t = (int)Timer;
			float there = Presence;
			MindArt.Keep = there >= 1f ? 1f : MathF.Pow(there, 0.8f);
			MindArt.Jolt = there >= 1f ? jolt : Math.Max(jolt, 26f * (1f - there) + 8f);
			MindArt.Seed = clock / (there < 1f ? 2 : 3) + NPC.whoAmI * 77;
			switch (CurrentPhase) {
				case Phase.Intro when t < IntroWake:
					MindArt.Keep = MathF.Pow(t / (float)IntroWake, 1.6f);
					MindArt.Jolt = Math.Max(jolt, 26f * (1f - t / (float)IntroWake));
					break;
				case Phase.Leaving when !IsCopy:
					MindArt.Keep = 1f - MathHelper.Clamp((t - 30f) / (LeaveTicks - 34f), 0f, 1f);
					MindArt.Jolt = MindArt.Keep < 1f ? 20f : 0f;
					break;
				case Phase.Dying when !IsCopy && t >= DeathOut:
					MindArt.Jolt = 6f + (t - DeathOut) * 0.8f;
					break;
			}
		}

		/// <summary>How he looks this tick.</summary>
		public MindLook LookNow(Color light) {
			LethalLearningMechanism m = Model;
			int t = (int)m.Timer, skin = Skin;
			float pulse = 0.5f + 0.5f * MathF.Sin(clock * 0.09f), life = NPC.life / (float)Math.Max(1, NPC.lifeMax);
			MindLook look = new() {
				Light = Color.Lerp(light, Color.White, 0.42f), Tint = eye.Tint, Stage = skin, Clock = clock, Strength = 1f,
				Gauge = Math.Clamp((int)((1f - life) * 6.2f) + (Last && clock / 5 % 3 == 0 ? 1 : 0), 0, R.GaugeFrames - 1),
				Glow = skin >= 4 ? 0.62f + 0.38f * pulse : 0f,
				Spill = 0.75f * eye.Openness,
				Mouths = Second ? 0.45f + 0.25f * pulse : 0f,
				Open = Second ? 6f + 2f * pulse : 0f,
				LeftUp = MathF.Sin(clock * 0.05f) * 1.6f,
				RightUp = MathF.Sin(clock * 0.05f + 1.4f) * 1.6f,
			};
			if (eye.Pose.LowMiddle < 5f && FaceNow().Mood == Mood.Laugh) {                     // his halves shake with it
				look.LeftUp = clock / 4 % 2 == 0 ? -4f : 0f;
				look.RightUp = clock / 4 % 2 == 0 ? 0f : -4f;
			}
			switch (m.CurrentPhase) {
				case Phase.Intro when t is >= IntroRoar and < IntroRoar + 30:
				case Phase.Tear when t >= TearBurst:
					look.Open += clock % 4 < 2 ? 6f : 2f;
					look.Mouths = 1f;
					look.Glow *= 1.3f;
					break;
				case Phase.Tear:
					look.Open = t < TearMost ? 0f : clock % 4 < 2 ? 4f : 0f;
					look.LeftUp = clock % 4 < 2 ? 2f : -2f;
					look.RightUp = -look.LeftUp;
					break;
				case Phase.Beam:
					look.Mouths = m.kind == Snipe ? 0.8f : MathHelper.Clamp(t / (float)BeamCharge, 0f, 1f);
					look.Glow = Math.Max(look.Glow, look.Mouths) * 1.2f;
					look.Open += look.Mouths * 4f;
					break;
				case Phase.Grab when m.kind == 1 && t >= ReelTicks && t < ThrowAt: {                    // the current is made in him
					float k = m.Current;
					look.Mouths = Math.Max(look.Mouths, k);
					look.Glow = Math.Max(look.Glow, (skin >= 4 ? 0.7f : 0f) + 0.6f * k);
					look.Open += clock % 4 < 2 ? 5f * k : 2f * k;
					break;
				}
				case Phase.Dying when !IsCopy: {
					float power = t < DeathPanic ? MindArt.Hash(clock / 3, 3) > 0.4f ? 1.2f : 0.2f : t < DeathBlue ? 0.35f : Math.Max(0f, 0.35f * (1f - (t - DeathBlue) / 20f));
					look.Glow *= power;
					look.Mouths *= power;
					look.Open = t < DeathPanic ? clock % 4 < 2 ? 12f : 6f : 8f;
					if (t < DeathPanic) {
						look.LeftUp = clock % 4 < 2 ? 4f : -2f;
						look.RightUp = clock % 6 < 3 ? -4f : 2f;
					}
					break;
				}
			}
			return look;
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (NPC.IsABestiaryIconDummy || !MindArt.Ready || eye == null || wires == null) {
				return false;                                                       // the bestiary has a picture of its own (SetStaticDefaults)
			}
			if (CurrentPhase == Phase.Dying && !IsCopy && Timer >= DeathBlast) {
				Burst(spriteBatch, screenPos, (int)Timer - DeathBlast, new Color(92, 172, 237));
				return false;
			}
			SetBands();
			try {
				DrawHim(spriteBatch, screenPos, drawColor, new Vector2(Main.screenWidth, Main.screenHeight));
			}
			finally {
				MindArt.Whole();
			}
			DrawWarnings(spriteBatch, screenPos);
			DrawTricks(spriteBatch, screenPos);
			return false;
		}

		public void DrawHim(SpriteBatch sb, Vector2 screenPos, Color light, Vector2 view) {
			MindLook look = LookNow(light);
			Vector2 at = NPC.Center - screenPos;
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			if (eye.Openness > 0.05f) {
				MindArt.Halo(sb, at, 460f, eye.Tint, 0.30f * eye.Openness * MindArt.Keep);
			}
			bool cables = MindArt.Keep > 0.06f;
			if (cables) {
				wires.Draw(sb, NPC.Center, at, look.Light, true, view);
			}
			if (MindArt.Jolt >= 5f) {
				MindBody.DrawParting(sb, at, look, MathF.Min(16f, 3f + MindArt.Jolt * 0.55f));       // a bad picture: its colours part
			}
			MindBody.Draw(sb, at, look, eye);
			if (cables) {
				wires.Draw(sb, NPC.Center, at, look.Light, false, view);
			}
			if (trick == Trick.Blink && trickTimer < BlinkOut && MathSafety.IsFinite(trickTo)) {
				DrawHint(sb, trickTo - screenPos, look, trickTimer / (float)BlinkOut);
			}
			else if (CurrentPhase == Phase.Beam && kind == Snipe && SnipeClock >= 0 && SnipeClock < Snipes * SnipeTicks && SnipeClock % SnipeTicks is > 0 and < SnipeOut) {
				DrawHint(sb, spot - screenPos, look, SnipeClock % SnipeTicks / (float)SnipeOut);
			}
			DrawCurrentIn(sb, screenPos, at);
		}

		/// <summary>Where he is about to be: a few bands of him already there.</summary>
		private void DrawHint(SpriteBatch sb, Vector2 at, MindLook look, float k) {
			(float keep, float jolted, int seed0) = (MindArt.Keep, MindArt.Jolt, MindArt.Seed);
			MindArt.Keep = 0.10f + 0.34f * k;
			MindArt.Jolt = 34f;
			MindArt.Seed = clock / 2 + 991;
			look.Strength = 0.25f + 0.45f * k;
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			MindBody.DrawParting(sb, at, look, 12f);
			(MindArt.Keep, MindArt.Jolt, MindArt.Seed) = (keep, jolted, seed0);
		}

		/// <summary>The current in the tentacles that hold somebody: it runs out along them, then burns in all of them, and round whoever is at the end.</summary>
		private void DrawCurrentIn(SpriteBatch sb, Vector2 screenPos, Vector2 at) {
			if (!Holding || Current <= 0f || HeldCount() == 0) {
				return;
			}
			int t = (int)Timer;
			bool shocks = t >= JoltAt;
			float front = shocks ? 1f : (t - ReelTicks) / (float)(JoltAt - ReelTicks), power = shocks ? 1.25f + 0.35f * ((t - JoltAt) % JoltEvery < 6 ? 1f : 0f) : 0.75f + 0.35f * front;
			MindArt.Halo(sb, at + new Vector2(0f, 88f), 170f + 60f * front, Volt, 0.55f * Current);
			if (!LightningFx.Open(sb)) {
				return;
			}
			try {
				for (int k = 0; k < MostHeld; k++) {
					if (held[k] == Nobody || !TryGetHold(held[k], out Vector2 victim, out int wire, out _)) {
						continue;
					}
					wires.DrawCurrent(sb, wire, NPC.Center, at, front, power, Volt);
					if (!shocks) {
						continue;
					}
					Vector2 v = victim - screenPos;
					for (int q = 0; q < 3; q++) {                                     // out of them into the air, any way
						int dice = t / 4 * 31 + q * 101 + wire * 7;
						float angle = MindArt.Hash(dice, 1) * MathHelper.TwoPi, far = 34f + 46f * MindArt.Hash(dice, 2);
						ArcLook look = ArcLook.Of(Volt, 1.1f, dice % 97);
						(look.Sway, look.Strands, look.Glow, look.Forks) = (9f, 1, 11f, 0.4f);
						LightningFx.Arc(sb, v, v + new Vector2(MathF.Cos(angle), MathF.Sin(angle)) * far, look);
					}
				}
			}
			finally {
				LightningFx.Shut(sb);
			}
		}

		/// <summary>What goes out from him when he roars or bursts: two rings of marks, a soft light at first.</summary>
		private void Burst(SpriteBatch sb, Vector2 screenPos, int t, Color color) {
			if (t is < 0 or > 34) {
				return;
			}
			Vector2 at = NPC.Center - screenPos;
			float k = t / 34f, out_ = 1f - (1f - k) * (1f - k);
			if (t < 16) {
				float fade = 1f - t / 16f;
				MindArt.Halo(sb, at, 420f + 26f * t, Color.Lerp(color, Color.White, 0.5f), 0.8f * fade * fade);
			}
			Ring(sb, at, 60f + 420f * out_, color, 1f - k, 54, 6f);
			Ring(sb, at, 40f + 290f * out_, Color.White, 0.8f * (1f - k), 36, 4f);
		}

		private void DrawWarnings(SpriteBatch sb, Vector2 screenPos) {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Tear when t >= TearBurst:
					Burst(sb, screenPos, t - TearBurst, new Color(232, 86, 86));
					break;
				case Phase.Intro when t >= IntroRoar:
					Burst(sb, screenPos, t - IntroRoar, new Color(232, 86, 86));
					break;
				case Phase.Beam when kind == Snipe: {
					int u = SnipeClock % SnipeTicks;
					if (SnipeClock < 0 || SnipeClock >= Snipes * SnipeTicks || u < SnipeOut + SnipeIn || u >= SnipeFire) {
						break;
					}
					Vector2 way = u >= SnipeLock && dash != Vector2.Zero ? dash : CurrentTarget is Player target ? (target.Center - NPC.Center).SafeNormalize(Vector2.UnitX) : Vector2.UnitX;
					DrawAim(sb, NPC.Center - screenPos, way, u < SnipeLock ? 0.45f * (u - SnipeOut - SnipeIn) / (SnipeLock - SnipeOut - SnipeIn) : 0.45f + 0.55f * (u - SnipeLock) / (SnipeFire - SnipeLock), 0.30f);
					break;
				}
				case Phase.Beam when t < BeamCharge && dash != Vector2.Zero: {
					float k = MathHelper.Clamp((t - (BeamCharge - BeamShown)) / (float)BeamShown, 0f, 1f);
					Vector2 at = NPC.Center - screenPos;
					if (kind == Follow) {
						DrawAim(sb, at, dash, k, 0.42f);
						break;
					}
					int way = spot.X < 0f ? -1 : 1;
					for (int b = 0; b < BeamCount; b++) {
						float angle = MathF.Atan2(dash.Y, dash.X) + MathHelper.TwoPi * b / BeamCount;
						DrawAim(sb, at, new Vector2(MathF.Cos(angle), MathF.Sin(angle)), k, 0.20f);
						for (int n = 1; n <= 9; n++) {                                    // marks round him, running the way they will turn
							float ahead = angle + way * (n + clock * 0.12f % 1f) * 0.085f;
							Vector2 p = MindArt.Snap(at + new Vector2(MathF.Cos(ahead), MathF.Sin(ahead)) * 190f);
							MindArt.Fill(sb, p.X - 3f, p.Y - 3f, 6f, 6f, MindArt.Added(Red, k * (1f - n / 11f)));
						}
					}
					break;
				}
				case Phase.Invert when t < InvertAt && CurrentTarget is Player here: {                  // all of them are about to be there
					float k = t / (float)InvertAt;
					Color blue = new(96, 150, 255);
					Vector2 at = here.Center - screenPos;
					Ring(sb, at, MathHelper.Lerp(190f, 40f, k * k), blue, 0.35f + 0.65f * k, 28, 6f);
					Ring(sb, at, MathHelper.Lerp(120f, 30f, k * k), Color.White, 0.25f + 0.55f * k, 18);
					MindArt.Halo(sb, at, 230f, blue, 0.45f * k);
					foreach (Player player in Main.ActivePlayers) {
						if (player != here && !player.dead && Vector2.DistanceSquared(player.Center, NPC.Center) < FightRange * FightRange) {
							Bracket(sb, player.Center - screenPos, MathHelper.Lerp(80f, 26f, k * (2f - k)), blue, 0.5f + 0.5f * k);
							MindArt.Line(sb, player.Center - screenPos, at, 2f, MindArt.Added(blue, 0.25f + 0.45f * k), 0.04f, 0.96f, 8f, 16f, clock * 9f);
						}
					}
					break;
				}
				case Phase.Grab when kind == 1 && t < ReelTicks:
					for (int k = 0; k < MostHeld; k++) {
						if (held[k] != Nobody && TryGetHold(held[k], out Vector2 at, out _, out _)) {
							Ring(sb, at - screenPos, MathHelper.Lerp(58f, 26f, t / (float)ReelTicks), new Color(255, 180, 90), 0.8f, 14);
						}
					}
					break;
			}
		}

		/// <summary>His attention gathers on a line: two edges <paramref name="spread"/> rad to either side of it that close in, the line itself, and what runs back along it into his eye.</summary>
		private void DrawAim(SpriteBatch sb, Vector2 at, Vector2 way, float k, float spread) {
			k = MathHelper.Clamp(k, 0f, 1f);
			float open = spread * (1f - k) * (1f - k);
			Vector2 from = at + way * 40f;
			Color rim = MindArt.Added(Red, 0.25f + 0.45f * k);
			for (int side = -1; side <= 1; side += 2) {
				Vector2 edge = way.RotatedBy(side * open);
				MindArt.Line(sb, from, from + edge * 1900f, 2f, rim, 0f, 1f, 12f, 8f, -clock * 5f);
			}
			bool now = k > 0.80f;
			MindArt.Line(sb, from, from + way * 1900f, now ? 6f : 2f, MindArt.Added(now ? Red : new Color(255, 214, 214), 0.30f + 0.6f * k), 0f, 1f, now ? 0f : 14f, 10f, -clock * 7f);
			if (now) {
				MindArt.Line(sb, from, from + way * 1900f, 2f, MindArt.Added(Color.White, clock % 4 < 2 ? 1f : 0.6f));
			}
			MindArt.Halo(sb, at, 90f + 120f * k, Red, 0.35f + 0.5f * k);
			for (int n = 0; n < 7; n++) {
				float far = (1f - (n + clock * 0.09f % 1f) / 7f) * 420f;
				Vector2 p = MindArt.Snap(from + way * far + way.RotatedBy(MathHelper.PiOver2) * MathF.Sin(n * 2.4f + clock * 0.2f) * far * open);
				MindArt.Fill(sb, p.X - 2f, p.Y - 2f, 4f, 4f, MindArt.Added(new Color(255, 170, 160), k * (1f - far / 460f)));
			}
		}

		/// <summary>What warns of an idle trick, over whatever else he is doing.</summary>
		private void DrawTricks(SpriteBatch sb, Vector2 screenPos) {
			if (trick == Trick.Swap && trickTimer < SwapTell) {
				float k = trickTimer / (float)SwapTell;
				for (int p = 0; p + 1 < pair.Length; p += 2) {
					if (PlaceOf(pair[p], out Vector2 a) && PlaceOf(pair[p + 1], out Vector2 b)) {
						DrawTrade(sb, a - screenPos, b - screenPos, k);
					}
				}
			}
			else if (trick == Trick.Hand && trickTimer < HandTell) {
				float k = trickTimer / (float)HandTell;
				foreach (Player player in Main.ActivePlayers) {
					if (!player.dead && Vector2.DistanceSquared(player.Center, NPC.Center) < FightRange * FightRange) {
						Vector2 at = player.Center + new Vector2(player.direction * 14f, 2f) - screenPos;                     // it is their hand he means
						MindArt.Line(sb, NPC.Center - screenPos, at, 2f, MindArt.Added(Green, 0.20f + 0.45f * k), 0.06f, 0.96f, 6f, 10f, clock * 6f);
						Bracket(sb, at, MathHelper.Lerp(60f, 17f, k * (2f - k)), Green, 0.45f + 0.55f * k);
						MindArt.Halo(sb, at, 70f, Green, 0.30f * k);
					}
				}
			}
		}

		private bool PlaceOf(byte who, out Vector2 at) {
			at = NPC.Center;
			if (who == Himself) {
				return true;
			}
			if (who >= Main.maxPlayers || !Main.player[who].active || Main.player[who].dead) {
				return false;
			}
			at = Main.player[who].Center;
			return true;
		}

		/// <summary>Two who are about to change places: a frame closes round each, and marks run both ways between them (0.88.0: no tentacles any more).</summary>
		private void DrawTrade(SpriteBatch sb, Vector2 a, Vector2 b, float k) {
			Vector2 d = b - a;
			if (!(d.LengthSquared() > 16f)) {
				return;
			}
			d.Normalize();
			Vector2 off = new Vector2(-d.Y, d.X) * 6f;
			Color c = MindArt.Added(Violet, 0.20f + 0.45f * k);
			MindArt.Line(sb, a + off, b + off, 2f, c, 0.04f, 0.96f, 8f, 18f, clock * 9f);
			MindArt.Line(sb, b - off, a - off, 2f, c, 0.04f, 0.96f, 8f, 18f, clock * 9f);
			float half = MathHelper.Lerp(86f, 28f, k * (2f - k));
			for (int side = 0; side < 2; side++) {
				Vector2 at = side == 0 ? a : b;
				Bracket(sb, at, half, Violet, 0.5f + 0.5f * k);
				MindArt.Halo(sb, at, 110f, Violet, 0.35f * k);
				if (k > 0.5f) {                                                   // who stands there breaks up already
					for (int n = 0; n < 7; n++) {
						float y = MindArt.Hash(clock / 3, n + side * 50) * 52f - 26f, w = 10f + 30f * MindArt.Hash(clock / 3, n + side * 50 + 200), x = (MindArt.Hash(clock / 3, n + side * 50 + 400) - 0.5f) * 34f;
						Vector2 p = MindArt.Snap(at + new Vector2(x - w * 0.5f, y));
						MindArt.Fill(sb, p.X, p.Y, MindArt.Snap(w), 2f, MindArt.Added(n % 2 == 0 ? Violet : new Color(120, 230, 255), (k - 0.4f) * 1.2f));
					}
				}
			}
		}

		/// <summary>Four corners of a frame, <paramref name="half"/> px from the middle.</summary>
		private static void Bracket(SpriteBatch sb, Vector2 at, float half, Color color, float strength) {
			Vector2 c = MindArt.Snap(at);
			half = MindArt.Snap(half);
			float leg = Math.Max(8f, MindArt.Snap(half * 0.45f));
			Color add = MindArt.Added(color, strength);
			for (int x = -1; x <= 1; x += 2) {
				for (int y = -1; y <= 1; y += 2) {
					float px = c.X + x * half, py = c.Y + y * half;
					MindArt.Fill(sb, x < 0 ? px : px - leg, py - 2f, leg, 4f, add);
					MindArt.Fill(sb, px - 2f, y < 0 ? py : py - leg, 4f, leg, add);
				}
			}
		}

		private void Ring(SpriteBatch sb, Vector2 at, float radius, Color color, float strength, int marks, float size = 4f) {
			for (int k = 0; k < marks; k++) {
				float angle = (k + clock * 0.03f * marks / 16f) / marks * MathHelper.TwoPi;
				Vector2 p = MindArt.Snap(at + new Vector2(MathF.Cos(angle), MathF.Sin(angle)) * radius);
				MindArt.Fill(sb, p.X - size * 0.5f, p.Y - size * 0.5f, size, size, MindArt.Added(color, strength));
			}
		}

		/// <summary>
		/// His eye over a black screen (<see cref="MindScreen"/>): where he is, or, while he hunts, at the edge of the screen he is past; what is left of its light behind it as he comes.
		/// </summary>
		public void DrawEyeInTheDark(SpriteBatch sb, float strength) {
			if (!MindArt.Ready || eye == null || Vanished) {
				return;
			}
			Vector2 half = new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f, room = half / (Main.GameViewMatrix?.Zoom ?? Vector2.One) - new Vector2(64f, 48f);
			bool under = Main.LocalPlayer.gravDir == -1f, hunts = RamClock < Rams * RamTicks;
			Vector2 OnScreen(Vector2 world, bool keep) {
				Vector2 at = world - Main.screenPosition - half;
				if (under) {
					at.Y = -at.Y;
				}
				at = (keep ? new Vector2(MathHelper.Clamp(at.X, -room.X, room.X), MathHelper.Clamp(at.Y, -room.Y, room.Y)) : at) + half;
				return new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			}
			Vector2 now = OnScreen(NPC.Center, hunts);
			int rushed = hunts ? RamClock % RamTicks - RamAim : 0;
			if (rushed > 0 && rushed < RamRush + 5) {                               // one streak of its light, from where it was a moment ago to where it is
				Vector2 was = trail[(trailAt - Math.Min(rushed, trail.Length - 1) + trail.Length) % trail.Length], head = OnScreen(NPC.Center, false), tail = OnScreen(was, false);
				float far = Vector2.Distance(head, tail), left = strength * Math.Min(1f, (RamRush + 5 - rushed) / 5f);
				if (was != Vector2.Zero && far is > 8f and < 300f) {
					for (float d = 0f; d < far; d += 18f) {
						float fade = 1f - d / far;
						MindArt.Halo(sb, Vector2.Lerp(head, tail, d / far), 60f + 110f * fade, eye.Tint, 0.17f * fade * left);
					}
					for (int k = 0; k < 5; k++) {                                     // the nearer the eye, the more of them on each other: it runs out to a point
						MindArt.Line(sb, head, tail, 2f + 4f * k, MindArt.Added(eye.Tint, 0.16f * left), 0f, 1f - 0.18f * k);
					}
				}
			}
			if (eye.Openness > 0.05f) {
				MindArt.Halo(sb, now, 260f, eye.Tint, 0.26f * eye.Openness * strength);
			}
			eye.Draw(sb, now, Color.White, alone: true, strength: strength);
			if (trick == Trick.Swap && trickTimer < SwapTell && !ComesNow) {        // two pairs of eyes, and a frame round each
				for (int p = 0; p < pair.Length; p++) {
					if (pair[p] < Main.maxPlayers && Main.player[pair[p]].active) {
						Bracket(sb, OnScreen(Main.player[pair[p]].Center - new Vector2(0f, 8f), false), MathHelper.Lerp(60f, 22f, trickTimer / (float)SwapTell), Violet, 0.6f * strength);
					}
				}
			}
		}
	}
}
