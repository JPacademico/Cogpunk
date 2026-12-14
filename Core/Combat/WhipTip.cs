using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Where a whip struck (0.38.0, the Stingwhip: "deal 50% more damage when hitting with the tip"). Vanilla's whip collision
	/// tests the projectile's own box centred on each control point of the lash (decompiled <c>Projectile.Colliding</c>: the whip
	/// branch fills <c>FillWhipControlPoints</c> and moves <c>myRect</c> onto each point), so a hit "with the tip" is one whose
	/// target box meets that box on one of the lash's last <c>points</c> control points. Called from the whip's
	/// <c>ModifyHitNPC</c>, the same tick as the collision (the points depend only on the synced whip state). One reused list (D1).
	/// </summary>
	public static class WhipTip
	{
		private static readonly List<Vector2> points = new(64);

		public static bool Touches(Projectile whip, Rectangle target, int tipPoints) {
			points.Clear();
			Projectile.FillWhipControlPoints(whip, points);
			int count = points.Count;
			if (count < 2) {
				return false;
			}
			Rectangle box = whip.Hitbox;
			for (int k = System.Math.Max(0, count - tipPoints); k < count; k++) {
				Point p = points[k].ToPoint();
				box.Location = new Point(p.X - box.Width / 2, p.Y - box.Height / 2);
				if (box.Intersects(target)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The lash's tip point this tick (the last control point), or the whip's centre when it has none.</summary>
		public static Vector2 TipPoint(Projectile whip) {
			points.Clear();
			Projectile.FillWhipControlPoints(whip, points);
			return points.Count > 0 ? points[^1] : whip.Center;
		}
	}
}
