using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// The Grotto-Garden's glowing vine (0.73.0, user: "no need to create extra except for some tipe of glowing vines if needed"): a strand
	/// of 1x1 pieces hanging from a solid block or the piece above, light in its buds. Three strands (frame x, from the column) and three
	/// pieces (frame y: a stalk, a stalk with a bud, the tip and its lantern). Cut like vanilla's vines; what is left with nothing over it
	/// falls. A tip grows back slowly, a tile at a time, up to <see cref="Longest"/>.
	/// </summary>
	public class GlowVineTile : CogpunkTile
	{
		public const int Longest = 9;

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileCut[Type] = true;
			Main.tileNoFail[Type] = true;
			Main.tileLavaDeath[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLighted[Type] = true;
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			DustType = DustID.JungleGrass;
			HitSound = SoundID.Grass;
			AddMapEntry(new Color(78, 212, 106), CreateMapEntryName());
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		private static bool CanHang(int i, int j, int type) =>
			TileSafety.TryGetTile(i, j - 1, out Tile above) && above.HasTile && (above.TileType == type || Main.tileSolid[above.TileType] && !Main.tileSolidTop[above.TileType]);

		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) {
			if (!CanHang(i, j, Type)) {
				WorldGen.KillTile(i, j);
				return false;
			}
			Tile tile = Main.tile[i, j];
			bool tip = !TileSafety.TryGetTile(i, j + 1, out Tile below) || !below.HasTile || below.TileType != Type;
			tile.TileFrameX = (short)(i % 3 * 18);
			tile.TileFrameY = (short)(tip ? 36 : (i + j) % 2 == 0 ? 18 : 0);
			return false;
		}

		/// <summary>A tip grows a piece now and then (server or a single player: vanilla's random tile updates).</summary>
		public override void RandomUpdate(int i, int j) {
			if (!TileSafety.TryGetTile(i, j + 1, out Tile below, TileSafety.EditMargin) || below.HasTile || below.LiquidAmount > 0 || !WorldGen.genRand.NextBool(6)
				|| !TileSafety.TryGetTile(i, j + 4, out Tile floor) || floor.HasTile) {
				return;
			}
			int length = 1;
			while (length < Longest && TileSafety.TryGetTile(i, j - length, out Tile t) && t.HasTile && t.TileType == Type) {
				length++;
			}
			if (length >= Longest) {
				return;
			}
			below.HasTile = true;
			below.TileType = Type;
			WorldGen.SquareTileFrame(i, j + 1);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, i, j + 1);
			}
		}

		private static float Pulse(int i, int j) => 0.86f + 0.14f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.6f + i * 1.9f + j * 0.35f);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			int piece = Main.tile[i, j].TileFrameY / 18;
			float k = (piece == 2 ? 1f : piece == 1 ? 0.6f : 0.15f) * Pulse(i, j);
			r = 0.45f * k;
			g = 0.92f * k;
			b = 0.58f * k;
		}

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (glow?.IsLoaded != true) {
				return;
			}
			Tile tile = Main.tile[i, j];
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange);
			spriteBatch.Draw(glow.Value, new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y) + zero,
				new Rectangle(tile.TileFrameX, tile.TileFrameY, 16, 16), Color.White * Pulse(i, j));
		}
	}
}
