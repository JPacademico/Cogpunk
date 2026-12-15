using System;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Summons
{
	/// <summary>
	/// A Builder's half minion slots, held exactly (0.41.0: "if an item gives +1 minion slot it gives only +0.5 instead"). Vanilla's
	/// cap is a whole number (decompiled <c>Projectile.Update</c>: <c>slotsMinions + minionSlots &gt; (float)maxMinions</c>, the
	/// newest over the cap killed; <c>Player.FreeUpPetsAndMinions</c> likewise as a summon is used), so <see cref="BuilderPlayer"/>
	/// rounds an odd bonus up and this takes the extra half back: after the projectiles' update, on the owner's client, while the
	/// local Builder's minions hold more than <see cref="BuilderPlayer.ExactMinionSlots"/>, one is put out, in vanilla's order (the
	/// smallest first), the oldest of a size first (vanilla's index order is about age), never one vanilla won't free nor the Stardust
	/// Dragon (its parts relink only through vanilla's own code). A half-slot minion (the Mice Bot, the Optic Staff's twins) can use
	/// the half; whole-slot minions are held to the whole slots below it, as vanilla's cap would.
	/// </summary>
	public sealed class BuilderMinionSlots : ModSystem
	{
		public const int MaxTrimsPerTick = 8;
		private const float Slack = 0.001f;

		public override void PostUpdateProjectiles() {
			if (Main.dedServ || Main.myPlayer < 0 || Main.myPlayer >= Main.maxPlayers) {
				return;
			}
			Player player = Main.LocalPlayer;
			if (!player.active || player.dead) {
				return;
			}
			BuilderPlayer builder = player.GetModPlayer<BuilderPlayer>();
			if (!builder.Builder || builder.ExactMinionSlots + Slack >= player.maxMinions) {
				return;                                          // no half left over: vanilla's own cap is the exact one
			}
			if (player.slotsMinions <= builder.ExactMinionSlots + Slack) {
				return;                                          // vanilla's count this tick (reset in Player.Update, summed by the projectiles)
			}
			for (int n = 0; n < MaxTrimsPerTick; n++) {
				float used = 0f;
				Projectile pick = null;
				uint pickTick = 0;
				foreach (Projectile p in Main.ActiveProjectiles) {
					if (p.owner != Main.myPlayer || !p.minion || p.minionSlots <= 0f) {
						continue;
					}
					used += p.minionSlots;
					if (!Freeable(p.type)) {
						continue;
					}
					uint tick = p.TryGetGlobalProjectile(out MechanistSummons g) ? g.spawnTick : 0u;
					if (pick == null || p.minionSlots < pick.minionSlots - Slack
						|| (Math.Abs(p.minionSlots - pick.minionSlots) <= Slack && tick < pickTick)) {
						pick = p;
						pickTick = tick;
					}
				}
				if (used <= builder.ExactMinionSlots + Slack || pick == null) {
					return;
				}
				pick.Kill();                                     // the owner's kill reaches the others (vanilla's message 29)
			}
		}

		private static bool Freeable(int type) {
			return type > ProjectileID.None && type < ProjectileID.Sets.MinionCannotBeFreed.Length && !ProjectileID.Sets.MinionCannotBeFreed[type]
				&& !ProjectileID.Sets.StardustDragon[type];
		}
	}
}
