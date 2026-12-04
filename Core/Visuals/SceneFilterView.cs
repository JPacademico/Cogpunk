using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// The world rectangle a scene filter's texture coordinates cover, for Cogpunk's screen shaders (0.17.0). Vanilla's
	/// <c>ScreenShaderData.Apply</c> (decompiled) gives its shaders <c>uScreenPosition</c> = the zoomed view's top-left minus
	/// <c>Main.offScreenRange</c> (192 px) and shifts <c>uTargetPosition</c> by the same, so the two only agree with each
	/// other; a shader that maps a pixel to the world from <c>uScreenPosition</c> and compares it with a plain world position
	/// lands 192 px off (the artifact aura's second, displaced bend). Ours use <c>uViewTopLeft</c> and <c>uViewSize</c>
	/// instead: <c>world = uViewTopLeft + coords * uViewSize</c>.
	/// </summary>
	public static class SceneFilterView
	{
		/// <summary>The view's top-left in world px, the zoom folded in (vanilla's own formula without the offset).</summary>
		public static Vector2 TopLeft {
			get {
				Vector2 half = new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f;
				return Main.screenPosition + half * (Vector2.One - Vector2.One / Main.GameViewMatrix.Zoom);
			}
		}

		/// <summary>The view's size in world px.</summary>
		public static Vector2 Size => new Vector2(Main.screenWidth, Main.screenHeight) / Main.GameViewMatrix.Zoom;

		public static void Set(Effect fx) {
			fx.Parameters["uViewTopLeft"]?.SetValue(TopLeft);
			fx.Parameters["uViewSize"]?.SetValue(Size);
		}
	}
}
