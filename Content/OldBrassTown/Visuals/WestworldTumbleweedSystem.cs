using System;
using Cogpunk.Content.Foliage;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Visuals
{
	/// <summary>
	/// Client-side ambient passing tumbleweed system in Westworld (<see cref="OldBrassTownBiome"/>, 0.6.0 visual quality update).
	/// Tumbleweeds roll and hop across the dusty frontier street and sandstone ledges using 8 pre-baked spin frames with
	/// fixed top-left lighting (zero mixels), kicking up sand specks and rustling <see cref="CogpunkFoliageTile"/> scrub as
	/// they pass through (D1: fixed struct pool, zero allocations; D0: every tile read through <see cref="TileSafety"/>).
	/// </summary>
	public sealed class WestworldTumbleweedSystem : ModSystem
	{
		private const int MaxTumbleweeds = 4;
		private const int MaxActiveTumbleweeds = 1;
		private const int SpinFrames = 8;
		private const int CellSize = 28;
		private const float Radius = 11f;

		private struct Tumbleweed
		{
			public bool Active;
			public Vector2 Pos;
			public Vector2 Vel;
			public sbyte Dir;
			public float RollDist;
			public ushort Age;
			public ushort MaxLife;
		}

		private static Asset<Texture2D> tumbleTex;
		private static Tumbleweed[] weeds;
		private static int foliageType = -1;
		private static int plankWallType = -1;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			tumbleTex = ModContent.Request<Texture2D>("Cogpunk/Content/OldBrassTown/Visuals/WestworldTumbleweed");
			weeds = new Tumbleweed[MaxTumbleweeds];
			On_Main.DrawInfernoRings += DrawTumbleweeds;
		}

		public override void PostSetupContent() {
			if (!Main.dedServ) {
				foliageType = ModContent.TileType<CogpunkFoliageTile>();
				plankWallType = ModContent.WallType<Walls.WeatheredPlankWallTile>();
			}
		}

		public override void Unload() {
			if (!Main.dedServ) {
				On_Main.DrawInfernoRings -= DrawTumbleweeds;
			}
			tumbleTex = null;
			weeds = null;
			foliageType = plankWallType = -1;
		}

		public override void ClearWorld() {
			if (weeds != null) {
				Array.Clear(weeds, 0, weeds.Length);
			}
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gamePaused || Main.gameMenu || weeds == null) {
				return;
			}

			Player me = Main.LocalPlayer;
			if (me != null && me.active && me.InModBiome<OldBrassTownBiome>() && Main.GameUpdateCount % 360 == 0
				&& Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				TrySpawnTumbleweed();
			}

			for (int i = 0; i < MaxTumbleweeds; i++) {
				if (!weeds[i].Active) {
					continue;
				}
				ref Tumbleweed tw = ref weeds[i];
				tw.Age++;
				if (tw.Age >= tw.MaxLife || (OldBrassTownSystem.Exists && !OldBrassTownSystem.Contains(tw.Pos))) {
					tw.Active = false;
					continue;
				}

				tw.Vel.Y = Math.Min(6.5f, tw.Vel.Y + 0.16f);
				float targetVx = tw.Dir * 2.35f;
				tw.Vel.X = MathHelper.Lerp(tw.Vel.X, targetVx, 0.06f);

				// Horizontal step & 1-tile hop-up check
				Vector2 nextX = new(tw.Pos.X + tw.Vel.X, tw.Pos.Y);
				if (HitsSolidWall(nextX)) {
					Vector2 stepUp = new(nextX.X, tw.Pos.Y - 16f);
					if (!HitsSolidWall(stepUp)) {
						tw.Pos = stepUp;
						tw.Vel.Y = -2.1f;
					}
					else {
						// Bounce or fade near end of street
						tw.Age = (ushort)Math.Max((int)tw.Age, tw.MaxLife - 28);
						tw.Vel.X = -tw.Vel.X * 0.45f;
						tw.Dir = (sbyte)(-tw.Dir);
					}
				}
				else {
					tw.Pos.X = nextX.X;
				}

				// Vertical ground bounce
				float nextY = tw.Pos.Y + tw.Vel.Y;
				int gx = (int)(tw.Pos.X / 16f);
				int gy = (int)((nextY + Radius) / 16f);
				if (tw.Vel.Y > 0f && IsGroundTile(gx, gy)) {
					tw.Pos.Y = gy * 16f - Radius;
					tw.Vel.Y = -Main.rand.NextFloat(1.85f, 3.25f);
					if (Main.rand.NextBool(2) && SafeSpawn.TryNewDust(new Vector2(tw.Pos.X - 6f, tw.Pos.Y + Radius - 4f), 12, 4, DustID.Sand, out Dust d)) {
						d.velocity = new Vector2(-tw.Dir * 0.7f, -0.6f);
						d.scale = 0.75f;
						d.noGravity = true;
					}
				}
				else {
					tw.Pos.Y = nextY;
				}

				tw.RollDist += tw.Vel.X;

				// Rustle Westworld small foliage as the tumbleweed rolls past!
				if (foliageType >= 0) {
					int fx = (int)(tw.Pos.X / 16f);
					int fy = (int)((tw.Pos.Y + 4f) / 16f);
					if (TileSafety.TryGetTile(fx, fy, out Tile ft, 2) && ft.HasTile && ft.TileType == foliageType) {
						FoliageSwaySystem.Rustle(fx, fy, tw.Dir * 0.75f);
					}
				}
			}
		}

		private static bool HitsSolidWall(Vector2 center) {
			int tx = (int)((center.X + Math.Sign(center.X) * 0f) / 16f);
			int txEdgeL = (int)((center.X - Radius + 3f) / 16f);
			int txEdgeR = (int)((center.X + Radius - 3f) / 16f);
			int tyMid = (int)(center.Y / 16f);
			return IsSolidBlock(tx, tyMid) || IsSolidBlock(txEdgeL, tyMid) || IsSolidBlock(txEdgeR, tyMid);
		}

		private static bool IsSolidBlock(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile t, 2) && t.HasTile && !t.IsActuated
				&& Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType];
		}

		private static bool IsGroundTile(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile t, 2) && t.HasTile && !t.IsActuated
				&& (Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType]);
		}

		private static void TrySpawnTumbleweed() {
			int activeCount = 0;
			int freeSlot = -1;
			for (int i = 0; i < MaxTumbleweeds; i++) {
				if (weeds[i].Active) {
					activeCount++;
				}
				else if (freeSlot < 0) {
					freeSlot = i;
				}
			}
			if (freeSlot < 0 || activeCount >= MaxActiveTumbleweeds) {
				return;
			}

			sbyte dir = Main.rand.NextBool() ? (sbyte)1 : (sbyte)-1;
			// Prefer spawning just outside one edge of the screen or along open street columns
			int startTileX = dir > 0
				? (int)(Main.screenPosition.X / 16f) - Main.rand.Next(2, 8)
				: (int)((Main.screenPosition.X + Main.screenWidth) / 16f) + Main.rand.Next(2, 8);
			int midTileY = (int)((Main.screenPosition.Y + Main.screenHeight * 0.55f) / 16f);

			for (int attempt = 0; attempt < 8; attempt++) {
				int tx = attempt == 0 ? startTileX : (int)((Main.screenPosition.X + Main.rand.NextFloat(0.05f, 0.95f) * Main.screenWidth) / 16f);
				for (int dy = -12; dy <= 14; dy++) {
					int ty = midTileY + dy;
					if (!OldBrassTownSystem.ContainsTile(new Point(tx, ty))) {
						continue;
					}
					if (!TileSafety.TryGetTile(tx, ty, out Tile air, 4) || air.HasTile || air.LiquidAmount > 0 || air.WallType == plankWallType) {
						continue;
					}
					if (!IsGroundTile(tx, ty + 1) || IsSolidBlock(tx, ty - 1)) {
						continue;
					}
					weeds[freeSlot] = new Tumbleweed {
						Active = true,
						Pos = new Vector2(tx * 16f + 8f, (ty + 1) * 16f - Radius),
						Vel = new Vector2(dir * 2.2f, -1.8f),
						Dir = dir,
						RollDist = Main.rand.NextFloat(0f, 64f),
						Age = 0,
						MaxLife = (ushort)Main.rand.Next(300, 480),
					};
					return;
				}
			}
		}

		private static void DrawTumbleweeds(On_Main.orig_DrawInfernoRings orig, Main self) {
			orig(self);

			if (Main.gameMenu || weeds == null || tumbleTex == null || !tumbleTex.IsLoaded) {
				return;
			}
			Texture2D tex = tumbleTex.Value;
			Vector2 origin = new(CellSize * 0.5f, CellSize * 0.5f);

			for (int i = 0; i < MaxTumbleweeds; i++) {
				ref readonly Tumbleweed tw = ref weeds[i];
				if (!tw.Active) {
					continue;
				}
				Vector2 screenPos = tw.Pos - Main.screenPosition;
				if (screenPos.X < -48f || screenPos.X > Main.screenWidth + 48f || screenPos.Y < -48f || screenPos.Y > Main.screenHeight + 48f) {
					continue;
				}

				int frame = ((int)MathF.Floor(tw.RollDist / 9f) % SpinFrames + SpinFrames) % SpinFrames;
				float fadeIn = Math.Min(1f, tw.Age / 18f);
				float fadeOut = Math.Min(1f, (tw.MaxLife - tw.Age) / 28f);
				int tx = Math.Clamp((int)(tw.Pos.X / 16f), 1, Main.maxTilesX - 2);
				int ty = Math.Clamp((int)(tw.Pos.Y / 16f), 1, Main.maxTilesY - 2);
				Color light = Lighting.GetColor(tx, ty) * (fadeIn * fadeOut);

				Rectangle src = new(0, frame * CellSize, CellSize, CellSize);
				Vector2 snapped = new(MathF.Round(screenPos.X), MathF.Round(screenPos.Y));
				Main.spriteBatch.Draw(tex, snapped, src, light, 0f, origin, 1f, SpriteEffects.None, 0f);
			}
		}
	}
}
