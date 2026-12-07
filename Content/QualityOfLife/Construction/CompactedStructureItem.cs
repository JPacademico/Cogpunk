using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.QualityOfLife.Construction
{
	/// <summary>
	/// A compacted structure (0.22.0): used at the cursor, it builds its structure there (<see cref="ConstructionPlan"/>,
	/// <see cref="ConstructionSystem"/>) and is used up. It can't be used while anything is in the way or out of reach (the
	/// preview shows which cells are blocked), and vanilla consumes a used item only when <see cref="UseItem"/> answers true
	/// (decompiled 1.4.4 <c>Player.ItemCheck_Inner</c>: <c>UseItem</c> true applies the item time, and the item is consumed
	/// the tick its item time starts), so a refused use costs nothing.
	/// </summary>
	public abstract class CompactedStructureItem : CogpunkItem
	{
		public abstract StructureKind Kind { get; }

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 10;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.maxStack = 9999;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.useTime = 30;
			Item.useAnimation = 30;
			Item.consumable = true;
			Item.rare = ItemRarityID.White;
		}

		/// <summary>The owner's client checks the plan at the cursor; other clients only replay the use.</summary>
		public override bool CanUseItem(Player player) {
			if (player.whoAmI != Main.myPlayer) {
				return true;
			}
			if (ConstructionSystem.LayAtCursor(player, Kind)) {
				return true;
			}
			ConstructionSystem.NoteBlocked(player);
			return false;
		}

		/// <summary>The owner, once a use: the build (or its request). True: used up; false: kept.</summary>
		public override bool? UseItem(Player player) {
			if (player.whoAmI != Main.myPlayer || !player.ItemAnimationJustStarted) {
				return null;
			}
			if (!ConstructionSystem.LayAtCursor(player, Kind)) {
				ConstructionSystem.NoteBlocked(player);
				return false;
			}
			ConstructionSystem.Request(player, Kind);
			return true;
		}
	}
}
