using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Water
{
	/// <summary>
	/// Fundamental Spring (0.62.0, user: "make so the waters on fundamental ruins increase mana regen"): water inside the
	/// Fundamental Ruins (<see cref="FundamentalRuinsSystem.Contains"/>) gives this buff while the player is in it, and for
	/// <see cref="FundamentalSpringPlayer.LingerTicks"/> after.
	/// <para>Its effect is the Mana Regeneration Potion's (<c>manaRegenBuff</c>: decompiled <c>Player.UpdateManaRegen</c> regenerates
	/// as if standing still, at the full rate whatever the mana left, the delay held to 20 ticks) plus the Mana Regeneration Band's
	/// (+25 regeneration, the delay counting down one more each tick). docs/balance/hazards.csv.</para>
	/// </summary>
	public sealed class FundamentalSpringBuff : CogpunkBuff
	{
		public const int ManaRegenBonus = 25;
		public const float ManaRegenDelayBonus = 1f;

		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			player.manaRegenBuff = true;
			player.manaRegenBonus += ManaRegenBonus;
			player.manaRegenDelayBonus += ManaRegenDelayBonus;
		}
	}

	/// <summary>The owner's client: in the ruins' water (water only: not lava, honey or shimmer), the buff is kept up.</summary>
	public sealed class FundamentalSpringPlayer : ModPlayer
	{
		public const int LingerTicks = 120;

		public override void PostUpdateMiscEffects() {
			if (Player.whoAmI != Main.myPlayer || Player.dead || !Player.wet || Player.lavaWet || Player.honeyWet || Player.shimmerWet) {
				return;
			}
			if (FundamentalRuinsSystem.Contains(Player.Center)) {
				Player.AddBuff(ModContent.BuffType<FundamentalSpringBuff>(), LingerTicks);   // quiet: vanilla syncs the buff list when it changes
			}
		}
	}
}
