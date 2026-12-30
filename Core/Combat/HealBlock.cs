using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Nothing heals a player while something holds their healing (0.69.0, user, of the Bubonic Plague: "inhibits healing/regen"). Call <see
	/// cref="Block"/> every tick it lasts, on every side (a buff's <c>Update(Player)</c>). While it holds:
	/// <list type="bullet">
	/// <item>life doesn't come back by itself: no regeneration of any kind, and vanilla's slow build-up of it starts over after;</item>
	/// <item>healing potions can't be drunk, by hand or by the quick heal key, so none is wasted; mana and buff potions can;</item>
	/// <item>hearts stay on the ground;</item>
	/// <item>whatever else gives life (life steal, a heal from any mod) gives none: on their own client the player's life can only fall, and
	/// vanilla syncs it from there.</item>
	/// </list>
	/// The Nurse still cures: she takes the debuff away with the wounds.
	/// </summary>
	public static class HealBlock
	{
		public static void Block(Player player) => player.GetModPlayer<HealBlockPlayer>().Hold();

		public static bool IsBlocked(Player player) => player.GetModPlayer<HealBlockPlayer>().Blocked;

		/// <summary>What held it is gone this moment (0.90.0, a cleanse that heals in the same breath: <see cref="Cleanse.Debuffs"/>). If something still does, it says so again next tick.</summary>
		internal static void Lift(Player player) => player.GetModPlayer<HealBlockPlayer>().LetGo();
	}

	public sealed class HealBlockPlayer : ModPlayer
	{
		private bool now, before;                              // asked for this tick, and the last: what runs before the buffs still sees it
		private int cap = int.MaxValue;                        // the owner: the most life they may have while it holds

		internal bool Blocked => now || before;

		internal void Hold() => now = true;

		internal void LetGo() {
			now = before = false;
			cap = int.MaxValue;
		}

		public override void ResetEffects() {
			before = now;
			now = false;
		}

		public override void UpdateDead() {
			now = before = false;
			cap = int.MaxValue;
		}

		public override void PostUpdateEquips() {
			if (now) {
				Player.palladiumRegen = false;                     // the ones that add themselves past lifeRegen
				Player.crimsonRegen = false;
				Player.shinyStone = false;
			}
		}

		public override void UpdateBadLifeRegen() {
			if (now) {
				Player.lifeRegenTime = 0f;
			}
		}

		public override void UpdateLifeRegen() {
			if (now && Player.lifeRegen > 0) {
				Player.lifeRegen = 0;
			}
		}

		public override void NaturalLifeRegen(ref float regen) {
			if (now) {
				regen = 0f;
			}
		}

		public override bool CanUseItem(Item item) => item.healLife <= 0 || !Blocked;

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (!now) {
				cap = int.MaxValue;
				return;
			}
			if (Player.statLife > cap) {
				Player.statLife = cap;
			}
			cap = Player.statLife;
		}
	}

	/// <summary>Hearts stay where they are for a player whom nothing heals, so they aren't wasted.</summary>
	public sealed class HealBlockHearts : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => entity.type is ItemID.Heart or ItemID.CandyApple or ItemID.CandyCane;

		public override bool CanPickup(Item item, Player player) => !HealBlock.IsBlocked(player);
	}
}
