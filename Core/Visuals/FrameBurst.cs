using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// A drawn effect that plays its frames once where it was spawned and is gone (a puff, a muzzle flash, an impact): a dust with its own
	/// sheet, one column of square cells, 2 px between them, full-bright, never turned or scaled. Spawn it with <see
	/// cref="TryPlay{T}"/>; clients only. Given an entity to ride on (kept in <c>Dust.customData</c>: a reference, nothing allocated), it
	/// moves along with it.
	/// </summary>
	public abstract class FrameBurst : ModDust
	{
		/// <summary>The side of a cell, px (2x art).</summary>
		protected abstract int Cell { get; }
		protected abstract int Frames { get; }
		protected virtual int TicksPerFrame => 4;
		/// <summary>The light of its first frame; it dims to nothing by the last.</summary>
		protected virtual Vector3 Light => Vector3.Zero;

		public override string Texture => TextureFallback.Resolve(base.Texture);

		public override void OnSpawn(Dust dust) {
			dust.noGravity = true;
			dust.velocity = Vector2.Zero;
			dust.frame = new Rectangle(0, 0, Cell, Cell);
			dust.alpha = 0;
			dust.fadeIn = 0f;                                          // its clock, ticks
		}

		public override bool Update(Dust dust) {
			int frame = (int)dust.fadeIn / TicksPerFrame;
			if (frame < 0 || frame >= Frames) {
				dust.active = false;
				return false;
			}
			dust.frame = new Rectangle(0, frame * (Cell + 2), Cell, Cell);
			dust.fadeIn++;
			if (dust.customData is Entity ridden && ridden.active) {
				dust.position += ridden.velocity;
			}
			Vector3 light = Light * (1f - frame / (float)Frames);
			if (light != Vector3.Zero) {
				Lighting.AddLight(dust.position, light);
			}
			return false;
		}

		public override Color? GetAlpha(Dust dust, Color lightColor) => Color.White;

		public override bool PreDraw(Dust dust) {
			Vector2 at = dust.position - Main.screenPosition - new Vector2(Cell * 0.5f);
			Main.spriteBatch.Draw(Texture2D.Value, new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y)), dust.frame, Color.White, 0f, Vector2.Zero, 1f,
				SpriteEffects.None, 0f);
			return false;
		}

		/// <summary>Clients: plays <typeparamref name="T"/> with its middle at <paramref name="at"/>, riding on <paramref name="ridden"/> if
		/// one is given.</summary>
		public static bool TryPlay<T>(Vector2 at, Entity ridden = null) where T : FrameBurst {
			if (Main.dedServ || !MathSafety.IsFinite(at) || !SafeSpawn.TryNewDust(at, 0, 0, ModContent.DustType<T>(), out Dust dust)) {
				return false;
			}
			dust.position = at;                                        // NewDust moves it by up to 4 px
			dust.customData = ridden;
			return true;
		}
	}
}
