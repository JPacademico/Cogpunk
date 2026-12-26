using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.Umbuzeiro
{
	/// <summary>
	/// Umbuzeiro Sagrado, a pre-Hardmode secret quest (0.63.0, user: "unlocked when the player finds the brazilian plum tree, a new
	/// small unbreakable tree from our mod that should allways spawn on the right side border of the left side crimson/corruption
	/// biome. this tree should stop evil biome spreading past it ... To complete the quest the user has to interact with it which
	/// should open a stylized menu with 4 slots and a main central slot the player has to put purifying powder on the central
	/// slot and 4 diferent fruits on the other 4 slots, completing the quest once the last slot is properly socketed and rewarding
	/// a 'Muda do Umbuzeiro' ... once completed the umbuzeiro should not be interactable anymore").
	/// <list type="bullet">
	/// <item>The tree (<see cref="BrazilianPlumTreeTile"/>): world generation plants it after vanilla's last pass on the clean side
	/// of the evil biome left of the spawn, as close to its edge as the ground allows (the first column, walking out from the
	/// spawn, with <see cref="EvilTilesInColumn"/> corrupt or crimson tiles between the sky and the top of the caverns; floating
	/// islands hold none). A world with no evil to the left gets it at the right one's edge, mirrored. A world made before
	/// 0.63.0 gets it once on load.</item>
	/// <item>The barrier: every tree, this one and those planted from the sapling, guards the columns from its far edge to the
	/// world's spawn, at every depth (<see cref="InfectionBarrier"/>).</item>
	/// <item>The quest: found within <see cref="FindRange"/> tiles; its menu (<see cref="UmbuzeiroUISystem"/>) has five sockets,
	/// the centre's for Purification Powder, four for four different fruits (vanilla's Fruit recipe group: any mod's fruit in it
	/// counts). A socket takes one item at once (nothing is held by the menu); the world keeps them. The last one completes it:
	/// the sapling (an artifact) for the player who socketed it, and the tree's menu is gone.</item>
	/// </list>
	/// The server decides (sockets, completion, the tree's place); a client asks with <see cref="UmbuSocketPacket"/>.
	/// </summary>
	public sealed class UmbuzeiroSystem : ModSystem
	{
		public const int Sockets = 5, Centre = 0;                // 0 the centre, 1-4 the fruits: top, right, bottom, left
		public const int FindRange = 30;                         // tiles from the trunk
		public const int UseRange = 14;                          // tiles from the trunk: the menu stays open, a socket counts
		public const int EvilTilesInColumn = 6, SearchReach = 60, BorderRun = 3;
		private const int TreeW = BrazilianPlumTreeTile.Width, TreeH = BrazilianPlumTreeTile.Height;

		private static int placedFlag = -1, foundFlag = -1, doneFlag = -1;
		private static Point16 wild = new(-1, -1);
		private static readonly int[] sockets = new int[Sockets];   // item types (this session's ids), 0 empty
		private static readonly List<Point16> trees = new();        // the server's: each tree's top-left

		public static readonly Color TextColour = new(252, 208, 46);

		public static bool Placed => placedFlag >= 0 && WorldFlagSystem.Get(placedFlag);
		public static bool Found => foundFlag >= 0 && WorldFlagSystem.Get(foundFlag);
		public static bool Done => doneFlag >= 0 && WorldFlagSystem.Get(doneFlag);
		public static bool HasWild => wild.X >= 0 && wild.Y >= 0;
		public static Vector2 WildCentre => new((wild.X + TreeW / 2f) * 16f, (wild.Y + TreeH / 2f) * 16f);

		public static bool IsWild(Point16 topLeft) => HasWild && topLeft == wild;

		public static int SocketType(int k) => k >= 0 && k < Sockets ? sockets[k] : 0;

		public override void Load() {
			StructureRegistry.Add("Umbuzeiro", static () => HasWild ? new Rectangle(wild.X, wild.Y, TreeW, TreeH) : default);
			placedFlag = WorldFlagSystem.Register("UmbuzeiroPlaced");
			foundFlag = WorldFlagSystem.Register("UmbuzeiroFound");
			doneFlag = WorldFlagSystem.Register("UmbuzeiroDone");
		}

		public override void Unload() {
			placedFlag = foundFlag = doneFlag = -1;
			trees.Clear();
		}

		public override void ClearWorld() {
			wild = new Point16(-1, -1);
			Array.Clear(sockets);
			trees.Clear();
		}

		// --- saving: the sockets by name (a mod's fruit keeps its place when ids move) ------------------------------------------

		public override void SaveWorldData(TagCompound tag) {
			if (HasWild) {
				tag["UmbuWildX"] = (int)wild.X;
				tag["UmbuWildY"] = (int)wild.Y;
			}
			List<string> names = new(Sockets);
			for (int k = 0; k < Sockets; k++) {
				names.Add(sockets[k] > 0 ? ItemKey(sockets[k]) : "");
			}
			tag["UmbuSockets"] = names;
		}

		public override void LoadWorldData(TagCompound tag) {
			wild = new Point16(-1, -1);
			if (tag.ContainsKey("UmbuWildX")) {
				int x = tag.GetInt("UmbuWildX"), y = tag.GetInt("UmbuWildY");
				if (TileSafety.InWorld(x, y) && TileSafety.InWorld(x + TreeW - 1, y + TreeH - 1)) {
					wild = new Point16(x, y);
				}
			}
			IList<string> names = tag.GetList<string>("UmbuSockets");
			for (int k = 0; k < Sockets; k++) {
				sockets[k] = k < names.Count ? ItemFromKey(names[k]) : 0;
			}
		}

		private static string ItemKey(int type) {
			ModItem item = ItemLoader.GetItem(type);
			return item != null ? item.FullName : "Terraria/" + ItemID.Search.GetName(type);
		}

		private static int ItemFromKey(string key) {
			int slash = string.IsNullOrEmpty(key) ? -1 : key.IndexOf('/');
			if (slash <= 0 || slash == key.Length - 1) {
				return 0;
			}
			string mod = key[..slash], name = key[(slash + 1)..];
			if (mod == "Terraria") {
				return ItemID.Search.TryGetId(name, out int id) ? id : 0;
			}
			return ModContent.TryFind(mod, name, out ModItem item) ? item.Type : 0;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write(wild.X);
			writer.Write(wild.Y);
			for (int k = 0; k < Sockets; k++) {
				writer.Write(sockets[k]);
			}
		}

		public override void NetReceive(BinaryReader reader) {
			short x = reader.ReadInt16(), y = reader.ReadInt16();
			wild = TileSafety.InWorld(x, y) ? new Point16(x, y) : new Point16(-1, -1);
			for (int k = 0; k < Sockets; k++) {
				int type = reader.ReadInt32();
				sockets[k] = type > 0 && type < ItemLoader.ItemCount ? type : 0;
			}
		}

		// --- the tree's place -----------------------------------------------------------------------------------------------

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, "Final Cleanup", new UmbuzeiroPass(), ref totalWeight);
		}

		/// <summary>The world pass (and the older world's first load): plants the quest's tree, then marks the try.</summary>
		internal static void Generate(UnifiedRandom rand) {
			if (placedFlag < 0) {
				return;
			}
			WorldFlagSystem.Flag(placedFlag) = true;
			PlaceWild(rand);
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			try {
				if (!Placed) {
					Generate(new UnifiedRandom(Main.worldID ^ 0x55424D55));
				}
				else if (HasWild && !Done && !TreeAt(wild)) {
					SafeLog.Warn("Umbuzeiro.Gone", "Umbuzeiro: the quest's tree was missing at {0}; planted again.", wild);
					PlaceWild(new UnifiedRandom(Main.worldID ^ 0x55424D56));
				}
				ScanTrees();
				RebuildBarrier();
			}
			catch (Exception e) {
				SafeLog.Warn("Umbuzeiro.LoadFailed", "Umbuzeiro: the tree's checks on load failed ({0}).", e.Message);
			}
		}

		public static bool TreeAt(Point16 p) {
			int type = ModContent.TileType<BrazilianPlumTreeTile>();
			return TileSafety.TryGetTile(p.X, p.Y, out Tile t) && t.HasTile && t.TileType == type && t.TileFrameX == 0 && t.TileFrameY == 0;
		}

		/// <summary>Server or singleplayer: every tree in the world (each top-left piece; a world's columns once, on load).</summary>
		private static void ScanTrees() {
			trees.Clear();
			int type = ModContent.TileType<BrazilianPlumTreeTile>();
			for (int x = 0; x < Main.maxTilesX; x++) {
				for (int y = 0; y < Main.maxTilesY; y++) {
					Tile t = Main.tile[x, y];
					if (!t.HasTile || t.TileType != type || t.TileFrameX != 0 || t.TileFrameY != 0) {
						continue;
					}
					if (trees.Count >= InfectionBarrier.MaxBands) {
						SafeLog.Warn("Umbuzeiro.ManyTrees", "Umbuzeiro: more than {0} trees; the rest guard nothing.", InfectionBarrier.MaxBands);
						return;
					}
					trees.Add(new Point16(x, y));
				}
			}
		}

		/// <summary>Server or singleplayer: a tree planted from the sapling (checked: the tree is there) guards its columns at once.</summary>
		internal static void AddTree(Point16 topLeft) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !TreeAt(topLeft) || trees.Contains(topLeft) || trees.Count >= InfectionBarrier.MaxBands) {
				return;
			}
			trees.Add(topLeft);
			RebuildBarrier();
		}

		/// <summary>Each tree guards from its far edge (away from the spawn) to the spawn's column: "from were it is planted to the
		/// initial spawn of the world ... including on a straight line down across the whole underground".</summary>
		public static void RebuildBarrier() {
			InfectionBarrier.Clear();
			int spawn = Main.spawnTileX;
			foreach (Point16 t in trees) {
				int left = t.X, right = t.X + TreeW - 1;
				if (right < spawn) {
					InfectionBarrier.Add(left, spawn);
				}
				else if (left > spawn) {
					InfectionBarrier.Add(spawn, right);
				}
				else {
					InfectionBarrier.Add(left, right);
				}
			}
		}

		private static bool IsEvil(int type) => TileID.Sets.Corrupt[type] || TileID.Sets.Crimson[type];

		private static bool IsCloud(int type) =>
			type == TileID.Cloud || type == TileID.RainCloud || type == TileID.SnowCloud || type == TileID.Sunplate;

		private static int SurfaceBottom => Math.Min(Main.maxTilesY - 220, (int)Main.worldSurface + 60);

		/// <summary>A column far enough from the world's sides for edits (the tree's whole width is checked by its callers).</summary>
		private static bool ColumnOk(int x) => x > TileSafety.EditMargin && x < Main.maxTilesX - TileSafety.EditMargin - 1;

		/// <summary>A column of the evil biome: <see cref="EvilTilesInColumn"/> corrupt or crimson tiles from the sky down to the top
		/// of the caverns.</summary>
		private static bool EvilColumn(int x) {
			if (!ColumnOk(x)) {
				return false;
			}
			int n = 0;
			for (int y = 20; y < SurfaceBottom; y++) {
				Tile t = Main.tile[x, y];
				if (t.HasTile && IsEvil(t.TileType) && ++n >= EvilTilesInColumn) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The evil column nearest the spawn on one side (with <see cref="BorderRun"/> evil columns in a row), or -1.</summary>
		private static int EvilBorder(int step) {
			int margin = 60;
			for (int x = Main.spawnTileX + step * 4; x > margin && x < Main.maxTilesX - margin; x += step) {
				bool run = true;
				for (int k = 0; k < BorderRun; k++) {
					if (!EvilColumn(x + k * step)) {
						run = false;
						break;
					}
				}
				if (run) {
					return x;
				}
			}
			return -1;
		}

		/// <summary>The ground's top in a column: the first full solid tile below any floating island (its clouds), or -1.</summary>
		private static int GroundY(int x) {
			if (!ColumnOk(x)) {
				return -1;
			}
			int start = 20;
			for (int y = 20; y < SurfaceBottom; y++) {
				Tile t = Main.tile[x, y];
				if (t.HasTile && IsCloud(t.TileType)) {
					start = y + 1;
				}
			}
			for (int y = start; y < SurfaceBottom; y++) {
				Tile t = Main.tile[x, y];
				if (t.HasTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType] && !IsCloud(t.TileType)) {
					return y;
				}
			}
			return -1;
		}

		private static bool FullBlock(Tile t) =>
			t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType] && !t.IsHalfBlock && t.Slope == SlopeType.Solid;

		/// <summary>The tree's footprint holds nothing but grass, flowers, vines and rubble (cleared before planting), and no liquid.</summary>
		private static bool FootprintClear(int tx, int ty) {
			for (int x = tx; x < tx + TreeW; x++) {
				for (int y = ty; y < ty + TreeH; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) || t.LiquidAmount > 0) {
						return false;
					}
					if (t.HasTile && !Main.tileCut[t.TileType] && t.TileType != TileID.SmallPiles && t.TileType != TileID.LargePiles
						&& t.TileType != TileID.LargePiles2) {
						return false;
					}
				}
			}
			return true;
		}

		/// <summary>Where the tree's left edge may stand: on the clean side of <paramref name="border"/>, not past the spawn.</summary>
		private static int LeftEdge(int border, int dir, int k) =>
			dir < 0 ? border + 2 + k : border - 2 - (TreeW - 1) - k;

		private static bool PastSpawn(int tx, int dir) =>
			dir < 0 ? tx + TreeW > Main.spawnTileX - 2 : tx < Main.spawnTileX + 2;

		/// <summary>Server, singleplayer or world generation: plants the quest's tree; false when the world has no evil biome.</summary>
		private static bool PlaceWild(UnifiedRandom rand) {
			int dir = -1;                                        // the left side's biome first, its right-hand edge
			int border = EvilBorder(-1);
			if (border < 0) {
				dir = 1;
				border = EvilBorder(1);
			}
			if (border < 0) {
				SafeLog.Warn("Umbuzeiro.NoEvil", "Umbuzeiro: no corruption or crimson found on the surface; no tree planted.");
				return false;
			}
			int type = ModContent.TileType<BrazilianPlumTreeTile>();
			// a flat, clear spot as close to the edge as the ground allows
			for (int k = 0; k < SearchReach; k++) {
				int tx = LeftEdge(border, dir, k);
				if (PastSpawn(tx, dir) || !ColumnOk(tx) || !ColumnOk(tx + TreeW - 1)) {
					break;
				}
				int gy = GroundY(tx + 2);
				if (gy < TreeH + 2) {
					continue;
				}
				bool flat = true;
				for (int x = tx + 2; x <= tx + 5 && flat; x++) {
					flat = GroundY(x) == gy && TileSafety.TryGetTile(x, gy, out Tile g) && FullBlock(g) && !IsEvil(g.TileType);
				}
				if (flat && FootprintClear(tx, gy - TreeH) && Plant(tx, gy, type)) {
					return true;
				}
			}
			// none: level a spot just inside the edge (the tree always grows: "should allways spawn")
			int fx = LeftEdge(border, dir, 1);
			int fy = GroundY(fx + 3);
			if (fy < TreeH + 2 || !TileSafety.InWorld(fx, fy, TileSafety.EditMargin + 1) || !TileSafety.InWorld(fx + TreeW - 1, fy + 2, TileSafety.EditMargin + 1)) {
				SafeLog.Warn("Umbuzeiro.NoGround", "Umbuzeiro: no ground at the evil biome's edge ({0}); no tree planted.", border);
				return false;
			}
			Level(fx, fy);
			if (Plant(fx, fy, type)) {
				return true;
			}
			SafeLog.Warn("Umbuzeiro.PlantFailed", "Umbuzeiro: the tree couldn't be planted at {0}.", new Point(fx, fy));
			return false;
		}

		/// <summary>Clears the footprint above row <paramref name="gy"/> and fills the ground row under the tree with dirt.</summary>
		private static void Level(int tx, int gy) {
			for (int x = tx; x < tx + TreeW; x++) {
				for (int y = gy - TreeH; y < gy; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin)) {
						continue;
					}
					if (t.HasTile) {
						WorldGen.KillTile(x, y, noItem: true);
					}
					t.LiquidAmount = 0;
				}
				for (int y = gy; y <= gy + 1; y++) {
					if (TileSafety.TryGetTile(x, y, out Tile g, TileSafety.EditMargin) && !FullBlock(g)) {
						if (g.HasTile && !Main.tileSolid[g.TileType]) {
							WorldGen.KillTile(x, y, noItem: true);
						}
						if (!g.HasTile) {
							WorldGen.PlaceTile(x, y, TileID.Dirt, mute: true, forced: true);
						}
						g.IsHalfBlock = false;
						g.Slope = SlopeType.Solid;
					}
				}
			}
		}

		/// <summary>Plants the tree with its bottom row on row <paramref name="gy"/> - 1; clears the small plants first.</summary>
		private static bool Plant(int tx, int gy, int type) {
			int ty = gy - TreeH;
			for (int x = tx; x < tx + TreeW; x++) {
				for (int y = ty; y < gy; y++) {
					if (TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) && t.HasTile) {
						WorldGen.KillTile(x, y, noItem: true);
					}
				}
			}
			WorldGen.PlaceObject(tx + BrazilianPlumTreeTile.OriginX, gy - 1, type, mute: true);
			Point16 topLeft = new(tx, ty);
			if (!TreeAt(topLeft)) {
				return false;
			}
			wild = topLeft;
			SafeLog.Info("Umbuzeiro.Planted", $"Umbuzeiro: the sacred tree grows at {tx}, {ty} (the spawn at {Main.spawnTileX}).");
			return true;
		}

		// --- the quest ------------------------------------------------------------------------------------------------------

		/// <summary>Whether <paramref name="type"/> fits socket <paramref name="slot"/>: Purification Powder in the centre, a fruit
		/// (vanilla's Fruit recipe group) none of the other sockets holds in the rest.</summary>
		public static bool Fits(int slot, int type) {
			if (type <= 0 || slot < 0 || slot >= Sockets) {
				return false;
			}
			if (slot == Centre) {
				return type == ItemID.PurificationPowder;
			}
			return IsFruit(type) && !FruitTaken(type, slot);
		}

		public static bool IsFruit(int type) =>
			RecipeGroup.recipeGroups.TryGetValue(RecipeGroupID.Fruit, out RecipeGroup group) && group.ValidItems.Contains(type);

		/// <summary>Whether a socket other than <paramref name="except"/> holds this fruit ("4 diferent fruits").</summary>
		public static bool FruitTaken(int type, int except) {
			for (int k = 1; k < Sockets; k++) {
				if (k != except && sockets[k] == type) {
					return true;
				}
			}
			return false;
		}

		public static bool Near(Player player, int tiles) {
			if (!HasWild || player == null || !player.active || player.dead) {
				return false;
			}
			float r = tiles * 16f;
			return Vector2.DistanceSquared(player.Center, WildCentre) < r * r;
		}

		/// <summary>Server or singleplayer: <paramref name="player"/> sockets one <paramref name="type"/>; false when it is refused
		/// (the caller gives the item back).</summary>
		internal static bool TrySocket(Player player, int slot, int type) {
			if (Done || slot < 0 || slot >= Sockets || sockets[slot] != 0 || !Fits(slot, type) || !Near(player, UseRange + 6)) {
				return false;
			}
			sockets[slot] = type;
			bool full = true;
			for (int k = 0; k < Sockets; k++) {
				full &= sockets[k] != 0;
			}
			if (full) {
				Complete(player);
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
			return true;
		}

		/// <summary>Server or singleplayer: an item the tree refused goes back to its player (dropped at their feet).</summary>
		internal static void GiveBack(Player player, int type) {
			if (type > 0 && type < ItemLoader.ItemCount && player != null && player.active) {
				SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), player.Hitbox, type, 1, out _);
			}
		}

		private static void Complete(Player player) {
			WorldFlagSystem.Flag(doneFlag) = true;
			int muda = ModContent.ItemType<MudaDoUmbuzeiro>();
			if (ArtifactSystem.Available(muda) && SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), player.Hitbox, muda, 1, out _)) {
				ArtifactSystem.MarkDropped(muda);
			}
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.Secrets.Umbuzeiro.Blessed"), TextColour);
				ModContent.GetInstance<UmbuBlessPacket>().Send();
			}
			else {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.Umbuzeiro.Blessed"), TextColour);
				Bless();
			}
		}

		/// <summary>Server or singleplayer: a player came within <see cref="FindRange"/> tiles of the tree: the quest is the world's.</summary>
		internal static void MarkFound() {
			if (!HasWild || Found || foundFlag < 0) {
				return;
			}
			WorldFlagSystem.Flag(foundFlag) = true;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.Secrets.Umbuzeiro.Found"), TextColour);
			}
			else {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.Umbuzeiro.Found"), TextColour);
			}
		}

		/// <summary>Clients: the tree takes the offering: golden motes rise off its crown with a chime (the effects setting).</summary>
		internal static void Bless() {
			if (Main.dedServ || !HasWild) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item4, WildCentre);
			Vector2 corner = new(wild.X * 16f, wild.Y * 16f);
			for (int k = 0; k < 48; k++) {
				if (!CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(corner, TreeW * 16, BrazilianPlumTreeTile.CrownRows * 16, DustID.GoldFlame, out Dust d)) {
					d.noGravity = true;
					d.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), Main.rand.NextFloat(-2.2f, -0.6f));
					d.scale = Main.rand.NextFloat(0.9f, 1.4f);
				}
			}
		}
	}

	/// <summary>The quest tree's world-generation pass: after vanilla's last pass, so the evil biome and the grass are final.</summary>
	internal sealed class UmbuzeiroPass : SafeGenPass
	{
		public UmbuzeiroPass() : base("Cogpunk: Umbuzeiro", 0.5) {
		}

		protected override void Generate(GenerationProgress progress, GameConfiguration configuration) {
			progress.Message = Language.GetTextValue("Mods.Cogpunk.WorldGen.Umbuzeiro");
			UmbuzeiroSystem.Generate(WorldGen.genRand);
		}
	}
}
