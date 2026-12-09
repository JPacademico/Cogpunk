using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.Secrets.RatThief
{
	/// <summary>
	/// The Rat Note (0.29.0, user: "the player has to find a rat note inside a dungeon chest and use it (like a consumable) ... Upon
	/// consuming the note the quest unlocks (globaly) and the tootip should say "A rat stole your loot! Maybe you can lure and get
	/// him""). One per world, alone in a Locked Gold Chest of the Dungeon (<see cref="RatQuestSystem.PlaceNote"/>). Read (used), it
	/// is consumed and the secret quest Loot Stolen is the world's (<see cref="RatQuestSystem.RequestUnlock"/>); once the quest is
	/// known it can't be used up for nothing.
	/// </summary>
	public class RatNote : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                       // a one-per-world quest item: never duplicated in Journey mode
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 26;
			Item.maxStack = 1;
			Item.consumable = true;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.useTime = Item.useAnimation = 30;
			Item.UseSound = SoundID.Grab with { Pitch = 0.35f };
			Item.rare = ItemRarityID.Quest;
			Item.value = 0;
		}

		public override bool CanUseItem(Player player) => !RatQuestSystem.Unlocked;

		public override bool? UseItem(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				RatQuestSystem.RequestUnlock(player);
			}
			return true;
		}
	}
}
