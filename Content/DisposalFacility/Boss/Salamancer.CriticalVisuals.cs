using System;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using R = Cogpunk.Content.DisposalFacility.Boss.SalamancerRigData;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer's last charge as it is seen and heard (0.77.0, user: "ensure a very cool effect for this attack"; 0.78.0, user: "compare it with "XG-07 Mars" boss
	/// from the "wrath of the gods" mod and update it to reach similar levels of quality"); clients, nothing here decides anything.
	/// <list type="number">
	/// <item>Everything in her goes out, the hall's light with it; behind her the sign of what she is, faint, begins to turn (<see cref="trefoil"/>).</item>
	/// <item>Plate by plate it comes back. Light is torn out of the whole hall into a small sun over her open mouth (<see cref="SalamancerOmega.Sun"/>): in streaks that
	/// spiral in, in rings that close, in bolts off the walls and the ceiling; three electrons go round it, behind it and before it; the air itself is drawn in (<see
	/// cref="SalamancerHaze"/>); the floor splits and glows under her, its splinters rise and hang; a counter ticks, faster and faster.</item>
	/// <item>In the last instants the sun falls in on itself, to a point: no sound, no light but that; and time all but stops for everyone who is there (0.79.0, user: "add a brief
	/// slom mo before the omega laser comes out"). A hair of light goes up from it.</item>
	/// <item>Then the beam (<see cref="SalamancerOmega.Beam"/>), as wide as she is long: it opens along that hair, its front climbing it, through ceiling and ice; bolts leap off
	/// its rims, the ceiling drips fire where it goes through, and a wall of bent light runs out along the hall and leaves nobody. The camera of whoever it took shows them
	/// what did it. It closes to the hair again, and goes out.</item>
	/// </list>
	/// <para>Everything is in fixed arrays, moved once a tick; a line is one stretched pixel. Reduce Flashing halves the dark, the white and the bending and stills what flickers.</para>
	/// </summary>
	public partial class Salamancer
	{
		private static Asset<Texture2D> trefoil, split;
		private const int TrefoilFrames = 6, SplitFrames = 5;
		/// <summary>Half the beam's width (px), how fast its front climbs (px a tick), how many ticks before it the hair of light goes up, and how long it takes to close.</summary>
		private const float BeamHalf = 124f, BeamClimb = 118f;
		private const int PilotTicks = 7, CloseTicks = 26;

		/// <summary>A streak of light on its way into her sun: where from, how it bends, how long it takes, how old it is.</summary>
		private struct Streak
		{
			public float Angle, Far, Bend;
			public short Life, Age;
		}

		/// <summary>A piece of the hall: of the floor, that rises and hangs (<see cref="Hang"/>, how high), or of the ceiling, burning, that falls (<see cref="Falls"/>).</summary>
		private struct Splinter
		{
			public Vector2 At, Speed;
			public float Hang;
			public byte Size;
			public bool Falls;
		}

		/// <summary>A bolt from one place to another; it writhes for as long as it lives.</summary>
		private struct Bolt
		{
			public Vector2 From, To;
			public int Seed;
			public float Thick;
			public short Life, Age;
		}

		private const int MaxStreaks = 84, MaxSplinters = 44, MaxRings = 4, MaxBolts = 30;
		private Streak[] streaks;                                  // made when they are first needed, on clients alone
		private Splinter[] splinters;
		private Bolt[] bolts;
		private short[] closing;                                   // the rings on their way in: their age, 0 for none
		private int nextRing, nextBolt;
		private const int RingTicks = 32;

		private static void LoadCritical() {
			const string path = "Cogpunk/Content/DisposalFacility/Boss/Critical";
			trefoil = DepthLayers.RequestOptional(path + "Trefoil");
			split = DepthLayers.RequestOptional(path + "Split");
		}

		private static void UnloadCritical() => trefoil = split = null;

		private static bool Calm => CogpunkClientConfig.Instance?.ReduceFlashing == true;

		/// <summary>How much of her own light she has: it all goes out as it begins, and is back long before the end.</summary>
		private float CriticalGlow => Clock < 14f ? 1f - Clock / 14f : MathHelper.Clamp((Clock - 40f) / 90f, 0.06f, 1f);

		/// <summary>The hall darkens as she takes its light; at the very end there is none left; and then there is none but the beam's.</summary>
		private float CriticalDark {
			get {
				float t = Clock;
				if (t >= CriticalTicks) {
					return MathHelper.Clamp((CriticalTicks + CriticalBeam + 20f - t) / 40f, 0f, 1f) * 0.58f;
				}
				float k = Math.Min(1f, t / 26f) * (0.30f + 0.34f * t / CriticalTicks), end = MathHelper.Clamp((t - CriticalTicks + CriticalLast) / 24f, 0f, 1f);
				return MathHelper.Lerp(k, 0.90f, end);
			}
		}

		/// <summary>How wide her sun is, px across: it grows with her charge, and falls in on itself at the end.</summary>
		private float SunWide {
			get {
				float t = Clock;
				if (t >= CriticalTicks || t < 70f) {
					return 0f;
				}
				float grown = 18f + 122f * MathF.Pow((t - 70f) / (CriticalTicks - 70f), 1.25f), fall = MathHelper.Clamp((t - CriticalTicks + 18f) / 12f, 0f, 1f);
				return MathHelper.Lerp(grown, 9f, fall * fall);
			}
		}

		private Vector2 SunAt => Mouth + new Vector2(0f, -(14f + SunWide * 0.5f));

		/// <summary>How far open the beam is, <paramref name="after"/> ticks since it went off: it bursts open wider than it stays, and at the end closes to nothing.</summary>
		private static float BeamOpen(float after) {
			if (after < 0f || after >= CriticalBeam) {
				return 0f;
			}
			float come = after < 6f ? MathHelper.Lerp(0.16f, 1.18f, after / 6f) : after < 18f ? MathHelper.SmoothStep(1.18f, 1f, (after - 6f) / 12f) : 1f;
			float go = MathHelper.Clamp((CriticalBeam - after) / CloseTicks, 0f, 1f);
			return come * go * go * (3f - 2f * go);
		}

		// --- once a tick ---

		private void CriticalMoments(int t) {
			if (Watched && streaks == null) {                         // once, whenever this client first sees her at it
				splinters = new Splinter[MaxSplinters];
				bolts = new Bolt[MaxBolts];
				closing = new short[MaxRings];
				streaks = new Streak[MaxStreaks];
			}
			if (Watched) {
				BendAir(t);
				MoveBolts();
			}
			if (t >= CriticalTicks) {
				BlastMoments(t - CriticalTicks);
				return;
			}
			float level = t / (float)CriticalTicks;
			bool end = t >= CriticalTicks - CriticalLast;
			if (t == 1) {
				SoundEngine.PlaySound(SoundID.NPCHit56 with { Pitch = -1f, Volume = 1f }, Feet);
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = -1f, Volume = 1f }, Feet);
				Shake(6f, 30);
				if (Watched) {
					Array.Clear(streaks);
					Array.Clear(splinters);
					Array.Clear(bolts);
					Array.Clear(closing);
					CombatText.NewText(new Rectangle((int)Feet.X - 60, (int)Feet.Y - 270, 120, 40), Glow, Language.GetTextValue("Mods.Cogpunk.DisposalFacility.CriticalMass"), dramatic: true);
				}
			}
			if (!Watched) {
				return;
			}
			if (t > 30 && !end && t % 40 == 0) {
				SoundEngine.PlaySound(SoundID.Item113 with { Pitch = 0.2f + 0.3f * level, Volume = 0.5f }, Feet);       // the hall's alarm
			}
			int tick = Math.Max(2, 26 - (int)(26f * level));             // a counter
			if (!end && t % tick == 0) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = Main.rand.NextFloat(0.2f, 0.7f), Volume = 0.55f, MaxInstances = 6 }, Main.LocalPlayer.Center);
			}
			int plate = (int)Burning;
			if (!end && plate > (int)(R.Plates * (t - 1f) / CriticalTicks) && plate > 0) {
				newest = plate - 1;
				newestAge = 0;
				SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -1f + 1.5f * level, Volume = 0.5f + 0.4f * level, MaxInstances = 3 }, Feet);
				SoundEngine.PlaySound(Tread with { Pitch = -0.8f, Volume = 0.6f + 0.4f * level }, Feet);
				Shake(2f + 6f * level, 14);
				Motes(PlateAt(plate - 1), 8, 4f, 8f);
			}
			if (t % 15 == 0 && !end && t > 60) {
				Shake(1f + 6f * level * level, 18);
			}
			if (t == CriticalTicks - CriticalLast) {
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = 0.2f, Volume = 1f }, Feet);          // it falls in on itself
			}
			else if (t == CriticalTicks - SlowLead) {                    // time stops, and the music with it
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = -0.8f, Volume = 1f }, Feet);
				if (InFight(Main.LocalPlayer)) {
					SoundMuffle.DipMusic(0.06f);
				}
			}
			else if (t == CriticalTicks - PilotTicks) {
				SoundEngine.PlaySound(SoundID.Item158 with { Pitch = 0.5f, Volume = 1f }, Feet);                       // the hair of light
			}
			Lighting.AddLight(SunAt, 0.7f * level + 0.1f, 1.7f * level + 0.2f, 0.16f);
			MoveStreaks(level, end);
			MoveSplinters(level, end);
			for (int k = 0; k < closing.Length; k++) {
				if (closing[k] > 0 && ++closing[k] > RingTicks) {
					closing[k] = 0;
				}
			}
			if (t > 60 && !end && --nextRing <= 0) {
				nextRing = 46 - (int)(30f * level);
				for (int k = 0; k < closing.Length; k++) {
					if (closing[k] == 0) {
						closing[k] = 1;
						break;
					}
				}
			}
			if (t > 90 && !end && Main.rand.NextFloat() < 0.03f + 0.30f * level * level) {
				BoltIn(level);
			}
			if (CogpunkClientConfig.RollEffect() && Main.rand.NextFloat() < 0.15f + 0.5f * level && SafeSpawn.TryNewDust(new Vector2(Main.LocalPlayer.Center.X + Main.rand.NextFloat(-700f, 700f), Ceiling + 20f), 8, 4, DustID.Stone, out Dust grit)) {
				grit.velocity = new Vector2(0f, Main.rand.NextFloat(1f, 4f));      // the ceiling won't bear it much longer
			}
		}

		/// <summary>The underside of what is over her (world px).</summary>
		private float Ceiling => FacilitySystem.InHall(NPC.Center, 8) ? FacilitySystem.Hall.Top * 16f : Feet.Y - 520f;

		/// <summary>What the air does this tick (<see cref="SalamancerHaze"/>).</summary>
		private void BendAir(int t) {
			float after = t - CriticalTicks, level = Math.Min(1f, t / (float)CriticalTicks);
			if (after >= CriticalBeam + 10) {
				return;
			}
			bool end = t >= CriticalTicks - CriticalLast;
			float draw = after >= 0f ? 0f : end ? MathHelper.Lerp(0.72f, 1f, (after + CriticalLast) / CriticalLast) : t < 70 ? 0f : 0.06f + 0.62f * level * level;
			Vector2 sun = SunAt;
			SalamancerHaze.Request(new Vector4(sun.X, sun.Y, 230f + 330f * level, draw), new Vector4(sun.X, sun.Y, (after + 1f) * CriticalWave * 0.55f, after < 0f ? 0f : 1f - after / 44f),
				new Vector4(Mouth.X, Mouth.Y, BeamHalf * BeamOpen(after), 0.85f * Math.Min(1f, BeamOpen(after))));
		}

		private void MoveStreaks(float level, bool end) {
			int want = end ? 0 : 12 + (int)(MaxStreaks * level * 0.95f), on = 0;
			for (int k = 0; k < streaks.Length; k++) {
				ref Streak s = ref streaks[k];
				if (s.Life > 0 && ++s.Age >= s.Life) {
					s.Life = 0;
				}
				if (s.Life > 0) {
					on++;
				}
				else if (on < want && Timer > 24f && Main.rand.NextBool(3)) {
					s = new Streak { Angle = Main.rand.NextFloat(MathHelper.TwoPi), Far = Main.rand.NextFloat(240f, 820f), Bend = Main.rand.NextFloat(0.6f, 1.5f), Life = (short)(Main.rand.Next(34, 62) - (int)(16f * level)) };
					on++;
				}
			}
		}

		private void MoveSplinters(float level, bool end) {
			for (int k = 0; k < splinters.Length; k++) {
				ref Splinter s = ref splinters[k];
				if (s.Size == 0) {
					if (!end && k < 6 + (int)(34 * level) && Main.rand.NextBool(12)) {
						s = new Splinter { At = Feet + new Vector2(Main.rand.NextFloat(-230f, 230f), -2f), Speed = new Vector2(0f, -Main.rand.NextFloat(0.6f, 2.2f)), Hang = Main.rand.NextFloat(24f, 210f), Size = (byte)Main.rand.Next(1, 4) };
					}
					continue;
				}
				if (end) {
					s.Speed = Vector2.Lerp(s.Speed, (SunAt - s.At).SafeNormalize(Vector2.Zero) * 9f, 0.12f);         // even they go in
					if (Vector2.DistanceSquared(s.At, SunAt) < 20f * 20f) {
						s.Size = 0;
					}
				}
				else if (Feet.Y - s.At.Y > s.Hang) {
					s.Speed.Y += (MathF.Sin(Timer * 0.09f + k) * 0.35f - s.Speed.Y) * 0.12f;
				}
				s.At += s.Speed;
			}
		}

		/// <summary>Those the beam has torn out of the ceiling: they fall, and are gone on the floor.</summary>
		private void DropSplinters(bool more) {
			float ceiling = Ceiling;
			for (int k = 0; k < splinters.Length; k++) {
				ref Splinter s = ref splinters[k];
				if (s.Size > 0 && !s.Falls) {
					s.Size = 0;                                       // the ones that hung went with the sun
				}
				if (s.Size == 0) {
					if (more && Main.rand.NextBool(26)) {
						float side = Main.rand.NextBool() ? 1f : -1f;
						s = new Splinter { At = new Vector2(Mouth.X + side * Main.rand.NextFloat(BeamHalf * 0.9f, BeamHalf + 70f), ceiling + 4f), Speed = new Vector2(side * Main.rand.NextFloat(0.4f, 4f), Main.rand.NextFloat(0f, 2f)), Size = (byte)Main.rand.Next(1, 5), Falls = true };
					}
					continue;
				}
				s.Speed.Y = Math.Min(s.Speed.Y + 0.34f, 13f);
				s.At += s.Speed;
				if (s.At.Y >= Feet.Y - 4f) {
					Motes(s.At, 1, 1.6f, 2f);
					s.Size = 0;
				}
			}
		}

		// --- the bolts ---

		private void AddBolt(Vector2 from, Vector2 to, int life, float thick) {
			bolts[nextBolt] = new Bolt { From = from, To = to, Seed = Main.rand.Next(1, 9999), Thick = thick, Life = (short)life, Age = 0 };
			nextBolt = (nextBolt + 1) % bolts.Length;
		}

		private void MoveBolts() {
			for (int k = 0; k < bolts.Length; k++) {
				if (bolts[k].Life > 0 && ++bolts[k].Age > bolts[k].Life) {
					bolts[k].Life = 0;
				}
			}
		}

		/// <summary>From somewhere in the hall into her sun.</summary>
		private void BoltIn(float level) {
			Vector2 sun = SunAt, way = Main.rand.NextVector2CircularEdge(1f, 1f);
			float far = Main.rand.NextFloat(170f, 330f + 330f * level), floor = Feet.Y - 2f, ceiling = Ceiling;
			Vector2 from = sun + way * far;
			from.Y = MathHelper.Clamp(from.Y, ceiling, floor);        // off the ceiling, off the floor, or out of the air
			AddBolt(from, sun + way * SunWide * 0.42f, Main.rand.Next(6, 13), 2f + 2f * level);
			if (Main.rand.NextBool(3)) {
				SoundEngine.PlaySound(SoundID.DD2_LightningAuraZap with { Pitch = 0.2f * level, Volume = 0.35f + 0.3f * level, MaxInstances = 4 }, from);
			}
			Motes(from, 2, 2f, 4f);
		}

		/// <summary>Off the beam's rim: most of them short, now and then a long one.</summary>
		private void BoltOut(float half) {
			float side = Main.rand.NextBool() ? 1f : -1f, long0 = 36f + 330f * MathF.Pow(Main.rand.NextFloat(), 3.4f);
			Vector2 from = new(Mouth.X + side * half * 0.97f, Mouth.Y - Main.rand.NextFloat(70f, 700f));
			AddBolt(from, from + new Vector2(side * long0, Main.rand.NextFloat(-0.7f, 0.5f) * long0), Main.rand.Next(5, 12), 2f + long0 * 0.008f);
		}

		private void BlastMoments(int t) {
			if (t == 0) {
				SoundEngine.PlaySound(SoundID.Zombie104 with { Pitch = -0.5f, Volume = 1f }, Feet);
				SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -1f, Volume = 1f }, Feet);
				SoundEngine.PlaySound(SoundID.Item122 with { Pitch = -0.8f, Volume = 1f }, Feet);
				SoundEngine.PlaySound(SoundID.Thunder with { Pitch = -0.5f, Volume = 1f, Type = SoundType.Sound }, Feet);
				Shake(28f, 90);
				Leave(Cracks, Feet);
				Leave(Landing, Feet);
				if (Watched) {
					ScreenFlash.Flash(26);
				}
			}
			if (!Watched) {
				return;
			}
			CinematicCamera.Request(Feet - new Vector2(0f, 190f + 120f * MathHelper.SmoothStep(0f, 1f, MathHelper.Clamp(t / 40f, 0f, 1f))), InFight(Main.LocalPlayer) || Main.LocalPlayer.dead ? CinematicCamera.Envelope(t, CriticalBeam + 30, 10f, 30f) : 0f);
			float open = BeamOpen(t);
			DropSplinters(t is > 2 and < CriticalBeam - 20);
			if (t < CriticalBeam) {
				if (t % 6 == 0) {
					Shake(4f + 8f * open * (1f - 0.5f * t / CriticalBeam), 10);
				}
				if (t is 34 or 68 or 102) {                              // it goes on
					SoundEngine.PlaySound(SoundID.Zombie104 with { Pitch = -0.7f, Volume = 0.7f }, Feet);
					SoundEngine.PlaySound(SoundID.DD2_BetsyFlameBreath with { Pitch = -0.6f, Volume = 1f }, Feet);
				}
				for (float y = 0f; y < 960f; y += 64f) {
					Lighting.AddLight(Mouth - new Vector2(0f, y), 1.1f * open, 2.2f * open, 0.6f * open);
				}
				for (int side = -1; side <= 1; side += 2) {              // it lights the hall to both sides, and the floor
					Lighting.AddLight(Mouth + new Vector2(side * 190f, -60f), 0.6f * open, 1.3f * open, 0.3f * open);
					Lighting.AddLight(Feet + new Vector2(side * 260f, -40f), 0.4f * open, 0.9f * open, 0.2f * open);
				}
				for (int k = 0; k < 5 && CogpunkClientConfig.RollEffect(); k++) {
					float side = Main.rand.NextBool() ? 1f : -1f;
					SludgeSystem.Mote(Mouth + new Vector2(side * Main.rand.NextFloat(BeamHalf * open, BeamHalf * open + 46f), -Main.rand.NextFloat(30f, 640f)), new Vector2(side * Main.rand.NextFloat(0.5f, 3.5f), -Main.rand.NextFloat(5f, 14f)));
				}
				if (t > 3 && open > 0.5f && CogpunkClientConfig.RollEffect()) {
					BoltOut(BeamHalf * open);
					if (Main.rand.NextBool()) {
						BoltOut(BeamHalf * open);
					}
				}
				if (t % 4 == 0) {
					Grit(Feet, 210f, 5, 7f);
				}
			}
			else if (t % 3 == 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Mouth - new Vector2(8f, 6f), 16, 8, DustID.Smoke, out Dust d)) {
				d.velocity = new Vector2(Main.rand.NextFloat(-0.8f, 0.8f), -Main.rand.NextFloat(0.8f, 2.4f));
				d.scale = Main.rand.NextFloat(1.3f, 2.1f);
				d.noGravity = true;
			}
			if (t > 4 && t < CriticalBeam + 60 && Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {       // the ceiling drips where it went through
				SludgeSystem.Mote(new Vector2(Mouth.X + Main.rand.NextFloatDirection() * (BeamHalf + 16f), Ceiling + 6f), new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(2f, 6f)));
			}
		}

		// --- drawing ---

		/// <summary>One stretched pixel from <paramref name="a"/> to <paramref name="b"/> (screen), added to what is there.</summary>
		private static void Line(SpriteBatch sb, Vector2 a, Vector2 b, float thick, Color colour) {
			Vector2 d = b - a;
			float long0 = d.Length();
			if (long0 > 0.5f && long0 < 4000f) {
				sb.Draw(TextureAssets.MagicPixel.Value, a, new Rectangle(0, 0, 1, 1), colour, d.ToRotation(), new Vector2(0f, 0.5f), new Vector2(long0 + 1f, thick), SpriteEffects.None, 0f);
			}
		}

		private static void Ring(SpriteBatch sb, Vector2 middle, float radius, float thick, Color colour, int pieces, float squash = 1f, float turn = 0f) {
			Vector2 last = middle + new Vector2(MathF.Cos(turn) * radius, MathF.Sin(turn) * radius * squash);
			for (int k = 1; k <= pieces; k++) {
				float a = turn + MathHelper.TwoPi * k / pieces;
				Vector2 next = middle + new Vector2(MathF.Cos(a) * radius, MathF.Sin(a) * radius * squash);
				Line(sb, last, next, thick, colour);
				last = next;
			}
		}

		private static Vector2 Even(Vector2 at) => new(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);

		/// <summary>Behind her: the sign, the split floor, what is torn out of the hall.</summary>
		private void DrawCriticalBehind(SpriteBatch sb, Vector2 screenPos) {
			float t = Clock, level = Math.Min(1f, t / CriticalTicks), after = t - CriticalTicks;
			float fade = after < 0f ? Math.Min(1f, t / 40f) : MathHelper.Clamp(1f - after / 30f, 0f, 1f);
			if (trefoil?.IsLoaded == true && fade > 0f) {
				int high = trefoil.Height() / TrefoilFrames;
				float turned = t * t * 0.00042f + t * 0.03f;           // slowly at first
				Rectangle source = new(0, (int)turned % TrefoilFrames * high, trefoil.Width(), high - 2);
				float beat = Calm ? 0.8f : 0.7f + 0.3f * MathF.Sin(t * (0.07f + 0.30f * level * level));
				sb.Draw(trefoil.Value, Even(Feet - new Vector2(0f, 190f) - screenPos), source, new Color(255, 255, 255, 0) * ((0.14f + 0.40f * level) * beat * fade), 0f, source.Size() * 0.5f, 1f, SpriteEffects.None, 0f);
			}
			if (split?.IsLoaded == true) {
				int high = split.Height() / SplitFrames, frame = Math.Clamp((int)(level * SplitFrames), 0, SplitFrames - 1);
				float hot = after < 0f ? Math.Min(1f, t / 60f) : MathHelper.Clamp(1f - (after - CriticalBeam) / CriticalRest, 0f, 1f);
				sb.Draw(split.Value, Even(Feet - screenPos) + new Vector2(0f, -2f), new Rectangle(0, frame * high, split.Width(), high - 2), Color.White * hot, 0f, new Vector2(split.Width() * 0.5f, 0f), 1f, SpriteEffects.None, 0f);
			}
			if (streaks == null) {
				return;
			}
			if (after < 0f) {
				Vector2 middle = SunAt;
				for (int k = 0; k < streaks.Length; k++) {
					ref Streak s = ref streaks[k];
					if (s.Life <= 0) {
						continue;
					}
					float p = s.Age / (float)s.Life;
					Color colour = new Color(120 + (int)(100f * p), 240, 40, 0) * (0.25f + 0.65f * p);
					Vector2 head = Along(in s, p, middle) - screenPos;
					for (int n = 1; n <= 3; n++) {                      // thick and bright at its head, a hair at its end
						Vector2 tail = Along(in s, Math.Max(0f, p - 0.035f * n), middle) - screenPos;
						Line(sb, tail, head, n == 1 ? (p > 0.5f ? 4f : 3f) : n == 2 ? 2f : 1f, colour * (n == 1 ? 1f : n == 2 ? 0.7f : 0.45f));
						head = tail;
					}
				}
				for (int k = 0; k < closing.Length; k++) {
					if (closing[k] > 0) {
						float p = closing[k] / (float)RingTicks, r = MathHelper.Lerp(430f, SunWide * 0.5f, p * p);
						Ring(sb, middle - screenPos, r, 2f + 2f * p, new Color(110, 230, 20, 0) * (0.08f + 0.42f * p), 56);
					}
				}
			}
			Texture2D px = TextureAssets.MagicPixel.Value;
			for (int k = 0; k < splinters.Length; k++) {
				ref Splinter s = ref splinters[k];
				if (s.Size > 0) {
					Vector2 at = Even(s.At - screenPos);
					int size = 2 + s.Size * 2;
					if (s.Falls) {                                       // it burns as it falls
						Line(sb, at + new Vector2(size * 0.5f), at + new Vector2(size * 0.5f) - s.Speed * 3.5f, size * 0.6f, new Color(90, 220, 10, 0) * 0.45f);
					}
					sb.Draw(px, new Rectangle((int)at.X, (int)at.Y, size, size), new Rectangle(0, 0, 1, 1), new Color(24, 34, 30));
					sb.Draw(px, new Rectangle((int)at.X, (int)at.Y, size - 2, size - 2), new Rectangle(0, 0, 1, 1), Color.Lerp(new Color(64, 84, 74), Glow, s.Falls ? 0.75f : 0.5f * level));
				}
			}
		}

		/// <summary>Where a streak is, <paramref name="p"/> of the way: round, and in, faster and faster.</summary>
		private static Vector2 Along(in Streak s, float p, Vector2 middle) {
			float a = s.Angle + s.Bend * p * p, r = s.Far * (1f - p * p * (0.6f + 0.4f * p));
			return middle + new Vector2(MathF.Cos(a), MathF.Sin(a) * 0.85f) * r;
		}

		/// <summary>Over her: the sparks between her plates, the bolts, the sun and what goes round it; and then the beam.</summary>
		private void DrawCriticalFront(SpriteBatch sb, Vector2 screenPos) {
			float t = Clock, level = Math.Min(1f, t / CriticalTicks), after = t - CriticalTicks;
			if (after >= -PilotTicks) {
				DrawOmega(sb, screenPos, after);
				if (after >= 0f) {
					return;
				}
			}
			bool end = t >= CriticalTicks - CriticalLast;
			int lit0 = (int)Burning;
			if (!Calm && !end && lit0 > 1 && (int)t % 6 < 4) {
				for (int k = 0; k < 1 + (int)(3f * level); k++) {        // from one plate to another
					int seed = (int)t / 6 * 7 + k * 13;
					Jagged(sb, PlateAt(seed % lit0) - screenPos, PlateAt((seed * 3 + 5) % lit0) - screenPos - new Vector2(0f, 14f), seed, 2f, 1f, branch: false);
				}
			}
			float wide = SunWide;
			if (wide <= 0f) {
				return;
			}
			Vector2 at = SunAt - screenPos;
			at = Even(at) + new Vector2(end || Calm || (int)t / 2 % 2 == 0 ? 0f : 2f * MathF.Round(level), 0f);
			DrawOrbits(sb, at, wide, level, end, front: false);
			DrawBolts(sb, screenPos);
			if (SalamancerOmega.Ready) {
				SalamancerOmega.Sun(sb, at, wide * 0.58f, end ? 1f : level * level, t / 60f);
			}
			else if (halo?.IsLoaded == true) {
				float air = wide * (end ? 2.4f : 3.6f) + 60f;
				sb.Draw(halo.Value, at, null, new Color(90, 220, 10, 0) * (0.45f + 0.45f * level), 0f, halo.Size() * 0.5f, air / halo.Width(), SpriteEffects.None, 0f);
				sb.Draw(halo.Value, at, null, new Color(255, 255, 220, 0), 0f, halo.Size() * 0.5f, wide * 1.6f / halo.Width(), SpriteEffects.None, 0f);
			}
			DrawOrbits(sb, at, wide, level, end, front: true);
			if (end) {                                                  // all there is: a cross of light on a point
				float k = (t - CriticalTicks + CriticalLast) / CriticalLast, ray = 40f + 330f * k * k * k;
				for (int n = 0; n < 2; n++) {
					Color colour = new Color(170, 255, 90, 0) * (n == 0 ? 0.45f * k : k);
					float reach = n == 0 ? ray : ray * 0.5f, thick = n == 0 ? 2f : 4f;
					Line(sb, at - new Vector2(reach, 0f), at + new Vector2(reach, 0f), thick, colour);
					Line(sb, at - new Vector2(0f, reach * 0.55f), at + new Vector2(0f, reach * 0.55f), thick, colour);
				}
			}
		}

		/// <summary>Three electrons round her sun, each on a tilted round of its own with its light trailing after it; half of every round is behind the sun.</summary>
		private void DrawOrbits(SpriteBatch sb, Vector2 at, float wide, float level, bool end, bool front) {
			if (level < 0.22f || end) {
				return;
			}
			const int Trail = 14;
			float radius = wide * 0.86f + 26f, come = Math.Min(1f, (level - 0.22f) * 6f), clock = Clock * (0.10f + 0.12f * level);
			Texture2D px = TextureAssets.MagicPixel.Value;
			for (int k = 0; k < 3; k++) {
				float tilt = MathHelper.Pi / 3f * k + 0.35f, turn = clock + k * 2.1f;
				Vector2 u = new(MathF.Cos(tilt) * radius, MathF.Sin(tilt) * radius), v = new(-MathF.Sin(tilt) * radius * 0.36f, MathF.Cos(tilt) * radius * 0.36f);
				Vector2 last = at + u * MathF.Cos(turn) + v * MathF.Sin(turn);
				for (int n = 1; n <= Trail; n++) {
					float a = turn - n * 0.17f;
					Vector2 next = at + u * MathF.Cos(a) + v * MathF.Sin(a);
					if (MathF.Sin(a) > 0f == front) {
						float fade = 1f - n / (float)(Trail + 1);
						Line(sb, last, next, fade > 0.6f ? 4f : 2f, new Color(130, 240, 20, 0) * (come * fade * (front ? 1f : 0.5f)));
					}
					last = next;
				}
				if (MathF.Sin(turn) > 0f == front) {
					Vector2 e = Even(at + u * MathF.Cos(turn) + v * MathF.Sin(turn));
					if (halo?.IsLoaded == true) {
						sb.Draw(halo.Value, e, null, new Color(150, 250, 40, 0) * (0.8f * come), 0f, halo.Size() * 0.5f, 34f / halo.Width(), SpriteEffects.None, 0f);
					}
					sb.Draw(px, new Rectangle((int)e.X - 3, (int)e.Y - 3, 6, 6), new Rectangle(0, 0, 1, 1), new Color(250, 255, 222) * come);
				}
			}
		}

		private void DrawBolts(SpriteBatch sb, Vector2 screenPos) {
			if (bolts == null || Calm) {
				return;
			}
			for (int k = 0; k < bolts.Length; k++) {
				ref Bolt b = ref bolts[k];
				if (b.Life > 0) {
					float p = b.Age / (float)b.Life;
					Jagged(sb, b.From - screenPos, b.To - screenPos, b.Seed + b.Age / 2 * 37, b.Thick, Math.Min(1f, (1f - p) * 2f), branch: true);
				}
			}
		}

		/// <summary>A bolt: a line with corners, the same for as long as its seed; its glow, its white heart, and a twig off it.</summary>
		private static void Jagged(SpriteBatch sb, Vector2 a, Vector2 b, int seed, float thick, float strength, bool branch) {
			const int Pieces = 8;
			Vector2 last = a, d = b - a, side = new Vector2(-d.Y, d.X).SafeNormalize(Vector2.UnitY);
			float swing = Math.Clamp(d.Length() * 0.12f, 6f, 34f);
			for (int k = 1; k <= Pieces; k++) {
				float p = k / (float)Pieces, off = k == Pieces ? 0f : MathF.Sin(seed * 12.9898f + k * 78.233f) * swing * (0.45f + 0.55f * MathF.Sin(p * MathHelper.Pi));
				Vector2 next = Even(a + d * p + side * off);
				float thin = thick * (1f - 0.45f * p);
				Line(sb, last, next, thin * 2.6f + 2f, new Color(60, 190, 8, 0) * (0.42f * strength));
				Line(sb, last, next, thin, new Color(232, 255, 176, 0) * strength);
				if (branch && k == 3 + seed % 3) {                       // a twig, half as long as what is left
					Vector2 twig = next, way = (d * 0.10f + side * (MathF.Sin(seed * 3.7f) > 0f ? 1f : -1f) * swing * 0.8f);
					for (int n = 1; n <= 3; n++) {
						Vector2 tip = Even(twig + way + side * MathF.Sin(seed * 5.1f + n * 31.7f) * swing * 0.3f);
						Line(sb, twig, tip, Math.Max(1f, thin * (0.8f - 0.2f * n)), new Color(170, 250, 80, 0) * (strength * (1f - 0.22f * n)));
						twig = tip;
					}
				}
				last = next;
			}
		}

		/// <summary>The beam, <paramref name="after"/> ticks since it went off (from <see cref="PilotTicks"/> before it: the hair of light), and what it does to the hall.</summary>
		private void DrawOmega(SpriteBatch sb, Vector2 screenPos, float after) {
			Vector2 from = Even(Mouth - screenPos);
			float open = BeamOpen(after);
			float pilot = after < 0f ? (after + PilotTicks + 1f) * 240f : after < 14f || after is > CriticalBeam - 9f and < CriticalBeam + 4f ? 4000f : 0f;
			if (open > 0f || pilot > 0f) {
				if (SalamancerOmega.Ready) {
					SalamancerOmega.Beam(sb, from, BeamHalf, (after + 1f) * BeamClimb, pilot, open, Math.Max(0f, after) / 60f);
				}
				else {                                                  // no shader: plain light, as wide and as long
					float half = Math.Max(3f, BeamHalf * open);
					sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle((int)(from.X - half), -40, (int)(half * 2f), (int)from.Y + 40), new Rectangle(0, 0, 1, 1), new Color(120, 230, 20, 0));
					sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle((int)(from.X - half * 0.6f), -40, (int)(half * 1.2f), (int)from.Y + 40), new Rectangle(0, 0, 1, 1), new Color(250, 255, 222));
				}
			}
			if (after < 0f) {
				return;
			}
			float hole = Math.Min(1f, after / 6f) * MathHelper.Clamp((CriticalBeam + 60f - after) / 60f, 0f, 1f);
			if (hole > 0f && halo?.IsLoaded == true && FacilitySystem.InHall(NPC.Center, 8)) {      // where it goes through the ceiling, white hot, and long red after
				Vector2 at = new(from.X, Ceiling - screenPos.Y);
				sb.Draw(halo.Value, at, null, new Color(90, 220, 20, 0) * (0.85f * hole), 0f, halo.Size() * 0.5f, new Vector2(BeamHalf * 4.4f / halo.Width(), 150f / halo.Height()), SpriteEffects.None, 0f);
				for (int side = -1; side <= 1; side += 2) {
					sb.Draw(halo.Value, at + new Vector2(side * (BeamHalf * Math.Max(0.35f, open) + 6f), 0f), null, new Color(250, 255, 190, 0) * (0.9f * hole), 0f, halo.Size() * 0.5f, new Vector2(96f / halo.Width(), 40f / halo.Height()), SpriteEffects.None, 0f);
				}
			}
			if (open > 0f && halo?.IsLoaded == true) {                    // on the floor, on both sides of her
				sb.Draw(halo.Value, Even(Feet - screenPos), null, new Color(90, 220, 20, 0) * (0.60f * Math.Min(1f, open)), 0f, halo.Size() * 0.5f, new Vector2(1000f / halo.Width(), 120f / halo.Height()), SpriteEffects.None, 0f);
			}
			DrawBolts(sb, screenPos);
			float r = (after + 1f) * CriticalWave;                        // the wall of light that takes them
			if (r < 2600f) {
				Color white = new(235, 255, 190, 0);
				Ring(sb, Feet - new Vector2(0f, 90f) - screenPos, r, Math.Max(4f, 26f - after), white * Math.Max(0.2f, 1f - after / 22f), 96);
				Ring(sb, Feet - new Vector2(0f, 90f) - screenPos, r * 0.86f, Math.Max(2f, 14f - after * 0.5f), Glow * Math.Max(0.1f, 0.7f - after / 30f), 96);
			}
			for (int k = 1; k <= 4; k++) {                              // slower ones after it, along the floor
				float r2 = (after - k * 14f) * 24f;
				if (r2 > 0f && r2 < 1500f) {
					Ring(sb, Feet - new Vector2(0f, 4f) - screenPos, r2, 4f, new Color(120, 230, 30, 0) * (0.55f * (1f - r2 / 1500f)), 56, 0.16f);
				}
			}
		}
	}
}
