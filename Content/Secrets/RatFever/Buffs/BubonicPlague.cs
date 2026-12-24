using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.RatFever.Buffs
{
	/// <summary>
	/// Bubonic Plague (0.69.0, user: "rats from the rat fever should aply a new debuff called bubonic plague for 5 seconds that reduces attack
	/// speed by 20% and inhibits healing/regen"): every rat of the event gives it with everything that hits, its touch, its shots, the gas, and
	/// so does their king; a new hit starts its <see cref="Ticks"/> again. Attacks of every class are <see cref="AttackSlow"/> slower and nothing
	/// heals (<see cref="HealBlock"/>). The Nurse can cure it.
	/// <para>The only sickness of the rats since 0.70.0 (user: "it should replace the old rat fever debuff"): the Rat Fever debuff, which took 10
	/// life a second on top, is gone. What it did to enemies stays, in the plague's name: The Shitgun's droppings take <see
	/// cref="BubonicPlagueNPC.LifePerSecond"/> life a second and stop them healing. A poison (<see cref="CogpunkSets.Poison"/>) for that.</para>
	/// </summary>
	[LegacyName("RatFeverBuff")]
	public sealed class BubonicPlague : CogpunkBuff
	{
		public const int Ticks = 5 * 60;
		public const float AttackSlow = 0.20f;

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.pvpBuff[Type] = true;
			Main.buffNoSave[Type] = true;
			CogpunkSets.Poison[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			player.GetAttackSpeed(DamageClass.Generic) -= AttackSlow;
			HealBlock.Block(player);
			player.GetModPlayer<BubonicPlaguePlayer>().Plagued = true;
		}

		public override void Update(NPC npc, ref int buffIndex) {
			if (npc.TryGetGlobalNPC(out BubonicPlagueNPC plague)) {
				plague.Plagued = true;
			}
		}

		/// <summary>The hit player's own client (vanilla sends the buff from there).</summary>
		public static void Infect(Player target) {
			if (target.whoAmI == Main.myPlayer) {
				target.AddBuff(ModContent.BuffType<BubonicPlague>(), Ticks);
			}
		}

		public static void Infect(NPC target, int ticks) => target.AddBuff(ModContent.BuffType<BubonicPlague>(), ticks);

		/// <summary>Clients: one of the flies about the sick.</summary>
		internal static void Fly(Vector2 position, int width, int height) {
			if (SafeSpawn.TryNewDust(position - new Vector2(6f), width + 12, height, DustID.Wraith, out Dust fly)) {
				fly.velocity = Main.rand.NextVector2Circular(1.2f, 0.9f) + new Vector2(0f, -0.3f);
				fly.scale = Main.rand.NextFloat(0.5f, 0.8f);
				fly.noGravity = true;
			}
		}
	}

	/// <summary>How it shows on a player (clients): blackened skin, and flies about them.</summary>
	public sealed class BubonicPlaguePlayer : ModPlayer
	{
		internal bool Plagued;

		public override void ResetEffects() {
			Plagued = false;
		}

		public override void PostUpdate() {
			if (Plagued && !Main.dedServ && Main.rand.NextBool(11) && CogpunkClientConfig.RollEffect()) {
				BubonicPlague.Fly(Player.position, Player.width, Player.height);
			}
		}

		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			if (Plagued) {
				r *= 0.74f;
				g *= 0.68f;
				b *= 0.80f;
			}
		}
	}

	/// <summary>The plague on an enemy (vanilla's damage over time: <c>lifeRegen</c> counts half a life a second, decompiled
	/// <c>NPC.UpdateNPC_BuffApplyDOTs</c>).</summary>
	public sealed class BubonicPlagueNPC : GlobalNPC
	{
		public const int LifePerSecond = 24, DamageChunk = 6;

		internal bool Plagued;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly && entity.lifeMax > 5;

		public override void ResetEffects(NPC npc) {
			Plagued = false;
		}

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			if (!Plagued) {
				return;
			}
			if (npc.lifeRegen > 0) {
				npc.lifeRegen = 0;
			}
			npc.lifeRegen -= LifePerSecond * 2 * PoisonDose.Factor(npc);
			if (damage < DamageChunk) {
				damage = DamageChunk;
			}
		}

		public override void DrawEffects(NPC npc, ref Color drawColor) {
			if (!Plagued) {
				return;
			}
			drawColor = new Color((int)(drawColor.R * 0.74f), (int)(drawColor.G * 0.68f), (int)(drawColor.B * 0.80f), drawColor.A);
			if (!Main.gamePaused && Main.rand.NextBool(11) && CogpunkClientConfig.RollEffect()) {
				BubonicPlague.Fly(npc.position, npc.width, npc.height);
			}
		}
	}
}
