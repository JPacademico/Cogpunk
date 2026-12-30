using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Sludge
{
	/// <summary>
	/// Corrosive Stain (0.75.0, user: "should aply an effect called "corrosive stain" that deals 5 damage every 0.5 seconds and reduces armor by 80% and lasts
	/// 5 seconds"): given by the facility's sludge, by the irradiated zombies' heads and by the Salamancer's; each new touch starts its <see
	/// cref="Ticks"/> again. The armor counts for a fifth, and exactly <see cref="Bite"/> life goes every <see cref="Every"/> ticks, whatever the armor;
	/// as under vanilla's burns and poisons no life comes back by itself meanwhile.
	/// </summary>
	public class CorrosiveStain : CogpunkBuff
	{
		public const int Ticks = 5 * 60, Bite = 5, Every = 30;
		public const float ArmorLost = 0.80f;

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.pvpBuff[Type] = true;
			Main.buffNoSave[Type] = true;
			Core.Combat.DebuffOrigin.From(Type, CorrosiveStainPlayer.InSludge);      // the sludge's own; a zombie's is an attack
		}

		public override void Update(Player player, ref int buffIndex) {
			player.GetModPlayer<CorrosiveStainPlayer>().Stained = true;
			player.statDefense *= 1f - ArmorLost;
		}

		/// <summary>The stained player's own client (vanilla sends the buff from there).</summary>
		public static void Give(Player target) {
			if (target.whoAmI == Main.myPlayer && !target.dead) {
				target.AddBuff(ModContent.BuffType<CorrosiveStain>(), Ticks);
			}
		}
	}

	public sealed class CorrosiveStainPlayer : ModPlayer
	{
		private int clock;

		internal bool Stained;

		public override void ResetEffects() {
			Stained = false;
		}

		public override void UpdateDead() {
			clock = 0;
		}

		internal static bool InSludge(Player player) => player.wet && !player.lavaWet && !player.honeyWet && !player.shimmerWet && FacilitySystem.Contains(player.Center);

		/// <summary>In the facility's sludge: stained, and stained anew for as long as they are in it.</summary>
		public override void PreUpdateBuffs() {
			if (Player.whoAmI == Main.myPlayer && InSludge(Player)) {
				CorrosiveStain.Give(Player);
			}
		}

		public override void UpdateBadLifeRegen() {
			if (Stained) {
				Player.lifeRegen = Math.Min(Player.lifeRegen, 0);
				Player.lifeRegenTime = 0f;
			}
		}

		/// <summary>Its bite: worked out on the player's own client, which owns their life; everyone else sees the number and the life it sends.</summary>
		public override void PostUpdateMiscEffects() {
			if (!Stained) {
				clock = 0;
				return;
			}
			if (GrabAttack.Holds(Player) && !NPCs.Blob.Holding(Player.whoAmI, out _)) {
				return;                                                  // a grab has them: it waits. In the Blob it is part of being eaten
			}
			if (++clock < CorrosiveStain.Every) {
				return;
			}
			clock = 0;
			if (!Main.dedServ) {
				CombatText.NewText(Player.Hitbox, CombatText.LifeRegen, CorrosiveStain.Bite, dramatic: false, dot: true);
			}
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			Player.statLife -= CorrosiveStain.Bite;
			if (Player.statLife <= 0) {
				Player.statLife = 0;
				Player.KillMe(PlayerDeathReason.ByCustomReason(NetworkText.FromKey("Mods.Cogpunk.DisposalFacility.DeathStain", Player.name)), 10.0, 0);
			}
		}

		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			if (!Stained) {
				return;
			}
			r *= 0.72f;
			b *= 0.62f;
			if (drawInfo.shadow == 0f && Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(Player.position + new Vector2(Main.rand.Next(Player.width), Main.rand.Next(Player.height)), new Vector2(Player.velocity.X * 0.3f, Main.rand.NextFloat(0.2f, 0.9f)));
			}
		}
	}
}
