using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.QualityOfLife.Construction
{
	/// <summary>
	/// Compacted House (0.22.0, user: "compacted house, when used it creates a small town npc house (basic, wood walls,
	/// door, torches, and furniture)"): a 10 x 6 wooden room with wood walls, a door towards you, a table, a chair and two
	/// torches, valid housing for one townsperson (<see cref="ConstructionPlan.HouseRows"/>). It costs what building it by
	/// hand costs ("the same material the would be spent if done by hand"; decompiled 1.4.4 recipes): 25 Wood for the frame,
	/// 8 for its 32 wood walls (4 a Wood), 6 for the door, 8 for the table and 4 for the chair: 51 Wood, plus the 2 Torches,
	/// at a Work Bench (the walls and furniture need one).
	/// </summary>
	public class CompactedHouse : CompactedStructureItem
	{
		public const int Wood = 51, Torches = 2;

		public override StructureKind Kind => StructureKind.House;

		public override void SetDefaults() {
			base.SetDefaults();
			Item.value = Item.buyPrice(silver: 1);         // the torches' and furniture's small worth (vanilla's Wood is worth nothing)
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.Wood, Wood)
				.AddIngredient(ItemID.Torch, Torches)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
