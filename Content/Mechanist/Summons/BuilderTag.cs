using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Summons
{
	/// <summary>
	/// A Builder's tag on an enemy (0.41.0: "all mechanist weapon aply tag effect (10% of the weapon damage)"): the Builder's own
	/// summons hitting it deal <c>damage</c> more, scaled per projectile as vanilla scales a whip's tag
	/// (<c>ProjectileID.Sets.SummonTagDamageMultiplier</c>, decompiled <c>Projectile.Damage</c>), until it runs out
	/// (<see cref="BuilderPlayer.TagTicks"/> after the last tagging hit; the latest hit sets the value).
	/// <para>Kept on each client for its own player only, so nothing is synced: the tagging hit and a summon's hit are both worked
	/// out on their owner's client (vanilla: a player's melee hits and projectiles hit on their owner's client), and a value that
	/// depends on the hit can't ride a synced tag buff. A new enemy in the slot starts with fresh globals, so a tag never outlives its
	/// enemy.</para>
	/// </summary>
	public sealed class BuilderTag : GlobalNPC
	{
		private int damage;
		private uint until;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly && !entity.townNPC;

		/// <summary>The owner's client: tags <paramref name="npc"/> for <paramref name="ticks"/>.</summary>
		public static void Apply(NPC npc, int damage, int ticks) {
			if (damage > 0 && ticks > 0 && npc.TryGetGlobalNPC(out BuilderTag tag)) {
				tag.damage = damage;
				tag.until = Main.GameUpdateCount + (uint)ticks;
			}
		}

		public override void ModifyHitByProjectile(NPC npc, Projectile projectile, ref NPC.HitModifiers modifiers) {
			if (damage <= 0 || Main.GameUpdateCount >= until || projectile.owner != Main.myPlayer || projectile.npcProj || projectile.trap
				|| !MechanistSummons.IsSummonAttack(projectile)) {
				return;
			}
			int type = projectile.type;
			float scale = type > ProjectileID.None && type < ProjectileID.Sets.SummonTagDamageMultiplier.Length
				? ProjectileID.Sets.SummonTagDamageMultiplier[type] : 1f;
			modifiers.FlatBonusDamage += damage * scale;
		}
	}
}
