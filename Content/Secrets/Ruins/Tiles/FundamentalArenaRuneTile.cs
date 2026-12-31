using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.Tiles
{
	/// <summary>
	/// The arena's rune bricks: the Rune Brick's look and glow, lining the arena's vault and its dais.
	/// <para>Unbreakable, but for the Drill Containment Unit (<see cref="GuardedTile"/>); world generation can't clear it either; it drops nothing. Merges with the ruins' other blocks (<see
	/// cref="RuinBlocks.Merge"/>).</para>
	/// </summary>
	public class FundamentalArenaRuneTile : GuardedTile
	{
		private const string Sheet = "Cogpunk/Content/Secrets/Ruins/Tiles/FundamentalRuneTile";
		private static Asset<Texture2D> glow;

		/// <summary>The rune brick's own sheets: it looks the same, it only can't be broken.</summary>
		public override string Texture => Sheet;

		public override void Load() {
			glow = DepthLayers.RequestOptional(Sheet + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetStaticDefaults() {
			TileID.Sets.GeneralPlacementTiles[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			Main.tileLighted[Type] = true;
			RuinBlocks.Merge(Type);
			DustType = DustID.Cobalt;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(46, 58, 100), CreateMapEntryName());
		}

		protected override bool Guarded(int i, int j) => true;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			float k = FundamentalRuneTile.Breath(i, j);
			r = 0.10f * k;
			g = 0.22f * k;
			b = 0.48f * k;
		}

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			RuinBlocks.DrawGlow(glow, i, j, spriteBatch, Color.White * FundamentalRuneTile.Breath(i, j));
		}
	}
}
