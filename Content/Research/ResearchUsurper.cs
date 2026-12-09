using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// "Usurper" (0.31.0; user, 2026-12-09: "add a node that reveals after killing queen bee (globaly) called "Usurper" that costs
	/// 2 knowledge points and makes so every second while in combat the player generates a small bee to attack enemies (same bee
	/// of the bee gun, but just one per second), the bee should deal 11 base damage and scale with any damage type (so every
	/// class can use)").
	/// <list type="bullet">
	/// <item><b>In combat</b> (my reading): the player hit an enemy, or was hit by one, in the last <see
	/// cref="ResearchNodes.UsurperCombatTicks"/> ticks. The bees' own hits don't count, so they never keep a fight going on
	/// their own; nor do critters, friendly NPCs, statue spawns or dummies.</item>
	/// <item><b>The bee</b>: vanilla's own small bee (<c>ProjectileID.Bee</c>, the Bee Gun's), one every <see
	/// cref="ResearchNodes.UsurperIntervalTicks"/> ticks of combat, the first as the fight starts.</item>
	/// <item><b>Any damage type</b>: <see cref="ResearchNodes.UsurperBeeDamage"/> scaled by the player's strongest class (every
	/// loaded damage class, other mods' included, compared by what it makes of the base), its crit chance and armor
	/// penetration with it; the bee is turned to the generic class on the owner, where vanilla works out its hits (vanilla's bee
	/// has no class of its own, so it couldn't crit).</item>
	/// </list>
	/// D2: hits and hurts are seen on the player's own client, so the clock and the spawns run there; the bee is a player
	/// projectile (<see cref="SafeSpawn"/> on the owner, synced by vanilla). D0: each attempt consumes the cooldown, even
	/// when the projectile array is nearly full.
	/// </summary>
	public sealed class UsurperPlayer : ModPlayer
	{
		/// <summary>The bees' spawn context (<see cref="UsurperBee"/> tells them from the Bee Gun's by it).</summary>
		public const string SourceContext = "Cogpunk:Usurper";

		private int combatTicks;                       // owner: combat left
		private int beeTicks;                          // owner: ticks to the next bee

		public override void OnHitNPCWithItem(Item item, NPC target, NPC.HitInfo hit, int damageDone) => Engaged(target);

		public override void OnHitNPCWithProj(Projectile proj, NPC target, NPC.HitInfo hit, int damageDone) {
			if (!UsurperBee.Is(proj)) {
				Engaged(target);
			}
		}

		public override void OnHitByNPC(NPC npc, Player.HurtInfo hurtInfo) => Fight();

		public override void OnHitByProjectile(Projectile proj, Player.HurtInfo hurtInfo) => Fight();

		private void Engaged(NPC target) {
			if (target != null && !target.friendly && !target.CountsAsACritter && !target.immortal && !target.SpawnedFromStatue && target.lifeMax > 5) {
				Fight();
			}
		}

		private void Fight() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (combatTicks <= 0) {
				beeTicks = 0;                              // a fight starting: the first bee at once
			}
			combatTicks = ResearchNodes.UsurperCombatTicks;
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || combatTicks <= 0) {
				return;
			}
			combatTicks--;
			if (Player.dead || !Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Usurper) || --beeTicks > 0) {
				return;
			}
			beeTicks = ResearchNodes.UsurperIntervalTicks;
			Release();
		}

		public override void OnRespawn() {
			combatTicks = 0;
		}

		/// <summary>The owner: one bee out of the player, its damage, crit and armor penetration from the strongest class.</summary>
		private void Release() {
			DamageClass best = Strongest(Player, ResearchNodes.UsurperBeeDamage, out int damage);
			Vector2 velocity = new(Main.rand.NextFloat(-2f, 2f), Main.rand.NextFloat(-2.5f, -1f));
			if (!SafeSpawn.TryNewProjectile(Player.GetSource_Misc(SourceContext), Player.Center, velocity, ProjectileID.Bee, damage, 0f,
				out Projectile bee, Player.whoAmI)) {
				return;
			}
			bee.DamageType = DamageClass.Generic;          // standard crits; set on the owner, where its hits are worked out
			bee.CritChance = (int)Player.GetTotalCritChance(best);
			bee.ArmorPenetration = (int)Player.GetTotalArmorPenetration(best);
		}

		/// <summary>The damage class that makes the most of <paramref name="baseDamage"/> for <paramref name="player"/> (every loaded
		/// class but the classless default; the generic class when none beats it), and what it makes of it.</summary>
		public static DamageClass Strongest(Player player, int baseDamage, out int damage) {
			DamageClass best = DamageClass.Generic;
			float most = player.GetTotalDamage(DamageClass.Generic).ApplyTo(baseDamage);
			for (int i = 0; i < DamageClassLoader.DamageClassCount; i++) {
				DamageClass c = DamageClassLoader.GetDamageClass(i);
				if (c == null || c == DamageClass.Default) {
					continue;
				}
				float value = player.GetTotalDamage(c).ApplyTo(baseDamage);
				if (float.IsFinite(value) && value > most) {
					most = value;
					best = c;
				}
			}
			damage = float.IsFinite(most) ? System.Math.Max(1, (int)most) : baseDamage;
			return best;
		}
	}

	/// <summary>Marks vanilla's bees that <see cref="UsurperPlayer"/> sent (by their spawn context), on the owner's client, so their
	/// hits don't count as the player's fighting. Only on bees (<see cref="AppliesToEntity"/>).</summary>
	public sealed class UsurperBee : GlobalProjectile
	{
		private bool usurper;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => entity.type == ProjectileID.Bee;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			usurper = source is EntitySource_Misc { Context: UsurperPlayer.SourceContext };
		}

		public static bool Is(Projectile projectile) {
			return projectile != null && projectile.type == ProjectileID.Bee && projectile.TryGetGlobalProjectile(out UsurperBee bee) && bee.usurper;
		}
	}
}
