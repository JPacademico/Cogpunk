using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// The mech's explosions (0.65.0: its missile's and Self Destruction's), one shader at any size (<c>Assets/Effects/MechBlast</c>:
	/// a pixel-art fireball on the 2 px grid that burns through into a thinning web, then the light it throws, added). Drawn from a
	/// projectile's <c>PreDraw</c>, so players and what they aim at stay on top of it. Without the shader the sparks still show.
	/// </summary>
	public sealed class MechBlast : ModSystem
	{
		private const float Margin = 40f;                             // px round the blast's radius: its ring and its ragged rim
		private static Asset<Effect> shader;

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/MechBlast")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/MechBlast");
			}
		}

		public override void Unload() {
			shader = null;
		}

		/// <summary>Whether a hitbox is within <paramref name="radius"/> px of the blast's middle.</summary>
		public static bool Reaches(Vector2 center, float radius, Rectangle target) {
			Vector2 nearest = Vector2.Clamp(center, target.TopLeft(), target.BottomRight());
			return Vector2.DistanceSquared(center, nearest) <= radius * radius;
		}

		/// <summary>Clients: <paramref name="count"/> sparks and specks of cactus thrown out over a blast.</summary>
		public static void Sparks(Vector2 center, float radius, int count) {
			if (!CogpunkClientConfig.RollEffect()) {
				count /= 3;
			}
			float speed = 3f + radius / 26f;
			for (int i = 0; i < count; i++) {
				int type = i % 3 == 0 ? DustID.OasisCactus : (i % 3 == 1 ? DustID.GreenTorch : DustID.Torch);
				if (SafeSpawn.TryNewDust(center - new Vector2(radius * 0.3f), (int)(radius * 0.6f), (int)(radius * 0.6f), type, out Dust d)) {
					d.velocity = Main.rand.NextVector2CircularEdge(speed, speed) * Main.rand.NextFloat(0.35f, 1f);
					d.scale = 1.4f;
					d.noGravity = type != DustID.OasisCactus;
				}
			}
		}

		/// <summary>Draws a blast of <paramref name="radius"/> px at <paramref name="progress"/> (0 to 1) of its life, from a projectile's
		/// <c>PreDraw</c>: vanilla's batch is ended, the fire (opaque pixels) and the light (added) drawn, and the batch begun again as
		/// it was, even if a draw throws.</summary>
		public static void Draw(Vector2 center, float radius, float progress, float seed) {
			if (shader?.IsLoaded != true || radius <= 0f || !MathSafety.IsFinite(center)) {
				return;
			}
			Effect fx = shader.Value;
			EffectTechnique cloud = fx.Techniques["MechCloud"], light = fx.Techniques["MechLight"];
			if (cloud == null || light == null) {
				return;
			}
			int half = (int)MathF.Ceiling((radius + Margin) / 2f) * 2;
			Vector2 at = center - Main.screenPosition;
			Rectangle quad = new((int)MathF.Round(at.X / 2f) * 2 - half, (int)MathF.Round(at.Y / 2f) * 2 - half, half * 2, half * 2);
			fx.Parameters["uProgress"]?.SetValue(MathHelper.Clamp(progress, 0f, 1f));
			fx.Parameters["uRadius"]?.SetValue(radius);
			fx.Parameters["uQuad"]?.SetValue(half * 2f);
			fx.Parameters["uSeed"]?.SetValue(seed % 61f);
			fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
			SpriteBatch sb = Main.spriteBatch;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			sb.End();
			try {
				fx.CurrentTechnique = cloud;
				sb.Begin(SpriteSortMode.Immediate, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
					Main.GameViewMatrix.TransformationMatrix);
				sb.Draw(pixel, quad, Color.White);
				sb.End();
				fx.CurrentTechnique = light;
				sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
					Main.GameViewMatrix.TransformationMatrix);
				sb.Draw(pixel, quad, Color.White);
				sb.End();
			}
			finally {
				fx.CurrentTechnique = cloud;
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}
	}
}
