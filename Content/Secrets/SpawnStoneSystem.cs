using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Secrets.Generation;
using Cogpunk.Core.Safety;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Fundamental Stone by the world's spawn point, the cross's: the last of the five to get a place (0.99.0, user, 2026-12-30: "the fifth fundamental stone should be allways located on spawn and looses its shield when moonlord is
	/// defeated"). A new world sets it down after everything else (<see cref="SpawnStonePass"/>); an older one gets it as it is loaded, or, where somebody has built everything over for hundreds of tiles, a line in the chat. Its place is
	/// saved by name.
	/// </summary>
	public sealed class SpawnStoneSystem : ModSystem
	{
		internal const string StructureName = "SpawnStone";

		/// <summary>Its upper left tile; nothing at the world's corner: it has none.</summary>
		public static Point Stone { get; private set; }
		public static bool Exists => Stone.X > 0 && Stone.Y > 0;
		/// <summary>The course of brick it stands on.</summary>
		internal static bool Keeps(int i, int j) => Exists && j == Stone.Y + FundamentalStoneTile.Height && i >= Stone.X - 1 && i <= Stone.X + FundamentalStoneTile.Width;
		/// <summary>An older world without room for it.</summary>
		public static bool NoRoom { get; private set; }

		public override void Load() => StructureRegistry.Add(StructureName, static () => Exists ? new Rectangle(Stone.X - 1, Stone.Y, FundamentalStoneTile.Width + 2, FundamentalStoneTile.Height + 1) : default);

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) => GenPassUtils.InsertAfter(tasks, "Final Cleanup", new SpawnStonePass(), ref totalWeight);

		internal static bool Build(bool retrofit) {
			if (Exists) {
				return false;
			}
			bool stands = SpawnStoneBuilder.TryBuild(retrofit, out Point at);
			Stone = stands ? at : default;
			NoRoom = retrofit && !stands;
			if (stands) {
				SafeLog.Info("WorldGen.SpawnStone", $"Fundamental Stone at spawn: ({at.X}, {at.Y}), {Math.Abs(at.X + FundamentalStoneTile.Width / 2 - Main.spawnTileX)} tiles from the spawn point{(retrofit ? " (an older world)" : "")}.");
			}
			else {
				SafeLog.Warn("WorldGen.NoSpawnStone", "Fundamental Stone at spawn: no level, untouched ground near ({0}).", Main.spawnTileX + ", " + Main.spawnTileY);
			}
			return stands;
		}

		private static bool Stands() => TileSafety.TryGetTile(Stone.X, Stone.Y, out Tile t) && t.HasTile && t.TileType == ModContent.TileType<FundamentalStoneTile>() && t.TileFrameX == FundamentalStones.Cross * FundamentalStoneTile.StyleWidth;

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			try {
				if (Exists && !Stands()) {
					Stone = default;                                 // it can't be broken: a map editor's work
				}
				Build(retrofit: true);
			}
			catch (Exception e) {
				SafeLog.Warn("SpawnStone.Load", "Fundamental Stone at spawn: setting it down on load failed ({0}).", e.Message);
			}
		}

		public override void ClearWorld() {
			Stone = default;
			NoRoom = false;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Exists) {
				tag["at"] = new[] { Stone.X, Stone.Y };
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			int[] at = tag.ContainsKey("at") ? tag.GetIntArray("at") : null;
			Stone = at != null && at.Length == 2 && TileSafety.InWorld(at[0], at[1]) ? new Point(at[0], at[1]) : default;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((short)Stone.X);
			writer.Write((short)Stone.Y);
			writer.Write(NoRoom);
		}

		public override void NetReceive(BinaryReader reader) {
			Stone = new Point(reader.ReadInt16(), reader.ReadInt16());
			NoRoom = reader.ReadBoolean();
		}
	}

	/// <summary>After every other structure: it stands where they aren't.</summary>
	internal sealed class SpawnStonePass : SafeGenPass
	{
		public SpawnStonePass() : base("Cogpunk: Spawn Stone", 1.0) {
		}

		public override int Order => 100;

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.SpawnStone");
			SpawnStoneSystem.Build(retrofit: false);
		}
	}

	/// <summary>Whoever comes into an older world that has no room for the stone reads why, once.</summary>
	public sealed class SpawnStoneNotice : ModPlayer
	{
		public override void OnEnterWorld() {
			if (Player.whoAmI == Main.myPlayer && SpawnStoneSystem.NoRoom) {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.SpawnStoneNoRoom"), new Color(124, 107, 224));
			}
		}
	}
}
