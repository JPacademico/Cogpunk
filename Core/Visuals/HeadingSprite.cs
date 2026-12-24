using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Draws a small projectile from a vertical strip pre-rendered at evenly spaced headings (row 0 points right, then
	/// clockwise on screen), so thin sprites stay clean pixel art instead of being rotated at runtime. Client drawing only.
	/// </summary>
	public static class HeadingSprite
	{
		/// <summary>The row nearest a flight direction, or 0 when the direction isn't finite.</summary>
		public static int RowOf(Vector2 direction, int headings) {
			float angle = direction.ToRotation();
			return float.IsFinite(angle) ? ((int)MathF.Round(angle / MathHelper.TwoPi * headings) % headings + headings) % headings : 0;
		}

		/// <summary>One row's cell; false when the strip is too short for it.</summary>
		public static bool TryFrame(Texture2D strip, int row, int cell, int gap, out Rectangle frame) {
			frame = new Rectangle(0, row * (cell + gap), cell, cell);
			return row >= 0 && frame.Bottom <= strip.Height;
		}

		/// <summary>Draws one row centred on a screen position; draws nothing if the strip is too short for it.</summary>
		public static void Draw(Texture2D strip, Vector2 screenCenter, int row, int cell, int gap, Color color) {
			if (!TryFrame(strip, row, cell, gap, out Rectangle frame)) {
				return;
			}
			Main.EntitySpriteDraw(strip, new Vector2(MathF.Round(screenCenter.X), MathF.Round(screenCenter.Y)), frame, color, 0f,
				new Vector2(cell / 2f), 1f, SpriteEffects.None);
		}
	}
}
