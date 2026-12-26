using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.WorldGeneration
{
	/// <summary>
	/// Every structure Cogpunk builds in a world, with the tiles it takes (0.75.0, user: "make sure that one grotto garden allways
	/// generate on the world and verify security measures for generation conflict").
	/// <para>Vanilla's own map of protected structures (<c>GenVars.structures</c>) only knows the world being generated: once a world is
	/// loaded it is empty, or still another world's, so what is built into an older world on its first load could not ask it. Here each
	/// structure's system adds its box once, in <c>Load</c>, as a live reading of what it keeps and saves; every builder asks <see
	/// cref="IsFree"/> before it changes a tile, in a new world and in an older one, and whatever digs outwards asks <see cref="At"/>
	/// for the tile ahead of it.</para>
	/// <para>When a world has been generated the boxes are held against each other once (<see cref="PostWorldGen"/>): two that overlap are
	/// a bug, and it is logged with their names.</para>
	/// </summary>
	public sealed class StructureRegistry : ModSystem
	{
		private readonly record struct Entry(string Name, Func<Rectangle> Box);

		private static readonly List<Entry> entries = new();

		/// <summary>Adds a structure by <paramref name="name"/>: <paramref name="box"/> reads the tiles it takes in the loaded world now
		/// (empty while this world has none). A structure of several boxes adds each under its own name.</summary>
		public static void Add(string name, Func<Rectangle> box) {
			if (box != null && !string.IsNullOrEmpty(name)) {
				entries.RemoveAll(e => e.Name == name);
				entries.Add(new Entry(name, box));
			}
		}

		public override void Unload() => entries.Clear();

		private static bool Taken(Rectangle r) => r.Width > 0 && r.Height > 0;

		/// <summary>Whether <paramref name="box"/>, with <paramref name="gap"/> tiles round it, touches no structure (but those whose name
		/// starts with <paramref name="self"/>).</summary>
		public static bool IsFree(Rectangle box, int gap, string self = null) {
			box.Inflate(gap, gap);
			foreach (Entry e in entries) {
				Rectangle r = e.Box();
				if (Taken(r) && box.Intersects(r) && !(self != null && e.Name.StartsWith(self, StringComparison.Ordinal))) {
					return false;
				}
			}
			return true;
		}

		/// <summary>Whether a structure (but <paramref name="self"/>'s) takes the tile, or lies within <paramref name="gap"/> tiles of it.</summary>
		public static bool At(int x, int y, int gap = 0, string self = null) => !IsFree(new Rectangle(x, y, 1, 1), gap, self);

		/// <summary>Every structure this world has, by name (for the checks and the tests).</summary>
		public static List<(string Name, Rectangle Box)> All() {
			List<(string, Rectangle)> all = new();
			foreach (Entry e in entries) {
				Rectangle r = e.Box();
				if (Taken(r)) {
					all.Add((e.Name, r));
				}
			}
			return all;
		}

		/// <summary>The pairs that overlap (parts of one structure, "Name.Part", may).</summary>
		public static List<string> Conflicts() {
			List<string> found = new();
			List<(string Name, Rectangle Box)> all = All();
			for (int a = 0; a < all.Count; a++) {
				for (int b = a + 1; b < all.Count; b++) {
					if (all[a].Box.Intersects(all[b].Box) && Root(all[a].Name) != Root(all[b].Name)) {
						found.Add($"{all[a].Name} {all[a].Box} and {all[b].Name} {all[b].Box}");
					}
				}
			}
			return found;
		}

		private static string Root(string name) {
			int dot = name.IndexOf('.');
			return dot < 0 ? name : name[..dot];
		}

		/// <summary>A new world is done: no two structures may share a tile.</summary>
		public override void PostWorldGen() {
			foreach (string pair in Conflicts()) {
				SafeLog.Warn("WorldGen.Conflict", "Two structures overlap: {0}.", pair);
			}
		}
	}
}
