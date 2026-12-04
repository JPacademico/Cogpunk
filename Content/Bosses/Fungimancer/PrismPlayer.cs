using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Fungimancer
{
	/// <summary>
	/// The prism's confusion (0.16.0, user: "all players get confusion debuff (inverted controls)"): while the Fungimancer
	/// holds the prism, every player within the fight's reach (<see cref="Fungimancer.PrismConfusionRange"/>) is Confused
	/// (vanilla's <c>BuffID.Confused</c>: left and right swap, decompiled <c>Player.Update</c>) until the prism ends. Each
	/// client gives it to its own player from the boss's synced state (buffs are the owner's; vanilla sends them), every
	/// <see cref="RefreshTicks"/> ticks, for the prism's ticks left; vanilla's immunities (the Trifold Map, the Ankh Charm)
	/// still count, as they do against his spores.
	/// </summary>
	public sealed class PrismPlayer : ModPlayer
	{
		public const int RefreshTicks = 10;

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || Player.dead || (Main.GameUpdateCount + (uint)Player.whoAmI) % RefreshTicks != 0) {
				return;
			}
			NPC boss = FungimancerSystem.TrackedBoss();
			if (boss?.ModNPC is not Fungimancer f) {
				return;
			}
			int left = f.PrismTicksLeft;
			if (left > 0 && Vector2.DistanceSquared(Player.Center, boss.Center) <= Fungimancer.PrismConfusionRange * Fungimancer.PrismConfusionRange) {
				Player.AddBuff(BuffID.Confused, left);
			}
		}
	}
}
