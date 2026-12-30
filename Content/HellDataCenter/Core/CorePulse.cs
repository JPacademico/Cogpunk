using System;
using Microsoft.Xna.Framework;
using Terraria;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter.Core
{
	/// <summary>
	/// The stone's beat: every <see cref="Seconds"/> it beats twice, and the light runs out from it through the floors, the servers and the lamps, <see cref="Speed"/> tiles a second, to the gate. A look, worked out from
	/// the client's own clock wherever it is asked for: nothing is kept or sent.
	/// </summary>
	public static class CorePulse
	{
		public const float Seconds = 7f, Speed = 90f, Second = 0.32f, Fade = 0.85f;

		/// <summary>How far along the beat a tile is, in seconds since it reached it (0 to <see cref="Seconds"/>).</summary>
		private static float Since(int i, int j) {
			Rectangle area = CenterSystem.Area;
			float far = Math.Abs(i - area.X - L.RingX) + Math.Abs(j - area.Y - L.RingY);
			float t = (Main.GlobalTimeWrappedHourly - far / Speed) / Seconds;
			return (t - MathF.Floor(t)) * Seconds;
		}

		/// <summary>The beat's light at a tile now, 0 to 1.</summary>
		public static float At(int i, int j) {
			float t = Since(i, j);
			float a = Math.Max(0f, 1f - t / Fade), b = t < Second ? 0f : Math.Max(0f, 1f - (t - Second) / Fade) * 0.7f;
			return Math.Max(a * a, b * b);
		}

		/// <summary>The number of the beat now, at the stone itself.</summary>
		public static int Count => (int)(Main.GlobalTimeWrappedHourly / Seconds);
	}
}
