using System;
using System.Reflection;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// How many times a projectile hit's on-hit effects count (0.40.0, user, of Star Platinum: "it should double all on hit effects
	/// not just the weak spot hit effects (as we will add more contact effect itens on the future)"). Content that makes a hit count
	/// more than once arms it from <c>ModifyHitByProjectile</c> on the shooter's client (<see cref="Arm"/>; Star Platinum's doubled
	/// weak-spot hit: 2), and every on-hit effect of that hit follows:
	/// <list type="bullet">
	/// <item><b>Debuffs</b>, whatever puts them on (vanilla's <c>StatusNPC</c>, flasks, the Magma Stone, the Deathsting, any
	/// <c>OnHitNPC</c> hook of Cogpunk's or another mod's): the target's debuff timers are noted when the hit is armed, and after every
	/// on-hit hook (<see cref="HitEffectsPlayer"/>: vanilla calls the projectile's <c>OnHitNPC</c>, the NPC's <c>OnHitByProjectile</c>,
	/// every player's <c>OnHitNPC</c> and then their <c>OnHitNPCWithProj</c>, decompiled <c>CombinedHooks.OnHitNPCWithProj</c> /
	/// <c>PlayerLoader.OnHitNPCWithProj</c>; tModLoader loads a mod's types by full name, so this <c>Cogpunk.Core</c> player's hook
	/// runs after every <c>Cogpunk.Content</c> one) each debuff the hit put on or refreshed is set to <see cref="Procs"/> times
	/// what the hit set it to, through vanilla's <c>AddBuff</c> (synced like any other). A buff whose <c>ReApply</c> stacks its time
	/// is left alone (adding the doubled time again would more than double it).</item>
	/// <item><b>Every other on-hit effect</b> (spawns, heals, stacks): it reads <see cref="Procs"/> and does itself that many times
	/// over (the Cacti Whip's spikes).</item>
	/// </list>
	/// Owner's client only (player projectiles' hits are judged there, decompiled <c>Projectile.Damage</c>); the arming lasts for
	/// that one hit, in that tick.
	/// </summary>
	public static class HitEffects
	{
		public const int MaxProcs = 4;
		public const int MaxTicks = short.MaxValue;          // NPC buff times travel as shorts (decompiled NetMessage 53/54)

		private static readonly int[] beforeType = new int[NPC.maxBuffs];
		private static readonly int[] beforeTime = new int[NPC.maxBuffs];
		private static bool[] stacking = Array.Empty<bool>();
		private static int armedShot = -1, armedIdentity, armedNpc = -1, armedProcs = 1;
		private static uint armedTick;

		/// <summary>The shooter's client, from <c>ModifyHitByProjectile</c>: <paramref name="shot"/>'s hit on <paramref name="target"/>
		/// counts <paramref name="procs"/> times (2 to <see cref="MaxProcs"/>; 1 or less arms nothing).</summary>
		public static void Arm(Projectile shot, NPC target, int procs) {
			if (procs <= 1 || shot == null || target == null || shot.owner != Main.myPlayer) {
				return;
			}
			armedShot = shot.whoAmI;
			armedIdentity = shot.identity;
			armedNpc = target.whoAmI;
			armedProcs = Math.Min(procs, MaxProcs);
			armedTick = Main.GameUpdateCount;
			for (int k = 0; k < NPC.maxBuffs; k++) {
				beforeType[k] = target.buffType[k];
				beforeTime[k] = target.buffTime[k];
			}
		}

		/// <summary>How many times <paramref name="shot"/>'s hit on <paramref name="target"/> counts (1 unless it was armed).</summary>
		public static int Procs(Projectile shot, NPC target) => IsArmed(shot, target) ? armedProcs : 1;

		private static bool IsArmed(Projectile shot, NPC target) =>
			armedShot >= 0 && shot != null && target != null && shot.whoAmI == armedShot && shot.identity == armedIdentity
			&& target.whoAmI == armedNpc && armedTick == Main.GameUpdateCount;

		/// <summary>After every on-hit hook of the armed hit: its debuffs run <see cref="Procs"/> times as long.</summary>
		internal static void Finish(Projectile shot, NPC target) {
			if (!IsArmed(shot, target)) {
				return;
			}
			int procs = armedProcs;
			armedShot = -1;
			if (!target.active || target.life <= 0) {
				return;
			}
			for (int k = 0; k < NPC.maxBuffs; k++) {
				int type = target.buffType[k];
				int time = target.buffTime[k];
				if (type <= 0 || time <= 0 || type < stacking.Length && stacking[type] || time <= TimeBefore(type)) {
					continue;                                    // none, a stacking buff, or not put on or refreshed by this hit
				}
				int want = (int)Math.Min(MaxTicks, (long)time * procs);
				if (want > time) {
					target.AddBuff(type, want);                  // vanilla's: the longer time wins, and it is sent
				}
			}
		}

		private static int TimeBefore(int type) {
			for (int k = 0; k < NPC.maxBuffs; k++) {
				if (beforeType[k] == type) {
					return beforeTime[k];
				}
			}
			return 0;
		}

		/// <summary>Load time: the modded buffs whose <c>ReApply(NPC, int, int)</c> is overridden (it may stack time).</summary>
		internal static void FindStackingBuffs() {
			stacking = new bool[BuffLoader.BuffCount];
			Type[] signature = { typeof(NPC), typeof(int), typeof(int) };
			for (int type = BuffID.Count; type < stacking.Length; type++) {
				ModBuff buff = BuffLoader.GetBuff(type);
				MethodInfo reApply = buff?.GetType().GetMethod(nameof(ModBuff.ReApply), signature);
				stacking[type] = reApply != null && reApply.DeclaringType != typeof(ModBuff);
			}
		}

		internal static void Clear() {
			stacking = Array.Empty<bool>();
			armedShot = -1;
		}
	}

	/// <summary>Finishes an armed hit after every other on-hit hook (<see cref="HitEffects"/>).</summary>
	public sealed class HitEffectsPlayer : ModPlayer
	{
		public override void OnHitNPCWithProj(Projectile proj, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Player.whoAmI == Main.myPlayer) {
				HitEffects.Finish(proj, target);
			}
		}
	}

	internal sealed class HitEffectsSystem : ModSystem
	{
		public override void PostSetupContent() => HitEffects.FindStackingBuffs();

		public override void Unload() => HitEffects.Clear();
	}
}
