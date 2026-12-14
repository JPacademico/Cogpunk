using Cogpunk.Content.Secrets.Backgrounds;
using Cogpunk.Content.Secrets.Water;
using Cogpunk.Core.UI;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Fundamental Ruins. Built by <see cref="Generation.FundamentalRuinsPass"/>. Active in its box (<see
	/// cref="FundamentalRuinsSystem.Contains"/>, O(1)); entering shows the biome title to the local player. High
	/// priority: it sits in the caverns, among other underground biomes, and wins over them. Its water is a light cyan (<see
	/// cref="RuinsWaterStyle"/>, 0.40.0).
	/// </summary>
	public class FundamentalRuinsBiome : ModBiome
	{
		public const string RuinsMusicPath = "Assets/Music/fundamental_echos";
		public const string OBezorroMusicPath = "Assets/Music/o_bezorro";

		/// <summary>Music slot for the Fundamental Ruins boss ("O Bezorro"), autoloaded from <c>Assets/Music/o_bezorro.ogg</c>.</summary>
		public static int OBezorroMusicSlot => MusicLoader.GetMusicSlot(ModContent.GetInstance<CogpunkMod>(), OBezorroMusicPath);

		public override int Music => MusicLoader.GetMusicSlot(Mod, RuinsMusicPath);

		public override SceneEffectPriority Priority => SceneEffectPriority.BiomeHigh;

		public override ModUndergroundBackgroundStyle UndergroundBackgroundStyle => ModContent.GetInstance<FundamentalRuinsBackgroundStyle>();

		public override ModWaterStyle WaterStyle => ModContent.GetInstance<RuinsWaterStyle>();

		public override bool IsBiomeActive(Player player) => FundamentalRuinsSystem.Contains(player.Center);

		public override void OnEnter(Player player) {
			if (!Main.dedServ && player.whoAmI == Main.myPlayer) {
				BiomeTitleSystem.Show(DisplayName);
			}
		}
	}
}
