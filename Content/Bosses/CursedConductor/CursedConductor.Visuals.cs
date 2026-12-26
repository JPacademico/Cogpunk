using System;
using Cogpunk.Content.Bosses.CursedConductor.Projectiles;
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
using Terraria.ModLoader;
using G = Cogpunk.Content.Bosses.CursedConductor.Projectiles.GhostTrainData;
using R = Cogpunk.Content.Bosses.CursedConductor.CursedConductorRigData;

namespace Cogpunk.Content.Bosses.CursedConductor
{
	/// <summary>
	/// The Cursed Conductor's look (clients only; drawn anew in 0.81.0, user: "now redesign/improve cursed conductor sprites and animations so it cooler and smoother").
	/// <para><b>Two clocks.</b> His coat and his turbine run on one that never stops (<see cref="lowerClock"/>), leaning into the way he floats; above the belt he does what
	/// his state says (<see cref="Upper"/>), each move a row of pictures with how long each is held. So nothing below the belt jumps when an arm does something else, and he
	/// eases from one lean to the next, a step at a time.</para>
	/// <para><b>He turns.</b> When his target passes him, his front comes round first, the lantern in both hands, and only then is he mirrored (<see cref="shownSide"/>); in
	/// the middle of a move he ends it first. What the server does (where a bolt comes from) goes by <c>NPC.spriteDirection</c> as before; the lantern hangs almost on his
	/// axis, so nobody sees the difference.</para>
	/// <para>Round him: the jet and the soot of the turbine, licks of ghost fire (<see cref="GhostFire"/>), the lantern's light as it swells (his attack's cue: a glow, no
	/// arm, user 2026-11-09), the tracks his trains will take, laid from the gate they come out of (<see cref="GhostGates"/>); the camera's hold in his intro and his death,
	/// his sounds, and the end: he salutes his last train, and it blows him to bits.</para>
	/// </summary>
	public partial class CursedConductor
	{
		public const float MaxParallax = 2f;
		private const int LowerTicks = 5, BlowTicks = 2, PointsTicks = 3, LimpTicks = 5;
		private const int RailPiece = 16, RingPieces = 138;       // game px between two pieces of track; how many make the loop's ring (one every RailPiece px or so)
		public const int DeathBits = 40;
		public const int PointTicks = 40;                         // the arm stays out this long, sending the loop's train

		// how long each picture of a move is held, ticks
		private static readonly byte[] TurnLens = { 2, 2, 2, 2 }, LiftLens = { 2, 2, 2, 2, 2, 2, 2 }, GaspLens = { 2, 2, 3, 1, 1, 1 }, DropLens = { 2, 2, 2, 2, 2, 2, 3, 3 },
			WindLens = { 2, 2, 2, 2, 2, 2 }, ThrowLens = { 1, 1, 2, 2, 2 }, BackLens = { 2, 2, 2, 2, 2, 2, 3, 3 },
			TipLens = { 3, 3, 3, 3, 3, 3, 3, 5, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 5, 5, 4, 3, 3, 3, 3, 3, 4, 2, 3, 3, 3, 3, 3, 3, 3, 3 },
			BurstLens = { 2, 2, 2, 2, 5, 1, 1, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 },
			FallLens = { 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 }, SaluteLens = { 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 3, 3 };

		private static readonly int TurnTicks = Sum(TurnLens), LiftTicks = Sum(LiftLens), GaspTicks = Sum(GaspLens), DropTicks = Sum(DropLens), WindTicks = Sum(WindLens),
			ThrowOut = Sum(ThrowLens), BurstTicks = Sum(BurstLens), FallTicks = Sum(FallLens),
			BurstHome = Sum(BurstLens, BurstBack);                 // torn open no longer: from here his arms come back

		private const int BurstBack = 14, LanternHome = 9;         // the outburst's first picture on the way back; ticks till the lantern hangs before his chest again
		private const int TipFrom = TipRaise - 26;                // the cap leaves his head at TipRaise
		private const int SaluteFrom = FarewellTick + 4;          // he hears it, and looks up
		private const int GaspFrom = WavePass2 - 20;              // the second shriek comes at WavePass2 - 10

		private readonly struct Sheet
		{
			public readonly Asset<Texture2D>[] Pages;
			public readonly short[] At, Parts;

			public Sheet(string name, int pages, short[] at, short[] parts) {
				Pages = DepthLayers.RequestPages("Cogpunk/Content/Bosses/CursedConductor/" + name, pages);
				At = at;
				Parts = parts;
			}
		}

		private static Sheet stackSheet, bodySheet, nearSheet, glowSheet, tailSheet, hemSheet, hemGlowSheet, railSheet;
		private static Asset<Texture2D> rotor, jet, wail, rays, halo, rift;

		private static int Sum(byte[] lens, int first = int.MaxValue) {
			int n = 0;
			for (int k = 0; k < lens.Length && k < first; k++) {
				n += lens[k];
			}
			return n;
		}

		private static void LoadVisuals() {
			if (Main.dedServ) {
				return;
			}
			stackSheet = new Sheet("CursedConductor_Stack", R.StackPages, R.StackAt, R.StackParts);
			bodySheet = new Sheet("CursedConductor", R.BodyPages, R.BodyAt, R.BodyParts);
			nearSheet = new Sheet("CursedConductor_Near", R.NearPages, R.NearAt, R.NearParts);
			glowSheet = new Sheet("CursedConductor_Glow", R.GlowPages, R.GlowAt, R.GlowParts);
			tailSheet = new Sheet("CursedConductor_Tail", R.TailPages, R.TailAt, R.TailParts);
			hemSheet = new Sheet("CursedConductor_Hem", R.HemPages, R.HemAt, R.HemParts);
			hemGlowSheet = new Sheet("CursedConductor_HemGlow", R.HemGlowPages, R.HemGlowAt, R.HemGlowParts);
			railSheet = new Sheet("Projectiles/GhostTrain_Rail", G.RailPages, G.RailAt, G.RailParts);
			const string path = "Cogpunk/Content/Bosses/CursedConductor/CursedConductor";
			rotor = DepthLayers.RequestOptional(path + "_Rotor");
			jet = DepthLayers.RequestOptional(path + "_Jet");
			wail = DepthLayers.RequestOptional(path + "_Wail");
			rays = DepthLayers.RequestOptional(path + "_Rays");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
			rift = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/CursedConductor/Projectiles/GhostRift");
		}

