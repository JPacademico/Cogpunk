using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Buffs
{
	/// <summary>
	/// Tetanus, on enemies (from the <see cref="Weapons.Tetanus"/> lance) and, on players: whoever has it takes <see
	/// cref="DamageTakenPercent"/>% more damage from every source while it lasts. Applied with <c>AddBuff</c> on the
	/// side that lands the hit; vanilla syncs both kinds of buff (ExampleMod 1.4.4 <c>ExampleDefenseDebuff</c>). The
	/// multiplier: <see cref="TetanusGlobalNPC"/> and <see cref="TetanusPlayer"/>; rust flakes drip off whoever has
	/// it (clients only). The <see cref="Items.TetanusShot"/> makes a player immune. No machine can have it (0.85.0, user: "mech enemies
	/// should be imune to tetanus"; <see cref="EnemyImmunities"/>).
	/// </summary>
	public class TetanusDebuff : CogpunkBuff
	{
		public const int DamageTakenPercent = 10;
		public const float DamageTakenMultiplier = 1f + DamageTakenPercent / 100f;

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.pvpBuff[Type] = false;
			Main.buffNoSave[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			if (!Main.dedServ && Main.rand.NextBool(8) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(player.position, player.width, player.height, DustID.Copper, out Dust d, 0f, 1f, 0, default, 0.7f)) {
				d.velocity *= 0.3f;
			}
		}

		public override void Update(NPC npc, ref int buffIndex) {
			if (!Main.dedServ && Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, DustID.Copper, out Dust d, 0f, 1f, 0, default, 0.8f)) {
				d.velocity *= 0.3f;
			}
		}
	}

	/// <summary>
	/// +10% damage taken under <see cref="TetanusDebuff"/> (ExampleMod 1.4.4 <c>DamageModificationGlobalNPC</c>).
	/// Runs per hit, not per tick, on the side that computes the hit; <c>HasBuff</c> is a scan of at most the NPC's
	/// 20 buff slots, so no per-entity state is needed.
	/// </summary>
	public sealed class TetanusGlobalNPC : GlobalNPC
	{
		// Any NPC can be hit by the lance, so this can't be narrowed by type; it holds no per-entity data.
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => true;

		public override void ModifyIncomingHit(NPC npc, ref NPC.HitModifiers modifiers) {
			if (npc.HasBuff<TetanusDebuff>()) {
				modifiers.FinalDamage *= TetanusDebuff.DamageTakenMultiplier;
			}
		}
	}

	/// <summary>+<see cref="TetanusDebuff.DamageTakenPercent"/>% damage taken by a player with Tetanus.</summary>
	public sealed class TetanusPlayer : ModPlayer
	{
		public override void ModifyHurt(ref Player.HurtModifiers modifiers) {
			if (Player.HasBuff<TetanusDebuff>()) {
				modifiers.FinalDamage *= TetanusDebuff.DamageTakenMultiplier;
			}
		}
	}

	/// <summary>
	/// The machines that give Tetanus on touch: the Mech Army's robots (Annoy-o-Tron, Boombot, the Jaeger, the Mech
	/// Walker, the Rogue Mice Bot), Westworld's (the Brass Bandit, the Dinamitrom, the Mechanical Bull, the Sheriff)
	/// and the Junkyard's (the Rust Collector and Trash-Tr0m), and since 0.58.0 every Cog Cultist; since 0.17.0 (user: "make so all mech enemies aply tetanus
	/// on contact (not on projectyles, unless its a rusted cog)") every enemy in <see cref="CogpunkSets.Mechanical"/> as well
	/// (Cogpunk's machines and vanilla's: the mechanical bosses and their parts and Probes, the Martians' machines, the Elf
	/// Copter, the Deadly Sphere). Their contact hit gives the player <see cref="TouchTicks"/> ticks of Tetanus; their
	/// projectiles don't, unless they are rusted cogs (<see cref="RustedCogTetanus"/>).
	/// </summary>
	public sealed class TetanusContactNPC : GlobalNPC
	{
		public const int TouchTicks = 240;
		private static bool[] gives;

		public override void SetStaticDefaults() {
			gives = new bool[NPCLoader.NPCCount];
			int[] types = {
				ModContent.NPCType<MechArmy.NPCs.AnnoyOTron>(), ModContent.NPCType<MechArmy.NPCs.Boombot>(), ModContent.NPCType<MechArmy.NPCs.Jaeger>(),
				ModContent.NPCType<MechArmy.NPCs.MechWalker>(), ModContent.NPCType<MechArmy.NPCs.RogueMiceBot>(),
				ModContent.NPCType<OldBrassTown.NPCs.BrassBandit>(), ModContent.NPCType<OldBrassTown.NPCs.Dinamitrom>(),
				ModContent.NPCType<OldBrassTown.NPCs.MechanicalBull>(), ModContent.NPCType<OldBrassTown.NPCs.Sheriff>(),
				ModContent.NPCType<Junkyard.NPCs.RustCollector>(), ModContent.NPCType<TrashTr0m>(),
				// every Cog Cultist (0.58.0, user: "all cultists should aply tetanus"); their arrows and spirit cogs give it too
				ModContent.NPCType<CogCultists.NPCs.CogCultist>(), ModContent.NPCType<CogCultists.NPCs.CogCultistMage>(),
				ModContent.NPCType<CogCultists.NPCs.CogCultistArcher>(), ModContent.NPCType<CogCultists.NPCs.CogCultistAssassin>(),
			};
			foreach (int t in types) {
				if (t > 0 && t < gives.Length) {
					gives[t] = true;
				}
			}
		}

		public override void Unload() {
			gives = null;
		}

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) {
			return lateInstantiation && entity.type > NPCID.None && !entity.friendly
				&& ((gives != null && entity.type < gives.Length && gives[entity.type]) || CogpunkSets.IsMechanical(entity));
		}

		public override void OnHitPlayer(NPC npc, Player target, Player.HurtInfo hurtInfo) {
			if (target.whoAmI == Main.myPlayer && Core.Combat.Elements.Striking == Core.Combat.HitElement.None) {      // a current (a grab's) is no rusty touch
				target.AddBuff(ModContent.BuffType<TetanusDebuff>(), TouchTicks);
			}
		}
	}

	/// <summary>
	/// Every rusted cog gives Tetanus (0.17.0, user: "make so every rusted cog projectile should aply tetanus"): a player's
	/// cog (the Scrap armor's, the Cog-launcher's, the Bag of Cogs', and since 0.85.0 every cog of the Enchanted Cog's weapons, which
	/// are not rusted: user, "all of the cogs shoot by them should aply tetanus") to the enemy it hits for <see cref="EnemyTicks"/> ticks
	/// (the owner's client, where vanilla works out the hit; <c>NPC.AddBuff</c> sends it), an enemy's cog (Trash-Tr0m's, the
	/// elites' bouncing cogs) to the player it hits for <see cref="TetanusContactNPC.TouchTicks"/> (that player's own
	/// client). Which projectiles are cogs: <see cref="CogpunkSets.RustedCog"/>.
	/// </summary>
	public sealed class RustedCogTetanus : GlobalProjectile
	{
		public const int EnemyTicks = Weapons.Tetanus.DebuffTicks;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && CogpunkSets.IsRustedCog(entity.type);

		public override void OnHitNPC(Projectile projectile, NPC target, NPC.HitInfo hit, int damageDone) {
			if (projectile.owner == Main.myPlayer && target.active) {
				target.AddBuff(ModContent.BuffType<TetanusDebuff>(), EnemyTicks);
			}
		}

		public override void OnHitPlayer(Projectile projectile, Player target, Player.HurtInfo info) {
			if (target.whoAmI == Main.myPlayer) {
				target.AddBuff(ModContent.BuffType<TetanusDebuff>(), TetanusContactNPC.TouchTicks);
			}
		}
	}
}
