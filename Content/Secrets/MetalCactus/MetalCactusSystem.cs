using System;
using System.IO;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.MetalCactus
{
	internal sealed class MetalCactusSystem : ModSystem
	{
		private const float DiscoveryDistance = 12f * 16f;
		private static int discoveredFlag = -1;
		public static bool Discovered => Bosses.Mechactus.MechactusSystem.Triggered
			|| Bosses.Mechactus.MechactusSystem.Downed || WorldFlagSystem.Get(discoveredFlag);
		// The bottom tile of the trunk. Keep the location after placement so a future cut won't respawn it.
		private Point location;

		public override void Load() => discoveredFlag = WorldFlagSystem.Register("MetalCactusDiscovered");

		public override void ClearWorld() => location = Point.Zero;

		public override void PostWorldGen() {
			Rectangle desert = GenVars.UndergroundDesertLocation;
			if (desert.IsEmpty) {
				desert = GenVars.UndergroundDesertHiveLocation;
			}
			PlaceOnce(desert, new UnifiedRandom(Main.ActiveWorldFileData.Seed));
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (location == Point.Zero) {
				// GenVars describes a generation session, so identify dunes from the loaded tiles instead.
				PlaceOnce(Rectangle.Empty, new UnifiedRandom(Main.worldID));
			}
			else {
				UpgradeExistingShapeIfNeeded();
			}
		}

		public override void SaveWorldData(TagCompound tag) {
			if (location != Point.Zero) {
				tag["x"] = location.X;
				tag["y"] = location.Y;
			}
		}

		public override void LoadWorldData(TagCompound tag) => location = new Point(tag.GetInt("x"), tag.GetInt("y"));

		public override void NetSend(BinaryWriter writer) {
			writer.Write(location.X);
			writer.Write(location.Y);
		}

		public override void NetReceive(BinaryReader reader) => location = new Point(reader.ReadInt32(), reader.ReadInt32());

		/// <summary>The trunk's bottom tile while the cactus stands there (0.29.0: it stands through the fight and goes up in
		/// <see cref="MetalCactusDetonation"/> once Mechactus is dead). Every side: the location and the tiles are synced.</summary>
		internal static bool TryGetStanding(out Point baseTile) {
			MetalCactusSystem sys = ModContent.GetInstance<MetalCactusSystem>();
			baseTile = sys?.location ?? Point.Zero;
			return baseTile != Point.Zero && TileSafety.TryGetTile(baseTile.X, baseTile.Y, out Tile trunk, 2) && trunk.HasTile
				&& trunk.TileType == ModContent.TileType<MetalCactusTile>();
		}

		/// <summary>Server or singleplayer: the cactus is blown away (its tiles cleared and sent); its location stays, and it
		/// grows back there only if its core never comes out (<see cref="PostUpdateWorld"/>).</summary>
		internal static void Destroy() {
			if (TryGetStanding(out Point baseTile)) {
				ChopCactusAt(baseTile.X, baseTile.Y);
			}
		}

		/// <summary>
		/// Server or singleplayer: clears the Metal Cactus tiles round <paramref name="hitX"/> (the saved trunk when it is within
		/// 3 tiles). Before 0.29.0 a strike with the Meteor Hamaxe did this to summon Mechactus; now only
		/// <see cref="Destroy"/> does, when the cactus blows up after the fight.
		/// </summary>
		internal static void ChopCactusAt(int hitX, int fallbackBaseY) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			MetalCactusSystem sys = ModContent.GetInstance<MetalCactusSystem>();
			Point site = sys != null && sys.location != Point.Zero && Math.Abs(sys.location.X - hitX) <= 3
				? sys.location
				: new Point(hitX, fallbackBaseY);
			ushort type = (ushort)ModContent.TileType<MetalCactusTile>();
			int x0 = site.X - 2, x1 = site.X + 2;
			int y0 = site.Y - MetalCactusTile.Rows, y1 = site.Y + 1;
			bool changed = false;
			for (int y = y0; y <= y1; y++) {
				for (int x = x0; x <= x1; x++) {
					if (TileSafety.TryGetTile(x, y, out Tile t, 2) && t.HasTile && t.TileType == type) {
						t.ClearTile();
						changed = true;
					}
				}
			}
			if (!changed) {
				return;
			}
			if (TileSafety.InWorld(x0 - 1, y0 - 1, 2) && TileSafety.InWorld(x1 + 1, y1 + 1, 2)) {
				WorldGen.RangeFrame(x0 - 1, y0 - 1, x1 + 1, y1 + 1);
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendTileSquare(-1, x0 - 1, y0 - 1, x1 - x0 + 3, y1 - y0 + 3);
				}
			}
		}

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (location != Point.Zero && !Discovered && Main.GameUpdateCount % ResearchPlayer.CheckInterval == 0) {
				foreach (Player player in Main.ActivePlayers) {
					if (CanDiscover(player)) {
						WorldFlagSystem.Flag(discoveredFlag) = true;
						if (Main.netMode == NetmodeID.Server) {
							NetMessage.SendData(MessageID.WorldData);
						}
						break;
					}
				}
			}
			if (Main.GameUpdateCount % 120 != 0) {
				return;
			}
			// Anti-softlock: the cactus grows back where it stood while it is still owed, once no Mechactus is about and it isn't
			// blowing up: before Mechactus is beaten (worlds from before 0.29.0, where striking it chopped it down; it stands
			// through the fight now), and after, while the Mechactus Core has never come out (0.29.1: it comes only from the
			// cactus's explosion, so a scene cut short by closing the world plays again: MetalCactusDetonation.CheckOwed).
			if (location == Point.Zero || !Owed() || MetalCactusDetonation.HoldsCore
				|| NPC.AnyNPCs(ModContent.NPCType<Bosses.Mechactus.Mechactus>())) {
				return;
			}
			ushort type = (ushort)ModContent.TileType<MetalCactusTile>();
			if (TileSafety.TryGetTile(location.X, location.Y, out Tile trunk) && trunk.HasTile && trunk.TileType == type) {
				return;
			}
			if (!TileSafety.TryGetTile(location.X, location.Y + 1, out Tile ground) || !ground.HasUnactuatedTile || !Main.tileSolid[ground.TileType]) {
				return;
			}
			int topOffset = -(MetalCactusTile.Rows - 1);
			for (int row = 0; row < MetalCactusTile.Rows; row++) {
				for (int column = 0; column < MetalCactusTile.Columns; column++) {
					if (!MetalCactusTile.Occupies(column, row)) {
						continue;
					}
					int tx = location.X + column - 1;
					int ty = location.Y + topOffset + row;
					if (!TileSafety.TryGetTile(tx, ty, out Tile cell, 2) || (cell.HasTile && cell.TileType != type)) {
						return;
					}
				}
			}
			StampPlantTiles(location);
			int x0 = location.X - 2, y0 = location.Y - MetalCactusTile.Rows;
			if (Main.netMode == NetmodeID.Server && TileSafety.InWorld(x0, y0, 2) && TileSafety.InWorld(x0 + 5, y0 + 7, 2)) {
				NetMessage.SendTileSquare(-1, x0, y0, 6, 8);
			}
		}

		/// <summary>Is the cactus still to stand? Until Mechactus is beaten, and after while the Mechactus Core is still available (never
		/// dropped, taken or claimed in this world: <see cref="Artifacts.ArtifactSystem.Available"/>).</summary>
		private static bool Owed() => !Bosses.Mechactus.MechactusSystem.Downed
			|| Artifacts.ArtifactSystem.Available(ModContent.ItemType<Bosses.Mechactus.Items.MechactusCore>());

		/// <summary>The highest intact trunk tile at the saved location, including the shorter cactus in older worlds.</summary>
		internal bool TryGetCrown(out Point crown) {
			crown = Point.Zero;
			if (location == Point.Zero || !TileSafety.TryGetTile(location.X, location.Y, out Tile trunk)
				|| !trunk.HasUnactuatedTile || trunk.TileType != ModContent.TileType<MetalCactusTile>()) {
				return false;
			}
			for (int y = location.Y - (MetalCactusTile.Rows - 1); y <= location.Y; y++) {
				if (TileSafety.TryGetTile(location.X, y, out Tile tile) && tile.HasUnactuatedTile && tile.TileType == trunk.TileType) {
					crown = new Point(location.X, y);
					return true;
				}
			}
			return false;
		}

		private bool CanDiscover(Player player) {
			if (location == Point.Zero || player.dead) {
				return false;
			}
			Point middle = new(location.X, location.Y - 1);
			Vector2 center = middle.ToWorldCoordinates();
			return Vector2.DistanceSquared(player.Center, center) <= DiscoveryDistance * DiscoveryDistance
				&& TileSafety.TryGetTile(middle.X, middle.Y, out Tile tile) && tile.HasTile
				&& tile.TileType == ModContent.TileType<MetalCactusTile>()
				&& Collision.CanHitLine(player.position, player.width, player.height, center - Vector2.One, 2, 2);
		}

		private void PlaceOnce(Rectangle desert, UnifiedRandom random) {
			if (location != Point.Zero) {
				return;
			}
			int left = WorldGen.beachDistance;
			int right = Main.maxTilesX - WorldGen.beachDistance;
			Point site = desert.IsEmpty ? Point.Zero
				: FindSite(Math.Max(left, desert.Left), Math.Min(right, desert.Right), random, knownDesert: true);
			if (site == Point.Zero) {
				site = FindSite(left, right, random, knownDesert: false);
			}
			if (site == Point.Zero) {
				SafeLog.Warn("MetalCactus.NoSite", "Metal Cactus: no exposed desert sand could accommodate the plant.");
				return;
			}
			location = site;
			StampPlantTiles(site);
		}

		private static void StampPlantTiles(Point site) {
			ushort type = (ushort)ModContent.TileType<MetalCactusTile>();
			int topOffset = -(MetalCactusTile.Rows - 1);
			for (int row = 0; row < MetalCactusTile.Rows; row++) {
				for (int column = 0; column < MetalCactusTile.Columns; column++) {
					int tx = site.X + column - 1;
					int ty = site.Y + topOffset + row;
					if (!TileSafety.TryGetTile(tx, ty, out Tile tile)) {
						continue;
					}
					if (!MetalCactusTile.Occupies(column, row)) {
						if (tile.HasTile && tile.TileType == type) {
							tile.HasTile = false;
						}
						continue;
					}
					tile.ResetToType(type);
					tile.TileFrameX = (short)(column * MetalCactusTile.FrameStride);
					tile.TileFrameY = (short)(row * MetalCactusTile.FrameStride);
				}
			}
		}

		private void UpgradeExistingShapeIfNeeded() {
			ushort type = (ushort)ModContent.TileType<MetalCactusTile>();
			// Only retrofit if the saved base trunk tile still holds the intact MetalCactusTile
			if (!TileSafety.TryGetTile(location.X, location.Y, out Tile baseTile)
				|| !baseTile.HasTile || baseTile.TileType != type) {
				return;
			}
			int topY = location.Y - (MetalCactusTile.Rows - 1);
			if (TileSafety.TryGetTile(location.X, topY, out Tile crownTile)
				&& crownTile.HasTile && crownTile.TileType == type && crownTile.TileFrameY == 0) {
				return; // already 5-tile tall layout
			}
			// Check that new upper cells don't overwrite unrelated solid/chest structures
			for (int row = 0; row < MetalCactusTile.Rows; row++) {
				for (int column = 0; column < MetalCactusTile.Columns; column++) {
					if (!MetalCactusTile.Occupies(column, row)) {
						continue;
					}
					int tx = location.X + column - 1;
					int ty = topY + row;
					if (!TileSafety.TryGetTile(tx, ty, out Tile t) || (t.HasTile && t.TileType != type)) {
						return;
					}
				}
			}
			StampPlantTiles(location);
		}

		private static Point FindSite(int left, int right, UnifiedRandom random, bool knownDesert) {
			Point selected = Point.Zero;
			int sites = 0;
			int surface = Math.Min((int)Main.worldSurface, Main.maxTilesY - TileSafety.EditMargin - 8);
			for (int x = left; x < right; x++) {
				for (int y = TileSafety.EditMargin + MetalCactusTile.Rows; y <= surface; y++) {
					Tile ground = Main.tile[x, y];
					if (!ground.HasUnactuatedTile || !Main.tileSolid[ground.TileType] || Main.tileSolidTop[ground.TileType]) {
						continue;
					}
					Point baseTile = new(x, y - 1);
					if (IsSand(ground) && !ground.IsHalfBlock && ground.Slope == SlopeType.Solid && !ground.HasActuator
						&& !InModBiome(new Point(x, y))
						&& HasRoom(baseTile) && (knownDesert || HasDune(x, y)) && random.Next(++sites) == 0) {
						selected = baseTile;
					}
					break; // The first solid ground in this column determines its surface.
				}
			}
			return selected;
		}

		private static bool HasRoom(Point baseTile) {
			int topOffset = -(MetalCactusTile.Rows - 1);
			for (int row = 0; row < MetalCactusTile.Rows; row++) {
				for (int column = 0; column < MetalCactusTile.Columns; column++) {
					if (!MetalCactusTile.Occupies(column, row)) {
						continue;
					}
					Point part = new(baseTile.X + column - 1, baseTile.Y + topOffset + row);
					Tile tile = Main.tile[part.X, part.Y];
					if (tile.HasTile || tile.WallType != WallID.None || tile.LiquidAmount != 0 || tile.HasActuator
						|| tile.RedWire || tile.BlueWire || tile.GreenWire || tile.YellowWire || InModBiome(part)) {
						return false;
					}
				}
			}
			return true;
		}

		private static bool InModBiome(Point tile) => JunkyardSystem.ContainsTile(tile) || OldBrassTownSystem.ContainsTile(tile)
			|| CoghavenSystem.ContainsTile(tile) || FundamentalRuinsSystem.ContainsTile(tile);

		private static bool HasDune(int x, int y) {
			int sandColumns = 0;
			for (int offset = -24; offset <= 24; offset += 6) {
				for (int row = y - 3; row <= y + 5; row++) {
					if (IsSand(Main.tile[x + offset, row])) {
						sandColumns++;
						break;
					}
				}
			}
			return sandColumns >= 5;
		}

		private static bool IsSand(Tile tile) => tile.HasUnactuatedTile && tile.TileType is
			TileID.Sand or TileID.Ebonsand or TileID.Crimsand or TileID.Pearlsand;
	}
}
