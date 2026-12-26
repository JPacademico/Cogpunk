using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// Draws the Salamancer's last light and the sun it comes out of (0.78.0, user: "her omega last charge laser is good but compare it with "XG-07 Mars" boss from
	/// the "wrath of the gods" mod and update it to reach similar levels of quality"), both by one shader (<c>Assets/Effects/SalamancerOmega</c>,
	/// art/effects/SalamancerOmega.fx) that reads a small tiling noise (<c>PlasmaNoise.png</c>). Clients only.
	/// <para>What was learned from his beam: it is huge; it blazes where it leaves him; its rims are white hot and its heart is dark, so that what races through it
	/// shows; what is near the middle races faster; light falls off it far out over the scene. Hers is drawn as a turning cylinder with a near and a far side round
	/// a white-hot thread, with flames torn off its rims and rings of electrons that climb round it.</para>
	/// <para>Each is a quad drawn twice: its fire (opaque pixels) and its light (added). Vanilla's enemy batch is ended and begun again as it was (decompiled
	/// <c>Main.DoDraw</c>), also when a draw throws.</para>
	/// </summary>
	internal sealed class SalamancerOmega : ModSystem
	{
		private const string Effect0 = "Cogpunk/Assets/Effects/SalamancerOmega";
		/// <summary>How far the beam's quad reaches below her mouth, and at most above it (px).</summary>
		private const int Foot = 130, MostHigh = 4000;
		private static Asset<Effect> shader;
		private static Asset<Texture2D> noise;

		/// <summary>Both are there; without them the charge draws plain light instead.</summary>
		public static bool Ready => shader?.IsLoaded == true && noise?.IsLoaded == true;

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset(Effect0)) {
				return;
			}
			shader = ModContent.Request<Effect>(Effect0);
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
		}

		public override void Unload() {
			shader = null;
			noise = null;
		}

		/// <summary>
		/// The beam, straight up from <paramref name="mouth"/> (on the screen, even px). <paramref name="half"/>: half its width, px; <paramref name="head"/>: how far up
		/// its front has come; <paramref name="pilot"/>: how far the thread before it has; <paramref name="open"/>: 0 shut to 1 open; <paramref name="seconds"/>: since it
		/// went off.
		/// </summary>
		public static void Beam(SpriteBatch sb, Vector2 mouth, float half, float head, float pilot, float open, float seconds) {
			int high = ((int)mouth.Y + Foot + 60) / 2 * 2;                 // up to the top of the screen
			if (!Ready || high <= 0 || mouth.Y > MostHigh) {
				return;
			}
			int wide = ((int)(half * 3.2f) + 380) / 4 * 4;
			Rectangle quad = new((int)mouth.X - wide / 2, (int)mouth.Y + Foot - high, wide, high);
			Effect fx = shader.Value;
			Set(fx, quad, seconds, half, open);
			fx.Parameters["uBase"]?.SetValue((float)Foot);
			fx.Parameters["uHead"]?.SetValue(head);
			fx.Parameters["uPilot"]?.SetValue(pilot);
			Draw(sb, fx, quad, "OmegaBeam", "OmegaLight", lightFirst: false);
		}

		/// <summary>The sun, <paramref name="radius"/> px, its middle <paramref name="at"/> (on the screen, even px); <paramref name="heat"/>: 0 just lit to 1 about to go.</summary>
		public static void Sun(SpriteBatch sb, Vector2 at, float radius, float heat, float seconds) {
			if (!Ready || radius < 1f) {
				return;
			}
			int size = ((int)(radius * 5f) + 260) / 4 * 4;
			Rectangle quad = new((int)at.X - size / 2, (int)at.Y - size / 2, size, size);
			Effect fx = shader.Value;
			Set(fx, quad, seconds, radius, 1f);
			fx.Parameters["uHeat"]?.SetValue(heat);
			Draw(sb, fx, quad, "OmegaSun", "OmegaSunLight", lightFirst: true);
		}

		private static void Set(Effect fx, Rectangle quad, float seconds, float half, float open) {
			fx.Parameters["uQuad"]?.SetValue(new Vector2(quad.Width, quad.Height));
			fx.Parameters["uTime"]?.SetValue(float.IsFinite(seconds) ? seconds : 0f);
			fx.Parameters["uHalf"]?.SetValue(Math.Max(1f, half));
			fx.Parameters["uOpen"]?.SetValue(MathHelper.Clamp(open, 0f, 1.5f));
			fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
		}

		private static void Draw(SpriteBatch sb, Effect fx, Rectangle quad, string fire, string light, bool lightFirst) {
			EffectTechnique solid = fx.Techniques[fire], added = fx.Techniques[light];
			if (solid == null || added == null || quad.Right < -400 || quad.X > Main.screenWidth + 400 || quad.Bottom < 0 || quad.Y > Main.screenHeight) {
				return;
			}
			GraphicsDevice device = Main.instance.GraphicsDevice;
			SamplerState before = device.SamplerStates[1];
			bool begun = false;
			sb.End();
			try {
				device.Textures[1] = noise.Value;
				device.SamplerStates[1] = SamplerState.LinearWrap;
				for (int k = 0; k < 2; k++) {
					bool adds = k == 0 == lightFirst;
					fx.CurrentTechnique = adds ? added : solid;
					sb.Begin(SpriteSortMode.Immediate, adds ? BlendState.Additive : BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
						Main.GameViewMatrix.TransformationMatrix);
					begun = true;
					sb.Draw(TextureAssets.MagicPixel.Value, quad, Color.White);      // the whole of the texture: the shader reads its coordinates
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
	}
}
