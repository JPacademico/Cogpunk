using System;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ModLoader;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter.Core
{
	/// <summary>
	/// The pictures on the Hellish Data Center's walls that are larger than any thing of tiles: what holds the ring and feeds from it (<c>CoreCradle</c>), the two cogged rings that turn round the stone (<c>CoreRing</c>,
	/// twelve frames, a tooth on in a loop), what they draw out of it (<c>CoreDraw</c>: threads of its light, blue as they leave it, green when the ring takes them) and the sigil on the front (<c>FrontSigil</c>). Each wall draws the piece that lies on it, by its own light (vanilla puts all its walls down first, so they lie over every wall
	/// and behind everything else); <see cref="BackdropMasks"/> says where there is anything to draw.
	/// </summary>
	public sealed class CenterBackdrops : ILoadable
	{
		public const int RingTicks = 7, RingFrames = 12, RingAcross = 4, DrawTicks = 5;
		/// <summary>The light climbs the trunk over the ring: a wave <see cref="ClimbTiles"/> long, <see cref="ClimbSpeed"/> tiles a second.</summary>
		private const float ClimbTiles = 7f, ClimbSpeed = 9f;

		private sealed class Picture
		{
			public Asset<Texture2D> Art, Glow;
			public string[] Mask;
			public int Left, Top;                                  // its upper left tile on the map

			/// <summary>The tile of it at a tile of the map; false where it has nothing.</summary>
			public bool At(int x, int y, out int column, out int row, out bool lit) {
				(column, row, lit) = (x - Left, y - Top, false);
				if (row < 0 || row >= Mask.Length || column < 0 || column >= Mask[0].Length || Mask[row][column] == '.') {
					return false;
				}
				lit = Mask[row][column] == 'g';
				return true;
			}
		}

		private static Picture cradle, ring, threads, sigil;

		public void Load(Mod mod) {
			static Picture Make(string name, string[] mask, int left, int top) => new() {
				Art = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Core/" + name), Glow = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Core/" + name + "_Glow"), Mask = mask, Left = left, Top = top,
			};
			cradle = Make("CoreCradle", BackdropMasks.Cradle, L.RingX - 24, L.RingY - 52);
			ring = Make("CoreRing", BackdropMasks.Ring, L.RingX - 13, L.RingY - 13);
			threads = new() { Glow = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Core/CoreDraw_Glow"), Mask = BackdropMasks.Draw, Left = L.RingX - 8, Top = L.RingY - 8 };        // nothing but light
			sigil = Make("FrontSigil", BackdropMasks.Sigil, L.SigilX, L.SigilY);
		}

		public void Unload() => cradle = ring = threads = sigil = null;

		/// <summary>From a wall's <c>PostDraw</c>: the pieces that lie on it.</summary>
		public static void Draw(int i, int j, SpriteBatch spriteBatch) {
			Rectangle area = CenterSystem.Area;
			int x = i - area.X, y = j - area.Y;
			if (cradle == null || !CenterSystem.ContainsTile(i, j)) {
				return;
			}
			float beat = CorePulse.At(i, j);
			if (x < L.Front) {
				Lay(sigil, i, j, x, y, spriteBatch, 0, 0, 0.70f + 0.30f * beat);
				return;
			}
			if (x < cradle.Left) {
				return;
			}
			Lay(cradle, i, j, x, y, spriteBatch, 0, 0, Trunk(x, y) ? Math.Max(Climb(y), beat) : 0.55f + 0.45f * beat);
			int frame = (int)(Main.GameUpdateCount / DrawTicks % RingFrames);
			Lay(threads, i, j, x, y, spriteBatch, frame % RingAcross * 256, frame / RingAcross * 256, 0.75f + 0.25f * beat);
			frame = (int)(Main.GameUpdateCount / RingTicks % RingFrames);
			Lay(ring, i, j, x, y, spriteBatch, frame % RingAcross * 416, frame / RingAcross * 416, 0.62f + 0.38f * beat);
		}

		/// <summary>The ring and the room in it: no lamp hangs there.</summary>
		public static bool InRing(int x, int y) => (x - L.RingX) * (x - L.RingX) + (y - L.RingY) * (y - L.RingY) < 14 * 14;

		/// <summary>The middle pipe over the ring, with the sight glasses.</summary>
		private static bool Trunk(int x, int y) => x - L.RingX is -1 or 0 && y < L.RingY - 14;

		private static float Climb(int y) => 0.62f + 0.38f * MathF.Sin((y + Main.GlobalTimeWrappedHourly * ClimbSpeed) * MathHelper.TwoPi / ClimbTiles);

		private static void Lay(Picture p, int i, int j, int x, int y, SpriteBatch spriteBatch, int left, int top, float shine) {
			if (!p.At(x, y, out int column, out int row, out bool lit)) {
				return;
			}
			Vector2 at = new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y) + (Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange));
			Rectangle source = new(left + column * 16, top + row * 16, 16, 16);
			if (p.Art?.IsLoaded == true) {
				spriteBatch.Draw(p.Art.Value, at, source, Lighting.GetColor(i, j));
			}
			if (lit && p.Glow?.IsLoaded == true) {
				spriteBatch.Draw(p.Glow.Value, at, source, Color.White * shine);
			}
		}

		/// <summary>The light they give, for the wall behind them: the ring, the crown's windows, the sigil.</summary>
		public static void Light(int i, int j, ref float r, ref float g, ref float b) {
			if (!CenterSystem.ContainsTile(i, j)) {
				return;
			}
			Rectangle area = CenterSystem.Area;
			int x = i - area.X, y = j - area.Y;
			if (x < L.Front) {
				int dx = x - L.SigilX - 6, dy = y - L.SigilY - 6;
				if (dx * dx + dy * dy < 22) {
					float k = 0.6f + 0.4f * CorePulse.At(i, j);
					(r, g, b) = (Math.Max(r, 0.72f * k), Math.Max(g, 0.60f * k), Math.Max(b, 0.16f * k));
				}
				return;
			}
			if (x < L.CoreLeft) {
				return;
			}
			int cx = x - L.RingX, cy = y - L.RingY, far = cx * cx + cy * cy;
			if (far is >= 92 and <= 132 || cx is >= -8 and <= 7 && cy == -14) {
				float k = 0.55f + 0.45f * CorePulse.At(i, j);
				(r, g, b) = (Math.Max(r, 0.26f * k), Math.Max(g, 0.74f * k), Math.Max(b, 0.12f * k));
			}
			else if (Trunk(x, y) && cy % 3 == 0) {
				float k = Climb(y);
				(r, g, b) = (Math.Max(r, 0.18f * k), Math.Max(g, 0.52f * k), Math.Max(b, 0.09f * k));
			}
			else if (far is >= 20 and < 60 && (cx + cy * 2) % 3 == 0) {                 // the threads
				(r, g, b) = (Math.Max(r, 0.16f), Math.Max(g, 0.34f), Math.Max(b, 0.36f));
			}
		}
	}
}
