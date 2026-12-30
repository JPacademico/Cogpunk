using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Content.Secrets.Nagas;
using Cogpunk.Core.Systems;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content
{
	/// <summary>
	/// Who shrugs off the mod's own ailments, by group (0.85.0): machines have no blood for Tetanus to be in (user: "mech enemies should be imune to tetanus"), and only the Nagas, whose poison
	/// it is, are safe from Infused Poison ("The unique enemy that should be imune to indused poison should be naga type enemies"). Vanilla works an enemy's immunities out from these sets each
	/// time it makes one (decompiled <c>NPC.SetDefaults</c>), a plain false counting even against an enemy that is immune to every debuff. Shields, traps and other things that are immune to
	/// everything, whips included, stay so: they are nobody.
	/// <para>Water wets whoever it hits (0.91.0), the Destroyer, Probes and Martian machines, too: the Wet effect does nothing by itself, so it counts among the marks (vanilla's whip tags) that even
	/// those carry who shrug off every debuff.</para>
	/// </summary>
	public sealed class EnemyImmunities : ModSystem
	{
		/// <summary>Before anybody's <c>PostSetupContent</c> asks which debuffs are marks (<c>NagaSystem</c>).</summary>
		public override void SetStaticDefaults() => BuffID.Sets.IsATagBuff[BuffID.Wet] = true;

		public override void PostSetupContent() {
			int tetanus = ModContent.BuffType<TetanusDebuff>(), infused = ModContent.BuffType<InfusedPoison>();
			for (int type = 1; type < NPCLoader.NPCCount; type++) {
				bool?[] immune = NPCID.Sets.SpecificDebuffImmunity[type];
				if (CogpunkSets.Mechanical[type]) {
					immune[tetanus] = true;
				}
				if (CogpunkSets.Naga[type]) {
					immune[infused] = true;
				}
				else if (!NPCID.Sets.ImmuneToAllBuffs[type]) {
					immune[infused] = false;
				}
			}
		}
	}
}
