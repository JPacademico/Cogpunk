using System;
using Cogpunk.Content.Research;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Summons
{
	/// <summary>
	/// The Builder node (0.41.0; user, 2026-12-15: "now mechanist can have summons aswell (that deal mechanist damage, and not summon
	/// damage, ad consume 1 steam per attack). For this add a new node to the mechanist bifurcation (the melee/ranged bifurcation)
	/// called "builder" that makes so the player summons deal mechanist damage instead of summon damage and all mechanist weapon aply
	/// tag effect (10% of the weapon damage) but the player only gains half of the minion slots from itens (so if an item gives +1
	/// minion slot it gives only +0.5 instead)"). Kept per player on every side, since research bits are synced:
	/// <list type="bullet">
	/// <item><see cref="Builder"/>, read by <see cref="MechanistSummons"/> (the summons' damage class, their steam, their halt);</item>
	/// <item><see cref="SummonsHeld"/>: a Builder who is overheated ("stop attacking when overheated"): the owner's own state, the
	/// <see cref="Overheat"/> buff for everyone else (vanilla syncs buffs);</item>
	/// <item>the minion slots: every slot over vanilla's 1 counts half (<see cref="ExactMinionSlots"/>); vanilla's cap is a whole
	/// number, so it is rounded up and <see cref="BuilderMinionSlots"/> trims to the exact half;</item>
	/// <item>the tag: a Mechanist weapon's hit (not a summon's) marks the enemy for <see cref="TagFraction"/> of the hit's damage
	/// for the Builder's own summons (<see cref="BuilderTag"/>) and points them at it, as a whip's hit does.</item>
	/// </list>
	/// </summary>
	public sealed class BuilderPlayer : ModPlayer
	{
		public const float TagFraction = 0.10f;          // "10% of the weapon damage"
		public const int TagTicks = 240;                 // vanilla's whip tag time (my call)
		public const int BaseMinions = 1;                // vanilla's own slot (Player.ResetEffects): not from an item, so not halved
		public const float BonusSlotShare = 0.5f;        // "if an item gives +1 minion slot it gives only +0.5 instead"

		/// <summary>The player has researched Builder (every side; refreshed every tick).</summary>
		public bool Builder { get; private set; }

		/// <summary>A Builder who is overheated: their summons stand still and don't attack (every side).</summary>
		public bool SummonsHeld { get; private set; }

		/// <summary>The minion slots this player really has: <c>maxMinions</c>, or for a Builder 1 + half of the rest.</summary>
		public float ExactMinionSlots { get; private set; } = BaseMinions;

		public override void ResetEffects() {
			Builder = Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Builder);
		}

		public override void UpdateDead() {
			SummonsHeld = false;
		}

		/// <summary>
		/// After every item and buff added its slots (decompiled <c>Player.Update</c>: buffs, equipment and set bonuses, then this
		/// hook; nothing in vanilla adds minion slots after it): the slots over vanilla's 1 count half. Vanilla compares minion slots
		/// with a whole number (decompiled <c>Projectile.Update</c> and <c>Player.FreeUpPetsAndMinions</c>), so an odd bonus is rounded
		/// up here and the half it can't hold is taken off by <see cref="BuilderMinionSlots"/>.
		/// </summary>
		public override void PostUpdateMiscEffects() {
			int bonus = Player.maxMinions - BaseMinions;
			if (!Builder || bonus <= 0) {
				ExactMinionSlots = Player.maxMinions;
				return;
			}
			ExactMinionSlots = BaseMinions + bonus * BonusSlotShare;
			Player.maxMinions = BaseMinions + (bonus + 1) / 2;
		}

		/// <summary>After the item check (an overheat can start in it) and before the projectiles update (decompiled
		/// <c>Main.DoUpdateInWorld</c>: players, then projectiles).</summary>
		public override void PostUpdate() {
			SummonsHeld = Builder && IsOverheated();
		}

		private bool IsOverheated() {
			return Player.whoAmI == Main.myPlayer ? Player.GetModPlayer<SteamPlayer>().Overheated : Player.HasBuff<Overheat>();
		}

		/// <summary>The owner's client (where vanilla works out a player's melee hit): a Mechanist weapon tags what it strikes.</summary>
		public override void OnHitNPCWithItem(Item item, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Builder && Player.whoAmI == Main.myPlayer && item.CountsAsClass<MechanistDamage>()) {
				Tag(target, hit);
			}
		}

		/// <summary>The owner's client: a Mechanist weapon's projectile tags what it strikes; a summon's never does (a Builder's summons
		/// deal Mechanist damage too).</summary>
		public override void OnHitNPCWithProj(Projectile proj, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Builder && Player.whoAmI == Main.myPlayer && proj.CountsAsClass<MechanistDamage>() && !MechanistSummons.IsSummonAttack(proj)) {
				Tag(target, hit);
			}
		}

		/// <summary>The tag is the hit's damage before defense and crits (<c>HitInfo.SourceDamage</c>) x <see cref="TagFraction"/>, at
		/// least 1; the summons turn to the tagged enemy as they do for a whip's (ExampleMod 1.4.4 <c>ExampleWhipProjectile</c>).</summary>
		private void Tag(NPC target, NPC.HitInfo hit) {
			if (target == null || !target.active || target.friendly) {
				return;
			}
			int damage = Math.Max(1, (int)Math.Round(hit.SourceDamage * TagFraction));
			BuilderTag.Apply(target, damage, TagTicks);
			Player.MinionAttackTargetNPC = target.whoAmI;
		}
	}
}
