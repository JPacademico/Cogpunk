using Cogpunk.Content.Dungeon.Items;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Weapons
{
	/// <summary>
	/// A weapon whose right click is the parry below (<see cref="MetalWrenchPlayer"/>). None has it: the Metal
	/// Wrench lost it; the weapon that gets it declares this, calls <see cref="MetalWrenchPlayer.BeginSwing"/> from
	/// its <c>UseItem</c>, <see cref="WrenchParry.ApplyRiposte"/> from its <c>ModifyHitNPC</c> and <see
	/// cref="MetalWrenchPlayer.OnSwingHit"/> from its <c>OnHitNPC</c>, and pays <see
	/// cref="WrenchParry.ParrySteamCost"/> as an <see cref="ISteamSkill"/>.
	/// </summary>
	public interface IParryWeapon : IRightClickSkill
	{
	}

	/// <summary>The parry's numbers and who wields it.</summary>
	public static class WrenchParry
	{
		public const int ParryTicks = 60;
		public const int CooldownTicks = 180;
		public const float RiposteMultiplier = 2.5f;
		public const int RiposteBuffTicks = 18000;        // it waits for the next swing (5 min, then it fades)
		public const int SlowMotionTicks = 42;
		public const float SlowMotionSpeed = 0.2f;
		public const int ParrySteamCost = 10;

		/// <summary>How long nothing hurts them after a parry: less than after a hit (0.97.0, user: "bounces should give less imunity frames than getting hit. Parry aswell"; <see cref="Deflect"/>).</summary>
		public static int Immunity(Player player) => Deflect.Immunity(player);

		/// <summary>The held item parries: an <see cref="IParryWeapon"/>, or a Combinator product whose right click is one's
		/// (<see cref="RightClickOwner"/>).</summary>
		public static bool Wields(Player player) {
			if (player == null) {
				return false;
			}
			int type = RightClickOwner.TypeOf(player.HeldItem, player);
			return type > 0 && ItemLoader.GetItem(type) is IParryWeapon;
		}

		/// <summary>A riposte swing's hit: x<see cref="RiposteMultiplier"/>, plus the Spring Gloves' bonus for the parry's steam.</summary>
		public static void ApplyRiposte(Player player, ref NPC.HitModifiers modifiers) {
			MetalWrenchPlayer wrench = player.GetModPlayer<MetalWrenchPlayer>();
			if (!wrench.RiposteSwing) {
				return;
			}
			modifiers.SourceDamage *= RiposteMultiplier;
			float gloves = SpringGlovesPlayer.BonusFor(player, wrench.RiposteSteam);
			if (gloves > 0f) {
				modifiers.SourceDamage += gloves;
				modifiers.Knockback += gloves;
			}
		}
	}

	/// <summary>
	/// The parry and riposte, on the owning client. The state is the owner's; others see the guard projectile, the
	/// clash projectile and the two buffs (vanilla sends the local player's buff list whenever it changes,
	/// decompiled <c>Main</c>: <c>NetMessage.SendData(50)</c>).
	/// </summary>
	public sealed class MetalWrenchPlayer : ModPlayer
	{
		private const int ClashDistance = 22;           // the clash shows this far from the player towards the attacker

		private int guardTicks;
		private int guardProjectile = -1;
		private int guardSteam;

		/// <summary>The steam the parry behind the ready riposte took (after discounts): what the Spring Gloves count for the
		/// riposte swing (owner).</summary>
		public int RiposteSteam { get; private set; }

		/// <summary>The swing in progress carries the riposte (owner).</summary>
		public bool RiposteSwing { get; private set; }

		private bool riposteClashed;
		private bool riposteShown;

		public bool Guarding => guardTicks > 0;

		public override void PreUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				guardTicks = 0;
				return;
			}
			if (guardTicks > 0 && (Player.dead || Player.CCed || Player.noItems || !WrenchParry.Wields(Player))) {
				EndGuard();
			}
		}

		// Just before the item check, right where vanilla handles its own right-click features.
		public override bool PreItemCheck() {
			if (Player.whoAmI != Main.myPlayer || guardTicks > 0 || !WrenchParry.Wields(Player)) {
				return true;
			}
			bool rightClick = Player.controlUseTile && Main.mouseRightRelease && !Player.tileInteractionHappened && Player.releaseUseItem
				&& !Player.controlUseItem && !Player.mouseInterface && !Main.HoveringOverAnNPC && !Main.SmartInteractShowingGenuine;
			if (!rightClick || Player.itemAnimation > 0 || Player.CCed || Player.noItems || Player.dead || Player.HasBuff<WrenchParryCooldown>()) {
				return true;
			}
			Main.mouseRightRelease = false;                 // the click is used up, as vanilla does with its own
			if (!Player.GetModPlayer<SteamPlayer>().TryPayAttack(WrenchParry.ParrySteamCost, out guardSteam)) {
				return true;
			}
			guardTicks = WrenchParry.ParryTicks;
			guardProjectile = -1;
			if (SafeSpawn.TryNewProjectile(Player.GetSource_ItemUse(Player.HeldItem), Player.Center, Vector2.Zero,
				ModContent.ProjectileType<MetalWrenchGuard>(), 0, 0f, out Projectile guard, Player.whoAmI)) {
				guardProjectile = guard.whoAmI;
			}
			return true;
		}

		public override void PostItemCheck() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (RiposteSwing && Player.itemAnimation <= 0) {
				EndRiposte();                                 // the riposte swing is over, landed or not
			}
		}

		private void EndRiposte() {
			RiposteSwing = false;
			RiposteSteam = 0;
			riposteClashed = riposteShown = false;
			Player.ClearBuff(ModContent.BuffType<WrenchRiposteBuff>());
		}

		public override void PostUpdate() {
			if (Player.whoAmI == Main.myPlayer && guardTicks > 0 && --guardTicks == 0) {
				EndGuard();
			}
		}

		public override void UpdateDead() {
			guardTicks = 0;
			guardSteam = 0;
			RiposteSteam = 0;
			RiposteSwing = false;
			riposteClashed = riposteShown = false;
		}

		/// <summary>Owner: a swing starts (<see cref="MetalWrench.UseItem"/>); it carries the riposte if one is ready.</summary>
		public void BeginSwing() {
			if (RiposteSwing) {
				EndRiposte();                                 // autoswing began the next swing on the tick the riposte's ended: it is spent
			}
			if (Player.HasBuff<WrenchRiposteBuff>()) {
				RiposteSwing = true;
				riposteClashed = riposteShown = false;
			}
		}

		/// <summary>Owner (melee hits are the attacker's): the riposte's clash, once per swing, on a boss or mini-boss.</summary>
		public void OnSwingHit(NPC target) {
			if (!RiposteSwing || Player.whoAmI != Main.myPlayer) {
				return;
			}
			bool boss = !riposteClashed && CogpunkSets.IsBossOrMiniboss(target);
			if (!boss && riposteShown) {
				return;                                       // one clash a swing, plus the boss's
			}
			Vector2 at = target.Hitbox.ClosestPointInRect(Vector2.Lerp(Player.Center, target.Center, 0.5f));
			riposteShown = true;
			if (boss) {
				riposteClashed = true;
			}
			SafeSpawn.TryNewProjectile(Player.GetSource_ItemUse(Player.HeldItem), at, Vector2.Zero, ModContent.ProjectileType<MetalClash>(), 0, 0f,
				out _, Player.whoAmI, ai0: boss ? MetalClash.BossMode : MetalClash.HitMode);
		}

		public override bool FreeDodge(Player.HurtInfo info) {
			if (guardTicks <= 0 || !Parries(info.DamageSource, out Vector2 attacker)) {
				return false;
			}
			Vector2 toward = (attacker - Player.Center).SafeNormalize(Vector2.UnitX * Player.direction);
			SafeSpawn.TryNewProjectile(Player.GetSource_FromThis(), Player.Center + toward * ClashDistance, Vector2.Zero,
				ModContent.ProjectileType<MetalClash>(), 0, 0f, out _, Player.whoAmI, ai0: MetalClash.ParryMode);
			Player.SetImmuneTimeForAllTypes(WrenchParry.Immunity(Player));
			Player.AddBuff(ModContent.BuffType<WrenchRiposteBuff>(), WrenchParry.RiposteBuffTicks);
			RiposteSteam = guardSteam;
			EndGuard();
			return true;
		}

		/// <summary>An NPC's touch, a hostile projectile, or the ground under a fall (0.97.0, user: "fall damage should be able to be parryed"; decompiled <c>PlayerDeathReason.ByOther(0)</c>); out: where it came from. Indices
		/// validated.</summary>
		private bool Parries(PlayerDeathReason source, out Vector2 at) {
			at = Vector2.Zero;
			if (source == null) {
				return false;
			}
			if (source.SourceOtherIndex == 0) {
				at = Player.Center + new Vector2(0f, 60f * Player.gravDir);
				return true;
			}
			int npc = source.SourceNPCIndex;
			if (npc >= 0 && npc < Main.maxNPCs && Main.npc[npc].active) {
				at = Main.npc[npc].Center;
				return true;
			}
			int proj = source.SourceProjectileLocalIndex;
			if (proj >= 0 && proj < Main.maxProjectiles && Main.projectile[proj].active && Main.projectile[proj].hostile) {
				at = Main.projectile[proj].Center;
				return true;
			}
			return false;
		}

		/// <summary>Owner: the guard is over (parried or timed out): the cooldown starts and the guard pose goes.</summary>
		private void EndGuard() {
			guardTicks = 0;
			Player.AddBuff(ModContent.BuffType<WrenchParryCooldown>(), WrenchParry.CooldownTicks);
			int index = guardProjectile;
			guardProjectile = -1;
			if (index >= 0 && index < Main.maxProjectiles && Main.projectile[index].active && Main.projectile[index].owner == Player.whoAmI
				&& Main.projectile[index].type == ModContent.ProjectileType<MetalWrenchGuard>()) {
				Main.projectile[index].Kill();
			}
		}
	}
}
