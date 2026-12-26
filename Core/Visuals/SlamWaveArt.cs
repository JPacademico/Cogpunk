using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>How a slam's wave looks (<see cref="SlamWave"/>): its size, its colours, what tumbles in it. All lengths in game px.</summary>
	public sealed class SlamWaveLook
	{
		/// <summary>Fire (light, sludge) or the ground itself on the move.</summary>
		public bool Fire { get; init; }
		/// <summary>How high its crest stands, how far its back runs out, how far its lip hangs out over its foot, half the width of the barrel under it.</summary>
		public float High { get; init; }
		public float Back { get; init; }
		public float Lean { get; init; }
		public float Bite { get; init; }
		/// <summary>How torn its edges are, how fast it rolls (turns a second), how much light it gives.</summary>
		public float Torn { get; init; }
		public float Spin { get; init; }
		public float Glow { get; init; }
		/// <summary>Nine colours from its darkest to its brightest; four of what burns in it.</summary>
		public Vector3[] Ramp { get; init; }
		public Vector3[] Hot { get; init; }
		/// <summary>The sheet of what it carries (<c>Assets/Effects</c>; art/effects/make_slam_debris_art.py), its rows, and how many pieces are in it at once.</summary>
		public string Sheet { get; init; }
		public int Kinds { get; init; }
		public int Pieces { get; init; }
		/// <summary>Souls leave it.</summary>
		public bool Souls { get; init; }
		/// <summary>Its light on the world.</summary>
		public Vector3 Light { get; init; }
		public Color Spark { get; init; }
		/// <summary>How far it lifts the ground it runs over.</summary>
		public float Heave { get; init; }

		internal Asset<Texture2D> Pictures;

		/// <summary>Colours of art/palettes/cogpunk.gpl, as the shader takes them.</summary>
		public static Vector3[] Colours(params int[] rgb) {
			Vector3[] made = new Vector3[rgb.Length];
			for (int k = 0; k < rgb.Length; k++) {
				made[k] = new Vector3(rgb[k] >> 16 & 255, rgb[k] >> 8 & 255, rgb[k] & 255) / 255f;
			}
			return made;
		}
	}

	/// <summary>
	/// Draws the waves the bosses' slams send along the ground (0.80.0, user: "improve the design/effects of every wave slam projectyle (trashtr0m, horacio) becouse
	/// currently it is bellow average, ensure cool look"). From the back to the front: the light it has left in the ground's cracks; the ground it is running over,
	/// lifted tile by tile (the real tiles, whatever they are); half of what it carries; the wave (<c>SlamWave.fxc</c>: a breaker with a hooked lip that rolls round
	/// itself); the other half; its light; sparks and souls.
	/// <para>However many waves there are, they are drawn together, when the first of them is asked to draw itself: vanilla's batch is ended and begun again once a frame
	/// (D1), also when a draw throws. Sparks and scars are two fixed pools. Clients only.</para>
	/// </summary>
	public sealed class SlamWaveArt : ModSystem
	{
		private const string Effect0 = "Cogpunk/Assets/Effects/SlamWave";
		public const int MostWaves = 24, MostSparks = 320, MostScars = 160;
		public const int Cell = 36, Ways = 16, SoulFrames = 4, ScarKinds = 3, ScarTicks = 54;
		/// <summary>How far the quad reaches past the wave: behind its back's end, before its lip, over its crest, under the ground.</summary>
		private const int Rear = 40, Fore = 62, Over = 46, Under = 64;

		private struct Spark
		{
			public Vector2 At, Speed;
			public int Life, Full;
			public byte Kind, Row, Turn;                               // 0 a spark, 1 a soul, 2 a piece of what it carried
			public SlamWaveLook Look;
		}

		private struct Scar
		{
			public Vector2 At;
			public int Age;
			public byte Kind;
			public Color Tint;
		}

		private static readonly SlamWave[] waves = new SlamWave[MostWaves];
		private static readonly Spark[] sparks = new Spark[MostSparks];
		private static readonly Scar[] scars = new Scar[MostScars];
		private static int nextSpark, nextScar;
		private static bool drawn;                                 // this frame's waves already are
		private static Asset<Effect> shader;
		private static Asset<Texture2D> noise, souls, cracks;

		public static bool Ready => shader?.IsLoaded == true && noise?.IsLoaded == true;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset(Effect0)) {
				shader = ModContent.Request<Effect>(Effect0);
			}
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
			souls = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SlamSoul");
			cracks = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SlamScar");
		}

		public override void Unload() {
			shader = null;
			noise = souls = cracks = null;
			Array.Clear(waves);
			Array.Clear(sparks);
			Array.Clear(scars);
		}

		public override void OnWorldUnload() {
			Array.Clear(waves);
			Array.Clear(sparks);
			Array.Clear(scars);
		}

		/// <summary>A new frame.</summary>
		public override void ModifyTransformMatrix(ref Terraria.Graphics.SpriteViewMatrix Transform) => drawn = false;

		// --- what the waves throw off (clients) ---

		public static void AddSpark(SlamWaveLook look, Vector2 at, Vector2 speed, int life) => Add(look, at, speed, life, 0, 0);

		public static void AddSoul(SlamWaveLook look, Vector2 at, Vector2 speed, int life) => Add(look, at, speed, life, 1, 0);

		public static void AddPiece(SlamWaveLook look, Vector2 at, Vector2 speed, int life, int row) => Add(look, at, speed, life, 2, row);

		private static void Add(SlamWaveLook look, Vector2 at, Vector2 speed, int life, byte kind, int row) {
			if (Main.dedServ || life <= 0 || !MathSafety.IsFinite(at) || !MathSafety.IsFinite(speed)) {
				return;
			}
			sparks[nextSpark] = new Spark { At = at, Speed = speed, Life = life, Full = life, Kind = kind, Row = (byte)row, Turn = (byte)Main.rand.Next(Ways), Look = look };
			nextSpark = (nextSpark + 1) % MostSparks;
		}

		/// <summary>Light left in the ground at <paramref name="at"/> (its surface).</summary>
		public static void AddScar(Vector2 at, Color tint) {
			if (Main.dedServ || !MathSafety.IsFinite(at)) {
				return;
			}
			scars[nextScar] = new Scar { At = at, Age = 1, Kind = (byte)Main.rand.Next(ScarKinds), Tint = tint };
			nextScar = (nextScar + 1) % MostScars;
		}

		public override void PostUpdateDusts() {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < sparks.Length; k++) {
				ref Spark s = ref sparks[k];
				if (s.Life <= 0) {
					continue;
				}
				s.Life--;
				s.At += s.Speed;
				if (s.Kind == 1) {
					s.Speed *= 0.965f;
					s.Speed.Y -= 0.05f;
				}
				else {
					s.Speed.Y += s.Kind == 2 ? 0.34f : 0.16f;
					s.Speed.X *= 0.985f;
				}
			}
			for (int k = 0; k < scars.Length; k++) {
				ref Scar s = ref scars[k];
				if (s.Age > 0 && ++s.Age > ScarTicks) {
					s.Age = 0;
				}
			}
		}

		// --- drawing ---

		/// <summary>From a wave's own drawing: the first of a frame draws them all.</summary>
		public static void DrawAll(SpriteBatch sb) {
			if (drawn || Main.dedServ) {
				return;
			}
			drawn = true;
			int count = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.ModProjectile is SlamWave wave && wave.Age > 0 && count < waves.Length) {
					Vector2 at = p.Center - Main.screenPosition;
					if (at.X > -400f && at.X < Main.screenWidth + 400f && at.Y > -300f && at.Y < Main.screenHeight + 300f) {
						waves[count++] = wave;
					}
				}
			}
			DrawScars(sb);
			for (int k = 0; k < count; k++) {
				DrawHeave(sb, waves[k]);
				DrawPieces(sb, waves[k], behind: true);
			}
			if (count > 0 && Ready) {
				DrawBodies(sb, count);
			}
			for (int k = 0; k < count; k++) {
				DrawPieces(sb, waves[k], behind: false);
			}
			DrawSparks(sb);
			Array.Clear(waves, 0, count);
		}

		private static void DrawBodies(SpriteBatch sb, int count) {
			Effect fx = shader.Value;
			EffectTechnique fire = fx.Techniques["TideFire"], earth = fx.Techniques["TideEarth"], light = fx.Techniques["TideLight"];
			if (fire == null || earth == null || light == null) {
				return;
			}
			GraphicsDevice device = Main.instance.GraphicsDevice;
			SamplerState before = device.SamplerStates[1];
			bool begun = false;
			sb.End();
			try {
				device.Textures[1] = noise.Value;
				device.SamplerStates[1] = SamplerState.LinearWrap;
				for (int pass = 0; pass < 2; pass++) {
					fx.CurrentTechnique = pass == 0 ? fire : light;
					sb.Begin(SpriteSortMode.Immediate, pass == 0 ? BlendState.AlphaBlend : BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
						Main.GameViewMatrix.TransformationMatrix);
					begun = true;
					for (int k = 0; k < count; k++) {
						SlamWave wave = waves[k];
						SlamWaveLook look = wave.Look;
						if (pass == 0) {
							fx.CurrentTechnique = look.Fire ? fire : earth;
						}
						Rectangle quad = Quad(wave);
						Set(fx, wave, look, quad);
						sb.Draw(TextureAssets.MagicPixel.Value, quad, Color.White);      // the whole of the texture: the shader reads its coordinates
					}
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				device.Textures[1] = null;
				device.SamplerStates[1] = before ?? SamplerState.LinearClamp;
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}

		private static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		private static Rectangle Quad(SlamWave wave) {
			SlamWaveLook look = wave.Look;
			int wide = ((int)(look.Back * 2.6f) + Rear + Fore) / 4 * 4, high = ((int)look.High + Over + Under) / 4 * 4;
			Vector2 foot = wave.Foot - Main.screenPosition;
			int front = (int)Even(foot.X), ground = (int)Even(foot.Y + 2f);
			return new Rectangle(wave.Way > 0 ? front + Fore - wide : front - Fore, ground + Under - high, wide, high);
		}

		private static void Set(Effect fx, SlamWave wave, SlamWaveLook look, Rectangle quad) {
			fx.Parameters["uQuad"]?.SetValue(new Vector2(quad.Width, quad.Height));
			fx.Parameters["uTime"]?.SetValue(wave.Age / 60f);
			fx.Parameters["uSeed"]?.SetValue(wave.Seed);
			fx.Parameters["uFlip"]?.SetValue(wave.Way > 0 ? 0f : 1f);
			fx.Parameters["uFront"]?.SetValue((float)(quad.Width - Fore));
			fx.Parameters["uBase"]?.SetValue((float)Under);
			fx.Parameters["uHigh"]?.SetValue(look.High);
			fx.Parameters["uBack"]?.SetValue(look.Back);
			fx.Parameters["uLean"]?.SetValue(look.Lean);
			fx.Parameters["uBite"]?.SetValue(look.Bite);
			fx.Parameters["uTorn"]?.SetValue(look.Torn);
			fx.Parameters["uSpin"]?.SetValue(look.Spin);
			fx.Parameters["uRise"]?.SetValue(wave.Rise);
			fx.Parameters["uFade"]?.SetValue(wave.Fade);
			fx.Parameters["uGround"]?.SetValue(wave.Behind);
			fx.Parameters["uDip"]?.SetValue(wave.Behind.LengthSquared() > 1f ? 10f : 0f);
			fx.Parameters["uGlow"]?.SetValue(look.Glow);
			fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
			for (int k = 0; k < RampNames.Length && k < look.Ramp.Length; k++) {
				fx.Parameters[RampNames[k]]?.SetValue(look.Ramp[k]);
			}
			for (int k = 0; k < HotNames.Length && k < look.Hot.Length; k++) {
				fx.Parameters[HotNames[k]]?.SetValue(look.Hot[k]);
			}
		}

		private static readonly string[] RampNames = { "uC0", "uC1", "uC2", "uC3", "uC4", "uC5", "uC6", "uC7", "uC8" }, HotNames = { "uE0", "uE1", "uE2", "uE3" };

		/// <summary>The ground it runs over, lifted: a second picture of each tile over the first, broken loose and turned a little (its own paint, frame and light).</summary>
		private static void DrawHeave(SpriteBatch sb, SlamWave wave) {
			SlamWaveLook look = wave.Look;
			float most = look.Heave * Math.Min(1f, wave.Rise) * (1f - wave.Fade);
			if (most < 2f) {
				return;
			}
			Vector2 foot = wave.Foot;
			for (int k = -2; k < 7; k++) {
				int x = (int)MathF.Floor((foot.X - wave.Way * k * 16f) / 16f);
				float behind = (foot.X - (x * 16f + 8f)) * wave.Way;      // px behind its foot
				float share = behind < 0f ? 1f + behind / 34f : MathF.Exp(-behind / 46f);
				float lift = most * share;
				if (share <= 0f || lift < 1.5f || !SlamWave.Surface(x, foot.Y, 4, 4, out int y) || !TileSafety.TryGetTile(x, y, out Tile tile, 1) || !tile.HasTile) {
					continue;
				}
				Texture2D sheet = Main.instance.TilesRenderer.GetTileDrawTexture(tile, x, y);
				Rectangle source = new(tile.TileFrameX, tile.TileFrameY, 16, 16);
				if (sheet == null || source.Right > sheet.Width || source.Bottom > sheet.Height || source.X < 0 || source.Y < 0) {
					continue;
				}
				float turn = wave.Way * ((x & 1) == 0 ? 0.16f : -0.10f) * share * (behind < 0f ? 0.6f : 1f);
				sb.Draw(sheet, new Vector2(x * 16f + 8f, y * 16f + 8f - MathF.Round(lift * 0.5f) * 2f) - Main.screenPosition, source, Lighting.GetColor(x, y - 1), turn, new Vector2(8f), 1f, SpriteEffects.None, 0f);
			}
		}

		/// <summary>Where a piece is, <paramref name="p"/> of the way round (px from the wave's foot, ahead and up): up through the barrel's back wall and over the crest,
		/// then either along the lip, off its end and under again, or down the wave's back into the ground.</summary>
		public static Vector2 Round(SlamWaveLook look, float high, float p, bool thrown) {
			Vector2 ring = new(look.Bite, high * 0.385f), eye = new(look.Lean - look.Bite, high * 0.965f - high * 0.385f * 1.14f);
			Vector2 OnRing(float turned, float far) => eye + new Vector2(MathF.Sin(turned * MathHelper.Pi) * ring.X, MathF.Cos(turned * MathHelper.Pi) * ring.Y) * far;
			if (thrown) {
				if (p < 0.62f) {
					return OnRing(MathHelper.Lerp(-0.84f, 0.56f, p / 0.62f), 1.14f);
				}
				Vector2 tip = OnRing(0.56f, 1.14f);
				if (p < 0.82f) {
					float q = (p - 0.62f) / 0.20f;
					return new Vector2(tip.X + 5f * q, MathHelper.Lerp(tip.Y, 3f, q * q));
				}
				return Vector2.Lerp(new Vector2(tip.X + 5f, 3f), OnRing(-0.84f, 1.14f), (p - 0.82f) / 0.18f);
			}
			if (p < 0.36f) {
				return OnRing(MathHelper.Lerp(-0.84f, -0.14f, p / 0.36f), 1.24f);
			}
			Vector2 top = OnRing(-0.14f, 1.24f);
			float r = (p - 0.36f) / 0.64f, back = r * look.Back * 1.75f;
			return new Vector2(top.X - back, MathHelper.Lerp(top.Y, high * MathF.Exp(-MathF.Pow(back / look.Back, 1.25f)) + 4f, Math.Min(1f, r * 5f)) - 16f * MathHelper.Clamp((r - 0.82f) / 0.18f, 0f, 1f));
		}

		public const int RoundTicks = 46;

		private static void DrawPieces(SpriteBatch sb, SlamWave wave, bool behind) {
			SlamWaveLook look = wave.Look;
			if (look.Pictures?.IsLoaded != true || look.Kinds <= 0 || wave.Rise < 0.35f) {
				return;
			}
			Texture2D sheet = look.Pictures.Value;
			float high = look.High * Math.Min(1f, wave.Rise);
			Vector2 foot = wave.Foot;
			Color light = Color.Lerp(Lighting.GetColor((foot - new Vector2(wave.Way * 20f, 24f)).ToTileCoordinates()), Color.White, 0.40f) * (1f - wave.Fade);
			for (int k = behind ? 0 : 1; k < look.Pieces; k += 2) {
				float p = wave.Age / (float)(RoundTicks + k % 3 * 5) + k * 0.6180340f + wave.Seed;
				int round = (int)p;
				p -= round;
				Vector2 at = Round(look, high, p, k % 5 < 3);
				at.Y += wave.Under(-at.X);
				int row = (k * 5 + round * 3 + (int)(wave.Seed * 97f)) % look.Kinds, way = (int)(p * Ways + k * 3) % Ways;
				if (wave.Way < 0) {
					way = (Ways - way) % Ways;
				}
				Vector2 middle = new Vector2(foot.X + wave.Way * at.X, foot.Y + 2f - at.Y) - Main.screenPosition;
				float shows = Math.Min(Cell, foot.Y + 4f - wave.Under(-at.X) - Main.screenPosition.Y - (middle.Y - Cell * 0.5f));      // what is under the ground isn't seen
				if (shows < 4f) {
					continue;
				}
				sb.Draw(sheet, new Vector2(Even(middle.X - Cell * 0.5f), Even(middle.Y - Cell * 0.5f)), new Rectangle(way * (Cell + 2), row * (Cell + 2), Cell, (int)shows / 2 * 2), light);
			}
		}

		private static void DrawScars(SpriteBatch sb) {
			if (cracks?.IsLoaded != true) {
				return;
			}
			int high = (cracks.Height() + 2) / ScarKinds;
			for (int k = 0; k < scars.Length; k++) {
				ref Scar s = ref scars[k];
				if (s.Age <= 0) {
					continue;
				}
				float left = 1f - s.Age / (float)ScarTicks;
				Color tint = s.Tint * left;
				tint.A = 0;
				sb.Draw(cracks.Value, new Vector2(Even(s.At.X - 16f - Main.screenPosition.X), Even(s.At.Y + 2f - Main.screenPosition.Y)), new Rectangle(0, s.Kind * high, cracks.Width(), high - 2), tint);
			}
		}

		private static void DrawSparks(SpriteBatch sb) {
			Texture2D px = TextureAssets.MagicPixel.Value;
			for (int k = 0; k < sparks.Length; k++) {
				ref Spark s = ref sparks[k];
				if (s.Life <= 0) {
					continue;
				}
				Vector2 at = s.At - Main.screenPosition;
				if (at.X < -40f || at.X > Main.screenWidth + 40f || at.Y < -40f || at.Y > Main.screenHeight + 40f) {
					continue;
				}
				float left = s.Life / (float)s.Full;
				if (s.Kind == 1) {
					if (souls?.IsLoaded == true) {
						int high = (souls.Height() + 2) / SoulFrames, age = s.Full - s.Life;
						Rectangle source = new(0, age / 4 % SoulFrames * high, souls.Width(), high - 2);
						Color shade = new Color(255, 255, 255, 90) * Math.Min(1f, Math.Min(age / 5f, left * 2.2f));
						sb.Draw(souls.Value, new Vector2(Even(at.X), Even(at.Y)), source, shade, 0f, new Vector2(source.Width, source.Height) * 0.5f, 1f, s.Speed.X > 0f ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
					}
				}
				else if (s.Kind == 2) {
					if (s.Look?.Pictures?.IsLoaded == true) {
						int way = (s.Turn + (s.Full - s.Life) / 3) % Ways;
						Color light = Color.Lerp(Lighting.GetColor(s.At.ToTileCoordinates()), Color.White, 0.3f) * Math.Min(1f, left * 3f);
						sb.Draw(s.Look.Pictures.Value, new Vector2(Even(at.X - Cell * 0.5f), Even(at.Y - Cell * 0.5f)), new Rectangle(way * (Cell + 2), s.Row * (Cell + 2), Cell, Cell), light);
					}
				}
				else if (s.Look != null) {
					Color hot = Color.Lerp(s.Look.Spark, Color.White, left * left * 0.7f) * Math.Min(1f, left * 2f);
					hot.A = 0;
					Vector2 way = s.Speed;
					int size = left > 0.5f ? 4 : 2;
					for (int n = 2; n >= 0; n--) {                       // its tail is where it was
						sb.Draw(px, new Rectangle((int)Even(at.X - way.X * n * 0.9f), (int)Even(at.Y - way.Y * n * 0.9f), n == 0 ? size : 2, n == 0 ? size : 2), new Rectangle(0, 0, 1, 1), hot * (1f - n * 0.3f));
					}
				}
			}
		}
	}
}
