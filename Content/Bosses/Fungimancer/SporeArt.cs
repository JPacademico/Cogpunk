using System;
using Cogpunk.Content.Bosses.Fungimancer.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Fungimancer
{
	/// <summary>
	/// How the Fungimancer's magic looks (0.82.0, user: "now improve fungimancer lasers mushroons and explosion visuals ... Also rework/improve the spore mist effect"):
	/// his lasers (<c>PrismBeams.fxc</c>), what blows up (<c>SporeBlast.fxc</c>), the gas of his spores (<c>SporeMist.fxc</c>), and the spores that drift about it all.
	/// <para>However many of his shots there are, they are drawn together when the first of them is asked to draw itself (<see cref="DrawAll"/>): gas, danger circles,
	/// explosions, spores, lasers, each kind in one or two batches (D1). Spores and the puffs he goes and comes in are two fixed pools: nothing is made while it runs, the
	/// oldest gives way. Every batch is given back as it was, also when a draw throws (D0). Where a shader is missing the shots draw what they drew before. Clients only.</para>
	/// </summary>
	public sealed class SporeArt : ModSystem
	{
		public const int MostMotes = 360, MostPuffs = 8;
		private const int MostMists = 28, MostBlasts = 10, MostRays = 12, MostCombs = 4;

		private enum Kind : byte { Spore, Spark, Chip }

		private struct Mote
		{
			public Vector2 At, Speed;
			public short Age, Life;
			public Kind Kind;
			public Color Hue;
			public float Drag, Lift, Turn;
		}

		private struct Puff
		{
			public Vector2 At, Half;
			public short Age, Life;
			public float Dense, Seed;
		}

		private static readonly Mote[] motes = new Mote[MostMotes];
		private static readonly Puff[] puffs = new Puff[MostPuffs];
		private static readonly Projectile[] mists = new Projectile[MostMists], blasts = new Projectile[MostBlasts], fuses = new Projectile[MostBlasts], rays = new Projectile[MostRays], combs = new Projectile[MostCombs];
		private static int nextMote, nextPuff, moving;
		private static bool drawn, motesDrawn, motesDrawnBefore;    // this frame's shots are; its spores are; the last frame's were
		private static Asset<Effect> prism, blast, mist;
		private static Asset<Texture2D> noise, halo;
		private static SamplerState before;
		private static Vector3[] spectrum;

		public static readonly Color Pink = new(248, 184, 248), Orchid = new(228, 112, 230), Cyan = new(67, 221, 248);

		private static bool Has(Asset<Effect> fx, string technique) => fx?.IsLoaded == true && noise?.IsLoaded == true && fx.Value.Techniques[technique] != null;

		public static bool LasersReady => Has(prism, "Ray") && Has(prism, "Comb");
		public static bool BlastsReady => Has(blast, "BlastCloud") && Has(blast, "BlastLight");
		public static bool MistReady => Has(mist, "Mist") && Has(mist, "MistLight");

		private static float Calm => CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			prism = Request("PrismBeams");
			blast = Request("SporeBlast");
			mist = Request("SporeMist");
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		private static Asset<Effect> Request(string name) {
			string path = "Cogpunk/Assets/Effects/" + name;
			return ModContent.HasAsset(path) ? ModContent.Request<Effect>(path) : null;
		}

		public override void Unload() {
			prism = blast = mist = null;
			noise = halo = null;
			before = null;
			spectrum = null;
			Clear();
		}

		public override void OnWorldUnload() => Clear();

		private static void Clear() {
			Array.Clear(motes);
			Array.Clear(puffs);
			Array.Clear(mists);
			Array.Clear(blasts);
			Array.Clear(fuses);
			Array.Clear(rays);
			Array.Clear(combs);
			moving = 0;
		}

		/// <summary>A new frame.</summary>
		public override void ModifyTransformMatrix(ref Terraria.Graphics.SpriteViewMatrix Transform) {
			drawn = false;
			motesDrawnBefore = motesDrawn;
			motesDrawn = false;
		}

		// --- the spores (clients) ---

		/// <summary>A spore: it slows, sways and rises.</summary>
		public static void Spore(Vector2 at, Vector2 speed, int life, Color hue) => Add(Kind.Spore, at, speed, life, hue, 0.95f, 0.012f);

		/// <summary>A spark: it goes where it is thrown.</summary>
		public static void Spark(Vector2 at, Vector2 speed, int life, Color hue) => Add(Kind.Spark, at, speed, life, hue, 0.93f, 0f);

		/// <summary>A piece of a cap: it falls.</summary>
		public static void Chip(Vector2 at, Vector2 speed, int life, Color hue) => Add(Kind.Chip, at, speed, life, hue, 0.985f, -0.26f);

		private static void Add(Kind kind, Vector2 at, Vector2 speed, int life, Color hue, float drag, float lift) {
			if (Main.dedServ || life <= 0 || !MathSafety.IsFinite(at) || !MathSafety.IsFinite(speed) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			motes[nextMote] = new Mote {
				At = at, Speed = speed, Life = (short)Math.Min(life, 400), Kind = kind, Hue = hue, Drag = drag, Lift = lift, Turn = Main.rand.NextFloat(MathHelper.TwoPi),
			};
			nextMote = (nextMote + 1) % MostMotes;
			moving = MostMotes;                                     // something to look at: the next update counts
		}

		/// <summary><paramref name="count"/> spores thrown out of <paramref name="at"/>, pink and a few cyan.</summary>
		public static void Burst(Vector2 at, int count, float speed, float round = 8f) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < count; k++) {
				Spore(at + Main.rand.NextVector2Circular(round, round), Main.rand.NextVector2Circular(speed, speed) - Vector2.UnitY * 0.4f, Main.rand.Next(34, 78),
					k % 4 == 3 ? Cyan : k % 2 == 0 ? Pink : Orchid);
			}
		}

		/// <summary>A cap bursts: <paramref name="count"/> pieces of it, in its colours.</summary>
		public static void Shatter(Vector2 at, int count, float speed, Color cap, Color spot) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < count; k++) {
				Chip(at + Main.rand.NextVector2Circular(9f, 7f), Main.rand.NextVector2Circular(speed, speed * 0.7f) - Vector2.UnitY * speed * 0.55f, Main.rand.Next(26, 46), k % 3 == 2 ? spot : cap);
			}
		}

		/// <summary>The puff he goes and comes in, and anything else that bursts into a cloud that hurts nobody.</summary>
		public static void AddPuff(Vector2 at, Vector2 half, int life, float dense) {
			if (Main.dedServ || life <= 0 || !MathSafety.IsFinite(at) || !MathSafety.IsFinite(half)) {
				return;
			}
			puffs[nextPuff] = new Puff { At = at, Half = half, Age = 1, Life = (short)Math.Min(life, 400), Dense = dense, Seed = Main.rand.NextFloat() };
			nextPuff = (nextPuff + 1) % MostPuffs;
		}

		public override void PostUpdateDusts() {
			if (Main.dedServ || !SlowMotion.DustShouldUpdate()) {
				return;
			}
			for (int k = 0; k < puffs.Length; k++) {
				ref Puff p = ref puffs[k];
				if (p.Age > 0 && ++p.Age > p.Life) {
					p.Age = 0;
				}
			}
			if (moving == 0) {
				return;
			}
			int count = 0;
			for (int k = 0; k < motes.Length; k++) {
				ref Mote m = ref motes[k];
				if (m.Age >= m.Life) {
					continue;
				}
				m.Age++;
				m.Speed *= m.Drag;
				m.Speed.Y -= m.Lift;
				if (m.Kind == Kind.Spore) {
					m.Speed.X += MathF.Sin(m.Age * 0.11f + m.Turn) * 0.035f;
				}
				m.At += m.Speed;
				count++;
			}
			moving = count;
		}

		/// <summary>The spores that are left when none of his shots is there to draw them.</summary>
		public override void PostDrawTiles() {
			if (Main.dedServ || moving == 0 || motesDrawnBefore) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				PaintMotes(sb);
			}
			finally {
				sb.End();
			}
		}

		// --- drawing ---

		/// <summary>From one of his shots' own drawing: the first of a frame draws them all.</summary>
		public static void DrawAll(SpriteBatch sb) {
			if (drawn || Main.dedServ) {
				return;
			}
			drawn = true;
			int gas = 0, bangs = 0, burning = 0, lines = 0, volleys = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				switch (p.ModProjectile) {
					case SporeCloud when gas < MostMists && Near(p.Center, 160f):
						mists[gas++] = p;
						break;
					case MushroomBlast when bangs < MostBlasts && Near(p.Center, 360f):
						blasts[bangs++] = p;
						break;
					case MushroomMissile m when m.Fuse > 0f && burning < MostBlasts && Near(p.Center, 200f):
						fuses[burning++] = p;
						break;
					case RainbowLaser when lines < MostRays:
						rays[lines++] = p;
						break;
					case PrismVolley when volleys < MostCombs:
						combs[volleys++] = p;
						break;
				}
			}
			if (gas > 0 && MistReady) {
				DrawMists(sb, gas);
			}
			if (burning > 0 && Has(blast, "Reach")) {
				DrawReaches(sb, burning);
			}
			if (bangs > 0 && BlastsReady) {
				DrawBlasts(sb, bangs);
			}
			motesDrawn = true;
			PaintMotes(sb);
			if (volleys > 0 && LasersReady) {
				DrawCombs(sb, volleys);
			}
			if (lines > 0 && LasersReady) {
				DrawRays(sb, lines);
			}
			Array.Clear(mists, 0, gas);
			Array.Clear(blasts, 0, bangs);
			Array.Clear(fuses, 0, burning);
			Array.Clear(rays, 0, lines);
			Array.Clear(combs, 0, volleys);
		}

		private static bool Near(Vector2 world, float margin) {
			Vector2 at = world - Main.screenPosition;
			return MathSafety.IsFinite(at) && at.X > -margin && at.Y > -margin && at.X < Main.screenWidth + margin && at.Y < Main.screenHeight + margin;
		}

		private static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		/// <summary>The fight's rainbow as the shaders take it.</summary>
		private static Vector3[] Hues {
			get {
				if (spectrum == null) {
					Vector3[] made = new Vector3[Spectrum.Colors.Length];
					for (int k = 0; k < made.Length; k++) {
						made[k] = Spectrum.Colors[k].ToVector3();
					}
					spectrum = made;
				}
				return spectrum;
			}
		}

		private static void Take() {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			before = device.SamplerStates[1];
			device.Textures[1] = noise.Value;
			device.SamplerStates[1] = SamplerState.LinearWrap;
		}

		private static Effect Open(SpriteBatch sb, Asset<Effect> asset, string technique, BlendState blend) {
			Effect fx = asset.Value;
			fx.CurrentTechnique = fx.Techniques[technique];
			fx.Parameters["uCalm"]?.SetValue(Calm);
			fx.Parameters["uColors"]?.SetValue(Hues);
			sb.Begin(SpriteSortMode.Immediate, blend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
			return fx;
		}

		private static void GiveBack(SpriteBatch sb) {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			device.Textures[1] = null;
			device.SamplerStates[1] = before ?? SamplerState.LinearClamp;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
		}

		/// <summary>The whole of the pixel texture over a rectangle: the shader reads its coordinates, 0 to 1.</summary>
		private static void Fill(SpriteBatch sb, Rectangle quad) => sb.Draw(TextureAssets.MagicPixel.Value, quad, Color.White);

		private static void DrawMists(SpriteBatch sb, int count) {
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Effect fx = Open(sb, mist, pass == 0 ? "Mist" : "MistLight", pass == 0 ? BlendState.AlphaBlend : BlendState.Additive);
					begun = true;
					for (int k = 0; k < count; k++) {
						if (mists[k].ModProjectile is SporeCloud cloud) {
							int age = cloud.Age;
							Gas(sb, fx, mists[k].Center, cloud.Half, age, 1f - MathF.Exp(-age / 5f), MathHelper.Clamp((age - 58) / 32f, 0f, 1f), SporeCloud.Opacity, mists[k].identity * 0.3819660f % 1f);
						}
					}
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		/// <summary>His puffs, from his own drawing (over him). Without the shader nothing: the spores still fly.</summary>
		public static void DrawPuffs(SpriteBatch sb) {
			bool any = false;
			for (int k = 0; k < puffs.Length; k++) {
				any |= puffs[k].Age > 0;
			}
			if (!any || !MistReady) {
				return;
			}
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Effect fx = Open(sb, mist, pass == 0 ? "Mist" : "MistLight", pass == 0 ? BlendState.AlphaBlend : BlendState.Additive);
					begun = true;
					for (int k = 0; k < puffs.Length; k++) {
						ref Puff p = ref puffs[k];
						if (p.Age > 0) {
							Gas(sb, fx, p.At, p.Half, p.Age, 1f - MathF.Exp(-p.Age / 3.2f), MathHelper.Clamp((p.Age / (float)p.Life - 0.28f) / 0.72f, 0f, 1f), p.Dense, p.Seed);
						}
					}
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		private static void Gas(SpriteBatch sb, Effect fx, Vector2 world, Vector2 half, int age, float burst, float thin, float dense, float seed) {
			if (half.X < 4f || half.Y < 4f || thin >= 1f || !Near(world, half.X * 3f)) {
				return;
			}
			int wide = (int)(half.X * 4.6f + 24f) / 4 * 4, high = (int)(half.Y * 4.6f + 24f) / 4 * 4;
			Vector2 at = world - Main.screenPosition;
			fx.Parameters["uTime"]?.SetValue(age / 60f);
			fx.Parameters["uSeed"]?.SetValue(seed);
			fx.Parameters["uQuad"]?.SetValue(new Vector2(wide, high));
			fx.Parameters["uHalf"]?.SetValue(half);
			fx.Parameters["uBurst"]?.SetValue(burst);
			fx.Parameters["uThin"]?.SetValue(thin);
			fx.Parameters["uDense"]?.SetValue(dense);
			Fill(sb, new Rectangle((int)Even(at.X - wide * 0.5f), (int)Even(at.Y - high * 0.5f), wide, high));
		}

		private static void DrawReaches(SpriteBatch sb, int count) {
			bool begun = false;
			sb.End();
			try {
				Take();
				Effect fx = Open(sb, blast, "Reach", BlendState.AlphaBlend);
				begun = true;
				int side = (int)(MushroomBlast.Radius * 2f + 22f) / 4 * 4;
				for (int k = 0; k < count; k++) {
					if (fuses[k].ModProjectile is MushroomMissile m) {
						SetBlast(fx, m.Fuse * MushroomMissile.FuseTicks / 60f, MushroomMissile.FuseTicks / 60f, MushroomBlast.Radius, new Vector2(side), new Vector2(side * 0.5f), 0f, 0f, 0f);
						Vector2 at = fuses[k].Center - Main.screenPosition;
						Fill(sb, new Rectangle((int)Even(at.X - side * 0.5f), (int)Even(at.Y - side * 0.5f), side, side));
					}
				}
				sb.End();
				begun = false;
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		private static void DrawBlasts(SpriteBatch sb, int count) {
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Effect fx = Open(sb, blast, pass == 0 ? "BlastCloud" : "BlastLight", pass == 0 ? BlendState.AlphaBlend : BlendState.Additive);
					begun = true;
					for (int k = 0; k < count; k++) {
						if (blasts[k].ModProjectile is MushroomBlast b) {
							Cloud(sb, fx, blasts[k].Center, b.Age, MushroomBlast.Life, MushroomBlast.Radius, blasts[k].identity * 0.3819660f % 1f, false, false);
						}
					}
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		/// <summary>The rainbow mushroom's own cloud and its ring over the whole screen, wherever that shot is drawn (behind everybody). False: no shader.</summary>
		public static bool DrawNova(SpriteBatch sb, Vector2 world, int age, int life, float size, float seed) {
			if (!BlastsReady) {
				return false;
			}
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Effect fx = Open(sb, blast, pass == 0 ? "BlastCloud" : "BlastLight", pass == 0 ? BlendState.AlphaBlend : BlendState.Additive);
					begun = true;
					Cloud(sb, fx, world, age, life, size, seed, true, pass == 1);
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
			return true;
		}

		public const int NovaWide = 3200, NovaHigh = 2000;                 // px: how far its ring is drawn
		private const int NovaRing = 2300;                                 // px a second: how fast that runs

		private static void Cloud(SpriteBatch sb, Effect fx, Vector2 world, int age, int life, float radius, float seed, bool rainbow, bool ring) {
			int wide = ring ? NovaWide : (int)(radius * 2.5f) / 4 * 4, high = ring ? NovaHigh : (int)(radius * 2.9f) / 4 * 4;
			Vector2 middle = new(wide * 0.5f, ring ? high * 0.5f : MathF.Round(radius * 1.72f)), at = world - Main.screenPosition - middle;
			if (!MathSafety.IsFinite(at)) {
				return;
			}
			SetBlast(fx, (age + 0.5f) / 60f, life / 60f, radius, new Vector2(wide, high), middle, seed, rainbow ? 1f : 0f, rainbow ? NovaRing : 0f);
			Fill(sb, new Rectangle((int)Even(at.X), (int)Even(at.Y), wide, high));
		}

		private static void SetBlast(Effect fx, float age, float life, float radius, Vector2 quad, Vector2 middle, float seed, float rainbow, float ring) {
			fx.Parameters["uAge"]?.SetValue(age);
			fx.Parameters["uLife"]?.SetValue(life);
			fx.Parameters["uRadius"]?.SetValue(radius);
			fx.Parameters["uQuad"]?.SetValue(quad);
			fx.Parameters["uAt"]?.SetValue(middle);
			fx.Parameters["uSeed"]?.SetValue(seed);
			fx.Parameters["uPrism"]?.SetValue(rainbow);
			fx.Parameters["uRing"]?.SetValue(ring);
		}

		/// <summary>How far a laser's quad reaches either side of its line: the strands of its warning start that far out.</summary>
		private const float RayAcross = 200f;

		private static void DrawRays(SpriteBatch sb, int count) {
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Vector2 size = new(pixel.Width, pixel.Height);
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Effect fx = Open(sb, prism, pass == 0 ? "RayLight" : "Ray", pass == 0 ? BlendState.Additive : BlendState.AlphaBlend);
					begun = true;
					for (int k = 0; k < count; k++) {
						if (rays[k].ModProjectile is not RainbowLaser laser) {
							continue;
						}
						laser.Ends(out Vector2 a, out Vector2 b);
						if (!LaserShaderSystem.ClipSegmentToView(a, b, RayAcross, out Vector2 first, out Vector2 last)) {
							continue;
						}
						Vector2 way = (b - a).SafeNormalize(Vector2.UnitX);
						// from a whole number of stretches down the line, so what runs along it doesn't jump as the view moves
						float from = MathF.Floor(Vector2.Distance(a, first) / 64f) * 64f, length = MathF.Ceiling((Vector2.Distance(a, last) - from) / 64f) * 64f;
						if (length < 64f) {
							continue;
						}
						Vector2 start = a + way * from - Main.screenPosition;
						laser.Look(out float close, out float open, out float gone);
						fx.Parameters["uTime"]?.SetValue(laser.Age / 60f);
						fx.Parameters["uFrom"]?.SetValue(from);
						fx.Parameters["uSeed"]?.SetValue(rays[k].identity * 0.3819660f % 1f);
						fx.Parameters["uQuad"]?.SetValue(new Vector2(length, RayAcross));
						fx.Parameters["uAt"]?.SetValue(start);
						fx.Parameters["uDir"]?.SetValue(way);
						fx.Parameters["uWide"]?.SetValue(RainbowLaser.Width + 2f);
						fx.Parameters["uClose"]?.SetValue(close);
						fx.Parameters["uOpen"]?.SetValue(open);
						fx.Parameters["uGone"]?.SetValue(gone);
						sb.Draw(pixel, start + way * (length * 0.5f), null, Color.White, way.ToRotation(), size * 0.5f, new Vector2(length, RayAcross) / size, SpriteEffects.None, 0f);
					}
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		private static void DrawCombs(SpriteBatch sb, int count) {
			// the view in world px, whatever the zoom
			Vector2 view = new Vector2(Main.screenWidth, Main.screenHeight) / Main.GameViewMatrix.Zoom;
			Vector2 corner = Main.screenPosition + new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f * (Vector2.One - Vector2.One / Main.GameViewMatrix.Zoom);
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Effect fx = Open(sb, prism, pass == 0 ? "CombLight" : "Comb", pass == 0 ? BlendState.Additive : BlendState.AlphaBlend);
					begun = true;
					for (int k = 0; k < count; k++) {
						if (combs[k].ModProjectile is not PrismVolley volley) {
							continue;
						}
						Vector2 middle = combs[k].Center;
						float x0 = Math.Max(middle.X - PrismVolley.HalfWidth, corner.X - 4f), x1 = Math.Min(middle.X + PrismVolley.HalfWidth, corner.X + view.X + 4f);
						float y0 = Math.Max(middle.Y - PrismVolley.HalfHeight, corner.Y - 4f), y1 = Math.Min(middle.Y + PrismVolley.HalfHeight, corner.Y + view.Y + 4f);
						if (x1 <= x0 || y1 <= y0) {
							continue;
						}
						Vector2 at = new(MathF.Floor(x0 - Main.screenPosition.X), MathF.Floor(y0 - Main.screenPosition.Y));
						Rectangle quad = new((int)at.X, (int)at.Y, (int)MathF.Ceiling(x1 - x0) + 1, (int)MathF.Ceiling(y1 - y0) + 1);
						volley.Look(out Vector2 way, out Vector2 across, out float period, out Vector2 span, out float close, out float open, out float gone);
						fx.Parameters["uTime"]?.SetValue(volley.Age / 60f);
						fx.Parameters["uSeed"]?.SetValue(0f);
						fx.Parameters["uQuad"]?.SetValue(new Vector2(quad.Width, quad.Height));
						fx.Parameters["uCorner"]?.SetValue(at);
						fx.Parameters["uAt"]?.SetValue(middle - Main.screenPosition - at);
						fx.Parameters["uDir"]?.SetValue(way);
						fx.Parameters["uNormal"]?.SetValue(across);
						fx.Parameters["uWide"]?.SetValue(PrismVolley.BeamWidth);
						fx.Parameters["uPeriod"]?.SetValue(period);
						fx.Parameters["uOffset"]?.SetValue(combs[k].ai[1]);
						fx.Parameters["uSpan"]?.SetValue(span);
						fx.Parameters["uHalf"]?.SetValue(new Vector2(PrismVolley.HalfWidth, PrismVolley.HalfHeight));
						fx.Parameters["uClose"]?.SetValue(close);
						fx.Parameters["uOpen"]?.SetValue(open);
						fx.Parameters["uGone"]?.SetValue(gone);
						Fill(sb, quad);
					}
					sb.End();
					begun = false;
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		/// <summary>Behind the rainbow mushroom he holds up: rays that turn and rings drawn into it. <paramref name="fed"/>: 0 .. 1.</summary>
		public static void DrawHalo(SpriteBatch sb, Vector2 world, float wide, float fed, int age) {
			if (!Has(prism, "Halo") || !Near(world, 260f)) {
				return;
			}
			const int side = 440;
			bool begun = false;
			sb.End();
			try {
				Take();
				Effect fx = Open(sb, prism, "Halo", BlendState.Additive);
				begun = true;
				Vector2 at = world - Main.screenPosition;
				fx.Parameters["uTime"]?.SetValue(age / 60f);
				fx.Parameters["uQuad"]?.SetValue(new Vector2(side));
				fx.Parameters["uWide"]?.SetValue(wide);
				fx.Parameters["uOpen"]?.SetValue(MathHelper.Clamp(fed, 0f, 1f));
				Fill(sb, new Rectangle((int)Even(at.X) - side / 2, (int)Even(at.Y) - side / 2, side, side));
				sb.End();
				begun = false;
			}
			finally {
				if (begun) {
					sb.End();
				}
				GiveBack(sb);
			}
		}

		/// <summary>A soft light round something, added (inside vanilla's own batch).</summary>
		public static void Glow(SpriteBatch sb, Vector2 world, float size, Color hue, float strength) {
			if (halo?.IsLoaded != true || strength <= 0.01f || size < 2f) {
				return;
			}
			Texture2D tex = halo.Value;
			int side = (int)Even(size);
			Vector2 at = world - Main.screenPosition;
			sb.Draw(tex, new Rectangle((int)Even(at.X - side * 0.5f), (int)Even(at.Y - side * 0.5f), side, side), hue with { A = 0 } * strength);
		}

		private static void PaintMotes(SpriteBatch sb) {
			if (moving == 0) {
				return;
			}
			Texture2D px = TextureAssets.MagicPixel.Value;
			Rectangle one = new(0, 0, 1, 1);
			for (int k = 0; k < motes.Length; k++) {
				ref Mote m = ref motes[k];
				if (m.Age >= m.Life) {
					continue;
				}
				Vector2 at = m.At - Main.screenPosition;
				if (at.X < -20f || at.Y < -20f || at.X > Main.screenWidth + 20f || at.Y > Main.screenHeight + 20f) {
					continue;
				}
				float t = m.Age / (float)m.Life;
				int x = (int)Even(at.X), y = (int)Even(at.Y);
				if (m.Kind == Kind.Chip) {
					int side = t < 0.6f ? 4 : 2;
					Color lit = Lighting.GetColor(m.At.ToTileCoordinates());
					sb.Draw(px, new Rectangle(x, y, side, side), one, Color.Lerp(lit, Color.White, 0.35f).MultiplyRGB(m.Hue));
					continue;
				}
				float strength = Math.Min(1f, (1f - t) * 2.4f);
				if (m.Kind == Kind.Spore) {
					strength *= 0.62f + 0.38f * MathF.Sin(m.Age * 0.23f + m.Turn);
					if (halo?.IsLoaded == true) {
						sb.Draw(halo.Value, new Rectangle(x - 6, y - 6, 14, 14), m.Hue with { A = 0 } * (strength * 0.34f));
					}
				}
				int wide = m.Kind == Kind.Spark && t < 0.4f ? 4 : 2;
				sb.Draw(px, new Rectangle(x, y, wide, wide), one, Color.Lerp(m.Hue, Color.White, 0.35f * (1f - t)) with { A = 0 } * strength);
			}
		}
	}
}
