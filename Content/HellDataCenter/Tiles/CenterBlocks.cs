using System;
using Cogpunk.Content.HellDataCenter.Core;
using Cogpunk.Content.HellDataCenter.Vault;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter.Tiles
{
	/// <summary>The Hellish Data Center's blocks: guarded where it stands from everything but the Drill Containment Unit (<see cref="CenterSystem.Guards"/>, <see cref="GuardedTile"/>). They have no items yet: those come with the hoard of whoever will guard it.</summary>
	public abstract class CenterBlock : StructureBlock
	{
		protected override int[] Joins => new[] { ModContent.TileType<InfernalPlatingTile>(), ModContent.TileType<CultBrassTile>(), ModContent.TileType<HellGrateTile>(), ModContent.TileType<FelConduitTile>(), TileID.Ash };

		protected override bool Guarded(int i, int j) => CenterSystem.Guards(i, j);

		/// <summary>Round the sealed vault the drill gets nowhere, either.</summary>
		protected override bool Fixed(int i, int j) => CoilVault.Keeps(i, j);

		protected override void Dug(int i, int j) => CenterSystem.NoteDug();

		protected static Vector2 At(int i, int j) => new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y) + (Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange));
	}

	/// <summary>Infernal Plating: the Underworld's iron, hammered and riveted.</summary>
	public class InfernalPlatingTile : CenterBlock
	{
		protected override Color MapColor => new(104, 66, 76);
	}

	/// <summary>Cult Brass, with their cogs cut into it: over doors, on edges, round what they thought holy.</summary>
	public class CultBrassTile : CenterBlock
	{
		protected override Color MapColor => new(184, 138, 51);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			DustType = DustID.Copper;
		}
	}

	/// <summary>Hell Grate: a floor of bars with the fire under it.</summary>
	public class HellGrateTile : CenterBlock
	{
		private static Asset<Texture2D> fire;

		protected override Color MapColor => new(236, 113, 40);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			Main.tileLighted[Type] = true;
			DustType = DustID.Torch;
			fire = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		/// <summary>It breathes, not everywhere at once.</summary>
		private static float Breath(int i, int j) => 0.80f + 0.20f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.7f + i * 0.45f) * MathF.Cos(Main.GlobalTimeWrappedHourly * 0.9f + j * 0.6f + i * 0.13f);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			float k = Breath(i, j);
			(r, g, b) = (0.78f * k, 0.32f * k, 0.09f * k);
		}

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (fire?.IsLoaded == true) {
				Tile tile = Main.tile[i, j];
				spriteBatch.Draw(fire.Value, At(i, j), new Rectangle(tile.TileFrameX, tile.TileFrameY, 16, 16), Color.White * Breath(i, j));
			}
		}
	}

	/// <summary>
	/// Fel Conduit: plating with a channel in it that goes on into every neighbour of its kind (<c>FelConduitTile_Line</c>, 16 pieces: 1 up, 2 left, 4 right, 8 down), and the light the stone drives through it (<see
	/// cref="CorePulse"/>). It runs in the floors from the core to the gate.
	/// </summary>
	public class FelConduitTile : CenterBlock
	{
		private static Asset<Texture2D> channel, light;

		protected override Color MapColor => new(118, 228, 0);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			Main.tileLighted[Type] = true;
			channel = DepthLayers.RequestOptional(Texture + "_Line");
			light = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		private bool Goes(int i, int j) => TileSafety.TryGetTile(i, j, out Tile t) && t.HasTile && t.TileType == Type;

		private static float Strength(int i, int j) => 0.42f + 0.58f * CorePulse.At(i, j);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			float k = Strength(i, j);
			(r, g, b) = (0.20f * k, 0.62f * k, 0.09f * k);
		}

		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (channel?.IsLoaded != true || light?.IsLoaded != true) {
				return;
			}
			int piece = (Goes(i, j - 1) ? 1 : 0) | (Goes(i - 1, j) ? 2 : 0) | (Goes(i + 1, j) ? 4 : 0) | (Goes(i, j + 1) ? 8 : 0);
			Rectangle source = new(piece * 18, 0, 16, 16);
			Vector2 at = At(i, j);
			spriteBatch.Draw(channel.Value, at, source, Lighting.GetColor(i, j));
			spriteBatch.Draw(light.Value, at, source, Color.White * Strength(i, j));
		}
	}

	/// <summary>The data center's catwalks: black iron, brass bolts.</summary>
	public class HellCatwalkTile : StructureCatwalk
	{
		protected override Color MapColor => new(148, 106, 106);

		protected override bool Guarded(int i, int j) => CenterSystem.Guards(i, j);

		protected override void Dug(int i, int j) => CenterSystem.NoteDug();
	}
}
