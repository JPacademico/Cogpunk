using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	public readonly struct GunRecoilProfile
	{
		public readonly float KickBackPx;
		public readonly float KickUpRadians;
		public readonly int DurationTicks;

		public GunRecoilProfile(float kickBackPx, float kickUpRadians, int durationTicks) {
			KickBackPx = kickBackPx;
			KickUpRadians = kickUpRadians;
			DurationTicks = Math.Max(3, durationTicks);
		}
	}

	/// <summary>
	/// Reusable procedural recoil motion for Cogpunk firearms. Any gun registers a <see cref="GunRecoilProfile"/>
	/// in <c>SetStaticDefaults</c> via <see cref="GunRecoil.Register"/>; firing triggers a crisp axial kickback and
	/// upward barrel flip that eases seamlessly back onto the aim line before the next shot, driving both the held
	/// weapon sprite and the player's front composite arm.
	/// <para>0.17.0 (user: "the recoil animation ... is too exagerated (turning the weapon completely up 90°)"): the flip is
	/// an offset on <c>itemRotation</c>, and vanilla sets a gun's rotation once a shot, not every tick (decompiled
	/// <c>Player.ItemCheck_Shoot</c>), so adding the flip every tick piled up (0.25 rad x the curve over 13 ticks: about
	/// 70-90 degrees). Now the flip added in <c>UseStyle</c> is taken back off in <see cref="GunRecoilPlayer.PreUpdate"/>,
	/// before vanilla's next item check, unless something set a new rotation meanwhile (a new shot, a synced one); it never
	/// adds up. The registered kicks are smaller too (at most about 10 degrees).</para>
	/// </summary>
	public static class GunRecoil
	{
		private static readonly Dictionary<int, GunRecoilProfile> profiles = new();

		public static void Register(int itemType, float kickBackPx = 5f, float kickUpRadians = 0.25f, int durationTicks = 13) {
			if (itemType > 0) {
				profiles[itemType] = new GunRecoilProfile(kickBackPx, kickUpRadians, durationTicks);
			}
		}

		public static bool TryGet(int itemType, out GunRecoilProfile profile) => profiles.TryGetValue(itemType, out profile);

		public static void Trigger(Player player, int itemType) {
			if (Main.dedServ || player == null || !player.active || !profiles.TryGetValue(itemType, out GunRecoilProfile profile)) {
				return;
			}
			player.GetModPlayer<GunRecoilPlayer>().StartKick(itemType, profile);
		}

		internal static void Clear() => profiles.Clear();
	}

	public sealed class GunRecoilPlayer : ModPlayer
	{
		private int activeItemType;
		private int elapsedTicks;
		private int durationTicks;
		private float kickScale = 1f;
		private int lastItemTime;
		private float appliedRot;                                       // the flip added to itemRotation this tick
		private float rotationAfter;                                    // itemRotation as the flip left it

		/// <summary>Every player, before vanilla's item check: this tick's flip comes back off, so the next one starts from the
		/// aim again (when the rotation is still the one the flip left: a new shot's or a synced rotation is kept).</summary>
		public override void PreUpdate() {
			if (appliedRot != 0f) {
				if (Player.itemRotation == rotationAfter) {
					Player.itemRotation -= appliedRot;
				}
				appliedRot = 0f;
			}
		}

		/// <summary>Adds this tick's flip to the held gun's rotation (from <c>UseStyle</c>), remembered for <see cref="PreUpdate"/>.</summary>
		internal void ApplyFlip(float radians) {
			Player.itemRotation += radians;
			appliedRot += radians;
			rotationAfter = Player.itemRotation;
		}

		public override void Unload() {
			GunRecoil.Clear();
		}

		public void StartKick(int itemType, GunRecoilProfile profile) {
			// Rapid sub-shots (e.g. fanning the Sheriff's Revolver) stack a snappy fresh kick without teleporting.
			float carry = CurrentAmount() * 0.25f;
			activeItemType = itemType;
			elapsedTicks = 0;
			durationTicks = profile.DurationTicks;
			kickScale = Math.Min(1.22f, 1f + carry);
		}

		public float CurrentAmount() {
			if (durationTicks <= 0 || elapsedTicks >= durationTicks) {
				return 0f;
			}
			float u = Math.Clamp(elapsedTicks / (float)durationTicks, 0f, 1f);
			const float snapEnd = 0.18f;
			float curve;
			if (u < snapEnd) {
				float s = u / snapEnd;
				float inv = 1f - s;
				curve = 1f - inv * inv * inv;
			}
			else {
				float w = (u - snapEnd) / (1f - snapEnd);
				float inv = 1f - w;
				curve = inv * inv * (1f + 0.6f * w);
			}
			return float.IsFinite(curve) ? curve * kickScale : 0f;
		}

		public override void PostUpdate() {
			if (Main.dedServ) {
				return;
			}
			Item held = Player.HeldItem;
			if (held == null || held.IsAir || held.type != activeItemType && Player.itemAnimation <= 0) {
				durationTicks = 0;
				elapsedTicks = 0;
				lastItemTime = 0;
				return;
			}

			// Remote clients don't run owner Shoot(), so detect new shot starts from itemTime rising/resetting.
			if (Player.whoAmI != Main.myPlayer && Player.itemAnimation > 0 && GunRecoil.TryGet(held.type, out GunRecoilProfile remoteProfile)) {
				if (Player.itemTime > lastItemTime || (Player.itemTimeMax > 0 && Player.itemTime == Player.itemTimeMax - 1)) {
					StartKick(held.type, remoteProfile);
				}
			}
			lastItemTime = Player.itemTime;

			if (durationTicks > 0) {
				elapsedTicks++;
				if (elapsedTicks >= durationTicks) {
					durationTicks = 0;
					elapsedTicks = 0;
				}
			}
		}

		internal bool TryGetActiveKick(Item item, out GunRecoilProfile profile, out float amount) {
			profile = default;
			amount = 0f;
			if (Main.dedServ || item == null || item.type != activeItemType || Player.heldProj >= 0 || Player.itemAnimation <= 0) {
				return false;
			}
			if (!GunRecoil.TryGet(item.type, out profile)) {
				return false;
			}
			amount = CurrentAmount();
			return amount > 0.001f;
		}
	}

	public sealed class GunRecoilGlobalItem : GlobalItem
	{
		public override bool Shoot(Item item, Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			if (!Main.dedServ && GunRecoil.TryGet(item.type, out _)) {
				GunRecoil.Trigger(player, item.type);
			}
			return base.Shoot(item, player, source, position, velocity, type, damage, knockback);
		}

		public override void UseStyle(Item item, Player player, Rectangle heldItemFrame) {
			if (item.useStyle != ItemUseStyleID.Shoot) {
				return;
			}
			GunRecoilPlayer recoil = player.GetModPlayer<GunRecoilPlayer>();
			if (!recoil.TryGetActiveKick(item, out GunRecoilProfile profile, out float amount)) {
				return;
			}

			float trueAimAngle = player.itemRotation + (player.direction < 0 ? MathHelper.Pi : 0f);
			Vector2 aimDir = trueAimAngle.ToRotationVector2();
			if (!MathSafety.IsFinite(aimDir)) {
				aimDir = Vector2.UnitX * player.direction;
			}

			recoil.ApplyFlip(-player.direction * profile.KickUpRadians * amount);                     // undone before the next tick
			player.itemLocation -= aimDir * (profile.KickBackPx * amount);                            // vanilla re-places it every tick
			player.itemLocation.Y -= 1f * amount;
		}

		public override void UseItemFrame(Item item, Player player) {
			if (item.useStyle != ItemUseStyleID.Shoot) {
				return;
			}
			GunRecoilPlayer recoil = player.GetModPlayer<GunRecoilPlayer>();
			if (!recoil.TryGetActiveKick(item, out GunRecoilProfile profile, out float amount)) {
				return;
			}

			float armAngle = player.itemRotation + (player.direction < 0 ? MathHelper.Pi : 0f) - MathHelper.PiOver2;
			Player.CompositeArmStretchAmount stretch = amount > 0.45f
				? Player.CompositeArmStretchAmount.ThreeQuarters
				: Player.CompositeArmStretchAmount.Full;
			player.SetCompositeArmFront(true, stretch, armAngle);
		}
	}
}
