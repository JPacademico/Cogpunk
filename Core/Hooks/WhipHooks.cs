using System;
using System.Collections.Generic;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Gives the mod's whips their own motion (<see cref="LashMotion"/>). Vanilla works out a whip's shape in one place, <c>Projectile.FillWhipControlPoints</c> (decompiled 1.4.4), and asks it for the hits, the tiles it cuts,
	/// the crack's sound and the flasks' lights; this answers for a <see cref="LashProjectile"/> and leaves every other whip to vanilla. Without the detour (or if a lash's shape came out wrong) they move as vanilla's do.
	/// </summary>
	public sealed class WhipHooks : ModSystem
	{
		public override void Load() {
			try {
				On_Projectile.FillWhipControlPoints += Fill;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.Whips", e);
			}
		}

		private static void Fill(On_Projectile.orig_FillWhipControlPoints orig, Projectile proj, List<Vector2> controlPoints) {
			if (proj?.ModProjectile is LashProjectile lash && lash.Shape(controlPoints, lash.Done)) {
				return;
			}
			orig(proj, controlPoints);
		}
	}
}
