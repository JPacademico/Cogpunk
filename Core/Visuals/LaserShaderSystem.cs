using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Draws bloom over the sprite cores of straight beams in a single additive batch and caps tile lighting to the visible segment.
	/// </summary>
	public sealed class LaserShaderSystem : ModSystem
	{
		private struct BeamEntry
		{
			public Vector2 Start;
			public Vector2 End;
			public float AuraWidth;
			public Color EncodedTint;
		}

		public const int MaxQueuedBeams = 64;
		private const float ScreenClipMargin = 160f;
		private const float EndCapRatio = 0.045f;

		private static Asset<Effect> shader;
		private static readonly BeamEntry[] queue = new BeamEntry[MaxQueuedBeams];
		private static int queuedCount;
		private static bool collecting;

		public override void Load() {
			const string path = "Cogpunk/Assets/Effects/LaserShader";
			if (!Main.dedServ && ModContent.HasAsset(path)) {
				shader = ModContent.Request<Effect>(path);
				On_Main.DrawProjectiles += PostDrawProjectilesBatch;
			}
		}

		public override void Unload() {
			if (shader != null) {
				On_Main.DrawProjectiles -= PostDrawProjectilesBatch;
			}
			shader = null;
			queuedCount = 0;
			collecting = false;
		}

		/// <summary>Clips segment <c>[a, b]</c> against an expanded viewport rectangle (Liang-Barsky, zero allocation).</summary>
		public static bool ClipSegmentToView(Vector2 a, Vector2 b, float margin, out Vector2 ca, out Vector2 cb) {
			ca = a;
			cb = b;
			if (!MathSafety.IsFinite(a) || !MathSafety.IsFinite(b)) {
				return false;
			}
			Vector2 min = SceneFilterView.TopLeft - new Vector2(margin);
			Vector2 max = min + SceneFilterView.Size + new Vector2(2f * margin);

			float dx = b.X - a.X;
			float dy = b.Y - a.Y;
			float t0 = 0f, t1 = 1f;

			if (!ClipAxis(-dx, a.X - min.X, ref t0, ref t1)
				|| !ClipAxis(dx, max.X - a.X, ref t0, ref t1)
				|| !ClipAxis(-dy, a.Y - min.Y, ref t0, ref t1)
				|| !ClipAxis(dy, max.Y - a.Y, ref t0, ref t1)) {
				return false;
			}

			ca = new Vector2(a.X + dx * t0, a.Y + dy * t0);
			cb = new Vector2(a.X + dx * t1, a.Y + dy * t1);
			return true;
		}

		private static bool ClipAxis(float p, float q, ref float t0, ref float t1) {
			if (MathF.Abs(p) < 1e-5f) {
				return q >= 0f;
			}
			float r = q / p;
			if (p < 0f) {
				if (r > t1) {
					return false;
				}
				if (r > t0) {
					t0 = r;
				}
			}
			else {
				if (r < t0) {
					return false;
				}
				if (r < t1) {
					t1 = r;
				}
			}
			return true;
		}

		/// <summary>
		/// Places up to <paramref name="maxSamples"/> evenly spaced dynamic <c>Lighting.AddLight</c> points ONLY along the
		/// on-screen segment of the beam (zero wasted tile lighting off-screen).
		/// </summary>
		public static void AddBeamLight(Vector2 start, Vector2 dir, float length, Vector3 lightColor, int maxSamples = 14) {
			if (Main.dedServ || length <= 0f || maxSamples <= 0) {
				return;
			}
			Vector2 end = start + dir * length;
			if (!ClipSegmentToView(start, end, 192f, out Vector2 ca, out Vector2 cb)) {
				return;
			}
			float clippedLen = Vector2.Distance(ca, cb);
			int samples = Math.Min(2 + (int)(clippedLen / 44f), maxSamples);
			for (int i = 0; i < samples; i++) {
				float t = i / (float)Math.Max(samples - 1, 1);
				Lighting.AddLight(Vector2.Lerp(ca, cb, t), lightColor);
			}
		}

		/// <summary>Queues a coloured laser beam for the single batched additive shader pass after <c>DrawProjectiles</c>.</summary>
		public static void QueueBeam(Vector2 start, Vector2 end, Color beamColor, float auraWidth, float strength = 1f)
			=> Queue(start, end, beamColor, auraWidth, strength, false, false);

		/// <summary>Queues a prismatic rainbow beam (Fungimancer's <c>RainbowLaser</c>) for the batched shader pass.</summary>
		public static void QueueRainbowBeam(Vector2 start, Vector2 end, float auraWidth, float strength, bool telegraph)
			=> Queue(start, end, default, auraWidth, strength, true, telegraph);

		private static void Queue(Vector2 start, Vector2 end, Color color, float width, float strength, bool rainbow, bool telegraph) {
			if (!collecting || queuedCount >= MaxQueuedBeams || strength <= 0.01f || width <= 1f) {
				return;
			}
			CogpunkClientConfig config = CogpunkClientConfig.Instance;
			float density = config?.EffectDensity ?? 1f;
			if (density <= 0.05f || !ClipSegmentToView(start, end, ScreenClipMargin, out _, out _)) {
				return;
			}
			if (config?.ReduceFlashing == true) {
				strength *= 0.65f;
			}
			byte intensity = (byte)Math.Clamp((int)MathF.Round(strength * density * 255f), 8, 255);
			queue[queuedCount++] = new BeamEntry {
				Start = start,
				End = end,
				AuraWidth = width,
				EncodedTint = rainbow ? new Color(intensity, telegraph ? (byte)255 : (byte)0, (byte)0, (byte)0)
					: new Color(color.R, color.G, color.B, intensity),
			};
		}

		private static void PostDrawProjectilesBatch(On_Main.orig_DrawProjectiles orig, Main self) {
			queuedCount = 0;
			Effect fx = shader?.IsLoaded == true ? shader.Value : null;
			collecting = fx != null;
			try {
				orig(self);
			}
			finally {
				collecting = false;
			}
			if (queuedCount == 0) {
				return;
			}

			Texture2D pixel = TextureAssets.MagicPixel.Value;
			SpriteBatch sb = Main.spriteBatch;
			float time = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0f : Main.GlobalTimeWrappedHourly;
			fx.Parameters["uTime"]?.SetValue(time);

			sb.Begin(SpriteSortMode.Deferred, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None,
				Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
			try {
				for (int i = 0; i < queuedCount; i++) {
					ref readonly BeamEntry b = ref queue[i];
					Vector2 delta = b.End - b.Start;
					float segLen = delta.Length();
					if (segLen < 1f) {
						continue;
					}
					float rot = MathF.Atan2(delta.Y, delta.X);
					Vector2 mid = (b.Start + b.End) * 0.5f - Main.screenPosition;
					Vector2 texSize = new(pixel.Width, pixel.Height);
					float totalLen = segLen / (1f - 2f * EndCapRatio);
					// Use the full UV range even if MagicPixel is larger than 1x1. The shader needs the coordinates only.
					sb.Draw(pixel, mid, null, b.EncodedTint, rot, texSize * 0.5f,
						new Vector2(totalLen, b.AuraWidth) / texSize, SpriteEffects.None, 0f);
				}
			}
			finally {
				sb.End();
			}
		}
	}
}