		private static void UnloadVisuals() {
			stackSheet = bodySheet = nearSheet = glowSheet = tailSheet = hemSheet = hemGlowSheet = railSheet = default;
			rotor = jet = wail = rays = halo = rift = null;
		}

		// ---- what he shows (every client by itself; nothing here is synced or decides anything) ----

		private int lowerClock, shownSide, turnAt = -1, burstAt = -1, blowClock;
		private float lean;                                        // -2 back .. 2 forward
		private int leanStep, leanHeld, flare, flareHeld;
		private bool enrageSeen, furySeen, shriek;
		private int effectState = -1;
		private const int Echoes = 4, EchoEvery = 3;
		private readonly Vector2[] echoes = new Vector2[Echoes];
		private int echoAt, echoClock;
		private readonly GhostGates.Gate[] gates = new GhostGates.Gate[2];

		private ref float TitleShown => ref NPC.localAI[0];
		private ref float LastEffectKey => ref NPC.localAI[1];

		private bool Flip => shownSide == 0 ? NPC.spriteDirection == 1 : shownSide == 1;

		private int LowerPhase => lowerClock / LowerTicks % R.LowerPhases;

		/// <summary>The picture of a move at tick <paramref name="t"/>, and whether it is over by then.</summary>
		private static int Step(byte[] lens, int t, out bool over) {
			for (int k = 0; k < lens.Length; k++) {
				t -= lens[k];
				if (t < 0) {
					over = false;
					return k;
				}
			}
			over = true;
			return lens.Length - 1;
		}

		private int Rest => R.Idle0 + (Math.Clamp(leanStep, -2, 2) + 2) * R.LowerPhases + LowerPhase;

