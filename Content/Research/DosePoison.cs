using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// The Dose Makes the Poison (0.38.0, user, 2026-12-14: "makes so poison effects deal 2x damage (also effects the player)"), the
	/// research node the Emperor Scorpion's death reveals (<see cref="ResearchNodes.TheDoseMakesThePoison"/>; its passive is <see
	/// cref="DosePlayer.Apply"/>). "Poison effects" are every poison of <see cref="Core.Systems.CogpunkSets.Poison"/> (0.40.0, user:
	/// "should also aply to tar poisoning and infused poison (and other future poison effects aswell.)"): vanilla's Poisoned and
	/// Venom, the Tar Plague, the Nagas' Infused Poison, and any later one; each deals its damage times its target's <see
	/// cref="PoisonDose"/> factor.
	/// <list type="bullet">
	/// <item><b>On enemies</b>: damage over time is worked out on every side (decompiled <c>NPC.UpdateNPC_BuffApplyDOTs</c>), so
	/// the doubling needs a mark every side sees: a researcher's hit on a poisoned enemy lays <see cref="LethalDose"/> for as long as
	/// its longest poison has left (vanilla syncs NPC buffs), and while it lasts the enemy's factor is <see cref="Factor"/>. So the
	/// poisons a researcher lays, and any on an enemy they keep hitting, count double.</item>
	/// <item><b>On the researcher</b> ("also effects the player"): their own factor is <see cref="Factor"/>, so every poison on them
	/// costs twice the life.</item>
	/// </list>
	/// </summary>
	public static class DosePoison
	{
		public const int Factor = 2;
		public const int RefreshTicks = 30;                     // a mark that still covers the poison but for this much isn't laid again
	}

	/// <summary>The researcher's side of <see cref="DosePoison"/>: the mark on the enemies it hits, its own poisons doubled.</summary>
	public sealed class DosePlayer : ModPlayer
	{
		public bool Dosed;

		public override void ResetEffects() {
			Dosed = false;
		}

		/// <summary>The node's passive (every tick, every side: <c>ResearchPlayer.PostUpdateEquips</c>, before the life regeneration).</summary>
		internal void Apply() {
			Dosed = true;
			PoisonDose.Dose(Player, DosePoison.Factor);
		}

		/// <summary>The researcher's client, after every hit of theirs (the weapon's own debuffs are on by then, decompiled
		/// <c>CombinedHooks.OnHitNPCWithProj</c>): the mark for as long as the enemy's longest poison lasts.</summary>
		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (!Dosed || Player.whoAmI != Main.myPlayer || !target.active || target.life <= 0) {
				return;
			}
			MarkTarget(target);
		}

		internal static void MarkTarget(NPC target) {
			int ticks = PoisonDose.LongestPoison(target);
			if (ticks <= 0) {
				return;
			}
			int mark = ModContent.BuffType<LethalDose>();
			int index = PoisonDose.ActiveBuffIndex(target, mark);
			if (index >= 0 && target.buffTime[index] >= ticks - DosePoison.RefreshTicks) {
				return;                                          // still covered: no buff message
			}
			target.AddBuff(mark, ticks);
		}
	}

	/// <summary>The mark of <see cref="DosePoison"/> on an enemy: its poisons count double while it lasts. Never on a player.</summary>
	public sealed class LethalDose : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
		}

		public override void Update(NPC npc, ref int buffIndex) {
			PoisonDose.Dose(npc, DosePoison.Factor);
		}
	}
}
