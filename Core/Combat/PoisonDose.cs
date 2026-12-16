using System;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Poisons and their dose (0.40.0, user: "The Dose Makes the Poison should also aply to tar poisoning and infused poison (and
	/// other future poison effects aswell.)"). A poison is a debuff in <see cref="CogpunkSets.Poison"/>: vanilla's Poisoned and
	/// Venom, and every Cogpunk poison (the Tar Plague, the Nagas' Infused Poison). A target's <see cref="Factor(Player)"/> /
	/// <see cref="Factor(NPC)"/> multiplies the damage its poisons deal: 1, or more while content raises it for the tick (<see
	/// cref="Dose(Player, int)"/>, <see cref="Dose(NPC, int)"/>: The Dose Makes the Poison, on its researcher and on the enemies
	/// bearing their Lethal Dose mark).
	/// <list type="bullet">
	/// <item>Vanilla's two poisons take their extra here, their decompiled losses again (<see cref="PoisonDoseNPC"/>, <see
	/// cref="PoisonDosePlayer"/>).</item>
	/// <item>A Cogpunk poison multiplies its own loss by the factor where it deals it (<c>TarPlagueNPC</c>, <c>TarPlayer</c>,
	/// <c>InfusedPoisonPlayer</c>).</item>
	/// </list>
	/// <para>A new poison: <c>CogpunkSets.Poison[Type] = true;</c> in its <c>SetStaticDefaults</c>, and its damage times <see
	/// cref="Factor(NPC)"/> / <see cref="Factor(Player)"/>. Damage over time is worked out on every side (decompiled
	/// <c>NPC.UpdateNPC_BuffApplyDOTs</c>, <c>Player.UpdateLifeRegen</c>), so whatever raises a factor must be seen on every side
	/// (a synced buff, a synced research node).</para>
	/// </summary>
	public static class PoisonDose
	{
		public const int MaxFactor = 4;
		public const int NpcPoisonRegen = 12, NpcVenomRegen = 60, NpcVenomChunk = 15;     // decompiled NPC.UpdateNPC_BuffApplyDOTs
		public const int PlayerPoisonRegen = 4, PlayerVenomRegen = 30;                    // decompiled Player.UpdateLifeRegen

		/// <summary>How many times over the poisons on <paramref name="player"/> hurt them this tick (1 = as written).</summary>
		public static int Factor(Player player) => player != null ? player.GetModPlayer<PoisonDosePlayer>().Factor : 1;

		/// <summary>How many times over the poisons on <paramref name="npc"/> hurt it this tick (1 = as written).</summary>
		public static int Factor(NPC npc) => npc != null && npc.TryGetGlobalNPC(out PoisonDoseNPC dose) ? dose.Factor : 1;

		/// <summary>Raises <paramref name="player"/>'s poison factor to <paramref name="factor"/> for this tick (the largest wins;
		/// call it every tick from an update before the life regeneration, such as an equip or a research passive).</summary>
		public static void Dose(Player player, int factor) {
			if (player != null) {
				PoisonDosePlayer dose = player.GetModPlayer<PoisonDosePlayer>();
				dose.Factor = Math.Clamp(Math.Max(dose.Factor, factor), 1, MaxFactor);
			}
		}

		/// <summary>Raises <paramref name="npc"/>'s poison factor for this tick (from a buff's <c>Update(NPC)</c>: every side).</summary>
		public static void Dose(NPC npc, int factor) {
			if (npc != null && npc.TryGetGlobalNPC(out PoisonDoseNPC dose)) {
				dose.Factor = Math.Clamp(Math.Max(dose.Factor, factor), 1, MaxFactor);
			}
		}

		/// <summary>The longest time any poison on <paramref name="npc"/> has left, in ticks (0: none).</summary>
		public static int LongestPoison(NPC npc) {
			int longest = 0;
			for (int k = 0; k < NPC.maxBuffs; k++) {
				if (CogpunkSets.IsPoison(npc.buffType[k]) && npc.buffTime[k] > longest) {
					longest = npc.buffTime[k];
				}
			}
			return longest;
		}

		/// <summary>Reads the live buff slot. Vanilla's FindBuffIndex skips buffs the NPC is normally immune to.</summary>
		internal static int ActiveBuffIndex(NPC npc, int type) {
			for (int k = 0; k < NPC.maxBuffs; k++) {
				if (npc.buffType[k] == type && npc.buffTime[k] > 0) {
					return k;
				}
			}
			return -1;
		}
	}

	/// <summary>A player's poison factor (<see cref="PoisonDose"/>), and vanilla's Poisoned and Venom taken again past 1.</summary>
	public sealed class PoisonDosePlayer : ModPlayer
	{
		internal int Factor = 1;

		public override void ResetEffects() {
			Factor = 1;
		}

		public override void UpdateDead() {
			Factor = 1;
		}

		/// <summary>Every side, after vanilla's debuffs took their regeneration (vanilla already holds it at 0 or below for them).</summary>
		public override void UpdateBadLifeRegen() {
			int extra = Factor - 1;
			if (extra <= 0) {
				return;
			}
			if (Player.poisoned) {
				Player.lifeRegen -= PoisonDose.PlayerPoisonRegen * extra;
			}
			if (Player.venom) {
				Player.lifeRegen -= PoisonDose.PlayerVenomRegen * extra;
			}
		}
	}

	/// <summary>An NPC's poison factor (<see cref="PoisonDose"/>), and vanilla's Poisoned and Venom taken again past 1.</summary>
	public sealed class PoisonDoseNPC : GlobalNPC
	{
		internal int Factor = 1;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly && entity.lifeMax > 5;

		public override void ResetEffects(NPC npc) {
			Factor = 1;
		}

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			int extra = Factor - 1;
			if (extra <= 0) {
				return;
			}
			if (npc.poisoned) {
				if (npc.lifeRegen > 0) {
					npc.lifeRegen = 0;
				}
				npc.lifeRegen -= PoisonDose.NpcPoisonRegen * extra;
			}
			if (npc.venom) {
				if (npc.lifeRegen > 0) {
					npc.lifeRegen = 0;
				}
				npc.lifeRegen -= PoisonDose.NpcVenomRegen * extra;
				damage = Math.Max(damage, PoisonDose.NpcVenomChunk);
			}
		}
	}
}
