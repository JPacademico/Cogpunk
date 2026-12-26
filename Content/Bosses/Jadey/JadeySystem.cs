using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey
{
	/// <summary>
	/// Jadey's world state. <see cref="Downed"/> is a <see cref="WorldFlagSystem"/> flag (saved by name, sent with
	/// the world data), set by <see cref="Jadey.OnKill"/>: from then on the Jade Vault opens like any chest instead
	/// of waking her (<see cref="Coghaven.Tiles.CoghavenChestTile"/>). <see cref="TryGetBoss"/> finds the living
	/// boss in O(1) (she reports her index every tick), for her projectiles and her minions.
	/// </summary>
	public sealed class JadeySystem : ModSystem
	{
		public const string DownedFlagName = "DownedJadey";

		private static int downedFlag = -1;
		private static Sighting<Jadey> sighting;

		public static bool Downed => WorldFlagSystem.Get(downedFlag);

		public static ref bool DownedFlag => ref WorldFlagSystem.Flag(downedFlag);

		public override void Load() {
			downedFlag = WorldFlagSystem.Register(DownedFlagName);
		}

		public override void Unload() {
			downedFlag = -1;
			sighting.Forget();
		}

		public override void OnWorldUnload() {
			Jadey.ForgetArena();                                 // the next world's vault is measured afresh
			sighting.Forget();
			JadeySummon.ResetCooldown();
		}

		/// <summary>Called by a living Jadey every tick on every side.</summary>
		internal static void Track(int whoAmI) {
			sighting.Note(Main.npc[whoAmI]);
		}

		/// <summary>The living Jadey, if there is one.</summary>
		public static bool TryGetBoss(out Jadey boss) => sighting.TryGet(out boss);
	}
}
