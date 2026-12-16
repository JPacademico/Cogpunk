using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.CogCultists.Items
{
	/// <summary>
	/// Enchanting Residue (0.50.0, user: "they should have a chance to drop 1-2 enchanting residue (hardmode crafting
	/// material)"): what is left of the Cog Cultists' enchantment, a heap of gilt dust shot with ember. Every Cog Cultist
	/// drops 1-2 one time in 3 (<see cref="NPCs.CogCultistVariant.ResidueOdds"/>); with ten Rusted Cogs it makes an <see
	/// cref="EnchantedCog"/>.
	/// </summary>
	public class EnchantingResidue : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 25;
			ItemID.Sets.ItemIconPulse[Type] = true;                      // it glimmers in the inventory, as the souls do
		}

		public override void SetDefaults() {
			Item.width = 22;
			Item.height = 24;
			Item.maxStack = Item.CommonMaxStack;
			Item.value = Item.sellPrice(silver: 3);
			Item.rare = ItemRarityID.LightRed;
		}

		public override void PostUpdate() {
			if (!Main.dedServ) {
				Lighting.AddLight(Item.Center, 0.28f, 0.18f, 0.05f);
			}
		}
	}
}
