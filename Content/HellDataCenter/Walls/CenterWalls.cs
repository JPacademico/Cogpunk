using System;
using Cogpunk.Content.HellDataCenter.Core;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter.Walls
{
	/// <summary>
	/// The Hellish Data Center's walls. Each sheet holds one picture <see cref="Wide"/> x 3 tiles large, and a wall shows the piece its place on the map has in it (<see cref="WallFrame"/>), so pipes, cabinets and ribs
	/// run on over many tiles; what shines in it lies on a picture of its own (<c>_Glow</c>). Nobody can live between them. Where the data center stands they are guarded as its blocks are (<see cref="GuardedWall"/>), and nothing teleports onto
	/// them while the seal holds. The great pictures (the core's ring, the sigil) are drawn over them (<see cref="CenterBackdrops"/>).
	/// </summary>
	public abstract class CenterWall : GuardedWall
	{
		private Asset<Texture2D> glow;
		private static Asset<Texture2D> sconce, sconceGlow;

		protected abstract Color MapColor { get; }

		/// <summary>The lamp on it at a place of the map: 0 none, 1 an ember behind bars, 2 fel fire in a cup.</summary>
		protected virtual int Lamp(int x, int y) => 0;

		/// <summary>The picture's columns.</summary>
		protected virtual int Wide => 5;

		public override void SetStaticDefaults() {
			Main.wallHouse[Type] = false;
			DustType = DustID.Stone;
			AddMapEntry(MapColor);
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			sconce ??= DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Walls/WallSconce");
			sconceGlow ??= DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Walls/WallSconce_Glow");
		}

		public override void Unload() => sconce = sconceGlow = null;

		private int LampAt(int i, int j) => CenterSystem.InBuilding(i, j) ? Lamp(i - CenterSystem.Area.X, j - CenterSystem.Area.Y) : 0;

		private static float Burns(int i, int j) => 0.90f + 0.10f * MathF.Sin(Main.GlobalTimeWrappedHourly * 6.3f + i * 1.3f + j) * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.9f + j * 0.7f);

		/// <summary>The piece of the picture a wall's place has: by the map, so what is drawn on it stands where the map wants it.</summary>
		protected void Piece(int i, int j, out int column, out int row) {
			Rectangle area = CenterSystem.Area;
			column = ((i - area.X) % Wide + Wide) % Wide;
			row = ((j - area.Y) % 3 + 3) % 3;
		}

		public override bool WallFrame(int i, int j, bool randomizeFrame, ref int style, ref int frameNumber) {
			Piece(i, j, out int column, out int row);
			if (style >= 15) {
				style = 15 + column;
			}
			frameNumber = row;
			return true;
		}

		protected override bool Guarded(int i, int j) => CenterSystem.Guards(i, j);

		protected override void Dug(int i, int j) => CenterSystem.NoteDug();

		/// <summary>Round the vault the drill takes none of them either, for as long as it is shut.</summary>
		protected override bool Fixed(int i, int j) => Vault.CoilVault.Keeps(i, j);

		public override bool CanBeTeleportedTo(int i, int j, Player player, string context) =>
			!Vault.CoilVault.Within(i, j) && (CenterSystem.Unlocked || !CenterSystem.InBuilding(i, j) || CenterSystem.Within(player.Center));

		/// <summary>How bright what shines in it is at a tile now (0: not drawn).</summary>
		protected virtual float Shine(int i, int j) => 1f;

		protected static Vector2 At(int i, int j) => new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y) + (Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange));

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (glow?.IsLoaded == true) {
				float k = Shine(i, j);
				if (k > 0f) {
					Piece(i, j, out int column, out int row);
					spriteBatch.Draw(glow.Value, At(i, j), new Rectangle(column * 16, row * 16, 16, 16), Color.White * k);
				}
			}
			CenterBackdrops.Draw(i, j, spriteBatch);
			int lamp = LampAt(i, j);
			if (lamp > 0 && sconce?.IsLoaded == true && sconceGlow?.IsLoaded == true) {
				Rectangle source = new((lamp - 1) * 18, 0, 16, 16);
				spriteBatch.Draw(sconce.Value, At(i, j), source, Lighting.GetColor(i, j));
				spriteBatch.Draw(sconceGlow.Value, At(i, j), source, Color.White * Burns(i, j));
			}
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			CenterBackdrops.Light(i, j, ref r, ref g, ref b);
			int lamp = LampAt(i, j);
			if (lamp > 0) {
				float k = Burns(i, j);
				(r, g, b) = lamp == 1 ? (Math.Max(r, 1.00f * k), Math.Max(g, 0.64f * k), Math.Max(b, 0.36f * k)) : (Math.Max(r, 0.58f * k), Math.Max(g, 0.98f * k), Math.Max(b, 0.42f * k));
			}
		}
	}

	/// <summary>Riveted plates, a pipe, a run of cable: where people worked.</summary>
	public class InfernalPanelWallTile : CenterWall
	{
		protected override Color MapColor => new(48, 26, 36);

		protected override int Lamp(int x, int y) => x % 12 == 4 && y % 8 == 2 ? 1 : 0;
	}

	/// <summary>Cabinets from the floor to the ceiling: the stacks' walls. Their lamps blink, each tile's in its own time, and all together when the beat comes by.</summary>
	public class ServerRackWallTile : CenterWall
	{
		protected override Color MapColor => new(46, 50, 59);

		protected override float Shine(int i, int j) {
			int own = i * 7919 + j * 104729;
			float t = Main.GlobalTimeWrappedHourly * (0.9f + (own & 7) * 0.13f) + (own & 63) * 0.31f;
			float step = MathF.Floor(t * 2f) * 12.9898f + (own & 1023);
			float n = MathF.Sin(step) * 43758.547f;
			n -= MathF.Floor(n);
			return Math.Min(1f, 0.30f + 0.55f * n + 0.5f * CorePulse.At(i, j));
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if ((i + j * 2) % 4 == 0) {
				float k = 0.7f + 0.3f * CorePulse.At(i, j);
				(r, g, b) = (0.26f * k, 0.44f * k, 0.24f * k);
			}
			base.ModifyLight(i, j, ref r, ref g, ref b);
		}
	}

	/// <summary>The cult's masonry, dark ashlar between ribs: the front, the intake hall, the choir, the core.</summary>
	public class CultMasonryWallTile : CenterWall
	{
		protected override Color MapColor => new(66, 38, 50);

		/// <summary>On its ribs; ember in the halls, fel round the stone with an ember between.</summary>
		protected override int Lamp(int x, int y) => x % 10 != 0 || y % 9 != 3 || CenterBackdrops.InRing(x, y) ? 0 : x >= L.CoreLeft && (x / 10 + y / 9) % 3 != 0 ? 2 : 1;
	}

	/// <summary>Braced girders and two toothed rails: the lift shaft's.</summary>
	public class LiftShaftWallTile : CenterWall
	{
		protected override Color MapColor => new(30, 24, 34);

		protected override int Lamp(int x, int y) => (x == 115 && y % 14 == 4 || x == 120 && y % 14 == 11) ? 1 : 0;
	}

	/// <summary>Scorched brick, embers in its joints: the works and the reservoir.</summary>
	public class ScorchedBrickWallTile : CenterWall
	{
		protected override Color MapColor => new(62, 24, 26);

		protected override float Shine(int i, int j) => 0.55f + 0.45f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.1f + i * 0.61f + j * 0.37f);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if ((i * 3 + j) % 5 == 0) {
				(r, g, b) = (0.46f, 0.24f, 0.13f);
			}
			base.ModifyLight(i, j, ref r, ref g, ref b);
		}
	}

	/// <summary>A wall with an opening's edge: the stone round it is drawn over whatever the walls next to it leave on it (<c>WindowFrame</c>, nine pieces).</summary>
	public abstract class CenterOpening : CenterWall
	{
		private static Asset<Texture2D> frame;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			frame ??= DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Walls/WindowFrame");
		}

		public override void Unload() {
			base.Unload();
			frame = null;
		}

		private bool Same(int i, int j) => TileSafety.TryGetTile(i, j, out Tile t) && t.WallType == Type;

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			base.PostDraw(i, j, spriteBatch);
			if (frame?.IsLoaded != true) {
				return;
			}
			int x = !Same(i - 1, j) ? 0 : !Same(i + 1, j) ? 2 : 1, y = !Same(i, j - 1) ? 0 : !Same(i, j + 1) ? 2 : 1;
			if (x != 1 || y != 1) {
				spriteBatch.Draw(frame.Value, At(i, j), new Rectangle(x * 18, y * 18, 16, 16), Lighting.GetColor(i, j));
			}
		}
	}

	/// <summary>An iron lattice and nothing between it: the Underworld is seen through it, and its glow comes in.</summary>
	public class HellWindowWallTile : CenterOpening
	{
		protected override Color MapColor => new(126, 48, 26);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			Main.wallLight[Type] = true;                          // vanilla lets the Underworld's own light in then, as it does where there is no wall
		}
	}

	/// <summary>Stained glass, a light behind it: the front's windows.</summary>
	public class StainedGlassWallTile : CenterOpening
	{
		protected override Color MapColor => new(118, 228, 0);
		protected override int Wide => 4;

		private static float Strength(int i, int j) => 0.72f + 0.28f * CorePulse.At(i, j);

		protected override float Shine(int i, int j) => Strength(i, j);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			float k = Strength(i, j);
			(r, g, b) = (0.42f * k, 0.62f * k, 0.16f * k);
			base.ModifyLight(i, j, ref r, ref g, ref b);
		}
	}
}
