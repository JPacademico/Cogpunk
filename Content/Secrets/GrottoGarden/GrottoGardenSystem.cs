using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.UI;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// Where the Grotto-Garden is (<see cref="GrottoGardenBuilder"/>), and its keeper: the Magical Snail is always on its mound. A new world
	/// builds the garden after vanilla's last pass; a world without one (made before 0.73.0, or where no place was found then) builds it as
	/// it is loaded (the server or a single player, before anyone joins), in natural ground only. <see cref="Build"/> is the only way in, and it
	/// does nothing while the world has one: every world has a garden and none has two (0.75.0). Saved by name with defaults,
	/// sent with the world data. The snail isn't saved: it is put back on its mound whenever it isn't there (<see cref="Keep"/>).
	/// <para><b>What it stands</b> (0.74.0, user: "make so if more than 30% of the garden grotto is destroied the snail gets pissed and
	/// puffs with magic making the quest failed forever"): the garden is surveyed as it is made (<see cref="Survey"/>: a bit a cell for a
	/// block of its own ground, one for a leaf wall; a garden made by 0.73.0 as it stands on its first load), and the server counts what
	/// is gone of it once a second (<see cref="Ruin"/>: the share of its blocks or of its walls, whichever is worse; plants, vines and herbs
	/// grow back and never count, and a block put back counts again). At <see cref="WarnAt"/> its lamps turn red and everyone is told;
	/// past <see cref="RuinLimit"/> it leaves for good (<see cref="Gone"/>, a world flag), and with it the peace of the place.</para>
	/// </summary>
	public sealed class GrottoGardenSystem : ModSystem
	{
		private const int RetrofitSalt = 0x534E4149;             // "SNAI": the older world's own stream of the seed
		private const int KeepEvery = 60;

		public const float RuinLimit = 0.30f, WarnAt = 0.15f;
		private const byte Block = 1, Wall = 2;

		/// <summary>Its name among the mod's structures (<see cref="StructureRegistry"/>).</summary>
		internal const string StructureName = "GrottoGarden";

		private static int goneFlag = -1;
		private static int timer;
		private static byte[] made;                               // the server's: what each cell of the garden's box held when it was made
		private static int madeBlocks, madeWalls;
		private static bool warned;

		/// <summary>The garden's inside, and the row of blocks its snail sits on (tiles).</summary>
		public static Rectangle Inside { get; private set; }
		public static Rectangle Stand { get; private set; }
		/// <summary>The passage that leads to it from the caves (empty in a world made before 0.75.0).</summary>
		public static Rectangle Way { get; private set; }
		/// <summary>The way the snail looks: 1 right, -1 left.</summary>
		public static int Facing { get; private set; } = 1;
		public static bool Exists => Inside.Width > 0 && Inside.Height > 0 && Stand.Width > 0;
		/// <summary>How much of it is destroyed, percent (synced).</summary>
		public static int Ruin { get; private set; }
		/// <summary>Its lamps are red: half of what it stands, or more.</summary>
		public static bool Upset => Ruin >= (int)(WarnAt * 100f);
		/// <summary>The snail has left this world for good.</summary>
		public static bool Gone => goneFlag >= 0 && WorldFlagSystem.Get(goneFlag);

		/// <summary>The garden's box with the ground round it.</summary>
		private static Rectangle Whole => new(Inside.X - GrottoGardenBuilder.Shell, Inside.Y - GrottoGardenBuilder.Shell,
			Inside.Width + 2 * GrottoGardenBuilder.Shell, Inside.Height + 2 * GrottoGardenBuilder.Shell);

		/// <summary>The point its foot rests on (world px).</summary>
		public static Vector2 Seat => new((Stand.X + Stand.Width / 2f) * 16f, Stand.Y * 16f);

		public static bool Contains(Vector2 world) => Exists && Inside.Contains(world.ToTileCoordinates());

		/// <summary>Builds the world's garden, if it has none: the world pass, or the load of a world without one.</summary>
		internal static bool Build(UnifiedRandom rand, bool retrofit) {
			if (Exists || !GrottoGardenBuilder.TryBuild(rand, retrofit, out GrottoGardenBuilder.Result result)) {
				return false;
			}
			Inside = result.Inside;
			Stand = result.Stand;
			Way = result.Way;
			Facing = result.Facing >= 0 ? 1 : -1;
			return true;
		}

		public override void Load() {
			goneFlag = WorldFlagSystem.Register("MagicalSnailGone");
			StructureRegistry.Add(StructureName, static () => Exists ? Whole : default);
			StructureRegistry.Add(StructureName + ".Way", static () => Exists ? Way : default);
		}

		public override void Unload() {
			goneFlag = -1;
			made = null;
		}

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new GrottoGardenPass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			if (!Exists) {
				SafeLog.Warn("GrottoGarden.Missing", "Grotto-Garden: this new world has none; it is tried again when the world is loaded.");
			}
			Survey();                                              // every pass is over: this is the garden as it was made
		}

		public override void ClearWorld() {
			Inside = Stand = Way = default;
			Facing = 1;
			timer = Ruin = madeBlocks = madeWalls = 0;
			made = null;
			warned = false;
		}

		/// <summary>A world without a garden gets it as it is loaded (the server or a single player, before anyone joins).</summary>
		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			try {
				if (!Exists) {
					Build(new UnifiedRandom(Main.worldID ^ RetrofitSalt), retrofit: true);
				}
				if (made == null) {
					Survey();                                      // built just now, or by 0.73.0: as it stands
				}
				Ruin = Percent(Measure());
				warned = Upset;                                    // told already, before the world was left
			}
			catch (Exception e) {
				SafeLog.Warn("GrottoGarden.Retrofit", "Grotto-Garden: the older world's build failed ({0}); the world is unchanged past that point.", e.Message);
			}
		}

		// ---- what is left of it ---------------------------------------------------------------------------------------------------

		/// <summary>Ground: a solid block, or one of the bed's planter boxes.</summary>
		private static bool IsBlock(Tile t) => t.HasTile && (Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType] || t.TileType == TileID.PlanterBox);

		/// <summary>Notes what the garden is made of: its open space is flooded from the snail's seat inside its box; the blocks within <see
		/// cref="GrottoGardenBuilder.Shell"/> tiles of that are its ground, the walls behind it are its walls.</summary>
		private static void Survey() {
			made = null;
			madeBlocks = madeWalls = 0;
			if (!Exists) {
				return;
			}
			Rectangle whole = Whole;
			byte[] cells = new byte[whole.Width * whole.Height];
			HashSet<Point> open = new();
			Queue<Point> todo = new();
			Point seat = new(Stand.X + Stand.Width / 2, Stand.Y - 1);
			if (Inside.Contains(seat) && open.Add(seat)) {
				todo.Enqueue(seat);
			}
			while (todo.Count > 0) {                               // at most the box's cells
				Point q = todo.Dequeue();
				for (int d = 0; d < 4; d++) {
					Point n = new(q.X + (d == 0 ? 1 : d == 1 ? -1 : 0), q.Y + (d == 2 ? 1 : d == 3 ? -1 : 0));
					if (Inside.Contains(n) && TileSafety.TryGetTile(n.X, n.Y, out Tile t) && !IsBlock(t) && open.Add(n)) {
						todo.Enqueue(n);
					}
				}
			}
			foreach (Point q in open) {
				if (Main.tile[q.X, q.Y].WallType != WallID.None) {
					cells[(q.Y - whole.Y) * whole.Width + q.X - whole.X] |= Wall;
					madeWalls++;
				}
				for (int x = q.X - GrottoGardenBuilder.Shell; x <= q.X + GrottoGardenBuilder.Shell; x++) {
					for (int y = q.Y - GrottoGardenBuilder.Shell; y <= q.Y + GrottoGardenBuilder.Shell; y++) {
						int k = (y - whole.Y) * whole.Width + x - whole.X;
						if (whole.Contains(x, y) && (cells[k] & Block) == 0 && TileSafety.TryGetTile(x, y, out Tile t) && IsBlock(t)) {
							cells[k] |= Block;
							madeBlocks++;
						}
					}
				}
			}
			made = cells;
		}

		/// <summary>How much of what it was made of is gone, 0 to 1: of its blocks or of its walls, the worse of the two.</summary>
		private static float Measure() {
			Rectangle whole = Whole;
			if (!Exists || made == null || made.Length != whole.Width * whole.Height) {
				return 0f;
			}
			int blocks = 0, walls = 0;
			for (int k = 0; k < made.Length; k++) {
				byte was = made[k];
				if (was == 0 || !TileSafety.TryGetTile(whole.X + k % whole.Width, whole.Y + k / whole.Width, out Tile t)) {
					continue;
				}
				blocks += (was & Block) != 0 && !IsBlock(t) ? 1 : 0;
				walls += (was & Wall) != 0 && t.WallType == WallID.None ? 1 : 0;
			}
			return Math.Max(madeBlocks > 0 ? blocks / (float)madeBlocks : 0f, madeWalls > 0 ? walls / (float)madeWalls : 0f);
		}

		private static int Percent(float share) => Math.Clamp((int)(share * 100f), 0, 100);

		/// <summary>Server or a single player, once a second: what is gone, the warning, and the end of the snail's patience.</summary>
		private static void Watch() {
			if (made == null) {
				Survey();
			}
			float now = Measure();
			bool changed = Percent(now) != Ruin;
			Ruin = Percent(now);
			if (!Gone) {
				if (now > RuinLimit) {
					WorldFlagSystem.Flag(goneFlag) = true;          // from this moment, whatever happens to its last seconds
					changed = true;
					if (!MagicalSnail.Enrage()) {
						GluttonousSnailSystem.TellGone();          // nobody there to see it off
					}
				}
				else if (Upset && !warned) {
					warned = true;
					GluttonousSnailSystem.TellUpset();
				}
				else if (now < WarnAt * 0.5f) {
					warned = false;                                // mended: the next time it says so again
				}
			}
			if (changed && Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>Server or a single player (the hook runs nowhere else): the snail is where it belongs, one of it, always.</summary>
		public override void PostUpdateWorld() {
			if (!Exists || ++timer < KeepEvery) {
				return;
			}
			timer = 0;
			Watch();
			if (!Gone) {
				Keep();
			}
		}

		internal static void Keep() {
			int type = ModContent.NPCType<MagicalSnail>(), kept = -1;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.type != type) {
					continue;
				}
				if (kept >= 0) {
					npc.active = false;                            // never two of them
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.SyncNPC, number: npc.whoAmI);
					}
					continue;
				}
				kept = npc.whoAmI;
			}
			if (kept < 0) {
				SafeSpawn.TryNewNPC(new EntitySource_WorldEvent(), (int)Seat.X, (int)Seat.Y, type, out _, critical: true);
			}
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Exists) {
				tag["gardenInside"] = new[] { Inside.X, Inside.Y, Inside.Width, Inside.Height };
				tag["gardenStand"] = new[] { Stand.X, Stand.Y, Stand.Width, Stand.Height };
				if (Way.Width > 0) {
					tag["gardenWay"] = new[] { Way.X, Way.Y, Way.Width, Way.Height };
				}
				tag["gardenFacing"] = Facing;
				if (made != null) {
					tag["gardenMade"] = (byte[])made.Clone();
				}
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			Inside = Rect(tag, "gardenInside");
			Stand = Rect(tag, "gardenStand");
			Way = Rect(tag, "gardenWay");
			Facing = tag.GetInt("gardenFacing") < 0 ? -1 : 1;
			made = null;
			madeBlocks = madeWalls = 0;
			byte[] saved = tag.ContainsKey("gardenMade") ? tag.GetByteArray("gardenMade") : null;
			if (Exists && saved != null && saved.Length == Whole.Width * Whole.Height) {
				made = (byte[])saved.Clone();
				foreach (byte cell in made) {
					madeBlocks += (cell & Block) != 0 ? 1 : 0;
					madeWalls += (cell & Wall) != 0 ? 1 : 0;
				}
			}
		}

		private static Rectangle Rect(TagCompound tag, string key) {
			int[] r = tag.ContainsKey(key) ? tag.GetIntArray(key) : null;
			return r != null && r.Length == 4 ? Checked(r[0], r[1], r[2], r[3]) : default;
		}

		private static Rectangle Checked(int x, int y, int w, int h) =>
			w > 0 && h > 0 && w < 400 && h < 400 && TileSafety.InWorld(x, y) && TileSafety.InWorld(x + w, y + h) ? new Rectangle(x, y, w, h) : default;

		public override void NetSend(BinaryWriter writer) {
			foreach (Rectangle r in stackalloc[] { Inside, Stand }) {
				writer.Write((short)r.X);
				writer.Write((short)r.Y);
				writer.Write((short)r.Width);
				writer.Write((short)r.Height);
			}
			writer.Write(Facing > 0);
			writer.Write((byte)Math.Clamp(Ruin, 0, 100));
		}

		public override void NetReceive(BinaryReader reader) {
			Inside = Checked(reader.ReadInt16(), reader.ReadInt16(), reader.ReadInt16(), reader.ReadInt16());
			Stand = Checked(reader.ReadInt16(), reader.ReadInt16(), reader.ReadInt16(), reader.ReadInt16());
			Facing = reader.ReadBoolean() ? 1 : -1;
			Ruin = Math.Min((int)reader.ReadByte(), 100);
		}
	}

	/// <summary>The garden's world-generation pass: after vanilla's last pass, so every structure it must keep clear of is already there.</summary>
	internal sealed class GrottoGardenPass : SafeGenPass
	{
		public GrottoGardenPass() : base("Cogpunk: Grotto-Garden", 1.0) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.GrottoGarden");
			GrottoGardenSystem.Build(WorldGen.genRand, retrofit: false);
		}
	}

	/// <summary>Active inside the garden's box (O(1)); entering it shows its name to the local player.</summary>
	public class GrottoGardenBiome : ModBiome
	{
		public override SceneEffectPriority Priority => SceneEffectPriority.BiomeMedium;

		public override bool IsBiomeActive(Player player) => GrottoGardenSystem.Contains(player.Center);

		public override void OnEnter(Player player) {
			if (!Main.dedServ && player.whoAmI == Main.myPlayer) {
				BiomeTitleSystem.Show(DisplayName);
			}
		}
	}

	/// <summary>The garden is a quiet place while its snail is there: nothing spawns for a player inside it (server; what wanders in from the
	/// caves still does).</summary>
	public sealed class GrottoGardenPeace : GlobalNPC
	{
		public override void EditSpawnRate(Player player, ref int spawnRate, ref int maxSpawns) {
			if (!GrottoGardenSystem.Gone && GrottoGardenSystem.Contains(player.Center)) {
				maxSpawns = 0;
			}
		}
	}

	/// <summary>The row of blocks under the snail stays, as the block under any unbreakable object does (<see cref="UnbreakableGround"/>; user,
	/// 2026-12-22), as long as it sits there. One rectangle checked a call.</summary>
	public sealed class GrottoGardenGround : GlobalTile
	{
		private static bool Kept(int i, int j) => j == GrottoGardenSystem.Stand.Y && GrottoGardenSystem.Exists && !GrottoGardenSystem.Gone && GrottoGardenSystem.Stand.Contains(i, j);

		public override bool CanKillTile(int i, int j, int type, ref bool blockDamaged) => !Kept(i, j);

		public override bool CanExplode(int i, int j, int type) => !Kept(i, j);

		public override bool Slope(int i, int j, int type) => !Kept(i, j);

		public override bool CanReplace(int i, int j, int type, int tileTypeBeingPlaced) => !Kept(i, j);
	}
}
