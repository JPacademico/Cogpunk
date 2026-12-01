using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.MechArmy.Minions
{
	/// <summary>
	/// The Alarm Head's bonus: +<see cref="MoveSpeedPerAlarm"/>% movement speed and +<see
	/// cref="AttackSpeedPerAlarm"/>% attack speed (all classes) for each friendly Alarmobô within <see
	/// cref="NPCs.AnnoyOTron.AlarmRange"/> of the player, whoever owns it; several stack.
	/// </summary>
	public sealed class AlarmPlayer : ModPlayer
	{
		public const int MoveSpeedPerAlarm = 20;
		public const int AttackSpeedPerAlarm = 10;

		private uint heardTick;
		private int heardCount;

		/// <summary>Alarmobôs in range as of the last projectile update (0 if none called in the last tick).</summary>
		public int Alarms => Main.GameUpdateCount - heardTick <= 1 ? heardCount : 0;

		/// <summary>An Alarmobô is within range of this player this tick.</summary>
		public void Hear() {
			uint now = Main.GameUpdateCount;
			if (heardTick != now) {
				heardTick = now;
				heardCount = 0;
			}
			heardCount++;
		}

		public override void PostUpdateEquips() {
			int alarms = Alarms;
			if (alarms <= 0) {
				return;
			}
			Player.moveSpeed += alarms * MoveSpeedPerAlarm / 100f;
			Player.GetAttackSpeed(DamageClass.Generic) += alarms * AttackSpeedPerAlarm / 100f;
		}
	}
}
