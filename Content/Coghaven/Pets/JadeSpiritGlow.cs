using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Pets
{
	/// <summary>Draws the spirits' halos together after the tiles, before Terraria draws the pets.</summary>
	internal sealed class JadeSpiritGlow : ModSystem
	{
		private const int Radius = 30;
		private Asset<Effect> shader;

		public override void Load() {
			const string path = "Cogpunk/Assets/Effects/JadeSpiritGlow";
			if (!Main.dedServ && ModContent.HasAsset(path)) {
				shader = ModContent.Request<Effect>(path);
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void PostDrawTiles() {
			if (shader?.IsLoaded != true) {
				return;
			}
			SpriteBatch batch = Main.spriteBatch;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			bool started = false;
			foreach (Projectile projectile in Main.ActiveProjectiles) {
				if (projectile.ModProjectile is not JadeFoxPet spirit) {
					continue;
				}
				float strength = spirit.GlowStrength;
				if (strength <= 0.01f) {
					continue;                                       // asleep: no halo
				}
				Vector2 center = spirit.GlowPosition - Main.screenPosition;
				if (!MathSafety.IsFinite(center) || center.X < -Radius || center.Y < -Radius
					|| center.X > Main.screenWidth + Radius || center.Y > Main.screenHeight + Radius) {
					continue;
				}
				if (!started) {
					batch.Begin(SpriteSortMode.Deferred, BlendState.Additive, SamplerState.PointClamp,
						DepthStencilState.None, Main.Rasterizer, shader.Value, Main.GameViewMatrix.TransformationMatrix);
					started = true;
				}
				int opacity = (int)(86f * strength);
				Rectangle area = new((int)center.X - Radius, (int)center.Y - Radius, Radius * 2, Radius * 2);
				batch.Draw(pixel, area, new Color(87, 231, 187, opacity));
			}
			if (started) {
				batch.End();
			}
		}
	}
}
