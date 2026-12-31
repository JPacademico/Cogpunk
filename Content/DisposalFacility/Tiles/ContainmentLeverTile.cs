using Cogpunk.Content.DisposalFacility.Boss;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent.ObjectInteractions;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Tiles
{
	/// <summary>The containment hall's lever: it lets out what the vessel behind it holds (<see cref="SalamancerSummon"/>). Thrown while that is out.</summary>
	public class ContainmentLeverTile : FacilityThing
	{
		public override int Columns => 4;
		public override int RowsTall => 3;
		protected override Color MapColor => new(236, 113, 40);

		/// <summary>Without it nobody would ever see her again.</summary>
		protected override bool Fixed(int i, int j) => true;

		private static bool Thrown => NPC.AnyNPCs(ModContent.NPCType<Salamancer>());

		public override bool HasSmartInteract(int i, int j, SmartInteractScanSettings settings) => true;

		public override bool RightClick(int i, int j) {
			SalamancerSummon.Request(Main.LocalPlayer);
			return true;
		}

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = ItemID.Lever;
		}

		public override void SetDrawPositions(int i, int j, ref int width, ref int offsetY, ref int height, ref short tileFrameX, ref short tileFrameY) {
			if (Thrown) {
				tileFrameX += 72;
			}
		}

		protected override int GlowShift(int i, int j) => Thrown ? 72 : 0;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY == 36) {
				(r, g, b) = Thrown ? (0.50f, 0.20f, 0.06f) : (0.16f, 0.40f, 0.06f);
			}
		}
	}
}
