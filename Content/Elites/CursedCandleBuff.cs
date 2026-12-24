using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	/// <summary>By a Cursed Candle: elites appear twice as often round you (a debuff, as vanilla's Water Candle).</summary>
	public sealed class CursedCandleBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			Main.buffNoTimeDisplay[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>The local player keeps the candle's debuff while the last scan found a Cursed Candle round them (vanilla's Water
	/// Candle zone works the same; the buff list reaches the server with vanilla's own sync when it changes: no packet).</summary>
	public sealed class CursedCandlePlayer : ModPlayer
	{
		public override void PreUpdateBuffs() {
			if (Player.whoAmI == Main.myPlayer && !Player.dead && CursedCandleSystem.NearbyCandles > 0) {
				Player.AddBuff(ModContent.BuffType<CursedCandleBuff>(), 2);
			}
		}
	}
}
