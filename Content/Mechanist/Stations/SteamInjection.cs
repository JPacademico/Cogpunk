using Cogpunk.Content.Furniture;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Stations
{
	/// <summary>
	/// Steam Injection, the <see cref="SteamInjectorTile"/>'s buff: <see cref="SteamMaxBonus"/> on the tank (<see
	/// cref="SteamPlayer.SteamMaxBonus"/>, so it gives a small tank of its own to a player who has none) and <see
	/// cref="CostReductionPercent"/>% off every steam cost (<see cref="SteamPlayer.SteamCostMultiplier"/>, the same
	/// field the Polished set lowers). Like every buff station's since the same request, it lasts until death (<see
	/// cref="BuffStationRules.MakeUntilDeath"/>).
	/// </summary>
	public class SteamInjection : CogpunkBuff
	{
		public const int SteamMaxBonus = 15;
		public const int CostReductionPercent = 5;

		public override LocalizedText Description => base.Description.WithFormatArgs(SteamMaxBonus, CostReductionPercent);

		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = false;
			BuffStationRules.MakeUntilDeath(Type);
		}

		public override void Update(Player player, ref int buffIndex) {
			SteamPlayer steam = player.GetModPlayer<SteamPlayer>();
			steam.SteamMaxBonus += SteamMaxBonus;
			steam.SteamCostMultiplier -= CostReductionPercent / 100f;
		}
	}
}
