using System;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Weapons
{
	/// <summary>
	/// The cylinders of the guns that reload (the Sheriff's Revolver, the Bandit's Dream; was SheriffsRevolverPlayer,
	/// one cylinder the guns shared): every gun its own since 0.10.0 (user, 2026-12-02: "diferent guns are sharing the
	/// same bullet count, provide a optimized fix making the bullet count of each reloadable gun independent"). Kept on
	/// the player, not on the item, so putting a gun away and drawing it again changes nothing. A gun gets a slot when it
	/// <see cref="Register"/>s in its SetStaticDefaults; every player keeps a fixed array of cylinders, all zero being all
	/// full, so nothing is allocated while they turn.
	/// <para>Firing the last round swings the cylinder out: a full reload of <see cref="ReloadTicks"/> that runs to its end
	/// whatever the player holds and can't be cut short. A gun not fired for <see cref="AutoReloadDelay"/> ticks with
	/// rounds missing tops itself up, a round every <see cref="RoundTicks"/> (user, 2026-12-02: "should start reloading
	/// automatically after 1.5 seconds without firing if theres bullets missing. this is so the player does not need to
	/// allways empty before reloading"); it can fire meanwhile, which stops the top-up with the rounds it put in.</para>
	/// <para>The owner's alone (only the owner fires the shots): other clients' and the server's copies stay full, so their
	/// item checks never refuse a shot the owner made. A death leaves every cylinder full, as a respawn leaves full
	/// mana.</para>
	/// </summary>
	public sealed class GunCylinderPlayer : ModPlayer
	{
		public const int Chambers = 6;
		public const int ReloadTicks = 90;                        // the full reload, after the last round
		public const int RoundTicks = ReloadTicks / Chambers;     // a round going in, topping up
		public const int AutoReloadDelay = 90;                    // ticks without a shot before a gun tops itself up
		public const int MaxGuns = 8;

		private static readonly int[] Guns = new int[MaxGuns];
		private static int gunCount;

		private struct Cylinder
		{
			public int Spent;                                     // rounds fired since it was last full
			public int Reload;                                    // ticks left: of the full reload, or of a round topping up
			public int ReloadTotal;                               // duration of the active full reload
			public int Idle;                                      // ticks since its last shot (stops at AutoReloadDelay)
			public bool Locked;                                   // the full reload: no shot until it ends
		}

		/// <summary>Additive reload speed bonus (e.g. 0.25f = +25% reload speed from Law Vest), reset every tick.</summary>
		public float ReloadSpeedBonus;

		public int EffectiveReloadTicks => Math.Max(6, (int)MathF.Round(ReloadTicks / (1f + Math.Max(0f, ReloadSpeedBonus))));
		public int EffectiveRoundTicks => Math.Max(2, (int)MathF.Round(RoundTicks / (1f + Math.Max(0f, ReloadSpeedBonus))));

		private Cylinder[] cylinders = new Cylinder[MaxGuns];

		/// <summary>Load time, from a gun's SetStaticDefaults: gives the gun a cylinder of its own.</summary>
		public static void Register(int itemType) {
			if (SlotOf(itemType) >= 0) {
				return;
			}
			if (gunCount >= MaxGuns) {
				SafeLog.Warn("GunCylinderPlayer.Full", "No cylinder left for item {0}: raise GunCylinderPlayer.MaxGuns.", itemType);
				return;
			}
			Guns[gunCount++] = itemType;
		}

		/// <summary>The gun's cylinder slot, or -1 for an item without one.</summary>
		public static int SlotOf(int itemType) {
			for (int i = 0; i < gunCount; i++) {
				if (Guns[i] == itemType) {
					return i;
				}
			}
			return -1;
		}

		public override void Unload() {
			Array.Clear(Guns);
			gunCount = 0;
		}

		public override void ResetEffects() {
			ReloadSpeedBonus = 0f;
		}

		public override void Initialize() {
			cylinders = new Cylinder[MaxGuns];                    // every player its own (and all full)
			ReloadSpeedBonus = 0f;
		}

		/// <summary>Rounds left in this gun (0 through its full reload; a gun without a cylinder is always full).</summary>
		public int Rounds(int itemType) {
			int slot = SlotOf(itemType);
			return slot < 0 ? Chambers : Chambers - Math.Clamp(cylinders[slot].Spent, 0, Chambers);
		}

		/// <summary>The full reload is running: this gun can't fire.</summary>
		public bool Reloading(int itemType) {
			int slot = SlotOf(itemType);
			return slot >= 0 && cylinders[slot].Locked;
		}

		/// <summary>Rounds are going back in on their own (it can still fire).</summary>
		public bool ToppingUp(int itemType) {
			int slot = SlotOf(itemType);
			return slot >= 0 && !cylinders[slot].Locked && cylinders[slot].Spent > 0 && cylinders[slot].Idle >= AutoReloadDelay;
		}

		/// <summary>0.1 how far the full reload has gone (1 when it isn't reloading).</summary>
		public float ReloadProgress(int itemType) {
			int slot = SlotOf(itemType);
			if (slot < 0 || !cylinders[slot].Locked) {
				return 1f;
			}
			int total = Math.Max(1, cylinders[slot].ReloadTotal > 0 ? cylinders[slot].ReloadTotal : ReloadTicks);
			return Math.Clamp(1f - cylinders[slot].Reload / (float)total, 0f, 1f);
		}

		/// <summary>True if this gun can fire a round now.</summary>
		public bool CanFire(int itemType) => !Reloading(itemType) && Rounds(itemType) > 0;

		/// <summary>Owner: this gun fired a round. A top-up stops where it is; the last round starts the full reload.</summary>
		public void Fired(int itemType) {
			int slot = SlotOf(itemType);
			if (slot < 0) {
				return;
			}
			ref Cylinder c = ref cylinders[slot];
			if (c.Locked) {
				return;
			}
			c.Spent = Math.Min(Chambers, c.Spent + 1);
			c.Idle = 0;
			c.Reload = 0;                                         // a round half in goes back out
			if (c.Spent >= Chambers) {
				c.Locked = true;
				c.Reload = c.ReloadTotal = EffectiveReloadTicks;
				PlayLocal(SoundID.Unlock with { Pitch = -0.3f, Volume = 0.7f });   // the cylinder swings out
			}
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			int held = Player.HeldItem?.type ?? 0;
			for (int slot = 0; slot < gunCount; slot++) {
				ref Cylinder c = ref cylinders[slot];
				bool inHand = Guns[slot] == held;
				if (c.Locked) {
					int step = Math.Max(2, (c.ReloadTotal > 0 ? c.ReloadTotal : ReloadTicks) / Chambers);
					c.Reload--;
					if (c.Reload > 0 && c.Reload % step == step / 2) {
						PlayLocal(SoundID.MenuTick with { Pitch = -0.2f, Volume = 0.6f });   // a round in
					}
					if (c.Reload <= 0) {
						c = default;                              // full
						PlayLocal(SoundID.Unlock with { Pitch = 0.3f, Volume = 0.8f });     // snapped shut
					}
					continue;
				}
				if (c.Spent <= 0) {
					continue;
				}
				if (c.Idle < AutoReloadDelay) {
					c.Idle++;
					if (c.Idle == AutoReloadDelay && inHand) {
						PlayLocal(SoundID.Unlock with { Pitch = -0.3f, Volume = 0.45f });  // the gate opens
					}
					continue;
				}
				if (c.Reload <= 0) {
					c.Reload = EffectiveRoundTicks;               // the next round starts in
				}
				if (--c.Reload > 0) {
					continue;
				}
				c.Spent--;
				if (inHand) {
					PlayLocal(c.Spent > 0 ? SoundID.MenuTick with { Pitch = -0.2f, Volume = 0.6f } : SoundID.Unlock with { Pitch = 0.3f, Volume = 0.6f });
				}
				if (c.Spent <= 0) {
					c = default;                                  // full
				}
			}
		}

		public override void OnRespawn() {
			Array.Clear(cylinders);
		}

		private void PlayLocal(in SoundStyle sound) {
			if (!Main.dedServ && Player.whoAmI == Main.myPlayer) {
				SoundEngine.PlaySound(sound, Player.Center);
			}
		}
	}
}
