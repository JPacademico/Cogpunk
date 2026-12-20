using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.Secrets.Nagas
{
	public sealed class NagaScale : CogpunkItem
	{
		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 25;

		public override void SetDefaults() {
			Item.width = 20;
			Item.height = 22;
			Item.maxStack = Item.CommonMaxStack;
			Item.material = true;
			Item.rare = ItemRarityID.Green;
		}
	}
}
