using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Secrets.Generation;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// Where the Hidden Grotto is (<see cref="HiddenGrottoBuilder"/>): its chamber, its whole footprint and the fifth Fundamental
	/// Stone's top-left tile. A new world builds it after vanilla's last pass (<see cref="HiddenGrottoPass"/>); a world
	/// without one (made before 0.28.0, or where no place was found) tries as it is loaded (the server or a single player, before
	/// anyone joins), and the build refuses any footprint that isn't natural ground there (no player's
	/// work is ever carved). Saved by name with defaults, sent with the world data.
	/// <para>0.62.0: the grotto's shell is unbreakable (<see cref="Ruins.Tiles.GrottoRockTile"/>); a grotto built before it gets its
	/// shell once on load (<see cref="HiddenGrottoBuilder.UpgradeShell"/>, a second world flag).</para>
	/// </summary>
	public sealed class HiddenGrottoSystem : ModSystem
	{
		private const string AfterEverything = "Final Cleanup";
		private const int RetrofitSalt = 0x47524F54;              // "GROT": the older world's own stream of the seed

		private static int shellFlag = -1;

		public static Rectangle Chamber { get; private set; }
		public static Rectangle Footprint { get; private set; }
		public static Point Stone { get; private set; }
		public static bool Exists => Chamber.Width > 0 && Chamber.Height > 0;

		internal static void Set(HiddenGrottoBuilder.Result result) {
			Chamber = result.Chamber;
			Footprint = result.Footprint;
			Stone = result.Stone;
		}

		public static bool Contains(Vector2 world) => Exists && Chamber.Contains(world.ToTileCoordinates());

		/// <summary>In its chamber or its floor and vault (the clients know no more of it than that): what it is built of there stays.</summary>
		internal static bool Keeps(int i, int j) => Exists && i >= Chamber.Left - Round && i < Chamber.Right + Round && j >= Chamber.Top - Round && j < Chamber.Bottom + Round;

		private const int Round = 3;

		/// <summary>Its name among the mod's structures (<see cref="StructureRegistry"/>).</summary>
		internal const string StructureName = "HiddenGrotto";

		public override void Load() {
			StructureRegistry.Add(StructureName, static () => Exists ? Footprint : default);
			shellFlag = WorldFlagSystem.Register("HiddenGrottoShell");
		}

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, AfterEverything, new HiddenGrottoPass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			if (shellFlag >= 0) {
				WorldFlagSystem.Flag(shellFlag) = true;            // built with its unbreakable shell
			}
		}

		public override void ClearWorld() {
			Chamber = default;
			Footprint = default;
			Stone = default;
		}

		/// <summary>A world without a grotto tries to build it as it is loaded (the server or a single player, before anyone joins).
		/// A grotto built before 0.62.0 gets its unbreakable shell once.</summary>
		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient || shellFlag < 0) {
				return;
			}
			if (!Exists) {
				try {
					if (HiddenGrottoBuilder.TryBuild(new UnifiedRandom(Main.worldID ^ RetrofitSalt), retrofit: true, out HiddenGrottoBuilder.Result result)) {
						Set(result);
						WorldFlagSystem.Flag(shellFlag) = true;     // built now: it has its shell
					}
				}
				catch (System.Exception e) {
					SafeLog.Warn("Grotto.Retrofit", "Hidden Grotto: the older world's build failed ({0}); the world is unchanged past that point.", e.Message);
				}
			}
			if (Exists && !WorldFlagSystem.Get(shellFlag)) {
				WorldFlagSystem.Flag(shellFlag) = true;
				try {
					int changed = HiddenGrottoBuilder.UpgradeShell(Chamber, Footprint);
					SafeLog.Info("Grotto.Shell", $"Hidden Grotto: an older world's grotto got its unbreakable shell ({changed} cells).");
				}
				catch (System.Exception e) {
					SafeLog.Warn("Grotto.ShellFailed", "Hidden Grotto: the shell upgrade failed ({0}); the grotto is unchanged past that point.", e.Message);
				}
			}
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Exists) {
				tag["grottoChamber"] = new[] { Chamber.X, Chamber.Y, Chamber.Width, Chamber.Height };
				tag["grottoFootprint"] = new[] { Footprint.X, Footprint.Y, Footprint.Width, Footprint.Height };
				tag["grottoStone"] = new[] { Stone.X, Stone.Y };
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			Chamber = Rect(tag, "grottoChamber");
			Footprint = Rect(tag, "grottoFootprint");
			int[] s = tag.ContainsKey("grottoStone") ? tag.GetIntArray("grottoStone") : null;
			Stone = s != null && s.Length == 2 ? new Point(s[0], s[1]) : default;
		}

		private static Rectangle Rect(TagCompound tag, string key) {
			int[] r = tag.ContainsKey(key) ? tag.GetIntArray(key) : null;
			return r != null && r.Length == 4 && r[2] > 0 && r[3] > 0 ? new Rectangle(r[0], r[1], r[2], r[3]) : default;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write(Chamber.X);
			writer.Write(Chamber.Y);
			writer.Write(Chamber.Width);
			writer.Write(Chamber.Height);
			writer.Write(Stone.X);
			writer.Write(Stone.Y);
		}

		public override void NetReceive(BinaryReader reader) {
			int x = reader.ReadInt32(), y = reader.ReadInt32(), w = reader.ReadInt32(), h = reader.ReadInt32();
			int sx = reader.ReadInt32(), sy = reader.ReadInt32();
			Chamber = w > 0 && h > 0 ? new Rectangle(x, y, w, h) : default;
			Stone = new Point(sx, sy);
		}
	}
}
