using Cogpunk.Content.Research;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Mechanist
{
	/// <summary>
	/// Steam dash learned through the <see cref="ResearchNodes.SteamDash"/> skill.
	/// <para>0.40.0 (user: "the steam dash should now dont cost steam but have a cooldown of 5 seconds. make so it gives i frames and
	/// can go through projectiles and enemies (the eye frames end before the ending of the dash, so it isnt broken)"): free, <see
	/// cref="CooldownTicks"/> between dashes, and for its first <see cref="IFrameTicks"/> of <see cref="DashTicks"/> ticks no enemy
	/// and no projectile can hit its user (<see cref="CanBeHitByNPC"/>, <see cref="CanBeHitByProjectile"/>), so it passes through
	/// bodies and shots; its last ticks are open again, and a body met then hits and ends it (<see cref="OnHitByNPC"/>). It still
	/// refuses while the boiler is overheated (the overheat's own penalty).</para>
	/// <para>Contact and hostile projectiles are checked on the hit player's own client (decompiled <c>Player.Update</c> and
	/// <c>Projectile.Damage</c>), so the i-frames need no sync.</para>
	/// </summary>
	public sealed class SteamDashPlayer : ModPlayer
	{
		private const string LegacyManualKey = "CogpunkerManual";
		public const int SkillSteamMax = 5;
		public const int CooldownTicks = 300;             // 0.40.0 (user): "a cooldown of 5 seconds" (was 4 s and 5 steam)
		public const int DashTicks = 12;
		public const int IFrameTicks = 8;                 // 0.40.0: the first 8 of the 12 ticks ("the eye frames end before the ending of the dash")
		public const int DashDistance = 164;              // 12 ticks at the old 15 px/tick, minus one 16 px tile
		public const float DashSpeed = DashDistance / (float)DashTicks;
		public const float EndSpeedFactor = 0.55f;        // the speed it keeps when the burst ends
		private const float LevelDashFallSpeed = 0.01f;
		public const int DoubleTapWindow = 15;            // ticks (ExampleDashPlayer)
		private const int TapRight = 2, TapLeft = 3;      // doubleTapCardinalTimer indices

		private bool HasSteamDash => Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.SteamDash);

		/// <summary>Ticks left in the dash (every client: drives the looks; the owner also moves).</summary>
		public int DashTimer { get; private set; }
		private Vector2 dashDirection = Vector2.UnitX;
		public int Cooldown { get; private set; }

		private int iFrames;
		private int clickTimer;
		private bool doubleTapped;
		private bool keyPressed;
		private bool legacyManualRead;

		public override void SaveData(TagCompound tag) {
			if (legacyManualRead) {
				tag[LegacyManualKey] = true;
			}
		}

		public override void LoadData(TagCompound tag) {
			legacyManualRead = tag.GetBool(LegacyManualKey);
		}

		public override void OnEnterWorld() {
			if (legacyManualRead && Player.whoAmI == Main.myPlayer && !HasSteamDash) {
				Player.GetModPlayer<ResearchPlayer>().RestoreLegacySteamDash();
			}
		}

		public override void ResetEffects() {
			doubleTapped = Player.whoAmI == Main.myPlayer
				&& ((Player.controlRight && Player.releaseRight && Player.doubleTapCardinalTimer[TapRight] < DoubleTapWindow)
					|| (Player.controlLeft && Player.releaseLeft && Player.doubleTapCardinalTimer[TapLeft] < DoubleTapWindow));
		}

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (SteamDashSystem.Keybind?.JustPressed == true) {
				keyPressed = true;
			}
		}

		public override void PreUpdateMovement() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			bool wantDash = keyPressed || (doubleTapped && Player.dashType == 0 && !Player.setSolar);
			keyPressed = false;
			if (DashTimer > 0) {
				ApplyDashVelocity();
				return;
			}
			if (clickTimer > 0) {
				clickTimer--;
			}
			if (!HasSteamDash || Cooldown > 0 || clickTimer > 0 || Player.dead || Player.CCed || Player.mount.Active || Player.pulley || Player.grappling[0] >= 0) {
				return;
			}
			if (!wantDash) {
				return;
			}
			if (Player.GetModPlayer<SteamPlayer>().Overheated) {
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, Player.Center);   // a dry click: the boiler is overheated
				}
				clickTimer = 20;                             // no click spam
				return;
			}
			Vector2 facing = new(Player.direction < 0 ? -1f : 1f, 0f);
			Vector2 aim = (Main.MouseWorld - Player.MountedCenter).SafeNormalize(facing);
			StartDash(aim);
			ApplyDashVelocity();
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<SteamDashPacket>().Send(Player.whoAmI, aim);
			}
		}

		private void ApplyDashVelocity() {
			Player.velocity = dashDirection * DashSpeed;
			// Vanilla refills wings and rockets at zero vertical speed. A tiny fall keeps a level air dash airborne
			// while tile collision still stops it and restores flight normally on a real landing.
			if (Player.velocity.Y == 0f) {
				Player.velocity.Y = LevelDashFallSpeed * Player.gravDir;
			}
			Player.fallStart = (int)(Player.position.Y / 16f);
		}

		/// <summary>Every side: a dash starts (the owner's own, or one reported by a <see cref="SteamDashPacket"/>).</summary>
		internal void StartDash(Vector2 aim) {
			dashDirection = aim;
			DashTimer = DashTicks;
			iFrames = IFrameTicks;
			Cooldown = CooldownTicks;
			if (aim.X != 0f) {
				Player.direction = aim.X > 0f ? 1 : -1;
			}
			if (!Main.dedServ) {
				BurstEffects();
			}
		}

		public override void PostUpdate() {
			if (DashTimer > 0) {
				DashTimer--;
				if (!Main.dedServ) {
					TrailEffects();
				}
				if (DashTimer == 0 && Player.whoAmI == Main.myPlayer) {
					Player.velocity *= EndSpeedFactor;
				}
			}
			if (iFrames > 0) {
				iFrames--;
			}
			if (Cooldown > 0) {
				Cooldown--;
				if (Cooldown == 0 && Player.whoAmI == Main.myPlayer && !Main.dedServ && !Player.dead && HasSteamDash) {
					ReadyEffects();
				}
			}
		}

		/// <summary>The dash's i-frames: no shot lands while they last.</summary>
		public override bool CanBeHitByProjectile(Projectile proj) {
			return iFrames <= 0;
		}

		/// <summary>The dash's i-frames: no body hits while they last, so the dash runs on through it.</summary>
		public override bool CanBeHitByNPC(NPC npc, ref int cooldownSlot) {
			return iFrames <= 0;
		}

		public override void OnHitByNPC(NPC npc, Player.HurtInfo hurtInfo) {
			DashTimer = 0;                                   // a body met after the i-frames: the knockback takes over
		}

		public override void UpdateDead() {
			DashTimer = 0;
			iFrames = 0;
		}

		public override void FrameEffects() {
			if (DashTimer > 0) {
				Player.armorEffectDrawShadowEOCShield = true;   // vanilla's afterimage trail (ExampleDashPlayer)
			}
		}

		// Looks (clients)

		private static readonly Color SteamWhite = new(238, 241, 243);

		private void BurstEffects() {
			SoundEngine.PlaySound(SoundID.Item34 with { Pitch = 0.2f, Volume = 0.8f }, Player.Center);           // the valve
			SoundEngine.PlaySound(SoundID.DD2_SonicBoomBladeSlash with { Pitch = 0.4f, Volume = 0.6f }, Player.Center);
			for (int i = 0; i < 18; i++) {                   // a ring of steam where it kicked off
				if (SafeSpawn.TryNewDust(Player.Center - new Vector2(4f), 8, 8, DustID.Smoke, out Dust d, 0f, 0f, 90, SteamWhite, 1.5f)) {
					d.velocity = (MathHelper.TwoPi * i / 18f).ToRotationVector2() * 3.2f - dashDirection * 2.5f;
					d.noGravity = true;
				}
			}
			for (int i = 0; i < 6; i++) {                    // brass sparks off the boiler
				if (SafeSpawn.TryNewDust(Player.Center - new Vector2(6f), 12, 12, DustID.GoldCoin, out Dust s)) {
					s.velocity = -dashDirection * 3f - Vector2.UnitY;
					s.noGravity = true;
					s.scale = 0.8f;
				}
			}
		}

		private void TrailEffects() {
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 back = Player.Center - dashDirection * Player.Size * 0.5f;
			for (int i = 0; i < 2; i++) {
				if (SafeSpawn.TryNewDust(back - new Vector2(5f), 10, 10, DustID.Smoke, out Dust d, 0f, 0f, 110, SteamWhite, 1.3f)) {
					d.velocity = -dashDirection * Main.rand.NextFloat(1f, 3f) + Main.rand.NextVector2Circular(0.6f, 0.6f);
					d.noGravity = true;
				}
			}
		}

		private void ReadyEffects() {
			SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = 0.5f, Volume = 0.5f }, Player.Center);
			for (int i = 0; i < 5; i++) {
				if (SafeSpawn.TryNewDust(Player.position + new Vector2(0f, Player.height - 8f), Player.width, 8, DustID.Smoke, out Dust d, 0f, -1.2f, 120, SteamWhite, 0.9f)) {
					d.noGravity = true;
				}
			}
		}
	}
}
