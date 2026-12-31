// Written by art/secrets/altar/make_puzzling_altar_art.py: change it there.
using Microsoft.Xna.Framework;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>The runic drawing's five pieces as they are cut: the one on the table, then upper right, lower right, lower left, upper left.</summary>
	public static class AltarArtData
	{
		public const int Pieces = 5, CellPx = 128, Stride = 130, WindowW = 560, WindowH = 352;
		/// <summary>The tablet's middle, the tray and the words' panel in the window (px from its corner).</summary>
		public static readonly Point Board = new(180, 190);
		public static readonly Rectangle Tray = new(304, 44, 240, 248), Words = new(304, 304, 240, 34);
		/// <summary>The middle of each piece's cell from the tablet's middle, px, where it belongs.</summary>
		public static readonly Point[] Home = { new(0, 0), new(50, -48), new(42, 42), new(-48, 42), new(-40, -48) };
		/// <summary>What each covers: a bit for every 4 x 4 px of its cell, a row a number, the leftmost column its highest bit.</summary>
		public static readonly uint[][] Covers = {
			new uint[] { 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x03C3C000u, 0x03EFF000u, 0x03FFF000u, 0x03FFF000u, 0x01FFF000u, 0x00FFF000u, 0x01FFFF80u, 0x01FFFF80u, 0x03FFFFC0u, 0x03FFFFC0u, 0x03FFFFC0u, 0x03FFFFC0u, 0x01FFFF80u, 0x01FFFF80u, 0x000FFF00u, 0x000FFF80u, 0x000FFFC0u, 0x000FFFC0u, 0x000FF7C0u, 0x0003C3C0u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u },
			new uint[] { 0x00000000u, 0x00000000u, 0x00000000u, 0x08000000u, 0x1FC00000u, 0x1FF80000u, 0x1FFE0000u, 0x1FFF8000u, 0x1FFFC000u, 0x01FFE000u, 0x01FFF000u, 0x01FFF800u, 0x01FFFC00u, 0x1FFFFE00u, 0x1FFFFF00u, 0x1FFFFF00u, 0x1FFFFF80u, 0x1FFFFFC0u, 0x0FFFFFC0u, 0x01FFFFC0u, 0x00FFFFE0u, 0x01FFFFE0u, 0x01FFFFE0u, 0x01FFFFF0u, 0x00CFE7F0u, 0x000FC3F0u, 0x0007C3F0u, 0x0007C3F0u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u },
			new uint[] { 0x00000000u, 0x00000200u, 0x00000F00u, 0x00000F80u, 0x00000F80u, 0x0001FFFCu, 0x0001FFFCu, 0x0001FFFCu, 0x0003FFFCu, 0x0003FFFCu, 0x0007FFF8u, 0x0001FFF8u, 0x0001FFF8u, 0x0021FFF8u, 0x00E1FFF0u, 0x07FFFFF0u, 0x07FFFFE0u, 0x07FFFFE0u, 0x07FFFFC0u, 0x07FFFF80u, 0x3FFFFF80u, 0x3FFFFF00u, 0x7FFFFE00u, 0x3FFFFC00u, 0x1FFFF800u, 0x07FFE000u, 0x07FFC000u, 0x07FF0000u, 0x07FC0000u, 0x07C00000u, 0x00000000u, 0x00000000u },
			new uint[] { 0x00000000u, 0x00100000u, 0x00780000u, 0x007C0000u, 0x007C0000u, 0x0FFFC000u, 0x1FFFE000u, 0x0FFFE000u, 0x0FFFE000u, 0x0FFFF700u, 0x0FFFFF80u, 0x0FFFFF80u, 0x07FFFF00u, 0x07FFFF00u, 0x07FFFFC0u, 0x03FFFFF0u, 0x03FFFFF0u, 0x01FFFFF0u, 0x01FFFFF0u, 0x00FFFFF0u, 0x007FFF80u, 0x003FFF00u, 0x001FFF00u, 0x000FFF80u, 0x0007FFF0u, 0x0003FFF0u, 0x0000FFF0u, 0x00007FF0u, 0x00000FF0u, 0x000001F0u, 0x00000000u, 0x00000000u },
			new uint[] { 0x00000000u, 0x00000000u, 0x00000000u, 0x00000040u, 0x00001FC0u, 0x0000FFC0u, 0x0003FFC0u, 0x0007FFC0u, 0x001FFFC0u, 0x003FFFF8u, 0x007FFFFCu, 0x00FFFFFCu, 0x01FFFFFCu, 0x03FFFFD8u, 0x03FFFFC0u, 0x07FFFFC0u, 0x0FFFFFC0u, 0x0FFFFFC0u, 0x1FFF0FC0u, 0x1FFF0C00u, 0x1FFF0000u, 0x3FFF0000u, 0x3FFFC000u, 0x3FFFC000u, 0x3F3F8000u, 0x3E1F8000u, 0x3E1F8000u, 0x7E1F8000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u },
		};
	}
}
