using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.DisposalFacility.Generation;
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
using L = Cogpunk.Content.DisposalFacility.Generation.FacilityLayout;

namespace Cogpunk.Content.DisposalFacility
{
	/// <summary>
	/// Where the Ancient Disposal Facility is (0.75.0, user: "add a new area/dungeon that can generate at the ice underground biome called
	/// "Ancient disposal facility" (only one per world) a abandoned nuclear waste repository"): its box and which way it faces; everything else is read
	/// from its map (<see cref="FacilityLayout"/>). A new world builds it in its own pass (<see cref="FacilityPass"/>); a world without one tries as it is
	/// loaded, in natural ground only (the server or a single player, before anyone joins); <see cref="Build"/> does nothing while the world has one.
	/// Saved by name with defaults, sent with the world data.
	/// <para><b>Locked until Plantera</b> (<see cref="Unlocked"/>): the vines in its mouth (<see cref="Vines.VineBarrier"/>) are the only way in: nothing
	/// breaks, replaces, hammers or blows up what it is made of (<see cref="Guards"/>, asked by its blocks, walls and things), before or after, and no
	/// teleport lands in it. As a world is loaded whatever is missing of its shell, its catwalks and its sludge is put back (<see cref="FacilityBuilder.Mend"/>);
	/// not once somebody has dug in it with a Drill Containment Unit (<see cref="NoteDug"/>), which alone can (0.100.0): what they took out, and what they built there, stays.</para>
	/// </summary>
	public sealed class FacilitySystem : ModSystem
	{
		internal const string StructureName = "DisposalFacility";
		private const int Salt = 0x57495050;                     // "WIPP": its own stream of the world's seed

		/// <summary>Its box in the world (tiles).</summary>
		public static Rectangle Area { get; private set; }
		/// <summary>Its mouth is on the right.</summary>
		public static bool Flip { get; private set; }
		/// <summary>The tunnel that leads to it from the caves.</summary>
		public static Rectangle Way { get; private set; }
		public static bool Exists => Area.Width == L.Width && Area.Height == L.Height;

		/// <summary>The vines are gone: Plantera has fallen in this world.</summary>
		public static bool Unlocked => NPC.downedPlantBoss;

		// ---- from the map to the world and back --------------------------------------------------------------------------------------------------

		/// <summary>The world's column of the map's.</summary>
		public static int X(int column) => Flip ? Area.Right - 1 - column : Area.X + column;

		/// <summary>A box of the map (both ends in it) in the world.</summary>
		public static Rectangle Box(int left, int top, int right, int bottom) =>
			new(Flip ? Area.Right - 1 - right : Area.X + left, Area.Y + top, right - left + 1, bottom - top + 1);

		public static Rectangle Gate => Box(L.GateLeft, L.GateTop, L.GateRight, L.GateBottom);
		/// <summary>The containment hall, inside its plating, down to its floor.</summary>
		public static Rectangle Hall => Box(L.HallLeft, L.HallTop, L.HallRight, L.HallFloor - 1);
		public static Rectangle Hatch => Box(L.HatchLeft, L.HatchTop, L.HatchRight, L.HallTop - 1);
		/// <summary>From outside into the facility: 1 right, -1 left.</summary>
		public static int Inwards => Flip ? -1 : 1;

		/// <summary>What the map has at a tile of the world; '#' outside it.</summary>
		public static char Cell(int i, int j) {
			int y = j - Area.Y, x = Flip ? Area.Right - 1 - i : i - Area.X;
			return Exists && x >= 0 && y >= 0 && x < L.Width && y < L.Height ? L.Rows[y][x] : '#';
		}

		private static bool Solid(char cell) => cell is '#' or 'L' or 'H' or 'S' or 'F';

		public static bool ContainsTile(int i, int j) => Exists && Area.Contains(i, j);

		public static bool Contains(Vector2 world) => Exists && Area.Contains(world.ToTileCoordinates());

		/// <summary>In one of its rooms (not in the ice between them), past the vines.</summary>
		public static bool Within(Vector2 world) {
			Point t = world.ToTileCoordinates();
			return Exists && Area.Contains(t) && !Solid(Cell(t.X, t.Y)) && (Flip ? Area.Right - 1 - t.X : t.X - Area.X) > L.GateRight;
		}

