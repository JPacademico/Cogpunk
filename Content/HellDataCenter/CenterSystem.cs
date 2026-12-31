using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.HellDataCenter.Generation;
using Cogpunk.Content.HellDataCenter.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.WorldBuilding;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter
{
	/// <summary>
	/// Where the Hellish Data Center is (0.98.0, user, 2026-12-30: "add a new area called "Hellish data center" to the right of hell biome. its suposed to be a hellish facility of the cog cultists powered by the energy
	/// of a fundamental stone were they researched a way to use fel infernal energy to "ascend" into mechanical beings. This area should have one of the fundamental stones and should only be available after golem is
	/// defeated"): at the right end of the Underworld, always, its gate to the left; everything in it is read from its map (<see cref="CenterLayout"/>). A new world builds it in its own pass (<see
	/// cref="CenterPass"/>); a world without one tries as it is loaded, but only where nobody has built anything (<see cref="Blocked"/>, and whoever comes in reads why). Saved by name with defaults, sent with the
	/// world data.
	/// <para><b>Locked until the Golem falls</b> (<see cref="Unlocked"/>): the fire in its gate (<see cref="Gate.FelGate"/>) is the only way in: nothing breaks, replaces, hammers or blows up what it is made of
	/// (<see cref="Guards"/>), before or after, and no teleport lands in it while the seal holds. As a world is loaded whatever is missing of it is put back (<see cref="CenterBuilder.Mend"/>); not once somebody has dug in it with a Drill Containment Unit (<see cref="NoteDug"/>), which
	/// alone can (0.100.0): what they took out, and what they built there, stays.</para>
	/// </summary>
	public sealed class CenterSystem : ModSystem
	{
		internal const string StructureName = "HellDataCenter";
		/// <summary>Tiles between it and the world's right edge: a player gets no nearer than 42.</summary>
		public const int RightGap = 40;

		/// <summary>Its box in the world (tiles), the lava and the causeway before it included.</summary>
		public static Rectangle Area { get; private set; }
		/// <summary>An older world without one, in which something is built where it would stand.</summary>
		public static bool Blocked { get; private set; }
		public static bool Exists => Area.Width == L.Width && Area.Height == L.Height;

		/// <summary>The seal is broken: the Golem has fallen in this world.</summary>
		public static bool Unlocked => NPC.downedGolemBoss;

		// ---- from the map to the world and back --------------------------------------------------------------------------------------------------

		/// <summary>A box of the map (both ends in it) in the world.</summary>
		public static Rectangle Box(int left, int top, int right, int bottom) => new(Area.X + left, Area.Y + top, right - left + 1, bottom - top + 1);

		public static Rectangle GateBox => Box(L.GateLeft, L.GateTop, L.GateRight, L.GateBottom);
		/// <summary>The hall of the stone, inside its plating, down to its floor.</summary>
		public static Rectangle CoreHall => Box(L.CoreLeft, L.CoreTop, L.CoreRight, L.CoreFloor - 1);
		/// <summary>The middle of the ring round the stone (world px).</summary>
		public static Vector2 Heart => new((Area.X + L.RingX) * 16f, (Area.Y + L.RingY) * 16f);

		/// <summary>What the map has at a tile of the world; a space outside it.</summary>
		public static char Cell(int i, int j) {
			int x = i - Area.X, y = j - Area.Y;
			return Exists && x >= 0 && y >= 0 && x < L.Width && y < L.Height ? L.Rows[y][x] : ' ';
		}

		internal static bool Solid(char cell) => cell is '#' or 'A' or 'P' or 'B' or 'G' or 'C';

		public static bool ContainsTile(int i, int j) => Exists && Area.Contains(i, j);

		public static bool Contains(Vector2 world) => Exists && Area.Contains(world.ToTileCoordinates());

		/// <summary>Behind its front, the gate's passage included (what lies before it is still the Underworld).</summary>
		public static bool InBuilding(int i, int j) => Exists && Area.Contains(i, j) && i - Area.X >= L.Front;

		public static bool InBuilding(Vector2 world) {
			Point t = world.ToTileCoordinates();
			return InBuilding(t.X, t.Y);
		}

		/// <summary>One of the Tesla coils it was built with, by its upper left tile.</summary>
		public static bool OwnCoil(int left, int top) {
			int x = left - Area.X, y = top - Area.Y + PowerPylonTile.Tall - 1;
			if (!Exists) {
				return false;
			}
			foreach (Point at in L.Coils) {
				if (at.X == x && at.Y == y) {
					return true;
				}
			}
			return false;
		}

		/// <summary>In one of its rooms, past the gate.</summary>
		public static bool Within(Vector2 world) {
			Point t = world.ToTileCoordinates();
			return Exists && Area.Contains(t) && t.X - Area.X > L.GateRight && !Solid(Cell(t.X, t.Y));
		}

		/// <summary>Its own blocks, walls and things can't be broken, blown up, replaced or hammered where it stands (anywhere else they are ordinary).</summary>
		public static bool Guards(int i, int j) => !CenterBuilder.Working && ContainsTile(i, j);

		private static int coilFlag = -1, dugFlag = -1;

		/// <summary>The server or a single player: a Drill Containment Unit has been at it, and from now on nothing of it is put back.</summary>
		internal static void NoteDug() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				WorldFlagSystem.Flag(dugFlag) = true;
			}
		}

		// ---- making it -----------------------------------------------------------------------------------------------------------------------------

		/// <summary>Builds the world's data center if it has none: the world pass, or the load of a world without one.</summary>
		internal static bool Build(bool retrofit) {
			if (Exists) {
				return false;
			}
			Rectangle place = CenterBuilder.Place(out int sea);
			if (!CenterBuilder.Fits(place, retrofit, out string why)) {
				Blocked = retrofit;
				SafeLog.Warn("DataCenter.NoPlace", "Hellish Data Center: not built, {0}.", why);
				return false;
			}
			Area = place;
			Blocked = false;
			CenterBuilder.Build(place, sea, retrofit);
			WorldFlagSystem.Flag(coilFlag) = true;                  // its highest locker was filled with a Tesla coil in it
			return true;
		}

		public override void Load() {
			StructureRegistry.Add(StructureName, static () => Exists ? Area : default);
			coilFlag = WorldFlagSystem.Register("DataCenterCoil");
			dugFlag = WorldFlagSystem.Register("DataCenterDug");
		}

		public override void Unload() => coilFlag = dugFlag = -1;

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) => GenPassUtils.InsertAfter(tasks, "Final Cleanup", new CenterPass(), ref totalWeight);

		public override void PostWorldGen() {
			if (!Exists) {
				SafeLog.Warn("DataCenter.Missing", "Hellish Data Center: this new world has none; it is tried again when the world is loaded.");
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
				else {
					CenterBuilder.Mend(whole: !WorldFlagSystem.Get(dugFlag));
				}
				if (Exists) {
					CenterBuilder.WakeCoils();
					Vault.CoilVault.Settle();
					if (!WorldFlagSystem.Get(coilFlag) && CenterLoot.GiveCoil(Area)) {
						WorldFlagSystem.Flag(coilFlag) = true;      // 0.98.0's worlds, once
					}
				}
				Coils.TeslaCoilEntity.WakeAll();
			}
			catch (Exception e) {
				SafeLog.Warn("DataCenter.Load", "Hellish Data Center: building or mending it on load failed ({0}); the world is unchanged past that point.", e.Message);
			}
		}

		// ---- keeping it ----------------------------------------------------------------------------------------------------------------------------

		public override void ClearWorld() {
			Area = default;
			Blocked = false;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Exists) {
				tag["at"] = new[] { Area.X, Area.Y };
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			int[] at = tag.ContainsKey("at") ? tag.GetIntArray("at") : null;
			Set(at != null && at.Length == 2 ? at[0] : 0, at != null && at.Length == 2 ? at[1] : 0);
		}

		private static void Set(int x, int y) {
			bool fits = x > 0 && y > 0 && TileSafety.InWorld(x, y) && TileSafety.InWorld(x + L.Width, y + L.Height);
			Area = fits ? new Rectangle(x, y, L.Width, L.Height) : default;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((short)Area.X);
			writer.Write((short)Area.Y);
			writer.Write(Blocked);
		}

		public override void NetReceive(BinaryReader reader) {
			int x = reader.ReadInt16(), y = reader.ReadInt16();
			Set(x, y);
			Blocked = reader.ReadBoolean();
		}
	}

	/// <summary>Whoever comes into an older world that has no room for it reads why, once.</summary>
	public sealed class CenterNotice : ModPlayer
	{
		public override void OnEnterWorld() {
			if (Player.whoAmI == Main.myPlayer && !CenterSystem.Exists && CenterSystem.Blocked) {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.HellDataCenter.NoRoom"), new Color(236, 113, 40));
			}
		}
	}
}
