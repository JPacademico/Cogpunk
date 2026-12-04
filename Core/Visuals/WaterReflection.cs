using System;
using Cogpunk.Core.Configs;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Graphics.Effects;
using Terraria.Graphics.Shaders;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Water reflections (0.17.0, user: "Add a optimized water reflection feature to our mod, and ensure no visual disruptive
	/// glitches"; studied against KZ Luminous Surge, which copies vanilla's water render target into a screen-sized target each
	/// frame and searches up the screen for the surface in its shader). Ours, cheaper and water-only:
	/// <list type="bullet">
	/// <item><b>The water map</b>, built on the CPU every <see cref="RebuildTicks"/> ticks: one texel a tile over the view
	/// and a <see cref="MarginTiles"/> margin (a fixed size for the view, so the texture is made again only when the screen or
	/// zoom changes), each water tile holding its own fill, its depth below its body's surface tile and that surface tile's
	/// fill (<c>Tile.LiquidType</c> water only: lava, honey and shimmer never reflect; a column is scanned from <see
	/// cref="ReachTiles"/> above the map, so a surface just above it is still found). About 10 000 tile reads at 1080p, no
	/// allocation (the texel array grows only with the screen).</item>
	/// <item><b>The mirror</b>, a vanilla scene filter (<c>Assets/Effects/WaterReflection</c>): a pixel under the surface takes
	/// the scene mirrored about it, a little squashed (<see cref="Squash"/>), rippling, tinted cool, fading over <see
	/// cref="ReachTiles"/> tiles of depth and towards the screen's edges, and never where the mirrored point is water too;
	/// every sample on the 2 px grid. The surface comes from the map, so the shader does no search: two texture reads more
	/// than the scene's.</item>
	/// </list>
	/// No glitches: the view mapping is our own (vanilla's <c>uScreenPosition</c> is shifted, <see cref="SceneFilterView"/>);
	/// the filter is on only while water is in view, the option is on and filters can run (Color or White lighting, not
	/// <c>drawToScreen</c>: decompiled <c>Main.DoDraw</c>); it fades in and out with vanilla's filter fade; a missing shader
	/// leaves the water as it was. Clients only; nothing is synced.
	/// <para>0.17.1 (user: "a rectangle of deeper blue colored pixel that is visible around blocks that are underwater"): the
	/// map knew only whole water tiles, but vanilla also draws water inside slopes and half blocks and behind every block that
	/// touches water (decompiled <c>TileDrawing.DrawTile_LiquidBehindTile</c>), seen through the gaps in the block's edge.
	/// That water went unreflected: a slope's open half stayed the deeper unreflected blue beside reflected water, and the
	/// edges of blocks were speckled. Water under a block also took the block's underside for its surface and mirrored the
	/// block. Now such tiles are <i>mixed</i> texels pointing at the water tile beside them, the shader reflecting only their
	/// pixels that match that water's colour (<see cref="MatchThreshold"/>); and water under a block takes the open surface of
	/// its body (<see cref="ScanColumns"/>, <see cref="LevelCappedWater"/>).</para>
	/// </summary>
	public sealed class WaterReflection : ModSystem
	{
		public const string FilterName = "Cogpunk:WaterReflection";
		public const int MarginTiles = 4, RebuildTicks = 3, ReachTiles = 7, MaxCols = 420, MaxRows = 300;
		public const float Squash = 0.9f;
		/// <summary>How close (per colour channel, 0..1) a mixed tile's pixel must be to the water beside it to count as water:
		/// vanilla's water behind a block is the same water, so it matches within a few steps; the blocks' own colours are far.</summary>
		public const float MatchThreshold = 0.12f;

		// the map's texels: a = FullWater (a water tile), MixedBase + MixedStep x the direction of the water tile beside it (0
		// left, 1 right, 2 up, 3 down: a tile part block, part water), or 0; r = the water's level in the tile (0..255 from its
		// bottom), g = rows below the open surface of its body (255: none known, no reflection), b = that surface tile's level
		private const byte FullWater = 255, MixedBase = 64, MixedStep = 32;
		private const byte KindNone = 0, KindWater = 1, KindWaterInBlock = 2, KindBlock = 3;
		public static readonly Vector3 Tint = new(0.80f, 0.92f, 1.0f);

		private static Asset<Effect> shader;
		private static Filter filter;
		private static WaterReflectionShaderData data;
		private static Texture2D mask;
		private static Color[] texels = Array.Empty<Color>();
		private static int[] surfaceRows = Array.Empty<int>();             // per texel: the open surface row of its water body, or -1
		private static byte[] kinds = Array.Empty<byte>(), fills = Array.Empty<byte>(), surfaceFills = Array.Empty<byte>();
		private static bool[] capped = Array.Empty<bool>();                // water under a block (its surface carried or levelled)
		private static int cols, rows, originX, originY;
		private static uint lastBuild;
		private static bool waterInView;

		internal static int Cols => cols;
		internal static int Rows => rows;
		internal static Vector2 MaskOrigin => new(originX * 16f, originY * 16f);

		/// <summary>The option's strength (0: off).</summary>
		public static float Strength {
			get {
				CogpunkClientConfig config = CogpunkClientConfig.Instance;
				return config == null ? 0.45f : config.WaterReflections ? Math.Clamp(config.WaterReflectionStrength, 0f, 1f) : 0f;
			}
		}

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset("Cogpunk/Assets/Effects/WaterReflection")) {
				return;
			}
			shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/WaterReflection");
			data = new WaterReflectionShaderData(shader, "WaterReflectionPass");
			filter = new Filter(data, EffectPriority.Medium);
			Filters.Scene[FilterName] = filter;
		}

		public override void Unload() {
			if (filter != null && filter.IsActive()) {
				filter.Deactivate();
			}
			Texture2D old = mask;
			if (old != null) {
				Main.QueueMainThreadAction(() => old.Dispose());
			}
			mask = null;
			filter = null;
			data = null;
			shader = null;
			texels = Array.Empty<Color>();
			surfaceRows = Array.Empty<int>();
			kinds = fills = surfaceFills = Array.Empty<byte>();
			capped = Array.Empty<bool>();
			cols = rows = 0;
		}

		public override void ClearWorld() {
			waterInView = false;
			lastBuild = 0;
		}

		/// <summary>Clients, every tick (the main thread: textures are made and filled here): the map rebuilt when due, the filter
		/// switched on while water is in view.</summary>
		public override void PostUpdateEverything() {
			if (Main.dedServ || filter == null) {
				return;
			}
			bool can = !Main.gameMenu && !Main.drawToScreen && Lighting.NotRetro && Strength > 0f && shader?.IsLoaded == true;
			if (can && (Main.GameUpdateCount - lastBuild >= RebuildTicks || lastBuild == 0)) {
				lastBuild = Main.GameUpdateCount;
				Build();
			}
			bool want = can && waterInView;
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, Main.LocalPlayer?.Center ?? Vector2.Zero);
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
			}
		}

		/// <summary>The water map over the view and its margin (a fixed size for the view's size: the texture is only made again
		/// when the screen or the zoom changes). Bounds: whole columns and rows outside the world are left empty, and inside it
		/// <c>Main.tile</c> is read only within <c>0..maxTiles - 1</c>.</summary>
		private static void Build() {
			Vector2 topLeft = SceneFilterView.TopLeft, size = SceneFilterView.Size;
			if (!float.IsFinite(topLeft.X) || !float.IsFinite(topLeft.Y) || !float.IsFinite(size.X) || !float.IsFinite(size.Y)) {
				return;
			}
			int c = Math.Clamp((int)Math.Ceiling(size.X / 16f) + 2 * MarginTiles + 1, 1, MaxCols);
			int r = Math.Clamp((int)Math.Ceiling(size.Y / 16f) + 2 * MarginTiles + 1, 1, MaxRows);
			if (mask == null || c != cols || r != rows) {
				mask?.Dispose();
				mask = new Texture2D(Main.graphics.GraphicsDevice, c, r, false, SurfaceFormat.Color);
				cols = c;
				rows = r;
				data.UseImage(mask, 0, SamplerState.PointClamp);
			}
			int n = c * r;
			if (texels.Length < n) {
				texels = new Color[n];
				surfaceRows = new int[n];
				kinds = new byte[n];
				fills = new byte[n];
				surfaceFills = new byte[n];
				capped = new bool[n];
			}
			originX = (int)Math.Floor(topLeft.X / 16f) - MarginTiles;
			originY = (int)Math.Floor(topLeft.Y / 16f) - MarginTiles;
			int viewX0 = (int)(topLeft.X / 16f), viewX1 = (int)((topLeft.X + size.X) / 16f);
			int viewY0 = (int)(topLeft.Y / 16f), viewY1 = (int)((topLeft.Y + size.Y) / 16f);
			ScanColumns(c, r);
			LevelCappedWater(c, r);
			bool any = WriteTexels(c, r, viewX0, viewX1, viewY0, viewY1);
			mask.SetData(texels, 0, n);
			waterInView = any;
		}

		/// <summary>Pass 1, down each column (from <see cref="ReachTiles"/> above the map, so a surface just above it is found):
		/// what each tile is, and the open surface of the water body each water tile belongs to. Water under open air (anything but
		/// a block above it) is the top of its body; water under a block (a submerged rock, a ledge) takes the surface this column
		/// had above that block, if any (<see cref="LevelCappedWater"/> may find a lower one). Water inside a slope or a half block
		/// is water here (vanilla draws it in the open part); <c>Main.tile</c> is read only inside the world.</summary>
		private static void ScanColumns(int c, int r) {
			for (int cx = 0; cx < c; cx++) {
				int x = originX + cx;
				bool column = x >= 0 && x < Main.maxTilesX;
				int bodySurface = -1, carried = -1;
				byte bodyFill = 0, carriedFill = 0;
				bool bodyCapped = false, prevWater = false, prevBlock = false;
				for (int ry = -ReachTiles; ry < r; ry++) {
					int y = originY + ry;
					byte fill = 0;
					bool water = false, block = false, partial = false;
					if (column && y >= 0 && y < Main.maxTilesY) {
						Tile tile = Main.tile[x, y];
						block = tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType];
						partial = block && (tile.IsHalfBlock || tile.Slope != SlopeType.Solid);
						fill = tile.LiquidAmount;
						water = fill > 0 && tile.LiquidType == LiquidID.Water && (!block || partial);
					}
					if (water && !prevWater) {
						if (ry == -ReachTiles || !prevBlock) {
							bodySurface = carried = y;
							bodyFill = carriedFill = fill;
							bodyCapped = false;
						}
						else {
							bodySurface = carried;
							bodyFill = carriedFill;
							bodyCapped = true;
						}
					}
					else if (!water) {
						bodySurface = -1;
						if (!block) {
							carried = -1;                                 // open air (or another liquid) ends what the column carried
						}
					}
					prevWater = water;
					prevBlock = block;
					if (ry < 0) {
						continue;
					}
					int i = ry * c + cx;
					kinds[i] = water ? (partial ? KindWaterInBlock : KindWater) : block ? KindBlock : KindNone;
					fills[i] = fill;
					surfaceRows[i] = water ? bodySurface : -1;
					surfaceFills[i] = water ? bodyFill : (byte)0;
					capped[i] = water && bodyCapped;
				}
			}
		}

		/// <summary>Pass 2, along each row: water under a block takes the lowest open surface of the water it joins in that row
		/// (a body's water stands level), so the water under a ledge or a submerged rock mirrors like the water beside it. Every
		/// loop moves on at least one texel a turn.</summary>
		private static void LevelCappedWater(int c, int r) {
			for (int ry = 0; ry < r; ry++) {
				int row = ry * c;
				int cx = 0;
				while (cx < c) {
					if (!IsWaterKind(kinds[row + cx])) {
						cx++;
						continue;
					}
					int start = cx, open = -1;
					byte openFill = 0;
					bool anyCapped = false;
					for (; cx < c && IsWaterKind(kinds[row + cx]); cx++) {
						int i = row + cx;
						if (capped[i]) {
							anyCapped = true;
						}
						else if (surfaceRows[i] > open) {
							open = surfaceRows[i];
							openFill = surfaceFills[i];
						}
					}
					if (!anyCapped || open < 0) {
						continue;
					}
					for (int k = start; k < cx; k++) {
						int i = row + k;
						if (capped[i] && open > surfaceRows[i]) {
							surfaceRows[i] = open;
							surfaceFills[i] = openFill;
						}
					}
				}
			}
		}

		private static bool IsWaterKind(byte kind) => kind == KindWater || kind == KindWaterInBlock;

		/// <summary>Pass 3, the texels. A water tile: its level, its depth below its body's surface, that surface's level. A tile
		/// part block, part water (water in a slope or a half block, or a block with water beside, above or below it: vanilla draws
		/// water behind such a block, decompiled <c>TileDrawing.DrawTile_LiquidBehindTile</c>) is mixed: it points at a water tile
		/// next to it (the same row first) and carries that water's surface, and the shader reflects only its pixels that look like
		/// that water. Returns whether water is in view.</summary>
		private static bool WriteTexels(int c, int r, int viewX0, int viewX1, int viewY0, int viewY1) {
			bool any = false;
			for (int ry = 0; ry < r; ry++) {
				int y = originY + ry;
				for (int cx = 0; cx < c; cx++) {
					int i = ry * c + cx;
					byte kind = kinds[i];
					Color t = default;
					if (kind == KindWater) {
						t = new Color(fills[i], DepthOf(y, surfaceRows[i]), surfaceFills[i], FullWater);
						int x = originX + cx;
						if (!any && x >= viewX0 && x <= viewX1 && y >= viewY0 && y <= viewY1) {
							any = true;
						}
					}
					else if (kind == KindWaterInBlock || kind == KindBlock) {
						int dir = -1, n = -1;
						if (cx > 0 && kinds[i - 1] == KindWater) {
							dir = 0;
							n = i - 1;
						}
						else if (cx < c - 1 && kinds[i + 1] == KindWater) {
							dir = 1;
							n = i + 1;
						}
						else if (ry > 0 && kinds[i - c] == KindWater) {
							dir = 2;
							n = i - c;
						}
						else if (ry < r - 1 && kinds[i + c] == KindWater) {
							dir = 3;
							n = i + c;
						}
						if (dir >= 0) {
							bool own = kind == KindWaterInBlock && surfaceRows[i] >= 0;
							int surface = own ? surfaceRows[i] : surfaceRows[n];
							byte surfaceFill = own ? surfaceFills[i] : surfaceFills[n];
							byte level = kind == KindWaterInBlock ? fills[i] : dir < 2 ? fills[n] : (byte)255;
							byte depth = DepthOf(y, surface);
							if (surface > y) {
								depth = 0;                                // a block over the water: the surface is its bottom edge
								surfaceFill = 0;
							}
							t = new Color(level, depth, surfaceFill, (byte)(MixedBase + dir * MixedStep));
						}
					}
					texels[i] = t;
				}
			}
			return any;
		}

		/// <summary>Rows below the surface for a texel's g: 255 (no reflection) when the body has no open surface known.</summary>
		private static byte DepthOf(int y, int surface) => surface < 0 ? (byte)255 : (byte)Math.Clamp(y - surface, 0, 255);
	}

	/// <summary>The water filter's shader data: vanilla's uniforms (and the map bound as <c>uImage1</c>, point-sampled) plus the
	/// view (<see cref="SceneFilterView"/>), the map's place and size and the look's numbers, set before vanilla applies the
	/// pass.</summary>
	public sealed class WaterReflectionShaderData : ScreenShaderData
	{
		public WaterReflectionShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				SceneFilterView.Set(fx);
				fx.Parameters["uMaskOrigin"]?.SetValue(WaterReflection.MaskOrigin);
				fx.Parameters["uMaskSize"]?.SetValue(new Vector2(Math.Max(1, WaterReflection.Cols), Math.Max(1, WaterReflection.Rows)));
				fx.Parameters["uStrength"]?.SetValue(WaterReflection.Strength);
				fx.Parameters["uReach"]?.SetValue(WaterReflection.ReachTiles * 16f);
				fx.Parameters["uSquash"]?.SetValue(WaterReflection.Squash);
				fx.Parameters["uTint"]?.SetValue(WaterReflection.Tint);
				fx.Parameters["uMatch"]?.SetValue(WaterReflection.MatchThreshold);
			}
			base.Apply();
		}
	}
}
