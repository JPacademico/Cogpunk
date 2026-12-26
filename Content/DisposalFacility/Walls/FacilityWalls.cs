using System;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Walls
{
	/// <summary>
	/// The Ancient Disposal Facility's walls. Each sheet holds one picture 5 x 3 tiles large, and a wall shows the piece its place has in it (<see
	/// cref="WallFrame"/>), so slabs, pipes and ribs run on over many tiles. Nobody can live between them. Where the facility stands they are guarded as
	/// its blocks are, nothing teleports onto them while the vines hold (as vanilla keeps the rods out of the Jungle Temple until Plantera is dead), and
	/// the sludge in front of them glows (<see cref="ModifyLight"/>: vanilla asks a tile's wall for light whatever is in front of it).
	/// </summary>
	public abstract class FacilityWall : CogpunkWall
	{
		public const int GlowTicks = 11, GlowFrames = 12;
		private static Asset<Texture2D> veins;

		protected abstract Color MapColor { get; }

		public override void Load() => veins ??= DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/Sludge/SludgeGlow");

		public override void Unload() => veins = null;

		public override void SetStaticDefaults() {
			Main.wallHouse[Type] = false;
			DustType = DustID.Stone;
			AddMapEntry(MapColor);
		}

		public override bool WallFrame(int i, int j, bool randomizeFrame, ref int style, ref int frameNumber) {
			if (style >= 15) {
				style = 15 + i % 5;                             // the picture's column
			}
			frameNumber = j % 3;                                // and its row
			return true;
		}

		public override void KillWall(int i, int j, ref bool fail) => fail |= FacilitySystem.Guards(i, j);

		public override bool CanExplode(int i, int j) => !FacilitySystem.Guards(i, j);

		public override bool CanBeTeleportedTo(int i, int j, Player player, string context) =>
			FacilitySystem.Unlocked || !FacilitySystem.ContainsTile(i, j) || FacilitySystem.Within(player.Center);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].LiquidAmount > 0 && FacilitySystem.ContainsTile(i, j)) {
				float k = Breath(i, j);
				r = Math.Max(r, 0.20f * k);
				g = Math.Max(g, 0.70f * k);
				b = Math.Max(b, 0.13f * k);
			}
		}

		/// <summary>The sludge's light swells and sinks, not everywhere at once.</summary>
		private static float Breath(int i, int j) => 0.86f + 0.14f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.3f + i * 0.37f) * MathF.Cos(j * 0.8f + i * 0.11f);

		/// <summary>The veins of light in the sludge: over the wall, under vanilla's drawing of the liquid (six tenths opaque), one picture 8 x 4 tiles large.</summary>
		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			Tile tile = Main.tile[i, j];
			if (tile.LiquidAmount == 0 || veins?.IsLoaded != true || !FacilitySystem.ContainsTile(i, j)) {
				return;
			}
			int high = Math.Max(2, tile.LiquidAmount * 16 / 255 / 2 * 2), frame = (int)(Main.GameUpdateCount / GlowTicks % GlowFrames);
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange);
			Vector2 at = new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 + 16 - high - (int)Main.screenPosition.Y) + zero;
			spriteBatch.Draw(veins.Value, at, new Rectangle(i % 8 * 16, frame * 64 + j % 4 * 16 + 16 - high, 16, high), Color.White * (0.94f * Breath(i, j)));
		}
	}

	/// <summary>Cast slabs with tie holes, and what ran out of them.</summary>
	public class RepositoryConcreteWallTile : FacilityWall
	{
		protected override Color MapColor => new(45, 58, 53);
	}

	/// <summary>Steel panels behind two runs of pipe.</summary>
	public class ServicePanelWallTile : FacilityWall
	{
		protected override Color MapColor => new(46, 50, 59);
	}

	/// <summary>Ribbed lead with slots of green light: the containment hall's.</summary>
	public class ContainmentWallTile : FacilityWall
	{
		protected override Color MapColor => new(21, 22, 28);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (i % 5 == 1 && j % 3 != 2) {                     // the slot in every fifth column
				(r, g, b) = (0.52f, 0.76f, 0.46f);             // enough to see a fight by
			}
			base.ModifyLight(i, j, ref r, ref g, ref b);
		}

		/// <summary>The great vessel stands on this wall: vanilla puts its walls down first (a batch of their own), so this lies over all of them and behind
		/// everything else.</summary>
		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			base.PostDraw(i, j, spriteBatch);
			if (FacilitySystem.ContainsTile(i, j)) {
				Boss.SalamancerSystem.DrawVessel(i, j, spriteBatch);
			}
		}
	}
}
