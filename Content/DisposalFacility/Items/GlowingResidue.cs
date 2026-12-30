using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.DisposalFacility.Items
{
	/// <summary>
	/// Glowing Residue (0.96.0, user, 2026-12-30: "make so enemies of the facility area drop glowing residue a new material item (no use yet)"): what the sludge dries to. The Irradiated Zombies and the Rouba-brisas drop
	/// it every other time, the Blob always; nothing is made of it yet. It shines by itself (<see cref="IHeldGlow"/>).
	/// </summary>
	public class GlowingResidue : CogpunkItem, IHeldGlow
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 25;
			ItemID.Sets.SortingPriorityMaterials[Type] = ItemID.Sets.SortingPriorityMaterials[ItemID.Ectoplasm];
		}

		public override void SetDefaults() {
			Item.width = 22;
			Item.height = 20;
			Item.maxStack = Item.CommonMaxStack;
			Item.value = Item.sellPrice(silver: 5);
			Item.rare = ItemRarityID.Lime;
			Item.material = true;
		}

		public override void PostUpdate() {
			if (!Main.dedServ) {
				Lighting.AddLight(Item.Center, new Vector3(0.22f, 0.62f, 0.14f) * (0.85f + 0.15f * System.MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)));
			}
		}
	}
}
