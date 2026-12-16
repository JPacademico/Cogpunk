using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Items
{
	/// <summary>
	/// Deathsting (0.38.0, user, 2026-12-14: "add a new rare drop from cogscorpion called "deathsting" its an accessory that makes
	/// so all user attacks aply poison. but also it should be a material to craft two weapons"): the Cogscorpion's jade sting,
	/// 1 in <see cref="Coghaven.NPCs.Cogscorpion.DeathstingOdds"/>. Worn, every hit its wearer lands, of any class (melee,
	/// projectiles, minions, whips), poisons for <see cref="PoisonTicks"/> (<see cref="DeathstingPlayer"/>); it is also what the
	/// Stingwhip and the Stingspear are made from.
	/// </summary>
	public class Deathsting : CogpunkItem
	{
		public const int PoisonTicks = 300;               // my call: 5 s, the low end of vanilla's Flask of Poison (5-9 s)

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(PoisonTicks / 60);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 24;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
			Item.rare = ItemRarityID.Orange;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<DeathstingPlayer>().Worn = true;
		}
	}

	/// <summary>
	/// The Deathsting's work: <c>ModPlayer.OnHitNPC</c> runs for every hit the player deals, by an item or by a projectile of
	/// theirs (decompiled <c>PlayerLoader.OnHitNPCWithItem</c>/<c>OnHitNPCWithProj</c> call it first), on the client where the hit
	/// is worked out, the wearer's own; <c>NPC.AddBuff</c> there is sent to the server (vanilla's buff sync). An immune enemy
	/// refuses it as it refuses any poison. A poison that still has most of its time isn't laid again (<see cref="RefreshTicks"/>):
	/// a fast weapon or a swarm of minions doesn't send a buff message every hit.
	/// </summary>
	public sealed class DeathstingPlayer : ModPlayer
	{
		public const int RefreshTicks = 30;

		public bool Worn;

		public override void ResetEffects() {
			Worn = false;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Worn && Player.whoAmI == Main.myPlayer) {
				Poison(target, Deathsting.PoisonTicks);
			}
		}

		/// <summary>Poisons <paramref name="target"/> for <paramref name="ticks"/> unless it is already poisoned for nearly that long.</summary>
		public static void Poison(NPC target, int ticks) {
			if (!target.active || target.life <= 0 || target.friendly) {
				return;
			}
			int index = PoisonDose.ActiveBuffIndex(target, BuffID.Poisoned);
			if (index >= 0 && target.buffTime[index] > ticks - RefreshTicks) {
				return;
			}
			target.AddBuff(BuffID.Poisoned, ticks);
		}
	}
}
