using Cogpunk.Content.Junkyard.Backgrounds;
using Cogpunk.Content.Junkyard.Tar;
using Cogpunk.Core.UI;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard
{
	/// <summary>
	/// The Junkyard: replaces the left-side beach and ocean (see <see cref="Generation.JunkyardPass"/>). Active inside the
	/// bounds recorded by <see cref="JunkyardSystem"/>. Entering it shows the biome title banner to the local player only.
	/// <para>While it is active, water is drawn as steaming tar (<see cref="TarWaterStyle"/>, the way Calamity's Sulphurous
	/// Sea recolours its water) and burns with <see cref="TarPlague"/> (<see cref="TarPlayer"/>). Vanilla enemies and
	/// critters don't spawn here (<see cref="JunkyardSpawnRules"/>). Uses <see cref="SceneEffectPriority.BiomeHigh"/> so
	/// <see cref="JunkyardBackgroundStyle"/> wins over vanilla's ocean depth check on the left edge of the world.</para>
	/// </summary>
	public class JunkyardBiome : ModBiome
	{
		public const string JunkyardMusicPath = "Assets/Music/junkyard_track";

		public override int Music => MusicLoader.GetMusicSlot(Mod, JunkyardMusicPath);

		public override SceneEffectPriority Priority => SceneEffectPriority.BiomeHigh;

		// Null on a dedicated server (styles only load on clients), which is what tModLoader expects there.
		public override ModWaterStyle WaterStyle => ModContent.GetInstance<TarWaterStyle>();

		public override ModSurfaceBackgroundStyle SurfaceBackgroundStyle => ModContent.GetInstance<JunkyardBackgroundStyle>();

		public override bool IsBiomeActive(Player player) {
			return JunkyardSystem.Contains(player.Center);
		}

		public override void OnEnter(Player player) {
			// OnEnter runs wherever this player's biomes are updated; the banner is UI for the local player only.
			if (!Main.dedServ && player.whoAmI == Main.myPlayer) {
				BiomeTitleSystem.Show(DisplayName);
			}
		}
	}
}
