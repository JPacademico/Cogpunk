using System;
using System.Numerics;
using Terraria;
using Vector2 = Microsoft.Xna.Framework.Vector2;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Is there still a way out? (0.89.0, for the two of the Lethal Learning Mechanism; user: "make modifications and security measures so when there is the duplicate their attacks dont overlap and turn into a
	/// impossible to dodge set up, it should be harder to dodge when they both are attacking but not impossible".) Whoever is about to throw something asks this first, with everything that is in the air already
	/// and what they mean to add.
	/// <para>The air round a player is <see cref="Columns"/> x <see cref="Rows"/> cells of a tile each, a bit a cell. Step by step what can be reached grows by one cell (straight, then straight or slanting, in
	/// turns), and what is solid or covered at that moment is taken away (<see cref="Step"/>). Nothing left: nobody could have lived through it. A step costs some 48 machine words, a line that is
	/// covered one word a row, so a question of a second and a half costs a few hundredths of a millisecond; it lives on the stack and allocates nothing.</para>
	/// <para>Its player is slower than most and in no hurry: how many ticks a step takes, when they begin to move, and how much room they like to have round them is up to whoever asks.</para>
	/// </summary>
	public ref struct WayOut
	{
		public const int Columns = 64, Rows = 48, Memory = Rows * 3;
		public const float Cell = 16f;

		private readonly Span<ulong> reach, covered, solid;
		private readonly Vector2 corner;                                     // the middle of the first cell
		private readonly float halfWide, halfTall;                           // of the box that has to stay clear
		private bool slant;

		/// <summary>Somebody of <paramref name="player"/>'s size at <paramref name="start"/> (their middle), who keeps <paramref name="margin"/> px clear of everything; <paramref name="memory"/>: <see
		/// cref="Memory"/> words on the caller's stack.</summary>
		public WayOut(Player player, Vector2 start, float margin, Span<ulong> memory) {
			reach = memory.Slice(0, Rows);
			covered = memory.Slice(Rows, Rows);
			solid = memory.Slice(Rows * 2, Rows);
			memory.Clear();
			corner = start - new Vector2(Columns / 2, Rows / 2) * Cell;
			halfWide = player.width * 0.5f + margin;
			halfTall = player.height * 0.5f + margin;
			slant = false;
			Ground(player.width, player.height);
			for (int r = -1; r <= 1; r++) {                                   // a little either way: nobody stands quite where one thinks
				reach[Rows / 2 + r] = 7UL << (Columns / 2 - 1);
				reach[Rows / 2 + r] &= ~solid[Rows / 2 + r] | (r == 0 ? 1UL << (Columns / 2) : 0UL);
			}
		}

		/// <summary>Which cells nobody fits into. All of them lie alike to the tiles, a tile apart: so the tiles are read once, and a cell is a few of their bits.</summary>
		private readonly void Ground(int width, int height) {
			int left = (int)MathF.Floor((corner.X - width * 0.5f) / Cell), top = (int)MathF.Floor((corner.Y - height * 0.5f) / Cell);
			int across = (int)MathF.Floor((corner.X + width * 0.5f - 0.1f) / Cell) - left, down = (int)MathF.Floor((corner.Y + height * 0.5f - 0.1f) / Cell) - top;
			across = Math.Clamp(across, 0, 6);
			down = Math.Clamp(down, 0, 7);
			for (int y = 0; y < Rows + down; y++) {
				UInt128 row = UInt128.Zero;
				for (int x = 0; x < Columns + across; x++) {
					if (Blocks(left + x, top + y)) {
						row |= UInt128.One << x;
					}
				}
				if (row == UInt128.Zero) {
					continue;
				}
				UInt128 any = row;
				for (int k = 1; k <= across; k++) {
					any |= row >> k;
				}
				ulong cells = (ulong)any;
				for (int r = Math.Max(0, y - down); r <= y && r < Rows; r++) {
					solid[r] |= cells;
				}
			}
		}

		private static bool Blocks(int x, int y) {
			if (x < 1 || y < 1 || x >= Main.maxTilesX - 1 || y >= Main.maxTilesY - 1) {
				return true;
			}
			Tile tile = Main.tile[x, y];
			return tile.HasUnactuatedTile && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType];
		}

		/// <summary>Until the next <see cref="Step"/>: a box of twice <paramref name="wide"/> by twice <paramref name="tall"/> px lies everywhere along the line from <paramref name="a"/> to <paramref name="b"/> (a beam, or
		/// something that flies from here to there in that time).</summary>
		public readonly void Cover(Vector2 a, Vector2 b, float wide, float tall) {
			if (!float.IsFinite(a.X + a.Y + b.X + b.Y)) {
				return;
			}
			float hx = wide + halfWide, hy = tall + halfTall;
			a -= corner;
			b -= corner;
			if (a.Y > b.Y) {
				(a, b) = (b, a);
			}
			float down = b.Y - a.Y, along = b.X - a.X;
			int first = Math.Max(0, (int)MathF.Ceiling(Math.Max(-Cell, a.Y - hy) / Cell)), last = (int)MathF.Floor(Math.Min(Rows * Cell, b.Y + hy) / Cell);
			for (int r = first; r <= last && r < Rows; r++) {
				float y = r * Cell, from = 0f, to = 1f;
				if (down > 0.01f) {
					from = Math.Clamp((y - hy - a.Y) / down, 0f, 1f);
					to = Math.Clamp((y + hy - a.Y) / down, 0f, 1f);
				}
				float x0 = a.X + along * from, x1 = a.X + along * to;
				if (x0 > x1) {
					(x0, x1) = (x1, x0);
				}
				if (x1 + hx < 0f || x0 - hx > (Columns - 1) * Cell) {
					continue;
				}
				int c0 = Math.Max(0, (int)MathF.Ceiling(Math.Max(0f, x0 - hx) / Cell)), c1 = Math.Min(Columns - 1, (int)MathF.Floor(Math.Min(Columns * Cell, x1 + hx) / Cell));
				if (c0 <= c1) {
					covered[r] |= ulong.MaxValue >> (Columns - 1 - c1 + c0) << c0;
				}
			}
		}

		/// <summary>One step on: they go one cell further, or none (<paramref name="moves"/>); what is covered now is closed. How many cells are left to them.</summary>
		public int Step(bool moves = true) {
			slant = !slant;
			ulong above = 0UL;
			int left = 0;
			for (int r = 0; r < Rows; r++) {
				ulong here = reach[r];
				if (moves) {
					ulong below = r + 1 < Rows ? reach[r + 1] : 0UL, up = above | below;
					above = here;
					here |= here << 1 | here >> 1 | up;
					if (slant) {
						here |= up << 1 | up >> 1;
					}
				}
				here &= ~(solid[r] | covered[r]);
				reach[r] = here;
				covered[r] = 0UL;
				left += BitOperations.PopCount(here);
			}
			return left;
		}
	}
}
