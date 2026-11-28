using Cogpunk.Content.Research;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>
	/// Detours <see cref="Player.DropTombstone"/> for the <see cref="ResearchNodes.RestInPeace"/> research node
	/// (user, 2026-11-28: "add a new node that can be unlocked using 5 grave stones (any) and it makes so diyng does not
	/// generate graves no more").
	/// <para>Why an <c>On_</c> detour in <c>Core/Hooks</c> (SKILL §3.8): tModLoader has no public pre-tombstone hook, and
	/// decompiled <c>Player.DropTombstone(long, NetworkText, int)</c> immediately indexes <c>Main.projectile[num5].miscText</c>
	/// after <c>Projectile.NewProjectile</c> on Singleplayer and Server. Skipping <c>DropTombstone</c> at entry spawns zero
	/// projectiles, works in Singleplayer, Host+Client, Dedicated Server (via synced <see cref="ResearchPlayer"/> bits), and
	/// <c>getGoodWorld</c> alike, and never interferes with enemy grave projectiles.</para>
	/// </summary>
	public sealed class TombstoneHooks : ModSystem
	{
		public override void Load() {
			On_Player.DropTombstone += SuppressPlayerTombstone;
		}

		public override void Unload() {
			On_Player.DropTombstone -= SuppressPlayerTombstone;
		}

		private static void SuppressPlayerTombstone(On_Player.orig_DropTombstone orig, Player self, long coinsOwned, NetworkText deathText, int hitDirection) {
			if (self != null && self.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.RestInPeace)) {
				return;
			}
			orig(self, coinsOwned, deathText, hitDirection);
		}
	}
}