		/// <summary>Within its containment hall, <paramref name="margin"/> tiles more to each side (the sludge basins and their floor included).</summary>
		public static bool InHall(Vector2 world, int margin = 0) {
			Rectangle hall = Box(L.HallLeft, L.HallTop, L.HallRight, L.HallBottom);
			hall.Inflate(margin, margin);
			return Exists && hall.Contains(world.ToTileCoordinates());
		}

		/// <summary>Its own blocks, walls and things can't be broken, blown up, replaced or hammered where it stands (anywhere else they are ordinary).</summary>
		public static bool Guards(int i, int j) => !FacilityBuilder.Working && ContainsTile(i, j);

		private static int dugFlag = -1;

		/// <summary>The server or a single player: a Drill Containment Unit has been at it, and from now on nothing of it is put back.</summary>
		internal static void NoteDug() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				WorldFlagSystem.Flag(dugFlag) = true;
			}
		}

		// ---- making it -----------------------------------------------------------------------------------------------------------------------------

		/// <summary>Builds the world's facility if it has none: the world pass, or the load of a world without one.</summary>
		internal static bool Build(bool retrofit) {
			if (Exists || !FacilityBuilder.TryPlace(new UnifiedRandom((retrofit ? Main.worldID : WorldGen._genRandSeed) ^ Salt), retrofit, out FacilityBuilder.Plan plan)) {
				return false;
			}
			Area = plan.Area;
			Flip = plan.Flip;
			Way = plan.Way;
			FacilityBuilder.Build(plan, retrofit);
			return true;
		}

		public override void Load() {
			StructureRegistry.Add(StructureName, static () => Exists ? Area : default);
			StructureRegistry.Add(StructureName + ".Way", static () => Exists ? Way : default);
			dugFlag = WorldFlagSystem.Register("FacilityDug");
		}

		public override void Unload() => dugFlag = -1;

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			FacilitySitePass.Reserved = default;
			GenPassUtils.InsertAfter(tasks, "Generate Ice Biome", new FacilitySitePass(), ref totalWeight);
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new FacilityPass(), ref totalWeight);
		}

		public override void PostWorldGen() {
			if (!Exists) {
				SafeLog.Warn("Facility.Missing", "Ancient Disposal Facility: this new world has none; it is tried again when the world is loaded.");
			}
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			try {
				if (!Exists) {
					Build(retrofit: true);
				}
				else if (!WorldFlagSystem.Get(dugFlag)) {
					FacilityBuilder.Mend();
				}
			}
			catch (Exception e) {
				SafeLog.Warn("Facility.Load", "Ancient Disposal Facility: building or mending it on load failed ({0}); the world is unchanged past that point.", e.Message);
			}
		}

		// ---- keeping it ----------------------------------------------------------------------------------------------------------------------------

		public override void ClearWorld() {
			Area = Way = default;
			Flip = false;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Exists) {
				tag["at"] = new[] { Area.X, Area.Y };
				tag["flip"] = Flip;
				tag["way"] = new[] { Way.X, Way.Y, Way.Width, Way.Height };
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			int[] at = tag.ContainsKey("at") ? tag.GetIntArray("at") : null, way = tag.ContainsKey("way") ? tag.GetIntArray("way") : null;
			Set(at != null && at.Length == 2 ? at[0] : 0, at != null && at.Length == 2 ? at[1] : 0, tag.GetBool("flip"));
			Way = Exists && way != null && way.Length == 4 && way[2] > 0 && way[3] > 0 && TileSafety.InWorld(way[0], way[1]) ? new Rectangle(way[0], way[1], way[2], way[3]) : default;
		}

		private static void Set(int x, int y, bool flip) {
			bool fits = x > 0 && y > 0 && TileSafety.InWorld(x, y) && TileSafety.InWorld(x + L.Width, y + L.Height);
			Area = fits ? new Rectangle(x, y, L.Width, L.Height) : default;
			Flip = fits && flip;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((short)Area.X);
			writer.Write((short)Area.Y);
			writer.Write(Flip);
		}

		public override void NetReceive(BinaryReader reader) {
			int x = reader.ReadInt16(), y = reader.ReadInt16();
			Set(x, y, reader.ReadBoolean());
		}
	}
}
