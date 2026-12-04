using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Core.Safety
{
	/// <summary>
	/// Room for something to appear in (0.16.0: the Fungimancer's toadstools and frog "getting stuck inside blocks when
	/// spawning too close to terrain"). A box of the spawn's size with no solid tile in it (vanilla's
	/// <c>Collision.SolidCollision</c>: solid, unactuated, not a platform), searched from where the spawn was meant to be
	/// outwards over a fixed table of tile offsets (nearest first, upwards first on a tie: things fall), so the search is a
	/// capped loop of at most <see cref="MaxCandidates"/> boxes and the spawn lands in the nearest open air. A walker set
	/// down there falls to the ground by itself; nothing ever starts inside the rock.
	/// </summary>
	public static class SpawnSpots
	{
		public const int MaxRadius = 6;                                  // tiles
		private static readonly Point[] Offsets = BuildOffsets(MaxRadius);

		public static int MaxCandidates => Offsets.Length;

		private static Point[] BuildOffsets(int radius) {
			List<Point> list = new((2 * radius + 1) * (2 * radius + 1));
			for (int dy = -radius; dy <= radius; dy++) {
				for (int dx = -radius; dx <= radius; dx++) {
					list.Add(new Point(dx, dy));
				}
			}
			list.Sort(static (a, b) => {
				int da = a.X * a.X + a.Y * a.Y, db = b.X * b.X + b.Y * b.Y;
				if (da != db) {
					return da.CompareTo(db);
				}
				return a.Y != b.Y ? a.Y.CompareTo(b.Y) : Math.Abs(a.X).CompareTo(Math.Abs(b.X));
			});
			return list.ToArray();
		}

		/// <summary>
		/// The nearest open box of <paramref name="width"/> x <paramref name="height"/> game px, searched from <paramref
		/// name="wantBottom"/> (the box's bottom middle, world px) outwards by whole tiles up to <paramref name="maxTiles"/>
		/// tiles away; true with its bottom middle in <paramref name="bottom"/>, false when every box that near is in the rock
		/// or off the world's edge (the caller then doesn't spawn). Allocation-free.
		/// </summary>
		public static bool TryFindClear(Vector2 wantBottom, int width, int height, int maxTiles, out Vector2 bottom) {
			bottom = wantBottom;
			if (!MathSafety.IsFinite(wantBottom) || width <= 0 || height <= 0) {
				return false;
			}
			int limit = Math.Clamp(maxTiles, 0, MaxRadius);
			int limit2 = limit * limit;
			for (int k = 0; k < Offsets.Length; k++) {
				Point o = Offsets[k];
				if (o.X * o.X + o.Y * o.Y > limit2) {
					break;                                                 // sorted by distance: nothing nearer is left
				}
				Vector2 at = wantBottom + new Vector2(o.X * 16f, o.Y * 16f);
				Vector2 topLeft = new(at.X - width * 0.5f, at.Y - height);
				if (!TileSafety.InWorld((int)(topLeft.X / 16f) - 1, (int)(topLeft.Y / 16f) - 1)
					|| !TileSafety.InWorld((int)((topLeft.X + width) / 16f) + 1, (int)((topLeft.Y + height) / 16f) + 1)) {
					continue;
				}
				if (!Collision.SolidCollision(topLeft, width, height)) {
					bottom = at;
					return true;
				}
			}
			return false;
		}

		/// <summary>A solid block for things that fall or walk: a tile that is there, not actuated, solid and not a platform
		/// (what <c>Collision.SolidCollision</c> stops at). Out of the world counts as solid.</summary>
		public static bool IsSolid(int i, int j) {
			if (!TileSafety.TryGetTile(i, j, out Tile tile)) {
				return true;
			}
			return tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType];
		}
	}
}
