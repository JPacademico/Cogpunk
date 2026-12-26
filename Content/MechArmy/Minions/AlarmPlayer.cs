using System;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.MechArmy.Minions
{
	/// <summary>
	/// The Alarm Head's bonus: +<see cref="MoveSpeedPerAlarm"/>% movement speed and +<see
	/// cref="AttackSpeedPerAlarm"/>% attack speed (all classes) for each friendly Alarmobô within <see
	/// cref="NPCs.AnnoyOTron.AlarmRange"/> of the player, whoever owns it. Each aura scales with its summoner.
	/// </summary>
	public sealed class AlarmPlayer : ModPlayer
	{
		public const int MoveSpeedPerAlarm = 20;
		public const int AttackSpeedPerAlarm = 10;
		public const int MaxScalePercent = 25;

		private uint heardTick;
		private int heardCount;
		private int heardScalePercent;

		/// <summary>Alarmobôs in range as of the last projectile update (0 if none called in the last tick).</summary>
		public int Alarms => SlowMotion.Lately(heardTick, 1) ? heardCount : 0;

		private float Strength => Alarms > 0 ? heardCount + heardScalePercent / 100f : 0f;
		public float MovementPercent => Strength * MoveSpeedPerAlarm;
		public float AttackPercent => Strength * AttackSpeedPerAlarm;

		/// <summary>Additional aura strength from the summoner's damage multiplier, with diminishing returns.</summary>
		public static int ScalePercent(StatModifier summonDamage) {
			float summonDamageMultiplier = summonDamage.Additive * summonDamage.Multiplicative;
			if (float.IsNaN(summonDamageMultiplier) || summonDamageMultiplier <= 1f) {
				return 0;
			}
			return (int)MathF.Round(MaxScalePercent * (1f - 1f / summonDamageMultiplier));
		}

		/// <summary>An Alarmobô is within range of this player this tick.</summary>
		public void Hear(int scalePercent) {
			uint now = Main.GameUpdateCount;
			if (heardTick != now) {
				heardTick = now;
				heardCount = 0;
				heardScalePercent = 0;
			}
			heardCount++;
			heardScalePercent += Math.Clamp(scalePercent, 0, MaxScalePercent);
		}

		public override void PostUpdateEquips() {
			if (Alarms > 0) {
				Player.moveSpeed += MovementPercent / 100f;
				Player.GetAttackSpeed(DamageClass.Generic) += AttackPercent / 100f;
			}
		}
	}
}
