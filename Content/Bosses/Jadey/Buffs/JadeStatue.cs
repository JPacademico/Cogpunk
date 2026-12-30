using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;

namespace Cogpunk.Content.Bosses.Jadey.Buffs
{
	/// <summary>
	/// A jade statue: for its <see cref="Items.JadeShaperPendant.StatueTicks"/> the player can't move or act, takes
	/// no damage, and is still knocked back (<see cref="JadeShaperPlayer"/>). A debuff the player can't cancel and
	/// the Nurse can't take off; not saved.
	/// </summary>
	public class JadeStatue : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
			CogpunkSets.Cleansed[Type] = true;
			CogpunkSets.NoAttack[Type] = true;                // the wearer's own pendant
		}
	}
}
