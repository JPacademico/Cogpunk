using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// The Ancient Amber's name and icon in the Ore GPS's menu (0.63.0: the GPS tracks the amber once it stands): never found,
	/// crafted, dropped or sold; it only lends the menu an item to draw and name (the menu draws its entries as items).
	/// </summary>
	public class AncientAmberMarker : CogpunkItem
	{
		public override string Texture => "Cogpunk/Content/Secrets/WellPreserved/AncientAmberIcon";

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.maxStack = 1;
			Item.value = 0;
		}
	}
}
