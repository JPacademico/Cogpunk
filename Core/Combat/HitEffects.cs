using System;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// How many times a projectile hit's on-hit effects count. Content that makes a hit count more than once arms it from
	/// <c>ModifyHitByProjectile</c> on the shooter's client (<see cref="Arm"/>; Star Platinum's doubled weak-spot hit: 2), and
	/// each on-hit effect that hit triggers reads <see cref="Procs"/> and applies itself that many times over (0.44.0, user: "it
	/// should not make so debuffs last twice as long it should only make so the on hit effects added to a projectile are added
	/// twice (like a "heal 3 on hit" or "deal 20% more damage on hit" or "aply a spike on the enemy on hit"). in the future i
	/// will add more on hit effects. also life steall should count as on hit but only if it isnt based on the damage done (so only
	/// if it is a fixed value per hit)"):
	/// <list type="bullet">
	/// <item><b>Counts</b>: an effect of a set size per hit: a heal of a fixed amount, a fixed life steal (the Jade Demon Glaive's
	/// 5, Jade Treatment's, the jade loong's), a damage bonus (the weak spot's own), spikes or shards thrown (the Cacti Whip's).
	/// A new on-hit effect multiplies by <see cref="Procs"/> (or <see cref="Times"/>).</item>
	/// <item><b>Doesn't count</b>: debuffs (their time is what the hit gives, once) and life steal that is a share of the damage
	/// dealt (vanilla's Vampire Knives and Spectre armor; it grows with the doubled damage already).</item>
	/// </list>
	/// Owner's client only (player projectiles' hits are judged there, decompiled <c>Projectile.Damage</c>); the arming lasts for
	/// that one hit, in that tick, and is let go after every on-hit hook (<see cref="HitEffectsPlayer"/>: vanilla calls the
	/// projectile's <c>OnHitNPC</c>, the NPC's <c>OnHitByProjectile</c>, every player's <c>OnHitNPC</c> and then their
	/// <c>OnHitNPCWithProj</c>, decompiled <c>CombinedHooks.OnHitNPCWithProj</c>; tModLoader loads a mod's types by full name, so
	/// this <c>Cogpunk.Core</c> player's hook runs after every <c>Cogpunk.Content</c> one).
	/// </summary>
	public static class HitEffects
	{
		public const int MaxProcs = 4;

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
		}

		/// <summary>How many times <paramref name="shot"/>'s hit on <paramref name="target"/> counts (1 unless it was armed).</summary>
		public static int Procs(Projectile shot, NPC target) => IsArmed(shot, target) ? armedProcs : 1;

		/// <summary><paramref name="amount"/> (a fixed heal, a count of spikes) times the hit's <see cref="Procs"/>; a null shot (a
		/// melee hit, a buff's tick) counts once.</summary>
		public static int Times(Projectile shot, NPC target, int amount) {
			long n = (long)amount * (shot == null ? 1 : Procs(shot, target));
			return (int)Math.Clamp(n, int.MinValue, int.MaxValue);
		}

		private static bool IsArmed(Projectile shot, NPC target) =>
			armedShot >= 0 && shot != null && target != null && shot.whoAmI == armedShot && shot.identity == armedIdentity
			&& target.whoAmI == armedNpc && armedTick == Main.GameUpdateCount;

		/// <summary>After every on-hit hook of the armed hit: let it go.</summary>
		internal static void Finish(Projectile shot, NPC target) {
			if (IsArmed(shot, target)) {
				armedShot = -1;
			}
		}

		internal static void Clear() {
			armedShot = -1;
		}
	}

	/// <summary>Lets an armed hit go after every other on-hit hook (<see cref="HitEffects"/>).</summary>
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
		public override void Unload() => HitEffects.Clear();
	}
}
