using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.CursedConductor
{
	/// <summary>
	/// How long each player has been alive: the boss counts a player as a fighter only after <see
	/// cref="CursedConductor.RespawnGraceTicks"/> alive (<see cref="CursedConductor.IsFighter"/>).
	/// </summary>
	public sealed class ConductorFightPlayer : ModPlayer
	{
		public const int Cap = 1 << 20;

		public int AliveTicks { get; private set; }

		public override void PostUpdate() {
			AliveTicks = Player.dead ? 0 : (AliveTicks < Cap ? AliveTicks + 1 : Cap);
		}

		public override void OnRespawn() {
			AliveTicks = 0;
		}
	}
}
