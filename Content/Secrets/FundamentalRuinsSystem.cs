using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Secrets.Generation;
using Cogpunk.Content.Secrets.Ruins.Tiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// Manages the Fundamental Ruins bounds, sequential 3-rune rubble puzzle (<b>Bottom → Right → Left</b>), and the
	/// gate-opening cutscene (with full player immunity while the camera focuses on the sealed gate lighting up and
	/// shattering open).
	/// </summary>
	public sealed class FundamentalRuinsSystem : ModSystem
	{
		private const string AfterEverything = "Final Cleanup";
		public const int GlyphCount = 3;
		public const float ShakeRange = 140f * 16f;

		public const int CutsceneTotalTicks = 165;
		public const int CutsceneOpenTick = 122;
		public const int CutsceneEaseInTicks = 32;
		public const int CutsceneEaseOutTicks = 27;

		private static readonly int[] glyphFlags = new int[GlyphCount];
		private static readonly int[] puzzleOrder = { 0, 1, 2 };   // [0] = Bottom, [1] = Right, [2] = Left
		private static bool orderResolved;
		private static int gateFlag = -1;
		private static bool sawGateShut;
		private static int cutsceneTick;

		public static Rectangle Area { get; private set; }
		public static Rectangle Arena { get; private set; }
		public static Point Gate { get; private set; }
		public static bool Exists => Area.Width > 0 && Area.Height > 0;
		public static bool HasGate => Gate.X > 0 && Gate.Y > 0;

		public static bool IsCutsceneActive => cutsceneTick > 0 && cutsceneTick <= CutsceneTotalTicks;
		public static int CutsceneTick => cutsceneTick;

		public static Vector2 GateWorldCenter => new(
			(Gate.X + FundamentalSealTile.Width * 0.5f) * 16f,
			(Gate.Y + FundamentalSealTile.Height * 0.5f) * 16f);

		/// <summary>0..1 rising arcane charge across the closed gate slab during the cutscene buildup.</summary>
		public static float CutsceneGateCharge => !IsCutsceneActive || cutsceneTick >= CutsceneOpenTick
			? 0f
			: MathHelper.Clamp((cutsceneTick - 28f) / (CutsceneOpenTick - 32f), 0f, 1f);

		public static void SetArea(Rectangle area, Rectangle arena) {
			Area = area;
			Arena = arena;
			orderResolved = false;
		}

		public static void SetGate(Point topLeft) {
			Gate = topLeft;
		}

		public static bool Contains(Vector2 worldPosition) => ContainsTile(worldPosition.ToTileCoordinates());

		public static bool ContainsTile(Point tile) => Exists && Area.Contains(tile);

		/// <summary>Its blocks and walls can't be broken where world generation has laid them: in the ruins, in the Hidden Grotto and under the stone by the spawn point (<see cref="Ruins.Tiles.RuinBlock"/>); anywhere else they are ordinary.</summary>
		public static bool Guards(int i, int j) => Exists && Area.Contains(i, j) || HiddenGrottoSystem.Keeps(i, j) || SpawnStoneSystem.Keeps(i, j);

		/// <summary>Tiles from one side of a window bay to its other: there is no wall in one (<c>BiomeVisualRetrofitSystem.OpenRuinsWindowBays</c>).</summary>
		private const int Bay = 5;

		/// <summary>In one of its rooms: before a wall of its own, or in a window bay between two; not in the rock round them, though that lies in its box as well.</summary>
		public static bool Within(Vector2 world) {
			Point at = world.ToTileCoordinates();
			return ContainsTile(at) && TileSafety.TryGetTile(at.X, at.Y, out Tile here) && !Shut(here) && (Own(here) || Beside(at, 1) || Beside(at, -1));
		}

		private static bool Own(Tile tile) => WallLoader.GetWall(tile.WallType) is Ruins.Walls.RuinWall;

		private static bool Shut(Tile tile) => tile.HasTile && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType];

		private static bool Beside(Point at, int way) {
			for (int k = 1; k <= Bay && TileSafety.TryGetTile(at.X + k * way, at.Y, out Tile tile) && !Shut(tile); k++) {
				if (Own(tile)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Its name among the mod's structures (<see cref="StructureRegistry"/>).</summary>
		internal const string StructureName = "FundamentalRuins";

		public override void Load() {
			StructureRegistry.Add(StructureName, static () => Area);
			for (int k = 0; k < GlyphCount; k++) {
				glyphFlags[k] = WorldFlagSystem.Register("RuinsGlyph" + (k + 1));
			}
			gateFlag = WorldFlagSystem.Register("RuinsGateOpen");
		}

		public static bool GlyphLit(int glyph) => glyph >= 0 && glyph < GlyphCount && WorldFlagSystem.Get(glyphFlags[glyph]);

		public static int GlyphsLit {
			get {
				int n = 0;
				for (int k = 0; k < GlyphCount; k++) {
					if (GlyphLit(k)) {
						n++;
					}
				}
				return n;
			}
		}

		public static bool GateOpen => WorldFlagSystem.Get(gateFlag);

		/// <summary>
		/// Resolves which glyph style sits at the Bottom, Right, and Left of the Fundamental Ruins (supporting both new
		/// 0.11.0 worlds where styles 0/1/2 are Bottom/Right/Left and any pre-0.11.0 world, while also clearing any
		/// legacy catacomb rubble above the Bottom rune so it is never blocked).
		/// </summary>
		private static void EnsurePuzzleOrder() {
			if (orderResolved || !Exists) {
				return;
			}
			orderResolved = true;
			puzzleOrder[0] = 0;
			puzzleOrder[1] = 1;
			puzzleOrder[2] = 2;

			int glyphTile = ModContent.TileType<FundamentalGlyphTile>();
			Span<Point> spots = stackalloc Point[GlyphCount];
			Span<bool> found = stackalloc bool[GlyphCount];

			int x0 = Math.Max(TileSafety.EditMargin, Area.Left);
			int x1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 1, Area.Right);
			int y0 = Math.Max(TileSafety.EditMargin, Area.Top);
			int y1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, Area.Bottom);

			for (int x = x0; x < x1; x++) {
				for (int y = y0; y < y1; y++) {
					Tile t = Main.tile[x, y];
					if (!t.HasTile || t.TileType != glyphTile || t.TileFrameY != 0 || t.TileFrameX % FundamentalGlyphTile.StyleWidth != 0) {
						continue;
					}
					int s = Math.Clamp(t.TileFrameX / FundamentalGlyphTile.StyleWidth, 0, GlyphCount - 1);
					spots[s] = new Point(x, y);
					found[s] = true;
				}
			}

			if (found[0] && found[1] && found[2]) {
				int bottom = 0;
				if (spots[1].Y > spots[bottom].Y) {
					bottom = 1;
				}
				if (spots[2].Y > spots[bottom].Y) {
					bottom = 2;
				}
				int a = (bottom + 1) % 3;
				int b = (bottom + 2) % 3;
				int right = spots[a].X >= spots[b].X ? a : b;
				int left = right == a ? b : a;
				puzzleOrder[0] = bottom;
				puzzleOrder[1] = right;
				puzzleOrder[2] = left;
			}

			// Legacy world safety: ensure no catacombs/ossuary rubble blocks the Bottom rune
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				UnblockLegacyBottomRubble();
			}
		}

		private static void UnblockLegacyBottomRubble() {
			if (!Exists) {
				return;
			}
			ushort rubbleType = (ushort)ModContent.TileType<FundamentalRubbleTile>();
			int catacombTop = Math.Max(TileSafety.EditMargin, Area.Top + 78 * FundamentalRuinsLayout.Cell);
			int ossuaryCeilingStart = Area.Top + 83 * FundamentalRuinsLayout.Cell;
			int x0 = Math.Max(TileSafety.EditMargin, Area.Left + 4 * FundamentalRuinsLayout.Cell);
			int x1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 1, Area.Right);
			int y1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, Area.Bottom);
			bool changed = false;

			for (int x = x0; x < x1; x++) {
				for (int y = catacombTop; y < y1; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) || !t.HasTile || t.TileType != rubbleType) {
						continue;
					}
					if (y == ossuaryCeilingStart) {
						t.TileType = TileID.Platforms;
						t.TileFrameX = 0;
						t.TileFrameY = (short)(FundamentalRuinsPass.StonePlatformStyle * 18);
					}
					else {
						t.HasTile = false;
					}
					changed = true;
				}
			}
			if (changed) {
				WorldGen.RangeFrame(x0 - 1, catacombTop - 1, x1, y1);
			}
		}

		/// <summary>Returns the next glyph style that must be activated in Bottom -> Right -> Left order, or -1 if all are lit.</summary>
		public static int NextRequiredGlyph() {
			EnsurePuzzleOrder();
			for (int step = 0; step < GlyphCount; step++) {
				int g = puzzleOrder[step];
				if (!GlyphLit(g)) {
					return g;
				}
			}
			return -1;
		}

		/// <summary>Step index (0 = Bottom, 1 = Right, 2 = Left) of a glyph style.</summary>
		public static int StepIndexOf(int glyph) {
			EnsurePuzzleOrder();
			for (int step = 0; step < GlyphCount; step++) {
				if (puzzleOrder[step] == glyph) {
					return step;
				}
			}
			return 0;
		}

		public static bool CanLightNow(int glyph) => glyph >= 0 && glyph < GlyphCount && !GlyphLit(glyph) && NextRequiredGlyph() == glyph;

		public static void RequestLight(int glyph, int left, int top) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				LightGlyph(glyph);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<RuinsGlyphPacket>().Send(glyph, left, top);
			}
		}

		/// <summary>
		/// Server or singleplayer: enforces Bottom (0) -> Right (1) -> Left (2) sequence, clears the rubble barrier
		/// blocking the next rune, and on the 3rd rune triggers the synchronized Gate Opening Cutscene.
		/// </summary>
		public static void LightGlyph(int glyph) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !CanLightNow(glyph)) {
				return;
			}
			int step = StepIndexOf(glyph);
			WorldFlagSystem.Flag(glyphFlags[glyph]) = true;

			if (step == 0) {
				ClearWingRubble(eastWing: true);
				BroadcastRuinsMessage("Mods.Cogpunk.Secrets.RubbleClearedRight", new Color(185, 205, 255));
			}
			else if (step == 1) {
				ClearWingRubble(eastWing: false);
				BroadcastRuinsMessage("Mods.Cogpunk.Secrets.RubbleClearedLeft", new Color(185, 205, 255));
			}
			else if (GlyphsLit >= GlyphCount && !GateOpen) {
				StartGateCutscene();
			}

			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		private static void ClearWingRubble(bool eastWing) {
			if (!Exists) {
				return;
			}
			ushort rubbleType = (ushort)ModContent.TileType<FundamentalRubbleTile>();
			int midX = Area.Center.X;
			int x0 = Math.Max(TileSafety.EditMargin, eastWing ? midX : Area.Left);
			int x1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 1, eastWing ? Area.Right : midX);
			int y0 = Math.Max(TileSafety.EditMargin, Area.Top);
			int y1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, Area.Top + 76 * FundamentalRuinsLayout.Cell);

			int minX = int.MaxValue, minY = int.MaxValue, maxX = int.MinValue, maxY = int.MinValue;
			for (int x = x0; x < x1; x++) {
				for (int y = y0; y < y1; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile tile, TileSafety.EditMargin) || !tile.HasTile || tile.TileType != rubbleType) {
						continue;
					}
					tile.HasTile = false;
					minX = Math.Min(minX, x);
					minY = Math.Min(minY, y);
					maxX = Math.Max(maxX, x);
					maxY = Math.Max(maxY, y);
				}
			}

			if (minX > maxX) {
				return;
			}

			int fx0 = Math.Max(TileSafety.EditMargin, minX - 1);
			int fy0 = Math.Max(TileSafety.EditMargin, minY - 1);
			int fx1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 1, maxX + 1);
			int fy1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, maxY + 1);
			WorldGen.RangeFrame(fx0, fy0, fx1, fy1);

			int w = fx1 - fx0 + 1;
			int h = fy1 - fy0 + 1;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, fx0, fy0, w, h);
				ModContent.GetInstance<RuinsRubbleBurstPacket>().Send((short)((minX + maxX) / 2), (short)((minY + maxY) / 2));
			}
			else if (!Main.dedServ) {
				PlayRubbleCollapseFX((minX + maxX) * 0.5f * 16f + 8f, (minY + maxY) * 0.5f * 16f + 8f);
			}
		}

		internal static void PlayRubbleCollapseFX(float worldX, float worldY) {
			if (Main.dedServ) {
				return;
			}
			Vector2 pos = new(worldX, worldY);
			SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.55f, Volume = 0.85f }, pos);
			SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.35f, Volume = 0.75f }, pos);
			for (int k = 0; k < 28 && CogpunkClientConfig.RollEffect(); k++) {
				int dust = k % 4 == 0 ? DustID.PurificationPowder : DustID.Stone;
				if (SafeSpawn.TryNewDust(pos - new Vector2(16f, 28f), 32, 56, dust, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(2.6f, 2.6f);
					d.scale = 1.25f;
				}
			}
		}

		internal static void StartGateCutscene() {
			if (!HasGate) {
				OpenGate();
				return;
			}
			cutsceneTick = 1;
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<RuinsCutscenePacket>().Send();
			}
		}

		private static void BroadcastRuinsMessage(string key, Color colour) {
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), colour);
			}
			else if (!Main.dedServ) {
				Main.NewText(Language.GetTextValue(key), colour);
			}
		}

		private static void OpenGate() {
			WorldFlagSystem.Flag(gateFlag) = true;
			if (HasGate) {
				int type = ModContent.TileType<FundamentalSealTile>();
				Point g = Gate;
				for (int dx = 0; dx < FundamentalSealTile.Width; dx++) {
					for (int dy = 0; dy < FundamentalSealTile.Height; dy++) {
						if (TileSafety.TryGetTile(g.X + dx, g.Y + dy, out Tile tile, TileSafety.EditMargin) && tile.HasTile && tile.TileType == type) {
							tile.ClearTile();
						}
					}
				}
				if (TileSafety.InWorld(g.X - 1, g.Y - 1, TileSafety.EditMargin) && TileSafety.InWorld(g.X + FundamentalSealTile.Width, g.Y + FundamentalSealTile.Height, TileSafety.EditMargin)) {
					WorldGen.RangeFrame(g.X - 1, g.Y - 1, g.X + FundamentalSealTile.Width, g.Y + FundamentalSealTile.Height);
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendTileSquare(-1, g.X - 1, g.Y - 1, FundamentalSealTile.Width + 2, FundamentalSealTile.Height + 2);
						NetMessage.SendData(MessageID.WorldData);
					}
				}
			}
			BroadcastRuinsMessage("Mods.Cogpunk.Secrets.GateOpened", new Color(198, 189, 255));
		}

		public static void SawGateShut() {
			if (!GateOpen) {
				sawGateShut = true;
			}
		}

		public override void PostUpdateEverything() {
			if (cutsceneTick > 0) {
				UpdateCutscene();
				return;
			}

			if (Main.dedServ || !sawGateShut || !GateOpen) {
				return;
			}
			sawGateShut = false;
			if (HasGate) {
				PlayGateShatterFX();
			}
		}

		private static void UpdateCutscene() {
			int tick = cutsceneTick;

			// Client camera focus + progressive gate light-up audio & particles
			if (!Main.dedServ && HasGate) {
				Vector2 centre = GateWorldCenter;
				Player me = Main.LocalPlayer;
				if (me != null && me.active && (Contains(me.Center) || Vector2.DistanceSquared(me.Center, centre) < (180f * 16f) * (180f * 16f))) {
					float camStrength = CinematicCamera.Envelope(tick, CutsceneTotalTicks, CutsceneEaseInTicks, CutsceneEaseOutTicks);
					CinematicCamera.Request(centre, camStrength);
				}

				if (tick == 40 || tick == 66 || tick == 92) {
					int socketIdx = tick == 40 ? 0 : (tick == 66 ? 1 : 2);
					float pitch = -0.25f + socketIdx * 0.28f;
					Vector2 sockPos = new((Gate.X + FundamentalSealTile.SocketColumns[socketIdx] + 0.5f) * 16f, (Gate.Y + 1.5f) * 16f);
					SoundEngine.PlaySound(SoundID.Item29 with { Pitch = pitch, Volume = 0.8f }, sockPos);
					for (int k = 0; k < 16 && CogpunkClientConfig.RollEffect(); k++) {
						if (SafeSpawn.TryNewDust(sockPos - new Vector2(10f), 20, 20, DustID.PurificationPowder, out Dust mote)) {
							mote.noGravity = true;
							mote.velocity = Main.rand.NextVector2Circular(2.5f, 2.5f) + new Vector2(0f, -0.8f);
							mote.scale = 1.25f;
						}
					}
				}
				else if (tick > 40 && tick < CutsceneOpenTick && tick % 4 == 0 && CogpunkClientConfig.RollEffect()) {
					if (SafeSpawn.TryNewDust(new Vector2(Gate.X * 16f, Gate.Y * 16f), FundamentalSealTile.Width * 16, FundamentalSealTile.Height * 16,
						DustID.PurificationPowder, out Dust mote)) {
						mote.noGravity = true;
						mote.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), Main.rand.NextFloat(-1.8f, -0.5f));
						mote.scale = 0.9f + 0.45f * CutsceneGateCharge;
					}
				}
			}

			// Climax: closed gate finishes charging and opens!
			if (tick == CutsceneOpenTick) {
				if (Main.netMode != NetmodeID.MultiplayerClient && !GateOpen) {
					OpenGate();
				}
				if (!Main.dedServ && HasGate) {
					sawGateShut = false;
					PlayGateShatterFX();
				}
			}

			cutsceneTick++;
			if (cutsceneTick > CutsceneTotalTicks) {
				cutsceneTick = 0;
			}
		}

		private static void PlayGateShatterFX() {
			Vector2 centre = GateWorldCenter;
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 0.9f }, centre);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.7f, Volume = 0.8f }, centre);
			for (int k = 0; k < 64 && CogpunkClientConfig.RollEffect(); k++) {
				int dust = k % 3 == 0 ? DustID.PurificationPowder : DustID.Stone;
				if (SafeSpawn.TryNewDust(new Vector2(Gate.X * 16f, Gate.Y * 16f), FundamentalSealTile.Width * 16, FundamentalSealTile.Height * 16, dust, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-2.4f, 2.4f), Main.rand.NextFloat(0.5f, 4.2f));
					d.noGravity = dust == DustID.PurificationPowder;
					d.scale = 1.35f;
				}
			}
			Player me = Main.LocalPlayer;
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && me != null && Vector2.DistanceSquared(me.Center, centre) < ShakeRange * ShakeRange) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(centre, Vector2.UnitY, 6f, 8f, 40, 2400f, "Cogpunk:RuinsGate"));
			}
		}

		public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight) {
			GenPassUtils.InsertAfter(tasks, AfterEverything, new FundamentalRuinsPass(), ref totalWeight);
		}

		public override void ClearWorld() {
			Area = default;
			Arena = default;
			Gate = default;
			orderResolved = false;
			sawGateShut = false;
			cutsceneTick = 0;
			FundamentalStoneTile.ResetShields();
			FundamentalGlyphTile.ResetSeen();
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Exists) {
				tag["ruinsArea"] = new[] { Area.X, Area.Y, Area.Width, Area.Height };
				tag["ruinsArena"] = new[] { Arena.X, Arena.Y, Arena.Width, Arena.Height };
			}
			if (HasGate) {
				tag["ruinsGate"] = new[] { Gate.X, Gate.Y };
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			int[] a = tag.GetIntArray("ruinsArea");
			int[] b = tag.GetIntArray("ruinsArena");
			int[] g = tag.GetIntArray("ruinsGate");
			Area = a != null && a.Length == 4 && a[2] > 0 && a[3] > 0 ? new Rectangle(a[0], a[1], a[2], a[3]) : default;
			Arena = b != null && b.Length == 4 && b[2] > 0 && b[3] > 0 ? new Rectangle(b[0], b[1], b[2], b[3]) : default;
			Gate = g != null && g.Length == 2 && TileSafety.InWorld(g[0], g[1]) ? new Point(g[0], g[1]) : default;
			orderResolved = false;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write(Area.X);
			writer.Write(Area.Y);
			writer.Write(Area.Width);
			writer.Write(Area.Height);
			writer.Write(Arena.X);
			writer.Write(Arena.Y);
			writer.Write(Arena.Width);
			writer.Write(Arena.Height);
			writer.Write(Gate.X);
			writer.Write(Gate.Y);
		}

		public override void NetReceive(BinaryReader reader) {
			int x = reader.ReadInt32(), y = reader.ReadInt32(), w = reader.ReadInt32(), h = reader.ReadInt32();
			int ax = reader.ReadInt32(), ay = reader.ReadInt32(), aw = reader.ReadInt32(), ah = reader.ReadInt32();
			int gx = reader.ReadInt32(), gy = reader.ReadInt32();
			Area = w > 0 && h > 0 ? new Rectangle(x, y, w, h) : default;
			Arena = aw > 0 && ah > 0 ? new Rectangle(ax, ay, aw, ah) : default;
			Gate = TileSafety.InWorld(gx, gy) ? new Point(gx, gy) : default;
			orderResolved = false;
		}
	}

	/// <summary>Grants full damage immunity to players while the Fundamental Ruins gate-opening cutscene is active.</summary>
	public sealed class FundamentalRuinsCutscenePlayer : ModPlayer
	{
		public override void PostUpdateEquips() {
			if (!FundamentalRuinsSystem.IsCutsceneActive) {
				return;
			}
			Player.immune = true;
			Player.immuneTime = Math.Max(Player.immuneTime, 6);
			Player.immuneNoBlink = true;
		}

		public override bool CanBeHitByNPC(NPC npc, ref int cooldownSlot) => !FundamentalRuinsSystem.IsCutsceneActive;

		public override bool CanBeHitByProjectile(Projectile proj) => !FundamentalRuinsSystem.IsCutsceneActive;
	}

	public sealed class RuinsGlyphPacket : CogpunkPacket
	{
		public void Send(int glyph, int left, int top) {
			ModPacket packet = Begin();
			packet.Write((byte)glyph);
			packet.Write((short)left);
			packet.Write((short)top);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int glyph = reader.ReadByte();
			int left = reader.ReadInt16(), top = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server || glyph >= FundamentalRuinsSystem.GlyphCount || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			Player player = Main.player[sender];
			if (!player.active || player.dead || !TileSafety.TryGetTile(left, top, out Tile tile, TileSafety.EditMargin)
				|| !tile.HasTile || tile.TileType != ModContent.TileType<FundamentalGlyphTile>()
				|| FundamentalGlyphTile.StyleAt(left, top, out int x0, out int y0) != glyph || x0 != left || y0 != top) {
				return;
			}
			Vector2 centre = new(left * 16f + FundamentalGlyphTile.Width * 8f, top * 16f + FundamentalGlyphTile.Height * 8f);
			float reach = FundamentalGlyphTile.Reach + 64f;
			if (Vector2.DistanceSquared(player.Center, centre) > reach * reach) {
				return;
			}
			FundamentalRuinsSystem.LightGlyph(glyph);
		}
	}

	public sealed class RuinsCutscenePacket : CogpunkPacket
	{
		public void Send() {
			if (Main.netMode == NetmodeID.Server) {
				Begin().Send();
			}
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				FundamentalRuinsSystem.StartGateCutscene();
			}
		}
	}

	public sealed class RuinsRubbleBurstPacket : CogpunkPacket
	{
		public void Send(short tileX, short tileY) {
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(tileX);
			packet.Write(tileY);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			short tx = reader.ReadInt16();
			short ty = reader.ReadInt16();
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				FundamentalRuinsSystem.PlayRubbleCollapseFX(tx * 16f + 8f, ty * 16f + 8f);
			}
		}
	}
}
