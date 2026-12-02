using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Enemy bits float: a body gore that falls into water or honey rises to the surface and bobs there, slowed, instead
	/// of sinking through it (vanilla gives a plain gore its gravity and tile collisions only: liquid isn't a tile, decompiled
	/// <c>Gore.Update</c>, so every chunk sank to the bottom).
	/// <para>Why this lives in Core/Hooks: tModLoader 1.4.4 has no hook for vanilla gores (only a <c>ModGore</c>'s own), so this
	/// detours <c>Gore.Update</c> and runs after it. Only plain bits float: vanilla's special gores keep their own behaviour
	/// (<c>GoreID.Sets.SpecialAI</c> 1-3: leaves, bubbles, smoke rings; liquid droplets; the floating bubbles 411-430; the clouds
	/// 907-909; the coins 1218), and lava keeps swallowing them. If the detour can't be applied, one error is logged and gores
	/// sink as vanilla's do. <see cref="SlowMotionHooks"/> detours the same method to hold gores in a slow motion: the float
	/// asks <see cref="SlowMotion.ShouldUpdate"/> with the gore's position before the update, the same test, so it acts only on
	/// the ticks the gore really moved, whichever detour wraps the other.</para>
	/// <para>One or two tile reads a gore a tick, clients only (vanilla doesn't update gores on a server); tiles
	/// bounds-checked, velocities finite and capped.</para>
	/// </summary>
	public sealed class GoreFloatHooks : ModSystem
	{
		public const float Rise = 0.32f, MaxRise = 2.2f, Bob = 0.45f;

		public static bool Loaded { get; private set; }

		public override void Load() {
			try {
				On_Gore.Update += Float;
				Loaded = true;
			}
			catch (Exception e) {
				Loaded = false;
				SafeLog.Error("Hooks.GoreFloat", e);
			}
		}

		public override void Unload() {
			Loaded = false;
		}

		private static void Float(On_Gore.orig_Update orig, Gore self) {
			Vector2 before = self.position;
			orig(self);
			if (!self.active || Main.dedServ || !Floats(self.type) || !self.sticky || !SlowMotion.ShouldUpdate(before)) {
				return;                                                   // a slow motion held it this tick: it didn't move, so the water waits too
			}
			Vector2 centre = self.position + new Vector2(8f);
			int tx = (int)(centre.X / 16f), ty = (int)(centre.Y / 16f);
			if (!TileSafety.TryGetTile(tx, ty, out Tile tile) || tile.LiquidAmount == 0 || tile.LiquidType == LiquidID.Lava) {
				return;
			}
			float surface = ty * 16f + 16f - tile.LiquidAmount / 16f;
			if (TileSafety.TryGetTile(tx, ty - 1, out Tile above) && above.LiquidAmount > 0 && above.LiquidType != LiquidID.Lava) {
				surface = (ty - 1) * 16f + 16f - above.LiquidAmount / 16f;   // deeper: the surface is a tile up (or more: it keeps rising)
			}
			float depth = centre.Y - surface;
			if (!float.IsFinite(depth) || depth < -4f) {
				return;                                                   // above the water: vanilla's fall
			}
			if (depth > 2f) {
				self.velocity.Y = Math.Max(self.velocity.Y * 0.8f - Rise, -MaxRise);   // rises, slowed by the water
				self.velocity.X *= 0.94f;
			}
			else {
				self.velocity.Y = self.velocity.Y * 0.5f + (depth > 0f ? -0.12f : 0.06f) + MathF.Sin(self.timeLeft * 0.08f + self.position.X * 0.05f) * Bob * 0.1f;
				self.velocity.X *= 0.97f;
				self.rotation *= 0.96f;                                   // settles flat on the surface
			}
			if (!MathSafety.IsFinite(self.velocity)) {
				self.velocity = Vector2.Zero;
			}
		}

		/// <summary>A plain body gore (vanilla's or a mod's): one with no special behaviour of its own.</summary>
		private static bool Floats(int type) {
			if (type <= 0 || type >= GoreID.Sets.SpecialAI.Length || GoreID.Sets.SpecialAI[type] != 0) {
				return false;
			}
			if (type < GoreID.Sets.LiquidDroplet.Length && GoreID.Sets.LiquidDroplet[type]) {
				return false;
			}
			return !(type >= 411 && type <= 430) && !(type >= 907 && type <= 909) && !(type >= 580 && type <= 582) && type != 1218;
		}
	}
}
