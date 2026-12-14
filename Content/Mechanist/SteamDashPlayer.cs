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
		public const int DoubleTapWindow = 15;            // ticks (ExampleDashPlayer)
		private const int TapRight = 2, TapLeft = 3;      // doubleTapCardinalTimer indices

		private bool HasSteamDash => Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.SteamDash);

		/// <summary>Ticks left in the dash (every client: drives the looks; the owner also moves).</summary>
		public int DashTimer { get; private set; }
		public int DashDirection { get; private set; } = 1;
		public int Cooldown { get; private set; }

		private int iFrames;
		private int clickTimer;
		private int tapDirection;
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
			tapDirection = 0;
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Player.controlRight && Player.releaseRight && Player.doubleTapCardinalTimer[TapRight] < DoubleTapWindow) {
				tapDirection = 1;
			}
			else if (Player.controlLeft && Player.releaseLeft && Player.doubleTapCardinalTimer[TapLeft] < DoubleTapWindow) {
				tapDirection = -1;
			}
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
			bool wantKey = keyPressed;
			keyPressed = false;
			if (DashTimer > 0) {
				Player.velocity.X = DashDirection * DashSpeed;
				Player.velocity.Y = 0f;                      // a flat burst: it carries over a gap
				Player.fallStart = (int)(Player.position.Y / 16f);
				return;
			}
			if (clickTimer > 0) {
				clickTimer--;
			}
			if (!HasSteamDash || Cooldown > 0 || clickTimer > 0 || Player.dead || Player.CCed || Player.mount.Active || Player.pulley || Player.grappling[0] >= 0) {
				return;
			}
			int dir = 0;
			if (wantKey) {
				dir = Player.controlRight ? 1 : (Player.controlLeft ? -1 : Player.direction);
			}
			else if (tapDirection != 0 && Player.dashType == 0 && !Player.setSolar) {
				dir = tapDirection;                          // vanilla-style double tap, only without a vanilla dash
			}
			if (dir == 0) {
				return;
			}
			if (Player.GetModPlayer<SteamPlayer>().Overheated) {
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, Player.Center);   // a dry click: the boiler is overheated
				}
				clickTimer = 20;                             // no click spam
				return;
			}
			StartDash(dir);
			Player.velocity.X = dir * DashSpeed;
			Player.velocity.Y = 0f;
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<SteamDashPacket>().Send(Player.whoAmI, dir);
			}
		}

		/// <summary>Every side: a dash starts (the owner's own, or one reported by a <see cref="SteamDashPacket"/>).</summary>
		internal void StartDash(int dir) {
			DashDirection = dir >= 0 ? 1 : -1;
			DashTimer = DashTicks;
			iFrames = IFrameTicks;
			Cooldown = CooldownTicks;
			Player.direction = DashDirection;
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
					Player.velocity.X *= EndSpeedFactor;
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
					d.velocity = (MathHelper.TwoPi * i / 18f).ToRotationVector2() * 3.2f - new Vector2(DashDirection * 2.5f, 0f);
					d.noGravity = true;
				}
			}
			for (int i = 0; i < 6; i++) {                    // brass sparks off the boiler
				if (SafeSpawn.TryNewDust(Player.Center - new Vector2(6f), 12, 12, DustID.GoldCoin, out Dust s, -DashDirection * 3f, -1f)) {
					s.noGravity = true;
					s.scale = 0.8f;
				}
			}
		}

		private void TrailEffects() {
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 back = new(Player.Center.X - DashDirection * Player.width * 0.5f, Player.position.Y + 6f);
			for (int i = 0; i < 2; i++) {
				if (SafeSpawn.TryNewDust(back, 4, Player.height - 12, DustID.Smoke, out Dust d, 0f, 0f, 110, SteamWhite, 1.3f)) {
					d.velocity = new Vector2(-DashDirection * Main.rand.NextFloat(1f, 3f), Main.rand.NextFloat(-0.6f, 0.2f));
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
