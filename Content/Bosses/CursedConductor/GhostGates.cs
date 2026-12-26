using System;
using Cogpunk.Content.Bosses.CursedConductor.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.CursedConductor
{
	/// <summary>
	/// <c>GhostGate.fxc</c> (0.81.0): the rifts his trains and his ghosts come out of (<see cref="Draw"/>: any number of them in one go, so vanilla's batch is ended and
	/// begun again once, D1), and the fire that takes him out of the world and gives him back (<see cref="BeginVeil"/> .. <see cref="EndVeil"/> round the drawing of his
	/// sheets). Without the shader <see cref="Ready"/> is false, and those who ask draw what they drew before: a small sprite, a plain fade. Clients only.
	/// </summary>
	public sealed class GhostGates : ModSystem
	{
		public struct Gate
		{
			/// <summary>Its middle on the screen, its radius when open (px), how open it is (0-1), how flat it lies (1 round).</summary>
			public Vector2 At;
			public float Size, Open, Flat, Seed;
		}

		private static readonly Gate[] rifts = new Gate[CursedConductor.MaxGhosts + 4];
		private static bool riftsDrawn;                            // this frame's already are
		private static Asset<Effect> shader;
		private static Asset<Texture2D> noise;
		private static SamplerState before;

		public static bool Ready => shader?.IsLoaded == true && noise?.IsLoaded == true && shader.Value.Techniques["Gate"] != null
			&& shader.Value.Techniques["GateLight"] != null && shader.Value.Techniques["Veil"] != null;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			const string path = "Cogpunk/Assets/Effects/GhostGate";
			if (ModContent.HasAsset(path)) {
				shader = ModContent.Request<Effect>(path);
			}
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
		}

		public override void Unload() {
			shader = null;
			noise = null;
			before = null;
		}

		/// <summary>A new frame.</summary>
		public override void ModifyTransformMatrix(ref Terraria.Graphics.SpriteViewMatrix Transform) => riftsDrawn = false;

		/// <summary>Every ghost's rift there is, once a frame, from the first one's own drawing. False: no shader.</summary>
		public static bool DrawRifts(SpriteBatch sb) {
			if (!Ready) {
				return false;
			}
			if (riftsDrawn) {
				return true;
			}
			riftsDrawn = true;
			GhostFire.DrawTrains(sb);
			int count = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.ModProjectile is GhostRift rift && count < rifts.Length) {
					rifts[count++] = new Gate { At = p.Center - Main.screenPosition, Size = GhostRift.Size, Open = rift.Open, Flat = GhostRift.Flat, Seed = p.identity * 0.3819660f % 1f };
				}
			}
			return Draw(sb, rifts, count);
		}

		private static void Open(SpriteBatch sb, BlendState blend, string technique) {
			Effect fx = shader.Value;
			fx.CurrentTechnique = fx.Techniques[technique];
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly % 600f);
			fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
			sb.Begin(SpriteSortMode.Immediate, blend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
		}

		private static void Take() {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			before = device.SamplerStates[1];
			device.Textures[1] = noise.Value;
			device.SamplerStates[1] = SamplerState.LinearWrap;
		}

		private static void GiveBack(SpriteBatch sb) {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			device.Textures[1] = null;
			device.SamplerStates[1] = before ?? SamplerState.LinearClamp;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
		}

		/// <summary>The first <paramref name="count"/> of <paramref name="gates"/>, inside vanilla's NPC or projectile batch. False: no shader, nothing drawn.</summary>
		public static bool Draw(SpriteBatch sb, Gate[] gates, int count) {
			if (!Ready || gates == null) {
				return false;
			}
			if (count <= 0) {
				return true;
			}
			bool begun = false;
			sb.End();
			try {
				Take();
				for (int pass = 0; pass < 2; pass++) {
					Open(sb, pass == 0 ? BlendState.Additive : BlendState.AlphaBlend, pass == 0 ? "GateLight" : "Gate");
					begun = true;
					Effect fx = shader.Value;
					for (int k = 0; k < count && k < gates.Length; k++) {
						ref Gate g = ref gates[k];
						if (g.Open <= 0f || g.Size <= 0f || !float.IsFinite(g.At.X) || !float.IsFinite(g.At.Y)) {
							continue;
						}
						float flat = Math.Max(0.25f, g.Flat);
						int wide = (int)(g.Size * 3.1f) / 4 * 4, high = (int)(g.Size * 3.1f / flat) / 4 * 4;
						Rectangle quad = new((int)(MathF.Round((g.At.X - wide * 0.5f) * 0.5f) * 2f), (int)(MathF.Round((g.At.Y - high * 0.5f) * 0.5f) * 2f), wide, high);
						if (quad.Right < -80 || quad.Bottom < -80 || quad.X > Main.screenWidth + 80 || quad.Y > Main.screenHeight + 80) {
							continue;
						}
						fx.Parameters["uQuad"]?.SetValue(new Vector2(quad.Width, quad.Height));
						fx.Parameters["uSize"]?.SetValue(g.Size);
						fx.Parameters["uOpen"]?.SetValue(MathHelper.Clamp(g.Open, 0f, 1f));
						fx.Parameters["uFlat"]?.SetValue(flat);
						fx.Parameters["uSeed"]?.SetValue(g.Seed);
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
				GiveBack(sb);
			}
			return true;
		}

		/// <summary>From here to <see cref="EndVeil"/> what is drawn burns away: <paramref name="gone"/> 0 whole .. 1 gone, from under his bell up. Call <see
		/// cref="VeilBox"/> before every box. False: no shader, and nothing has changed.</summary>
		public static bool BeginVeil(SpriteBatch sb, float gone, float seed, float high) {
			if (!Ready) {
				return false;
			}
			Effect fx = shader.Value;
			fx.Parameters["uGone"]?.SetValue(MathHelper.Clamp(gone, 0f, 1f));
			fx.Parameters["uSeed"]?.SetValue(seed);
			fx.Parameters["uHigh"]?.SetValue(Math.Max(1f, high));
			bool begun = false;
			sb.End();
			try {
				Take();
				Open(sb, BlendState.AlphaBlend, "Veil");
				begun = true;
			}
			finally {
				if (!begun) {
					GiveBack(sb);                                  // whatever went wrong, the batch is open again (D0)
				}
			}
			return true;
		}

		/// <summary>Where the box that is drawn next is from: its page's size, and where on that page his origin would be.</summary>
		public static void VeilBox(Texture2D page, float shiftX, float shiftY) {
			Effect fx = shader.Value;
			fx.Parameters["uPage"]?.SetValue(new Vector2(page.Width, page.Height));
			fx.Parameters["uShift"]?.SetValue(new Vector2(shiftX, shiftY));
		}

		public static void EndVeil(SpriteBatch sb) {
			sb.End();
			GiveBack(sb);
		}
	}
}