		/// <summary>His picture above the belt, from his state; <paramref name="acting"/>: it is a move of its own, not how he floats.</summary>
		private int Upper(out bool acting) {
			int t = (int)Timer, k;
			bool over;
			acting = true;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t >= TipFrom) {
						k = Step(TipLens, t - TipFrom, out over);
						if (!over) {
							return R.Tip + k;
						}
					}
					break;
				case Phase.Loop:
					if (t < LiftTicks) {
						return R.Lift + Step(LiftLens, t, out _);
					}
					if (t < LoopTelegraph - WindTicks) {
						return Blowing;
					}
					if (t < LoopTelegraph) {
						return R.Wind + Step(WindLens, t - LoopTelegraph + WindTicks, out _);
					}
					t -= LoopTelegraph;
					if (t < ThrowOut) {
						return R.Throw + Step(ThrowLens, t, out _);
					}
					if (t < PointTicks) {
						return R.Points + t / PointsTicks % R.PointsFrames;
					}
					k = Step(BackLens, t - PointTicks, out over);
					if (!over) {
						return R.Back + k;
					}
					break;
				case Phase.Whistle:
					if (t < LiftTicks) {
						return R.Lift + Step(LiftLens, t, out _);
					}
					if (t >= WhistleTicks - DropTicks) {
						return R.Drop + Step(DropLens, t - WhistleTicks + DropTicks, out _);
					}
					return t >= GaspFrom && t < GaspFrom + GaspTicks ? R.Gasp + Step(GaspLens, t - GaspFrom, out _) : Blowing;
				case Phase.Dying:
					if (t < FallTicks) {
						return R.Fall + Step(FallLens, t, out _);
					}
					return t < SaluteFrom ? R.Limp + t / LimpTicks % R.LimpFrames : R.Salute + Step(SaluteLens, t - SaluteFrom, out _);
			}
			if (burstAt >= 0) {
				return R.Burst + Step(BurstLens, burstAt, out _);
			}
			acting = false;
			return turnAt < 0 ? Rest : R.Turn + (turnAt < TurnTicks ? Step(TurnLens, turnAt, out _) : R.TurnFrames - 1 - Step(TurnLens, Math.Min(TurnTicks - 1, turnAt - TurnTicks), out _));
		}

		private int Blowing => R.Blow + blowClock / BlowTicks % R.BlowFrames;

		/// <summary>Where something of him is now, in the world (one of the rig data's <c>*AtX/Y</c>).</summary>
		private Vector2 Seen(short[] xs, short[] ys, int upper) {
			int k = Math.Clamp(upper, 0, xs.Length - 1);
			return RigOrigin + new Vector2(Flip ? -xs[k] : xs[k], ys[k]);
		}

		/// <summary>0-1: how much of him there is (coming, shifting, leaving, blown to bits).</summary>
		public float Fade {
			get {
				return CurrentPhase switch {
					Phase.Intro => MathHelper.Clamp(Timer / FadeTicks, 0f, 1f),
					Phase.PhaseShift => Timer < PhaseShiftFade
						? MathHelper.Clamp(1f - Timer / PhaseShiftFade, 0f, 1f)
						: MathHelper.Clamp((Timer - PhaseShiftFade) / PhaseShiftFade, 0f, 1f),
					Phase.Leaving => MathHelper.Clamp(1f - Timer / LeaveTicks, 0f, 1f),
					Phase.Dying => Timer >= PickupTick ? 0f : 1f,
					_ => 1f,
				};
			}
		}

		/// <summary>Every tick: the clocks, his lean, the way he looks.</summary>
		private void Move() {
			lowerClock++;
			blowClock++;
			Upper(out bool acting);
			if (burstAt >= 0) {
				burstAt++;
				if (burstAt < BurstHome && throwTick >= ThrowWindup - LanternHome && throwTick <= ThrowWindup) {
					burstAt = BurstHome;                           // his arm is flung out: the lantern is home again when its flames leave it
				}
				if (burstAt >= BurstTicks) {
					burstAt = -1;
				}
			}
			if (Enraged && !enrageSeen && (CurrentPhase != Phase.Hover || throwTick < 0 || throwTick > ThrowWindup)) {   // not while the lantern gathers its light
				enrageSeen = shriek = true;
				if (CurrentPhase == Phase.Hover) {
					burstAt = 0;
					turnAt = -1;
				}
			}
			int side = NPC.spriteDirection == 1 ? 1 : -1;
			bool unseen = CurrentPhase == Phase.Intro && Timer < FadeTicks * 0.4f || CurrentPhase == Phase.PhaseShift && Math.Abs(Timer - PhaseShiftFade) <= 2f;
			if (shownSide == 0 || unseen) {
				shownSide = side;
				turnAt = -1;
			}
			else if (turnAt >= 0) {
				turnAt++;
				if (turnAt == TurnTicks) {
					shownSide = -shownSide;
				}
				if (turnAt >= 2 * TurnTicks) {
					turnAt = -1;
				}
			}
			else if (side != shownSide && !acting) {
				turnAt = 0;
			}
			bool wide = CurrentPhase is Phase.Whistle or Phase.Loop && acting && Timer >= LiftTicks || burstAt > BurstTicks / 4;
			float want = acting || turnAt >= 0 ? 0f : MathHelper.Clamp(NPC.velocity.X * shownSide / 2.4f, -2f, 2f);
			lean += MathHelper.Clamp(want - lean, -0.11f, 0.11f);
			leanHeld++;
			if (leanHeld >= 4 && Math.Abs(lean - leanStep) > 0.62f) {
				leanStep = Math.Clamp(leanStep + Math.Sign(lean - leanStep), -2, 2);
				leanHeld = 0;
			}
			if (++flareHeld >= 4) {
				int to = wide && leanStep == 0 ? 2 : 0;
				if (flare != to) {
					flare += Math.Sign(to - flare);
					flareHeld = 0;
				}
			}
			if (++echoClock >= EchoEvery) {
				echoClock = 0;
				echoAt = (echoAt + 1) % Echoes;
				echoes[echoAt] = RigOrigin;
			}
		}

		private int LowerSet => flare > 0 ? R.Leans + flare - 1 : Math.Clamp(leanStep, -2, 2) + 2;

		// ---- drawing ----

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (NPC.IsABestiaryIconDummy) {
				Vector2 page = NPC.Bottom - new Vector2(0f, R.BodyBottom) - screenPos;
				int phase = (int)(Main.GameUpdateCount / LowerTicks % R.LowerPhases);
				DrawHim(spriteBatch, new Vector2(MathF.Round(page.X), MathF.Round(page.Y)), R.Idle2 + phase, 2 * R.LowerPhases + phase, 2, NPC.spriteDirection == 1, Color.White, Color.White, 0f, false,
					Main.GameUpdateCount);
				return false;
			}
			DrawTelegraphs(spriteBatch, screenPos);
			GhostFire.Draw(spriteBatch, GhostFire.Plane.Behind);    // it pours out under the bell and out of the stacks
			float fade = Fade;
			if (fade > 0f) {
				DrawAll(spriteBatch, screenPos, drawColor, fade);
			}
			GhostFire.Draw(spriteBatch, GhostFire.Plane.Front);
			GhostFire.DrawLast(spriteBatch);
			return false;
		}

		private void DrawAll(SpriteBatch sb, Vector2 screenPos, Color drawColor, float fade) {
			Vector2 at = RigOrigin - screenPos + new Vector2(0f, NPC.gfxOffY);
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			int upper = Upper(out _), set = LowerSet, lower = set * R.LowerPhases + LowerPhase;
			bool flip = Flip;
			// a ghost: the world's light only darkens him so far (his curse glows); furious, it burns through brighter
			Color light = Color.Lerp(drawColor, Color.White, Furious ? 0.75f : 0.58f);
			float far = DepthLayers.Shift(at, DepthLayers.Far, MaxParallax).X;
			if (Furious && fade >= 1f && CurrentPhase != Phase.Dying) {
				for (int k = Echoes - 1; k > 0; k--) {                    // what he leaves behind him out of his town
					Vector2 was = echoes[(echoAt - k + Echoes) % Echoes];
					if (was != Vector2.Zero && Vector2.DistanceSquared(was, RigOrigin) is > 60f and < 90000f) {
						Color ghost = new Color(58, 166, 118, 0) * (0.30f * (1f - k / (float)Echoes));
						Vector2 p = was - screenPos;
						p = new Vector2(DepthLayers.Snap(p.X), DepthLayers.Snap(p.Y));
						Lay(sb, hemSheet, lower, p, ghost, flip, false);
						Lay(sb, bodySheet, upper, p, ghost, flip, false);
						Lay(sb, nearSheet, upper, p, ghost, flip, false);
					}
				}
			}
			if (fade < 1f && GhostGates.BeginVeil(sb, 1f - fade, NPC.whoAmI * 0.37f, -R.BodyTop)) {
				try {
					DrawHim(sb, at, upper, lower, set, flip, light, Color.White, far, true, (uint)lowerClock);
				}
				finally {
					GhostGates.EndVeil(sb);
				}
				return;
			}
			DrawJet(sb, at, set, flip, fade);
			DrawHim(sb, at, upper, lower, set, flip, light * fade, Color.White * fade, far, false, (uint)lowerClock);
			DrawLights(sb, at, upper, flip, fade);
		}

		private static void DrawHim(SpriteBatch sb, Vector2 at, int upper, int lower, int set, bool flip, Color light, Color full, float far, bool veil, uint clock) {
			Vector2 back = at + new Vector2(far, 0f);
			Color dim = new((byte)(light.R * 0.86f), (byte)(light.G * 0.86f), (byte)(light.B * 0.86f), light.A);
			Lay(sb, tailSheet, lower, back, dim, flip, veil);
			Lay(sb, stackSheet, upper, back, dim, flip, veil);
			DrawRotor(sb, at, set, flip, light, veil, clock);          // in the drum's window, which his coat's sheet leaves open
			Lay(sb, hemSheet, lower, at, light, flip, veil);
			Lay(sb, hemGlowSheet, lower, at, full, flip, veil);
			Lay(sb, bodySheet, upper, at, light, flip, veil);
			Lay(sb, nearSheet, upper, at, light, flip, veil);
			Lay(sb, glowSheet, upper, at, full, flip, veil);
		}

		private static void Lay(SpriteBatch sb, in Sheet sheet, int picture, Vector2 at, Color color, bool flip, bool veil) {
			if (!veil) {
				DepthLayers.DrawParts(sb, sheet.Pages, sheet.At, sheet.Parts, picture, at, 0, color, flip, whole: true);
				return;
			}
			if (sheet.Pages == null || sheet.At == null || sheet.Parts == null || picture < 0 || picture + 1 >= sheet.At.Length) {
				return;
			}
			for (int k = sheet.At[picture]; k < sheet.At[picture + 1]; k++) {
				int i = k * DepthLayers.FrameFields;
				if (i + DepthLayers.FrameFields > sheet.Parts.Length || sheet.Parts[i] < 0 || sheet.Parts[i] >= sheet.Pages.Length || sheet.Pages[sheet.Parts[i]]?.IsLoaded != true) {
					continue;
				}
				GhostGates.VeilBox(sheet.Pages[sheet.Parts[i]].Value, sheet.Parts[i + 1] + sheet.Parts[i + 5], sheet.Parts[i + 2] + sheet.Parts[i + 6]);
				DepthLayers.DrawFrame(sb, sheet.Pages, sheet.Parts, k, at, 0, color, flip, whole: true, piece: true);
			}
		}

		/// <summary>The vanes: a picture a tick when he is furious, one every two otherwise; as he dies they run down.</summary>
		private static void DrawRotor(SpriteBatch sb, Vector2 at, int set, bool flip, Color light, bool veil, uint clock) {
			if (rotor?.IsLoaded != true) {
				return;
			}
			int frame = (int)(clock % R.RotorFrames), x = R.RotorX + R.RotorShift[Math.Clamp(set, 0, R.RotorShift.Length - 1)];
			Rectangle source = new(0, frame * (R.RotorHeight + 2), R.RotorWidth, R.RotorHeight);
			if (source.Bottom > rotor.Height()) {
				return;
			}
			if (veil) {
				GhostGates.VeilBox(rotor.Value, -x, source.Y - R.RotorY);
			}
			sb.Draw(rotor.Value, at + new Vector2(flip ? -x - R.RotorWidth : x, R.RotorY), source, light, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
		}

		/// <summary>0 the turbine chokes, 1 it carries him, 2 it drives him.</summary>
		private int Thrust => CurrentPhase == Phase.Dying ? (Timer < FallTicks / 2 || Timer >= SaluteFrom + 12 ? 1 : 0)
			: Enraged || Furious || flare > 0 || Math.Abs(leanStep) == 2 ? 2 : 1;

		private void DrawJet(SpriteBatch sb, Vector2 at, int set, bool flip, float fade) {
			if (jet?.IsLoaded != true) {
				return;
			}
			int frame = lowerClock / 3 % R.JetFrames, shift = R.BellShift[Math.Clamp(set, 0, R.BellShift.Length - 1)];
			Rectangle source = new(Thrust * (R.JetWidth + 2), frame * (R.JetHeight + 2), R.JetWidth, R.JetHeight);
			if (source.Right > jet.Width() || source.Bottom > jet.Height()) {
				return;
			}
			float x = R.ExhaustX + (flip ? -shift : shift);
			Vector2 p = at + new Vector2(x - R.JetWidth / 2, R.ExhaustY);
			if (halo?.IsLoaded == true) {
				Halo(sb, at + new Vector2(x, R.ExhaustY + 8), new Color(30, 114, 88, 0) * (0.75f * fade), 84f);
			}
			sb.Draw(jet.Value, p, source, new Color(255, 255, 255, 110) * fade, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
		}

		private static void Halo(SpriteBatch sb, Vector2 at, Color colour, float size) {
			sb.Draw(halo.Value, at, null, colour, 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None, 0f);
		}

		/// <summary>What shines of him: his eyes (they flare as a train is called), the fire in his jaw, the lantern: a breath of light at rest, and as its bolts gather a
		/// light that swells, shafts turning in it, the soul in the glass crying out; then a flash.</summary>
		private void DrawLights(SpriteBatch sb, Vector2 at, int upper, bool flip, float fade) {
			if (halo?.IsLoaded != true || CurrentPhase == Phase.Dying && Timer > FallTicks && Timer < SaluteFrom + 6) {
				return;
			}
			float calm = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f;
			Vector2 Of(short[] xs, short[] ys) {
				int k = Math.Clamp(upper, 0, xs.Length - 1);
				return at + new Vector2(flip ? -xs[k] : xs[k], ys[k]);
			}
			float call = passiveTick is >= 0 and < 18 ? 1f - passiveTick / 18f : 0f, anger = Furious ? 1f : Enraged ? 0.6f : 0f, beat = 0.85f + 0.15f * MathF.Sin(lowerClock * 0.09f);
			Color eye = new(118, 220, 162, 0);
			float size = 22f + 10f * anger + 34f * call * calm;
			Halo(sb, Of(R.EyeAtX, R.EyeAtY), eye * ((0.42f + 0.25f * anger + 0.5f * call * calm) * fade), size);
			Halo(sb, Of(R.FarEyeAtX, R.FarEyeAtY), eye * ((0.42f + 0.25f * anger + 0.5f * call * calm) * fade), size);
			bool loud = upper >= R.Blow && upper < R.Blow + R.BlowFrames || upper >= R.Points && upper < R.Points + R.PointsFrames || upper >= R.Burst + 7 && upper < R.Burst + 14;
			Halo(sb, Of(R.JawAtX, R.JawAtY), new Color(58, 166, 118, 0) * ((loud ? 0.55f : 0.22f) * beat * fade), loud ? 70f : 40f);
			Vector2 glass = Of(R.LanternAtX, R.LanternAtY);
			Halo(sb, glass, new Color(58, 166, 118, 0) * (0.60f * beat * fade), 74f);
			if (throwTick < 0) {
				return;
			}
			float swell = MathHelper.Clamp(throwTick / (float)ThrowWindup, 0f, 1f), after = throwTick <= ThrowWindup ? 0f : (throwTick - ThrowWindup) / (float)Math.Max(1, ThrowTicks - ThrowWindup);
			float burn = throwTick <= ThrowWindup ? swell * swell * (3f - 2f * swell) : MathF.Pow(1f - MathHelper.Clamp(after, 0f, 1f), 1.6f);
			if (rays?.IsLoaded == true) {
				Vector2 mid = rays.Size() * 0.5f;
				float turn = lowerClock * 0.016f, scale = (0.35f + 0.85f * burn) * 192f / rays.Width();
				sb.Draw(rays.Value, glass, null, new Color(118, 220, 162, 0) * (0.85f * burn * calm * fade), turn, mid, scale, SpriteEffects.None, 0f);
				sb.Draw(rays.Value, glass, null, new Color(58, 166, 118, 0) * (0.65f * burn * calm * fade), -turn * 1.4f + 1f, mid, scale * 1.25f, SpriteEffects.None, 0f);
			}
			Halo(sb, glass, new Color(58, 166, 118, 0) * (0.95f * burn * fade), 60f + 130f * burn);
			Halo(sb, glass, new Color(196, 250, 214, 0) * (0.80f * burn * fade), 26f + 44f * burn);
			if (wail?.IsLoaded == true && burn > 0.16f) {                 // over the glass: the soul in it cries out
				Rectangle cry = new(0, lowerClock / 4 % 2 * 14, 16, 12);
				Vector2 p = glass + new Vector2(flip ? -10f : -6f, -6f);
				sb.Draw(wail.Value, p, cry, Color.White * (Math.Min(1f, burn * 2f) * fade), 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
			}
			if (throwTick > ThrowWindup && after < 0.5f) {
				Halo(sb, glass, new Color(196, 250, 214, 0) * ((0.5f - after) * 1.6f * calm * fade), 90f + 260f * after);
			}
		}

		// ---- the warnings ----

		/// <summary>The warnings in progress: the track a train will take, laid from the gate it comes out of; the loop's ring; the whistle's wave.</summary>
		private void DrawTelegraphs(SpriteBatch sb, Vector2 screenPos) {
			int open = 0, t = (int)Timer;
			if (PassiveTelegraphNowFor(out Vector2 entry, out Vector2 exit, out _, out float strength)) {
				Vector2 d = exit - entry;
				float length = d.Length();
				Vector2 u = length > 1f ? d / length : Vector2.UnitX;
				float laid = Laid(passiveTick, passiveLength, length);
				int count = Math.Min(140, (int)(length / RailPiece));
				for (int k = 0; k <= count; k++) {
					Track(sb, entry + u * (k * RailPiece) - screenPos, u, Shine(k, laid - k * RailPiece, strength));
				}
				gates[open++] = new GhostGates.Gate { At = entry - screenPos, Size = 62f, Open = strength, Flat = 1f, Seed = passivePoint.X * 0.013f % 1f };
			}
			if (CurrentPhase == Phase.Loop && locked != Vector2.Zero) {
				float ring = TelegraphStrength(t, LoopTelegraph + LoopEnter);
				if (ring > 0f) {
					float side = Side >= 0f ? 1f : -1f, laid = Laid(t, LoopTelegraph, LoopApproach + MathHelper.TwoPi * LoopRadius);
					Vector2 top = locked - new Vector2(0f, LoopRadius);
					int run = (int)(LoopApproach / RailPiece);
					for (int k = 0; k < run; k++) {                       // the way in, from its gate to the top of the ring
						Track(sb, top + new Vector2(side * (LoopApproach - k * RailPiece), 0f) - screenPos, new Vector2(-side, 0f), Shine(k, laid - k * RailPiece, ring));
					}
					for (int k = 0; k < RingPieces; k++) {                // and round, as the train will go
						float a = -MathHelper.PiOver2 - side * MathHelper.TwoPi * k / RingPieces;
						Vector2 out_ = new(MathF.Cos(a), MathF.Sin(a));
						Track(sb, locked + out_ * LoopRadius - screenPos, new Vector2(-out_.Y, out_.X) * -side, Shine(run + k, laid - LoopApproach - k * RailPiece, ring));
					}
					gates[open++] = new GhostGates.Gate { At = top + new Vector2(side * LoopApproach, 0f) - screenPos, Size = 62f, Open = ring, Flat = 1f, Seed = locked.X * 0.013f % 1f };
				}
			}
			if (CurrentPhase == Phase.Whistle && locked != Vector2.Zero && WavePass(t, out int pass, out int local)) {
				float wave = TelegraphStrength(local, WaveTelegraph);
				if (wave > 0f) {
					float dir = pass == 0 ? 1f : -1f, laid = Laid(local, WaveTelegraph, 2f * ScreenHalfWidth), step = MathHelper.TwoPi / GhostTrain.WaveLength;
					int k = 0;
					for (float run = 0f; run <= 2f * ScreenHalfWidth && k < 200; k++) {
						float a = wavePhase + step * run, slope = GhostTrain.WaveAmplitude * step * MathF.Cos(a);
						Vector2 way = new Vector2(dir, slope).SafeNormalize(Vector2.UnitX);
						Track(sb, new Vector2(locked.X - dir * ScreenHalfWidth + dir * run, locked.Y + GhostTrain.WaveAmplitude * MathF.Sin(a)) - screenPos, way, Shine(k, laid - run, wave));
						run += RailPiece * Math.Abs(way.X);
					}
					gates[open++] = new GhostGates.Gate {
						At = new Vector2(locked.X - dir * ScreenHalfWidth, locked.Y + GhostTrain.WaveAmplitude * MathF.Sin(wavePhase)) - screenPos, Size = 62f, Open = wave, Flat = 1f, Seed = wavePhase * 0.16f,
					};
				}
			}
			if (open > 0 && !GhostGates.Draw(sb, gates, open) && rift?.IsLoaded == true) {      // no shader: the small sprite
				for (int k = 0; k < open; k++) {
					int cell = GhostRift.Cell, frame = Math.Clamp((int)(gates[k].Open * GhostRift.Frames), 0, GhostRift.Frames - 1);
					sb.Draw(rift.Value, gates[k].At - new Vector2(cell * 0.5f), new Rectangle(0, frame * (cell + 2), cell, cell), Color.White * gates[k].Open);
				}
			}
		}

		/// <summary>How many px of a track lie there at tick <paramref name="t"/> of a warning <paramref name="length"/> ticks long: all of it by two fifths of it.</summary>
		private static float Laid(int t, int length, float px) => px * MathHelper.Clamp(t / (Math.Max(1, length) * 0.4f), 0f, 1.2f);

		/// <summary>The light of piece <paramref name="k"/> of a track: bright as it is laid (<paramref name="past"/> px ago), then a glimmer that runs along it, the way the
		/// train will.</summary>
		private float Shine(int k, float past, float strength) {
			if (past < 0f) {
				return 0f;
			}
			float run = 0.5f + 0.5f * MathF.Cos((k - lowerClock * 0.55f) * 0.42f);
			return strength * (0.42f + 0.34f * run * run * run + 0.55f * MathHelper.Clamp(1f - past / 260f, 0f, 1f));
		}

		private static void Track(SpriteBatch sb, Vector2 at, Vector2 way, float shine) {
			if (shine <= 0.02f || at.X < -40f || at.Y < -40f || at.X > Main.screenWidth + 40f || at.Y > Main.screenHeight + 40f) {
				return;
			}
			if (way.X < 0f) {
				way = -way;                                        // a track is the same both ways
			}
			int heading = GhostTrain.HeadingFrame(way, out _);
			DepthLayers.DrawParts(sb, railSheet.Pages, railSheet.At, railSheet.Parts, heading, new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y)), 0,
				new Color(1f, 1f, 1f, 0.45f) * Math.Min(1f, shine), false, whole: true);
		}

		/// <summary>0-1 over a warning of <paramref name="length"/> ticks: in over its first third, held to its end, then out over 12 ticks as the train comes.</summary>
		private static float TelegraphStrength(int t, int length) {
			if (t <= 0) {
				return 0f;
			}
			if (t <= length) {
				return MathHelper.Clamp(t / (length / 3f), 0f, 1f);
			}
			return MathHelper.Clamp(1f - (t - length) / 12f, 0f, 1f);
		}

		// ---- client effects ----

		/// <summary>True once per tick of the current state, in ascending order (a resync never replays one).</summary>
		private bool Once(int tick) {
			if (Timer < tick || LastEffectKey >= tick + 1) {
				return false;
			}
			LastEffectKey = tick + 1;
			return true;
		}

		private void ResetEffectKeys() {
			if (State != effectState) {
				effectState = State;
				LastEffectKey = 0f;
			}
		}

		private static bool Shake => CogpunkClientConfig.Instance?.ScreenShake ?? true;

		private static void Punch(Vector2 at, Vector2 direction, float strength, int frames, string id) {
			if (Shake) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, direction, strength, 10f, frames, 2400f, id));
			}
		}

		/// <summary>0-1: how firmly <paramref name="viewer"/>'s camera is locked on him (the intro and the death).</summary>
		public float CameraLock(Player viewer) {
			if (viewer == null || !viewer.active || Vector2.DistanceSquared(viewer.Center, CameraFocus) > CameraLockRange * CameraLockRange) {
				return 0f;
			}
			if (CurrentPhase == Phase.Intro) {
				return CinematicCamera.Envelope(Timer, IntroTicks, CameraEaseTicks, CameraEaseTicks);
			}
			if (IsDying) {
				return CinematicCamera.Envelope(Timer, DeathTicks, CameraEaseTicks, 40f);
			}
			return 0f;
		}

		private static readonly SoundStyle WhistleSound = SoundID.DD2_WyvernScream with { Pitch = 0.6f, Volume = 0.55f, MaxInstances = 2 };

		private void StateEffects() {
			int t = (int)Timer;
			Move();
			int upper = Upper(out _);
			GhostLight(upper);
			Smoke(upper);
			if (shriek) {
				shriek = false;
				SoundEngine.PlaySound(WhistleSound with { Pitch = 0.9f, Volume = 0.8f }, NPC.Center);   // the shriek of the enrage
			}
			if (burstAt == 14) {                                       // he is torn open
				SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.2f, Volume = 0.7f }, NPC.Center);
				Punch(NPC.Center, Vector2.UnitY, 5f, 26, "Cogpunk:ConductorBurst");
				Blast(upper, 26);
			}
			if (Furious != furySeen) {
				furySeen = Furious;
				if (Furious) {
					SoundEngine.PlaySound(SoundID.NPCDeath6 with { Pitch = -0.6f, Volume = 0.9f }, NPC.Center);   // furious: you left his town
					Mist(NPC.Center, 18);
				}
			}
			if (throwTick == 1) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.4f }, NPC.Center);              // the flame flares
			}
			if (throwTick >= 0 && throwTick < ThrowWindup - 6 && throwTick % 2 == 0) {              // what it draws in
				Vector2 way = Main.rand.NextVector2CircularEdge(1f, 1f), glass = Seen(R.LanternAtX, R.LanternAtY, upper);
				float far = Main.rand.NextFloat(48f, 86f);
				GhostFire.Spark(GhostFire.Plane.Front, glass + way * far, way * (-far / 18f) + NPC.velocity, 18);
			}
			if (throwTick == ThrowWindup) {
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.2f }, NPC.Center);
				for (int k = 0; k < 14; k++) {
					GhostFire.Spark(GhostFire.Plane.Front, Seen(R.LanternAtX, R.LanternAtY, upper), Main.rand.NextVector2Circular(5f, 5f), Main.rand.Next(14, 26));
				}
			}
			if (passiveTick == 1) {
				SoundEngine.PlaySound(SoundID.Item103 with { Pitch = -0.6f, Volume = 0.5f, MaxInstances = 2 }, passivePoint);   // the rift moans open
				Lids(upper, 3, 2.4f);
			}
			switch (CurrentPhase) {
				case Phase.Intro:
					IntroEffects(t, upper);
					break;
				case Phase.Loop:
					if (Once(LiftTicks)) {
						SoundEngine.PlaySound(WhistleSound with { Pitch = 0.4f }, NPC.Center);
						Lids(upper, 6, 4f);
					}
					if (Once(LoopTelegraph)) {
						SoundEngine.PlaySound(SoundID.Item71 with { Pitch = -0.3f, Volume = 0.7f }, NPC.Center);                     // the arm goes out
					}
					break;
				case Phase.Whistle:
					if (Once(LiftTicks) || Once(WavePass2 - 10)) {
						SoundEngine.PlaySound(WhistleSound with { Pitch = 0.75f, Volume = 0.85f }, NPC.Center);   // the long shriek
						Lids(upper, 10, 5f);
						Punch(NPC.Center, Vector2.UnitY, 3f, 24, "Cogpunk:ConductorWhistle");
					}
					break;
				case Phase.Leaving:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.NPCDeath6 with { Pitch = 0.2f, Volume = 0.6f }, NPC.Center);
					}
					Burn(t / (float)LeaveTicks);
					break;
				case Phase.PhaseShift:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item8 with { Pitch = 0.35f, Volume = 0.75f }, NPC.Center);
					}
					if (Once(PhaseShiftFade + 1)) {
						SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.2f, Volume = 0.85f }, NPC.Center);
					}
					Burn(1f - Fade);
					break;
				case Phase.Dying:
					DeathEffects(t, upper);
					break;
			}
		}

		/// <summary>Licks of ghost fire off the line that eats him, <paramref name="gone"/> 0-1 of the way up.</summary>
		private void Burn(float gone) {
			if (gone <= 0.02f || gone >= 0.98f) {
				return;
			}
			for (int k = 0; k < 3; k++) {
				float up = MathHelper.Clamp(gone * 1.25f - 0.15f + Main.rand.NextFloat(-0.12f, 0.12f), 0f, 1f);
				GhostFire.Wisp(GhostFire.Plane.Front, RigOrigin + new Vector2(Main.rand.NextFloat(-28f, 28f), R.BodyTop * up), new Vector2(Main.rand.NextFloat(-0.5f, 0.5f), -Main.rand.NextFloat(0.8f, 2f)), Main.rand.Next(16, 28));
			}
		}

		/// <summary>His eyes, his lantern, his jet light the town; ghost fire gets loose from them, more of it as he is angrier.</summary>
		private void GhostLight(int upper) {
			if (Fade <= 0f || Hidden) {
				return;
			}
			bool cold = CurrentPhase == Phase.Dying && Timer > FallTicks && Timer < SaluteFrom + 6;
			float k = Fade * (cold ? 0.2f : Furious ? 1.4f : 1f);
			Vector2 eye = Seen(R.EyeAtX, R.EyeAtY, upper), glass = Seen(R.LanternAtX, R.LanternAtY, upper);
			Lighting.AddLight(eye, 0.15f * k, 0.45f * k, 0.35f * k);
			float flare = throwTick >= 0 && throwTick <= ThrowWindup + 6 ? 1f + throwTick / (float)ThrowWindup : 1f;   // the attack's glow
			Lighting.AddLight(glass, 0.2f * k * flare, 0.6f * k * flare, 0.45f * k * flare);
			Lighting.AddLight(RigOrigin + new Vector2(0f, 8f), 0.12f * k, 0.42f * k, 0.30f * k);
			if (cold || Fade < 1f) {
				return;
			}
			if ((Enraged || Furious) && Main.rand.NextBool(Furious ? 2 : 4)) {
				GhostFire.Wisp(GhostFire.Plane.Front, Main.rand.NextBool() ? eye : Seen(R.FarEyeAtX, R.FarEyeAtY, upper), new Vector2(NPC.velocity.X * 0.35f, -Main.rand.NextFloat(0.6f, 1.4f)), Main.rand.Next(14, 22));
			}
			if (Main.rand.NextBool(16)) {
				GhostFire.Wisp(GhostFire.Plane.Front, glass + new Vector2(Main.rand.NextFloat(-8f, 8f), -16f), new Vector2(NPC.velocity.X * 0.3f, -Main.rand.NextFloat(0.4f, 1f)), Main.rand.Next(16, 26));
			}
		}

		/// <summary>The soot under his bell, thrown back as he floats; a breath of it out of a stack when its lid claps.</summary>
		private void Smoke(int upper) {
			int every = CurrentPhase == Phase.Dying ? 7 : Furious ? 2 : 3;
			bool there = CurrentPhase switch {
				Phase.Intro => Timer >= FadeTicks * 0.7f,
				Phase.PhaseShift => Timer < 5 || Timer >= PhaseShiftTicks - 5,
				Phase.Leaving => Timer < LeaveTicks / 2,
				Phase.Dying => Timer < PickupTick,
				_ => true,
			};
			if (!there) {
				return;
			}
			if (lowerClock % every == 0) {
				int shift = R.BellShift[Math.Clamp(LowerSet, 0, R.BellShift.Length - 1)];
				Vector2 mouth = RigOrigin + new Vector2((Flip ? -shift : shift) + Main.rand.NextFloat(-7f, 7f), 14f);
				GhostFire.Soot(GhostFire.Plane.Behind, mouth, new Vector2(Main.rand.NextFloat(-0.6f, 0.6f) + (Flip ? -shift : shift) * 0.16f, Main.rand.NextFloat(2.5f, 3.4f)) + NPC.velocity * 0.4f, Main.rand.Next(42, 56));
			}
			bool loud = upper >= R.Blow && upper < R.Blow + R.BlowFrames || upper >= R.Points && upper < R.Points + R.PointsFrames || upper >= R.Burst + 7 && upper < R.Burst + 14;
			int phase = LowerPhase;
			if (loud && lowerClock % 3 == 0) {
				Lids(upper, 1, 3.4f);
			}
			else if (!loud && lowerClock % LowerTicks == 0 && phase is 4 or 12 && Fade >= 1f && CurrentPhase != Phase.Dying) {
				bool one = phase == 4;
				Vector2 lid = one ? Seen(R.LidAtX, R.LidAtY, upper) : Seen(R.FarLidAtX, R.FarLidAtY, upper);
				GhostFire.Soot(GhostFire.Plane.Behind, lid, new Vector2(NPC.velocity.X * 0.3f, -1.4f), 34);
			}
		}

		/// <summary>Both stacks blow: soot with ghost fire in it.</summary>
		private void Lids(int upper, int count, float speed) {
			for (int k = 0; k < count; k++) {
				for (int s = 0; s < 2; s++) {
					Vector2 lid = s == 0 ? Seen(R.LidAtX, R.LidAtY, upper) : Seen(R.FarLidAtX, R.FarLidAtY, upper);
					float out_ = s == 0 == Flip ? 1f : -1f;
					Vector2 way = new(out_ * Main.rand.NextFloat(0.2f, 0.9f), -speed * Main.rand.NextFloat(0.6f, 1.1f));
					GhostFire.Soot(GhostFire.Plane.Behind, lid, way + NPC.velocity * 0.4f, Main.rand.Next(34, 50));
					if (Main.rand.NextBool(2)) {
						GhostFire.Wisp(GhostFire.Plane.Front, lid, way * 1.1f + NPC.velocity * 0.4f, Main.rand.Next(16, 28));
					}
				}
			}
		}

		/// <summary>Fire out of his jaw and his stacks, all round.</summary>
		private void Blast(int upper, int count) {
			Vector2 jaw = Seen(R.JawAtX, R.JawAtY, upper);
			for (int k = 0; k < count; k++) {
				Vector2 way = (MathHelper.TwoPi * k / count).ToRotationVector2() * Main.rand.NextFloat(2.5f, 6f);
				GhostFire.Wisp(GhostFire.Plane.Front, jaw + way * 2f, way, Main.rand.Next(20, 34));
				GhostFire.Spark(GhostFire.Plane.Front, jaw, way * 1.5f, Main.rand.Next(16, 30));
			}
			Lids(upper, 8, 6f);
		}

		private static void Mist(Vector2 at, int count) {
			for (int i = 0; i < count; i++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(8f), 16, 16, DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), Main.rand.NextFloat(0.2f, 1.2f));
					d.scale = Main.rand.NextFloat(0.8f, 1.3f);
				}
			}
		}

		private void IntroEffects(int t, int upper) {
			float lockAmount = CameraLock(Main.LocalPlayer);
			if (lockAmount > 0f) {
				CinematicCamera.Request(CameraFocus, lockAmount);
			}
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.NPCDeath6 with { Pitch = -0.5f }, NPC.Center);          // a wail out of the dark
			}
			if (t < FadeTicks) {
				Burn(1f - Fade);
			}
			if (TitleShown == 0f && t >= TitleTick && lockAmount > 0f) {
				TitleShown = 1f;
				BossTitleSystem.Show(DisplayName, epithet, TitleHoldTicks);
			}
			if (Once(TipRaise)) {                                        // the cap is off, and the fire stands out of him
				SoundEngine.PlaySound(WhistleSound with { Pitch = 0.3f }, NPC.Center);
				Lids(upper, 8, 4.5f);
				Punch(NPC.Center, Vector2.UnitX, 4f, 30, "Cogpunk:ConductorIntro");
			}
			int k = Math.Clamp(upper, 0, R.CrownAtY.Length - 1);
			if (R.CrownAtY[k] > -400 && t % 2 == 0) {
				GhostFire.Wisp(GhostFire.Plane.Front, Seen(R.CrownAtX, R.CrownAtY, upper) + new Vector2(Main.rand.NextFloat(-9f, 9f), -6f), new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), -Main.rand.NextFloat(1f, 2.2f)), Main.rand.Next(16, 28));
			}
		}

		private void DeathEffects(int t, int upper) {
			float lockAmount = CameraLock(Main.LocalPlayer);
			if (lockAmount > 0f) {
				CinematicCamera.Request(CameraFocus, lockAmount);
			}
			if (Once(1)) {
				SoundEngine.PlaySound(SoundID.NPCDeath6 with { Pitch = -0.3f }, NPC.Center);
				Blast(upper, 18);
			}
			if (Once(FallTicks)) {
				SoundEngine.PlaySound(SoundID.Item13 with { Pitch = -0.6f }, NPC.Center);              // the lantern goes out
				for (int k = 0; k < 6; k++) {
					GhostFire.Wisp(GhostFire.Plane.Front, Seen(R.LanternAtX, R.LanternAtY, upper), new Vector2(Main.rand.NextFloat(-0.5f, 0.5f), -Main.rand.NextFloat(0.8f, 1.8f)), Main.rand.Next(24, 38));
				}
			}
			if (Once(FarewellTick)) {
				SoundEngine.PlaySound(WhistleSound with { Pitch = 0.2f, Volume = 0.8f }, NPC.Center);  // the last train's whistle, far off
			}
			if (Once(PickupTick)) {
				// the last train hits him: he explodes in tiny bits
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.2f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.NPCDeath14 with { Pitch = -0.4f }, NPC.Center);
				Punch(NPC.Center, Vector2.UnitX, 9f, 45, "Cogpunk:ConductorPickup");
				Explode();
				Mist(NPC.Center, 30);
			}
		}

		/// <summary>The explosion as the last train hits him: <see cref="DeathBits"/> tiny pieces of him (brass, coat, plate, a wisp, a tooth, a bolt) thrown out the way the
		/// train runs, his cap, his head, his coat, his lantern and his turbine among them, a burst of ghost fire. Gore and dust on clients only (vanilla caps both: at the
		/// cap the rest are refused).</summary>
		private void Explode() {
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			float push = Side >= 0f ? -1f : 1f;                // the train runs from his side across him
			Vector2 centre = NPC.Center;
			for (int k = 0; k < 34; k++) {
				Vector2 way = Main.rand.NextVector2Circular(8f, 6f) + new Vector2(push * 4f, -1f);
				GhostFire.Wisp(GhostFire.Plane.Front, centre + Main.rand.NextVector2Circular(24f, 60f), way, Main.rand.Next(24, 44));
				GhostFire.Spark(GhostFire.Plane.Front, centre, way * 1.6f, Main.rand.Next(20, 40));
			}
			for (int k = 0; k < DeathBits; k++) {
				if (Mod.TryFind("CursedConductor_Bit" + (k % R.Bits), out ModGore bit)) {
					Vector2 at = centre + Main.rand.NextVector2Circular(NPC.width * 0.5f, NPC.height * 0.5f);
					Vector2 v = Main.rand.NextVector2Circular(6f, 6f) + new Vector2(push * Main.rand.NextFloat(3f, 9f), -Main.rand.NextFloat(1f, 4f));
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), at, v, bit.Type, out _);
				}
			}
			for (int k = 0; k < ShellGores.Length; k++) {
				if (Mod.TryFind(ShellGores[k], out ModGore gore)) {
					Vector2 v = new(push * Main.rand.NextFloat(4f, 8f), -Main.rand.NextFloat(3f, 6f));
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), centre + new Vector2(0f, NPC.height * (-0.42f + 0.2f * k)), v, gore.Type, out _);
				}
			}
			for (int i = 0; i < 24; i++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.Smoke : DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(7f, 7f) + new Vector2(push * 3f, 0f);
					d.scale = Main.rand.NextFloat(1.1f, 1.8f);
				}
			}
		}

		private static readonly string[] ShellGores = { "CursedConductor_GoreCap", "CursedConductor_GoreHead", "CursedConductor_GoreCoat", "CursedConductor_GoreLantern", "CursedConductor_GoreTurbine" };

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 3; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i == 0 ? DustID.CursedTorch : DustID.Iron, out _);
			}
		}
	}
}
