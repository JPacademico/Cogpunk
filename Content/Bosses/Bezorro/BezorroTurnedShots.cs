using System;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// The shots Bezorro turns back are his attacks too, so they ignore half the defense like the rest (0.46.0, user, 2026-12-16:
	/// "bezorro should ignore 50% of player defense in every attack"). He turns a shot on its shooter's client (<see
	/// cref="Bezorro.OnHitByProjectile"/>), which marks the shot's slot here; it flies back at that shooter, and vanilla works a
	/// hostile shot's hit out on the hit player's own client against the local player only (decompiled <c>Projectile.Damage</c>),
	/// so the mark never has to leave that client. A slot's mark holds its shot's type and runs out after <see
	/// cref="MarkTicks"/>; vanilla clears <c>reflected</c> in <c>SetDefaults</c>, so a new shot in the slot is never taken for it.
	/// </summary>
	public sealed class BezorroTurnedShots : ModPlayer
	{
		public const int MarkTicks = 600;

		private static readonly int[] turnedType = new int[Main.maxProjectiles + 1];     // the turned shot's type + 1, by slot
		private static readonly uint[] turnedUntil = new uint[Main.maxProjectiles + 1];

		/// <summary>The shooter's client: <paramref name="projectile"/> was just turned back by him.</summary>
		internal static void Mark(Projectile projectile) {
			int i = projectile.whoAmI;
			if (i < 0 || i >= turnedType.Length) {
				return;
			}
			turnedType[i] = projectile.type + 1;
			turnedUntil[i] = Main.GameUpdateCount + MarkTicks;
		}

		private static bool IsTurned(Projectile projectile) {
			int i = projectile.whoAmI;
			return projectile.reflected && projectile.hostile && i >= 0 && i < turnedType.Length && turnedType[i] == projectile.type + 1
				&& Main.GameUpdateCount < turnedUntil[i];
		}

		public override void ModifyHitByProjectile(Projectile proj, ref Player.HurtModifiers modifiers) {
			if (IsTurned(proj)) {
				Bezorro.Pierce(ref modifiers);
			}
		}

		public override void OnEnterWorld() {
			Array.Clear(turnedType);
			Array.Clear(turnedUntil);
		}
	}
}
