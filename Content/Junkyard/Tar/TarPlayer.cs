using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Tar
{
	/// <summary>
	/// The Junkyard's tar hurts: a player whose hitbox is in water inside the Junkyard (all of it is drawn as tar
	/// there, see <see cref="TarWaterStyle"/>) gets <see cref="TarPlague"/>, and the plague deals <see
	/// cref="TickDamage"/> every <see cref="TickInterval"/> ticks, the way vanilla's damage-over-time debuffs do
	/// (decompiled <c>Player.UpdateLifeRegen</c>): life is subtracted on every side with a DoT number, positive
	/// regeneration stops, and only the owner kills the player, which syncs the death and the life total.
	/// </summary>
	public sealed class TarPlayer : ModPlayer
	{
		public const int TickDamage = 10;
		public const int TickInterval = 30;
		public const int LingerTicks = 40;              // a brief dip costs one tick, never two
		private const float TarTintR = 0.48f, TarTintG = 0.45f, TarTintB = 0.42f;
		private const int DripOneIn = 6;

		private static LocalizedText deathMessage;

		/// <summary>Set every tick by <see cref="TarPlague.Update"/>; read by the damage tick and the draw tint.</summary>
		public bool Plagued;

		private int tickTimer;

		public override void SetStaticDefaults() {
			deathMessage = Mod.GetLocalization("Junkyard.TarDeath");
		}

		public override void Unload() {
			deathMessage = null;
		}

		public override void ResetEffects() {
			Plagued = false;
		}

		// After the equip updates, so an item's buffImmune[TarPlague] (the future diving gear) is already set and AddBuff
		// refuses the buff. wet is last tick's collision result, like every vanilla wet check at this point.
		public override void PostUpdateMiscEffects() {
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.ghost) {
				return;
			}
			if (Player.wet && !Player.lavaWet && !Player.honeyWet && !Player.shimmerWet && JunkyardSystem.Contains(Player.Center)) {
				Player.AddBuff(ModContent.BuffType<TarPlague>(), LingerTicks);
			}
		}

		public override void UpdateBadLifeRegen() {
			if (!Plagued || Player.dead) {
				tickTimer = 0;
				return;
			}
			if (Player.lifeRegen > 0) {
				Player.lifeRegen = 0;
			}
			Player.lifeRegenTime = 0;
			if (GrabAttack.Holds(Player) || ++tickTimer < TickInterval) {      // a grab has them: it waits (0.88.0)
				return;
			}
			tickTimer = 0;
			int dealt = TickDamage * PoisonDose.Factor(Player);         // 0.40.0: a poison's dose
			Player.statLife -= dealt;
			CombatText.NewText(Player.Hitbox, CombatText.LifeRegen, dealt, dramatic: false, dot: true);
			if (Player.statLife <= 0 && Player.whoAmI == Main.myPlayer) {
				Player.KillMe(PlayerDeathReason.ByCustomReason(deathMessage.ToNetworkText(Player.name)), 10.0, 0);
			}
		}

		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			if (!Plagued) {
				return;
			}
			r *= TarTintR;
			g *= TarTintG;
			b *= TarTintB;
			if (drawInfo.shadow == 0f && !Main.gamePaused && Main.rand.NextBool(DripOneIn) && CogpunkClientConfig.RollEffect()) {
				Vector2 at = drawInfo.Position + new Vector2(Main.rand.NextFloat(Player.width), Main.rand.NextFloat(Player.height * 0.7f));
				if (SafeSpawn.TryNewDust(at, 2, 2, ModContent.DustType<TarSplash>(), out Dust drip)) {
					drip.velocity = new Vector2(Player.velocity.X * 0.2f, Main.rand.NextFloat(0.5f, 1.5f));
				}
			}
		}
	}
}
