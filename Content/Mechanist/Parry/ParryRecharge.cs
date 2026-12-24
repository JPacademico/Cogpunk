using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Parry
{
	/// <summary>
	/// The parry is recharging: its icon and its time. <see cref="ParryPlayer.Cooldown"/> is what counts, so a lost icon gives no
	/// parry early. A debuff only so that it can't be clicked off.
	/// </summary>
	public class ParryRecharge : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
			BuffID.Sets.LongerExpertDebuff[Type] = false;
		}

		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) {
			tip = Description.Format(ParryNumbers.CooldownTicks / 60);
		}
	}
}
