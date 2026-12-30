using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>What the serpent of the Naga Scale armor lends its wearer after a meal (<see cref="NagaArmorPlayer"/>; 0.84.0, user: "20% cast speed and - 50% mana consumption for
	/// 15 seconds after swalow a debuff and the player becomes imune to that swallowed debuff for this duration"): spells <see cref="CastingSpeed"/>% faster (tModLoader's attack
	/// speed of the magic class: use time and animation), for <see cref="ManaSaved"/>% less mana (<see cref="NagaArmorPlayer.ModifyManaCost"/>), and what it ate can't be laid on them
	/// again meanwhile (vanilla's <c>Player.buffImmune</c>: cleared each tick just before the buffs, asked by every <c>AddBuff</c> until the next).</summary>
	public class SerpentsHaste : CogpunkBuff
	{
		public const int CastingSpeed = 20, ManaSaved = 50;

		private static LocalizedText immune;

		public override LocalizedText Description => base.Description.WithFormatArgs(CastingSpeed, ManaSaved);

		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
			immune = this.GetLocalization("Immune");
		}

		public override void Unload() {
			immune = null;
		}

		public override void Update(Player player, ref int buffIndex) {
			player.GetAttackSpeed(DamageClass.Magic) += CastingSpeed / 100f;
			NagaArmorPlayer naga = player.GetModPlayer<NagaArmorPlayer>();
			naga.Hasted = true;
			if (naga.Eaten > 0 && naga.Eaten < player.buffImmune.Length) {
				player.buffImmune[naga.Eaten] = true;
			}
		}

		/// <summary>What they are safe from, under the pointer.</summary>
		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) {
			int eaten = Main.LocalPlayer.GetModPlayer<NagaArmorPlayer>().Eaten;
			if (eaten > 0 && eaten < BuffLoader.BuffCount && immune != null) {
				tip += "\n" + immune.Format(Lang.GetBuffName(eaten));
			}
		}
	}

	/// <summary>The serpent has left its skin and grows a new one: the set's recharge. It is no harm (nothing cleanses it) and it is kept when the player leaves, so that
	/// leaving doesn't end it.</summary>
	public class ShedSkin : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
			BuffID.Sets.LongerExpertDebuff[Type] = false;
			CogpunkSets.NoAttack[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			NagaArmorPlayer naga = player.GetModPlayer<NagaArmorPlayer>();
			naga.Recovering = true;
			if (player.whoAmI == Main.myPlayer) {
				naga.Recharge = player.buffTime[buffIndex];                  // the others count along from its strike (vanilla sends which buffs, not how long)
			}
		}
	}
}
