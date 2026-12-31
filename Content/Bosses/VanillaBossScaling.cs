using System;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses
{
	/// <summary>
	/// Vanilla's bosses hit and endure <see cref="Boost"/> harder with Cogpunk (0.10.0, user 2026-12-02: "increase the
	/// health and damage at expert dificulty for the base terraria bosses by 12% in our mod"). Every number we set is the
	/// Expert one (D3 rule 0), so the 12% lands on vanilla's base life and contact damage and vanilla's own game-mode
	/// scaling carries it: Expert is +12% exactly, Classic and Master keep their ratios to it.
	/// <para>How (decompiled 1.4.4 <c>NPC.SetDefaults</c>): <c>NPCLoader.SetDefaults</c> runs before <c>defDamage =
	/// damage</c> and before <c>ScaleStats</c>, whose Expert tweaks and player scaling all multiply, so the boost rides
	/// every mode, every player count and every phase that rescales from <c>defDamage</c> (the Eye's second phase).
	/// Life is synced with the NPC; the stats are worked out the same on every side.</para>
	/// <para>The bosses' own projectiles carry fixed damage (<c>GetAttackDamage_ForProjectiles</c>), not the NPC's, so
	/// <see cref="VanillaBossProjectileScaling"/> boosts each hostile projectile a boosted boss part spawns.</para>
	/// <para>Scope: the main progression bosses and the parts that hit or take their damage (King Slime to Moon Lord,
	/// Deerclops and Queen Slime included); not their minions (Servants, Probes, Bees, the Hungry) nor event bosses.</para>
	/// <para>0.28.0 (user, 2026-12-08: "increase all bosses health by 8% (except worm bosses and moonlord)"): life takes <see
	/// cref="LifeExtra"/> more on top of <see cref="Boost"/> (x1.2096 of vanilla's), except the worms (the Eater of Worlds, the
	/// Destroyer) and Moon Lord's parts, which keep x1.12; damage stays at <see cref="Boost"/>. Cogpunk's own bosses carry the
	/// 8% in their Expert life.</para>
	/// <para>0.91.0 (user, 2026-12-29: "increase life and damage of all post skeletron bosses by 5%"): whoever comes after Skeletron takes <see cref="LateBoost"/> more, life and damage, on top of
	/// the rest: Deerclops (the wiki's order, and this mod's), the Wall of Flesh and all of Hardmode's, this time the Destroyer and Moon Lord, too. Cogpunk's own carry it in their numbers.</para>
	/// <para>0.102.0 (user, 2026-12-31: "increase health and damage for all bosses after horacio by 5%"): whoever comes after Horacio, who comes after Queen Slime and before the mechanical bosses, takes <see cref="LastBoost"/> more, life and damage, on top of all
	/// that: the mechanical bosses, Plantera, the Golem, Duke Fishron, the Empress of Light, the Lunatic Cultist and Moon Lord. Cogpunk's own (the Rat King, the Lethal Learning Mechanism, Bezorro, the Salamancer, the Fungimancer) carry it in
	/// their numbers.</para>
	/// </summary>
	public class VanillaBossScaling : GlobalNPC
	{
		public const float Boost = 1.12f;
		/// <summary>0.28.0: the extra life every boss gets, the worms and Moon Lord excepted (<see cref="NoExtraLife"/>).</summary>
		public const float LifeExtra = 1.08f;
		/// <summary>0.91.0: what the bosses after Skeletron have more, in life and in damage (<see cref="UpToSkeletron"/> are the others).</summary>
		public const float LateBoost = 1.05f;
		/// <summary>0.102.0: what the bosses after Horacio have more once again (<see cref="UpToHoracio"/> come before him).</summary>
		public const float LastBoost = 1.05f;

		private static readonly int[] BoostedTypes = {
			NPCID.KingSlime, NPCID.EyeofCthulhu, NPCID.EaterofWorldsHead, NPCID.EaterofWorldsBody, NPCID.EaterofWorldsTail,
			NPCID.BrainofCthulhu, NPCID.Creeper, NPCID.QueenBee, NPCID.SkeletronHead, NPCID.SkeletronHand, NPCID.Deerclops,
			NPCID.WallofFlesh, NPCID.WallofFleshEye, NPCID.QueenSlimeBoss, NPCID.Retinazer, NPCID.Spazmatism,
			NPCID.TheDestroyer, NPCID.TheDestroyerBody, NPCID.TheDestroyerTail, NPCID.SkeletronPrime, NPCID.PrimeCannon,
			NPCID.PrimeSaw, NPCID.PrimeVice, NPCID.PrimeLaser, NPCID.Plantera, NPCID.Golem, NPCID.GolemHead,
			NPCID.GolemFistLeft, NPCID.GolemFistRight, NPCID.GolemHeadFree, NPCID.DukeFishron, NPCID.HallowBoss,
			NPCID.CultistBoss, NPCID.CultistBossClone, NPCID.MoonLordCore, NPCID.MoonLordHead, NPCID.MoonLordHand,
			NPCID.MoonLordFreeEye,
		};

		/// <summary>The parts that keep x1.12 life (0.28.0): the worm bosses and Moon Lord.</summary>
		private static readonly int[] NoExtraLife = {
			NPCID.EaterofWorldsHead, NPCID.EaterofWorldsBody, NPCID.EaterofWorldsTail, NPCID.TheDestroyer, NPCID.TheDestroyerBody,
			NPCID.TheDestroyerTail, NPCID.MoonLordCore, NPCID.MoonLordHead, NPCID.MoonLordHand, NPCID.MoonLordFreeEye,
		};

		private static readonly int[] UpToSkeletron = {
			NPCID.KingSlime, NPCID.EyeofCthulhu, NPCID.EaterofWorldsHead, NPCID.EaterofWorldsBody, NPCID.EaterofWorldsTail,
			NPCID.BrainofCthulhu, NPCID.Creeper, NPCID.QueenBee, NPCID.SkeletronHead, NPCID.SkeletronHand,
		};

		/// <summary>After Skeletron, but before Horacio.</summary>
		private static readonly int[] UpToHoracio = { NPCID.Deerclops, NPCID.WallofFlesh, NPCID.WallofFleshEye, NPCID.QueenSlimeBoss };

		private static bool[] boosted, extraLife, late, last;

		/// <summary>True for a vanilla boss part this boost covers (any id is safe to ask).</summary>
		public static bool Boosts(int type) => boosted != null && type >= 0 && type < boosted.Length && boosted[type];

		public override void Load() {
			boosted = new bool[NPCID.Count];
			extraLife = new bool[NPCID.Count];
			late = new bool[NPCID.Count];
			last = new bool[NPCID.Count];
			foreach (int type in BoostedTypes) {
				boosted[type] = extraLife[type] = late[type] = last[type] = true;
			}
			foreach (int type in NoExtraLife) {
				extraLife[type] = false;
			}
			foreach (int type in UpToSkeletron) {
				late[type] = last[type] = false;
			}
			foreach (int type in UpToHoracio) {
				last[type] = false;
			}
		}

		public override void Unload() => boosted = extraLife = late = last = null;

		private static bool In(bool[] set, int type) => set != null && type >= 0 && type < set.Length && set[type];

		/// <summary>The damage multiplier of a boosted part: x1.12, x1.05 more after Skeletron, and x1.05 more after Horacio.</summary>
		public static float DamageBoost(int type) => Boost * (In(late, type) ? LateBoost : 1f) * (In(last, type) ? LastBoost : 1f);

		/// <summary>The life multiplier of a boosted part: as its damage, and x1.08 more unless it is a worm's or Moon Lord's.</summary>
		public static float LifeBoost(int type) => DamageBoost(type) * (In(extraLife, type) ? LifeExtra : 1f);

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => Boosts(entity.type);

		public override void SetDefaults(NPC npc) {
			npc.lifeMax = Math.Max(1, (int)Math.Round(npc.lifeMax * LifeBoost(npc.type)));
			npc.damage = (int)Math.Round(npc.damage * DamageBoost(npc.type));
		}
	}

	/// <summary>The hostile projectiles a <see cref="VanillaBossScaling"/> boss part spawns hit <see
	/// cref="VanillaBossScaling.DamageBoost"/> times as hard. Vanilla bosses spawn their attacks through
	/// <c>GetSpawnSource_ForProjectile</c> (an <see cref="EntitySource_Parent"/> naming the NPC), on the server or in
	/// singleplayer; <c>ProjectileLoader.OnSpawn</c> runs before <c>Projectile.NewProjectile</c> sends the projectile to
	/// the clients (decompiled), so they get the boosted damage. A projectile spawned by a projectile is left alone.</summary>
	public class VanillaBossProjectileScaling : GlobalProjectile
	{
		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && entity.hostile;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (projectile.damage > 0 && source is EntitySource_Parent { Entity: NPC npc } && VanillaBossScaling.Boosts(npc.type)) {
				projectile.damage = (int)Math.Round(projectile.damage * VanillaBossScaling.DamageBoost(npc.type));
			}
		}
	}
}
