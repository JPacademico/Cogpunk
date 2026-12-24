using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Armor
{
	/// <summary>
	/// The Cog Cultist set bonus (0.64.0, user: "full set bonus: +1 minion slot and ..."; 0.64.1, user: "now it should give the player
	/// a single ghost cog that shoots at enemies (like horacio ghost cog, green but smaller) dealing 120 mechanist damage boucing once
	/// then charge spin for 2 seconds to shoot again (if theres no enemies it returns to the player)"): one <see
	/// cref="CogCultistGhostCog"/> for the wearer while the set is worn (the hood gives the minion slot). The owner's client keeps it
	/// (player projectiles are owner-only, D2): one more forms <see cref="RespawnTicks"/> after the last one is gone; the cog fades
	/// by itself when the set comes off.
	/// </summary>
	public sealed class CogCultistArmorPlayer : ModPlayer
	{
		public const int CogDamage = 120, RespawnTicks = 30;
		public const float CogKnockback = 4f;

		public bool SetBonus;
		private int respawn;

		public override void ResetEffects() {
			SetBonus = false;
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (!SetBonus || Player.dead) {
				respawn = RespawnTicks;
				return;
			}
			int type = ModContent.ProjectileType<CogCultistGhostCog>();
			if (Player.ownedProjectileCounts[type] > 0) {
				respawn = RespawnTicks;
				return;
			}
			if (--respawn > 0) {
				return;
			}
			respawn = RespawnTicks;
			SafeSpawn.TryNewProjectile(Player.GetSource_Misc("CogCultistSet"), Player.Center + new Vector2(0f, -40f), Vector2.Zero, type,
				CogDamage, CogKnockback, out _, Player.whoAmI, ai2: -1f);
		}
	}
}
