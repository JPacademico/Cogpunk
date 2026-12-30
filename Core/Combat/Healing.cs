using System;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// How much of what heals a player reaches them (0.90.0, the Fruit of Life's "increases healing recieved by 20%"; the Salamancer's radiation, "healing effects by 50%", since 0.76.0, had this to
	/// itself): call <see cref="Scale"/> every tick it lasts, on the player's own client at least (a buff's <c>Update(Player)</c>). Several multiply.
	/// <list type="bullet">
	/// <item><b>Potions</b> are scaled where they are drunk (<c>GetHealLife</c>), so their tooltip and the quick heal's choice are true.</item>
	/// <item><b>Everything else</b> that gives life (hearts, life steal, the Nurse, regeneration, a heal from any mod) is seen on the player's own client as life gained since the last tick, and made more or
	/// less there. Odd points wait for the next one, so slow regeneration is scaled exactly, too. One place for all of them: two that each watched the player's life would take each other's corrections
	/// for healing.</item>
	/// </list>
	/// What stops healing altogether is <see cref="HealBlock"/>.
	/// </summary>
	public static class Healing
	{
		public static void Scale(Player player, float factor) => player.GetModPlayer<HealingPlayer>().Factor *= Math.Max(0f, factor);

		/// <summary>1: as much as it says.</summary>
		public static float Of(Player player) => player.GetModPlayer<HealingPlayer>().Factor;
	}

	public sealed class HealingPlayer : ModPlayer
	{
		/// <summary>Healing that comes in one piece, not drop by drop: what is added to it is said over the player's head.</summary>
		private const int Burst = 5;

		internal float Factor = 1f;
		/// <summary>What potions gave this tick, scaled already.</summary>
		internal int Drunk;
		private int lastLife = -1;
		private float owed;

		public override void ResetEffects() => Factor = 1f;

		public override void UpdateDead() {
			Factor = 1f;
			lastLife = -1;
			Drunk = 0;
			owed = 0f;
		}

		public override void GetHealLife(Item item, bool quickHeal, ref int healValue) {
			if (Factor != 1f && healValue > 0) {
				healValue = (int)MathF.Ceiling(healValue * Factor - 0.001f);
			}
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Factor != 1f && lastLife >= 0 && !Player.dead) {
				int gained = Math.Max(0, Player.statLife - lastLife - Drunk);
				owed += gained * (Factor - 1f);
				int whole = (int)owed;                                       // towards zero, either way
				owed -= whole;
				if (whole < 0) {
					Player.statLife = Math.Max(1, Player.statLife - Math.Min(-whole, gained));
				}
				else if (whole > 0 && Player.statLife < Player.statLifeMax2) {
					int more = Math.Min(whole, Player.statLifeMax2 - Player.statLife);
					Player.statLife += more;
					if (gained >= Burst) {
						Player.HealEffect(more);
					}
				}
			}
			else {
				owed = 0f;
			}
			lastLife = Player.dead ? -1 : Player.statLife;
			Drunk = 0;
		}
	}

	/// <summary>Potions drunk while healing is scaled: what they gave isn't scaled a second time.</summary>
	public sealed class ScaledPotions : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => lateInstantiation && entity.healLife > 0;

		public override void OnConsumeItem(Item item, Player player) {
			HealingPlayer healing = player.GetModPlayer<HealingPlayer>();
			if (healing.Factor != 1f) {
				healing.Drunk += player.GetHealLife(item);
			}
		}
	}
}
