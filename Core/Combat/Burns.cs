using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Fire that goes on burning an enemy (0.86.0, user: "make so plants insects and slime enemies take more damage from fire burn effects (20%)"; 10% since 0.88.0). A burn is a debuff in <see
	/// cref="CogpunkSets.Burn"/>: vanilla's On Fire!, Hellfire, Cursed Inferno, Shadowflame and Daybreak. Frostburn and Frostbite are cold, not fire, and stay out.
	/// <list type="bullet">
	/// <item>Vanilla's burns take their extra here (<see cref="BurnsNPC"/>), a tenth of what each takes by itself (decompiled <c>NPC.UpdateNPC_BuffApplyDOTs</c>), oil in it included.</item>
	/// <item>A burn of Cogpunk's own would multiply its loss by <see cref="Factor"/> where it deals it, as the poisons do (<see cref="PoisonDose"/>).</item>
	/// <item>Whoever is wet burns a tenth less (0.90.0, <see cref="Elements.Wet"/>), so a slime in water burns like anybody else. On Fire! itself goes out in water, as in vanilla.</item>
	/// </list>
	/// </summary>
	public static class Burns
	{
		public const int WeaknessPercent = 10;
		public const float Weakness = 1f + WeaknessPercent / 100f;

		// decompiled NPC.UpdateNPC_BuffApplyDOTs: life regeneration, half a life a second each
		public const int OnFireRegen = 8, HellfireRegen = 30, CursedRegen = 48, ShadowflameRegen = 30, DaybreakRegen = 200, OiledRegen = 50;

		private const EnemyGroup Flammable = EnemyGroup.Plant | EnemyGroup.Insect | EnemyGroup.Slime;

		/// <summary>Whether it burns harder than others: plants, insects and slimes.</summary>
		public static bool BurnsWell(NPC npc) => !npc.friendly && CogpunkSets.Is(npc, Flammable);

		public static float Factor(NPC npc) => 1f + PercentMore(npc) / 100f;

		/// <summary>How many percent more of its life than others a burn takes from it: 10, 0 or -10.</summary>
		public static int PercentMore(NPC npc) => (BurnsWell(npc) ? WeaknessPercent : 0) - (Elements.Wet(npc) ? Elements.WetPercent : 0);

		/// <summary>What vanilla's burns take from its regeneration this tick, as vanilla counts them (0: it isn't burning).</summary>
		public static int Regen(NPC npc) {
			int loss = 0;
			if (npc.onFire) {
				loss += OnFireRegen;
			}
			if (npc.onFire3) {
				loss += HellfireRegen;
			}
			if (npc.onFire2) {
				loss += CursedRegen;
			}
			if (npc.shadowFlame) {
				loss += ShadowflameRegen;
			}
			if (npc.oiled && loss > 0) {
				loss += OiledRegen;
			}
			if (npc.daybreak) {
				int javelins = 0;                                              // each one stuck in it burns by itself
				foreach (Projectile p in Main.ActiveProjectiles) {
					if (p.type == ProjectileID.Daybreak && p.ai[0] == 1f && p.ai[1] == npc.whoAmI) {
						javelins++;
					}
				}
				loss += DaybreakRegen * System.Math.Max(1, javelins);
			}
			return loss;
		}
	}

	/// <summary>The tenth more on the enemies that burn well, the tenth less on whoever is wet. Every side works damage over time out, as vanilla does. A tenth of On Fire!'s 8 is no whole number: what
	/// is left over waits for the next tick, so in the end it is exactly a tenth.</summary>
	public sealed class BurnsNPC : GlobalNPC
	{
		private float owed;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && entity.lifeMax > 5 && !entity.friendly;

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			int burn = Burns.Regen(npc), more = burn > 0 ? Burns.PercentMore(npc) : 0;
			if (more == 0) {
				owed = 0f;
				return;
			}
			owed += burn * (more / 100f);
			int whole = (int)owed;                                              // towards zero, either way
			owed -= whole;
			npc.lifeRegen -= whole;
			if (more > 0 && !Main.dedServ && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
				Flare(npc);
			}
		}

		/// <summary>Clients: it goes up like tinder. A tall lick of whatever flame it burns with, over vanilla's own.</summary>
		private static void Flare(NPC npc) {
			int kind = npc.daybreak ? DustID.SolarFlare : npc.onFire2 ? DustID.CursedTorch : npc.shadowFlame ? DustID.Shadowflame : DustID.Torch;
			if (SafeSpawn.TryNewDust(npc.position - new Vector2(2f), npc.width + 4, npc.height + 4, kind, out Dust d, npc.velocity.X * 0.3f, -2.6f, 80)) {
				d.noGravity = true;
				d.velocity = new Vector2(d.velocity.X * 0.4f, -Main.rand.NextFloat(1.8f, 3.6f));
				d.scale = Main.rand.NextFloat(1.7f, 2.5f);
			}
		}
	}
}
