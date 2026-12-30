using Microsoft.Xna.Framework;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>Written by art/secrets/naga/make_naga_armor_art.py: what the Naga Scale armor's tail (<see cref="NagaTail"/>) is painted with, each from its shade to its light, and where
	/// its gold rings sit (shares of its length: from, to).</summary>
	public static class NagaTailData
	{
		public static readonly Color Edge = new(30, 16, 24);
		public static readonly Color[] Scales = { new(66, 38, 50), new(84, 52, 62), new(104, 66, 76), new(124, 84, 90) };
		public static readonly Color[] Belly = { new(138, 90, 60), new(165, 113, 76), new(194, 142, 98), new(222, 180, 132) };
		public static readonly Color[] Gold = { new(162, 116, 42), new(205, 163, 63), new(223, 185, 78), new(246, 231, 161) };
		public static readonly float[] Rings = { 0.13f, 0.185f, 0.52f, 0.56f, 0.6f, 0.64f };
	}
}
