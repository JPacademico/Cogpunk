using System;
using Cogpunk.Content.DisposalFacility.Boss;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>
	/// How the scales' chain looks (<see cref="ScalesChain"/>): the clouds (<c>Assets/Effects/Fallout</c>), the ray (<c>Assets/Effects/OmegaRay</c>) and the sun it leaves (the Salamancer's own, <see cref="SalamancerOmega"/>).
	/// Clients only. All the clouds there are, are drawn together when the first of them is asked to draw itself, in two batches (D1); every batch is given back as it was, also when a draw throws (D0). Without the shaders plain
	/// light stands in for them.
	/// </summary>
	public sealed class ScalesArt : ModSystem
	{
		private const int MostClouds = 24;
		private const int Foot = 80, Across = 200;                  // px: how much of the ray's quad lies behind where it begins, and how wide that is

		private static readonly FalloutBlast[] clouds = new FalloutBlast[MostClouds];
		private static Asset<Effect> fallout, ray;
		private static Asset<Texture2D> noise, halo;
		private static SamplerState before;
		private static bool drawn;                                  // this frame's clouds are

		private static bool Has(Asset<Effect> fx, string technique) => fx?.IsLoaded == true && noise?.IsLoaded == true && fx.Value.Techniques[technique] != null;

		private static float Calm => CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f;

		private static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			fallout = Request("Fallout");
			ray = Request("OmegaRay");
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		private static Asset<Effect> Request(string name) {
			string path = "Cogpunk/Assets/Effects/" + name;
			return ModContent.HasAsset(path) ? ModContent.Request<Effect>(path) : null;
		}

		public override void Unload() {
			fallout = ray = null;
			noise = halo = null;
			before = null;
			Array.Clear(clouds);
			ScalesChain.Unload();
		}

		public override void OnWorldUnload() => Array.Clear(clouds);

		/// <summary>A new frame.</summary>
		public override void ModifyTransformMatrix(ref Terraria.Graphics.SpriteViewMatrix Transform) => drawn = false;

		/// <summary>Light, added: as wide as <paramref name="size"/> px, its middle <paramref name="at"/> (on the screen).</summary>
		internal static void Halo(Vector2 at, Color colour, float size) {
			if (halo?.IsLoaded == true) {
				Main.EntitySpriteDraw(halo.Value, at, null, colour, 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None);
			}
		}

		// --- the clouds ---

		/// <summary>From one of the clouds' own drawing: the first of a frame draws them all.</summary>
		internal static void DrawClouds(SpriteBatch sb) {
			if (drawn || Main.dedServ) {
				return;
			}
			drawn = true;
			int count = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (count < MostClouds && p.ModProjectile is FalloutBlast b && OnScreen(p.Center, b.Radius * 2.2f)) {
					clouds[count++] = b;
				}
			}
			if (count > 0 && Has(fallout, "FalloutCloud") && Has(fallout, "FalloutLight")) {
				Clouds(sb, count);
			}
			else {
				for (int k = 0; k < count; k++) {
					Halo(clouds[k].Projectile.Center - Main.screenPosition, new Color(120, 230, 30, 0) * MathF.Exp(-clouds[k].Age / 14f), clouds[k].Radius * 2.4f);
				}
			}
			Array.Clear(clouds, 0, count);
		}

		private static bool OnScreen(Vector2 world, float margin) {
			Vector2 at = world - Main.screenPosition;
			return MathSafety.IsFinite(at) && at.X > -margin && at.Y > -margin && at.X < Main.screenWidth + margin && at.Y < Main.screenHeight + margin;
		}

		private static void Clouds(SpriteBatch sb, int count) {
			bool begun = false;
			sb.End();
			try {
				Take();
				Effect fx = fallout.Value;
				for (int pass = 0; pass < 2; pass++) {
					Open(sb, fx, pass == 0 ? "FalloutCloud" : "FalloutLight", pass == 0 ? BlendState.AlphaBlend : BlendState.Additive);
					begun = true;
					for (int k = 0; k < count; k++) {
						FalloutBlast b = clouds[k];
						float radius = b.Radius;
						int wide = (int)(radius * 2.5f) / 4 * 4, high = (int)(radius * 2.9f) / 4 * 4;
						Vector2 middle = new(wide * 0.5f, MathF.Round(radius * 1.72f)), at = b.Projectile.Center - Main.screenPosition - middle;
						fx.Parameters["uAge"]?.SetValue((b.Age + 0.5f) / 60f);
						fx.Parameters["uLife"]?.SetValue(FalloutBlast.Life / 60f);
						fx.Parameters["uRadius"]?.SetValue(radius);
						fx.Parameters["uBody"]?.SetValue(b.Body);
						fx.Parameters["uQuad"]?.SetValue(new Vector2(wide, high));
						fx.Parameters["uAt"]?.SetValue(middle);
						fx.Parameters["uSeed"]?.SetValue(b.Projectile.identity * 0.3819660f % 1f);
						fx.Parameters["uCalm"]?.SetValue(Calm);
						sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle((int)Even(at.X), (int)Even(at.Y), wide, high), Color.White);      // the whole of the texture: the shader reads its coordinates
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

		// --- the ray ---

		/// <summary>The sun it leaves; <paramref name="at"/> on the screen, even px.</summary>
		internal static void Sun(SpriteBatch sb, Vector2 at, float radius, float heat, float seconds) {
			if (SalamancerOmega.Ready) {
				SalamancerOmega.Sun(sb, at, radius, heat, seconds);
			}
			else {
				Halo(at, new Color(150, 240, 30, 0), radius * 5f);
				Halo(at, new Color(255, 255, 220, 0), radius * 2.2f);
			}
		}

		/// <summary>From <paramref name="at"/> (on the screen, even px) along <paramref name="way"/>: <paramref name="half"/>: half its width, px; <paramref name="head"/>: how far its front has come; <paramref name="open"/>: 0
		/// shut to 1 open.</summary>
		internal static void Ray(SpriteBatch sb, Vector2 at, Vector2 way, float half, float head, float open, float seconds) {
			if (open <= 0f || !MathSafety.IsFinite(way) || way == Vector2.Zero) {
				return;
			}
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Vector2 size = new(pixel.Width, pixel.Height);
			float turn = way.ToRotation();
			if (!Has(ray, "Ray") || !Has(ray, "RayLight")) {
				Main.EntitySpriteDraw(pixel, at + way * (head * 0.5f), null, new Color(110, 220, 20, 0) * open, turn, size * 0.5f, new Vector2(head, half * 2f * open) / size, SpriteEffects.None);
				Main.EntitySpriteDraw(pixel, at + way * (head * 0.5f), null, new Color(255, 255, 230, 0) * open, turn, size * 0.5f, new Vector2(head, half * 0.7f * open) / size, SpriteEffects.None);
				return;
			}
			float length = Foot + MathF.Ceiling(Math.Min(head + 60f, 2600f) / 64f) * 64f;
			Vector2 middle = at + way * (length * 0.5f - Foot);
			bool begun = false;
			sb.End();
			try {
				Take();
				Effect fx = ray.Value;
				fx.Parameters["uTime"]?.SetValue(seconds);
				fx.Parameters["uQuad"]?.SetValue(new Vector2(length, Across));
				fx.Parameters["uAt"]?.SetValue(at);
				fx.Parameters["uDir"]?.SetValue(way);
				fx.Parameters["uFoot"]?.SetValue((float)Foot);
				fx.Parameters["uHalf"]?.SetValue(half);
				fx.Parameters["uHead"]?.SetValue(head);
				fx.Parameters["uOpen"]?.SetValue(open);
				fx.Parameters["uCalm"]?.SetValue(Calm);
				for (int pass = 0; pass < 2; pass++) {
					Open(sb, fx, pass == 0 ? "RayLight" : "Ray", pass == 0 ? BlendState.Additive : BlendState.AlphaBlend);
					begun = true;
					sb.Draw(pixel, middle, null, Color.White, turn, size * 0.5f, new Vector2(length, Across) / size, SpriteEffects.None, 0f);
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

		// --- batches ---

		private static void Take() {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			before = device.SamplerStates[1];
			device.Textures[1] = noise.Value;
			device.SamplerStates[1] = SamplerState.LinearWrap;
		}

		private static void Open(SpriteBatch sb, Effect fx, string technique, BlendState blend) {
			fx.CurrentTechnique = fx.Techniques[technique];
			sb.Begin(SpriteSortMode.Immediate, blend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
		}

		private static void GiveBack(SpriteBatch sb) {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			device.Textures[1] = null;
			device.SamplerStates[1] = before ?? SamplerState.LinearClamp;
			before = null;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
		}
	}
}
