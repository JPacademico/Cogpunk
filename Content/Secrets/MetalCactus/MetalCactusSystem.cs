using System;
using System.IO;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Core.Safety;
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
		// The bottom tile of the trunk. Keep the location after placement so a future cut won't respawn it.
		private Point location;

		public override void ClearWorld() => location = Point.Zero;

		public override void PostWorldGen() {
			Rectangle desert = GenVars.UndergroundDesertLocation;
			if (desert.IsEmpty) {
				desert = GenVars.UndergroundDesertHiveLocation;
			}
			PlaceOnce(desert, new UnifiedRandom(Main.ActiveWorldFileData.Seed));
		}

		public override void PostWorldLoad() {
			if (Main.netMode != NetmodeID.MultiplayerClient && location == Point.Zero) {
				// GenVars describes a generation session, so identify dunes from the loaded tiles instead.
				PlaceOnce(Rectangle.Empty, new UnifiedRandom(Main.worldID));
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

		public bool CanDiscover(Player player) {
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
			ushort type = (ushort)ModContent.TileType<MetalCactusTile>();
			for (int row = 0; row < MetalCactusTile.Size; row++) {
				for (int column = 0; column < MetalCactusTile.Size; column++) {
					if (!MetalCactusTile.Occupies(column, row)) {
						continue;
					}
					Tile tile = Main.tile[site.X + column - 1, site.Y + row - 2];
					tile.ResetToType(type);
					tile.TileFrameX = (short)(column * MetalCactusTile.FrameStride);
					tile.TileFrameY = (short)(row * MetalCactusTile.FrameStride);
				}
			}
		}

		private static Point FindSite(int left, int right, UnifiedRandom random, bool knownDesert) {
			Point selected = Point.Zero;
			int sites = 0;
			int surface = Math.Min((int)Main.worldSurface, Main.maxTilesY - TileSafety.EditMargin - 8);
			for (int x = left; x < right; x++) {
				for (int y = TileSafety.EditMargin + MetalCactusTile.Size; y <= surface; y++) {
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
			for (int row = 0; row < MetalCactusTile.Size; row++) {
				for (int column = 0; column < MetalCactusTile.Size; column++) {
					if (!MetalCactusTile.Occupies(column, row)) {
						continue;
					}
					Point part = new(baseTile.X + column - 1, baseTile.Y + row - 2);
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
