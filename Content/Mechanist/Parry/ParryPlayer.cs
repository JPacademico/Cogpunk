using System;
using Cogpunk.Content.Bosses.Fungimancer.Polymorph;
using Cogpunk.Content.Bosses.Jadey;
using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.Bosses.TrashTr0m;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameInput;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using P = Cogpunk.Content.Mechanist.Parry.ParryNumbers;

namespace Cogpunk.Content.Mechanist.Parry
{
	/// <summary>
	/// The parry the Jaeger's node teaches (<see cref="ResearchNodes.Parry"/>; it took the steam dash's place in 0.71.0). User,
	/// 2026-12-24: "a parry mechanic were the player can set a buton to activate a 0.33 seconds parry window that negates the first
	/// damage (ends early right when the first attack is negated) with a cool effect and very brief slow motion (30 seconds cooldown)
	/// the player cannot attack while on the parry window, and a 0.5s invencibility right after a sucessfull parry. Ensure coop
	/// compatbility."
	/// <list type="bullet">
	/// <item><b>The guard</b> (<see cref="Guard"/>, <see cref="P.WindowTicks"/> ticks from the press): whatever item was in use stops,
	/// as vanilla stops one for a stunned player, and no item can be used (<see cref="SetControls"/>, <see cref="CanUseItem"/>).</item>
	/// <item><b>The parry</b> (<see cref="FreeDodge"/>, which vanilla asks on the hurt player's client before any dodge chance): the
	/// first hit does nothing, the guard is over at once, and no hit of any kind lands for <see cref="P.WardTicks"/> ticks (<see
	/// cref="ImmuneTo"/>, undodgeable ones included). Burns, poison and drowning are not hits.</item>
	/// <item><b>Co-op</b>: the owner decides and tells the others through <see cref="ParryPacket"/>; every side keeps the same clocks,
	/// shows the same ring (<see cref="ParryRingLayer"/>) and starts the same slow motion, the server's enemies included.</item>
	/// </list>
	/// The clocks count the player's own updates: a slow motion that holds the player holds its guard too.
	/// </summary>
	[LegacyName("SteamDashPlayer")]                        // the save slot of the Cogpunker Manual's flag
	public sealed class ParryPlayer : ModPlayer
	{
		private const string LegacyManualKey = "CogpunkerManual";
		/// <summary>How long after the window the server still takes the owner's word for a parry: the packet's trip.</summary>
		public const int NetGraceTicks = 40;
		/// <summary>How far the server's cooldown may lag behind the owner's (their slow motions don't start on the same tick).</summary>
		public const int CooldownSlack = 180;
		public const int FoldTicks = 15, BurstTicks = 24, OpenArmTicks = 9;
		public const float StarDistance = 34f;
		private const int RemindTicks = 30;

		/// <summary>Ticks left in the parry window (every side).</summary>
		public int Guard { get; private set; }
		/// <summary>Ticks left in a parry's invincibility (every side).</summary>
		public int Ward { get; private set; }
		/// <summary>Ticks until the next parry (every side; the owner's counts).</summary>
		public int Cooldown { get; private set; }

		private int sinceGuard = int.MaxValue;
		private bool landed;
		private int clickTimer;
		private bool legacyManualRead;

		// looks, by the world's clock (they keep full speed in the slow motion they start); 0: never
		private uint burstAt, foldAt;
		/// <summary>Where the parried hit came from, radians.</summary>
		internal float HitAngle { get; private set; }

		private bool Learned => Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Parry);

		/// <summary>The server: a guard this player raised and hasn't parried with yet, as late as the packets may be.</summary>
		internal bool GuardKnown => !landed && sinceGuard <= P.WindowTicks + NetGraceTicks;

		/// <summary>The server: the player may raise its guard again.</summary>
		internal bool MayRaise => Cooldown <= CooldownSlack && !Player.dead;

		/// <summary>Ticks since the parry landed, or -1 once its burst is over (clients).</summary>
		internal int BurstAge => Age(burstAt, BurstTicks);

		/// <summary>Ticks since the guard closed on nothing, or -1 (clients).</summary>
		internal int FoldAge => Age(foldAt, FoldTicks);

		private static int Age(uint at, int length) {
			uint age = Main.GameUpdateCount - at;
			return at != 0 && age < (uint)length ? (int)age : -1;
		}

		public static bool Guarding(Player player) => player.GetModPlayer<ParryPlayer>().Guard > 0;

		// --- saving: only the old manual's flag, from before the research tree taught what it did ---

		public override void SaveData(TagCompound tag) {
			if (legacyManualRead) {
				tag[LegacyManualKey] = true;
			}
		}

		public override void LoadData(TagCompound tag) {
			legacyManualRead = tag.GetBool(LegacyManualKey);
		}

		public override void OnEnterWorld() {
			if (legacyManualRead && Player.whoAmI == Main.myPlayer && !Learned) {
				Player.GetModPlayer<ResearchPlayer>().RestoreLegacyManual();
			}
		}

		// --- the owner's side ---

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (ParrySystem.TakePress()) {
				TryRaise();
			}
		}

		/// <summary>The owner: the key was pressed.</summary>
		internal void TryRaise() {
			if (Player.whoAmI != Main.myPlayer || !Learned || Guard > 0 || !Able()) {
				return;
			}
			if (Cooldown > 0) {
				if (clickTimer <= 0) {
					clickTimer = 20;
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, Player.Center);
				}
				return;
			}
			Raise();
			Player.AddBuff(ModContent.BuffType<ParryRecharge>(), P.CooldownTicks);
			ModContent.GetInstance<ParryPacket>().Send(ParryPacket.Kind.Guard, Player.whoAmI, Player.Center, 0f);
		}

		/// <summary>Not dead, stunned, frozen or swallowed, and in a body that has arms to parry with.</summary>
		internal bool Able() {
			if (Player.dead || Player.ghost || Player.CCed || Player.GetModPlayer<MechactusFormPlayer>().Form
				|| Player.GetModPlayer<JadeShaperPlayer>().Statue || Player.GetModPlayer<TrashTr0mPlayer>().IsHeld) {
				return false;
			}
			PolymorphPlayer polymorph = Player.GetModPlayer<PolymorphPlayer>();
			return !polymorph.Toad && !polymorph.Stunned;
		}

		public override void SetControls() {
			if (Guard > 0) {
				Player.controlUseItem = Player.controlUseTile = false;
			}
		}

		public override bool CanUseItem(Item item) => Guard <= 0;

		/// <summary>The hurt player's own client, before every dodge chance: the first hit on a raised guard is parried.</summary>
		public override bool FreeDodge(Player.HurtInfo info) {
			if (Guard <= 0 || Player.whoAmI != Main.myPlayer) {
				return false;
			}
			LandAndTell(AngleOf(info.DamageSource, info.HitDirection));
			return true;
		}

		/// <summary>The owner: another player's hit was held back by its own side because this guard was up (<see cref="ImmuneTo"/>).</summary>
		internal void StruckByPlayer(float angle) {
			if (Guard > 0) {
				LandAndTell(angle);
			}
		}

		private void LandAndTell(float angle) {
			Vector2 at = Player.Center;
			Land(at, angle);
			ModContent.GetInstance<ParryPacket>().Send(ParryPacket.Kind.Parried, Player.whoAmI, at, angle);
		}

		/// <summary>Where a hit comes from: its projectile or enemy, the ground under a fall, else the side it pushes from.</summary>
		private float AngleOf(PlayerDeathReason source, int hitDirection) {
			if (source != null) {
				int projectile = source.SourceProjectileLocalIndex, npc = source.SourceNPCIndex;
				if (projectile >= 0 && projectile < Main.maxProjectiles && Main.projectile[projectile].active) {
					return (Main.projectile[projectile].Center - Player.Center).ToRotation();
				}
				if (npc >= 0 && npc < Main.maxNPCs && Main.npc[npc].active) {
					return (Main.npc[npc].Center - Player.Center).ToRotation();
				}
				if (source.SourceOtherIndex == 0) {
					return MathHelper.PiOver2 * Player.gravDir;
				}
			}
			return hitDirection > 0 ? MathHelper.Pi : 0f;
		}

		// --- every side ---

		/// <summary>
		/// Nothing hits a warded player, by any means. A hostile player's hit is worked out on that player's client, which never asks
		/// this one's <see cref="FreeDodge"/>: there the raised guard holds the hit back and its owner is told of it.
		/// </summary>
		public override bool ImmuneTo(PlayerDeathReason damageSource, int cooldownCounter, bool dodgeable) {
			if (Ward > 0) {
				return true;
			}
			if (Guard <= 0 || !dodgeable || Main.netMode != NetmodeID.MultiplayerClient || Player.whoAmI == Main.myPlayer
				|| damageSource == null || damageSource.SourcePlayerIndex != Main.myPlayer) {
				return false;
			}
			Guard = 0;                                       // this side's guess, until the owner's word comes back
			Ward = P.WardTicks;
			ModContent.GetInstance<ParryPacket>().Send(ParryPacket.Kind.Struck, Player.whoAmI, Player.Center,
				(Main.LocalPlayer.Center - Player.Center).ToRotation());
			return true;
		}

		/// <summary>The guard goes up: the item in use is let go (vanilla's way with a stunned player, decompiled
		/// <c>Player.ItemCheck</c>; the use's own recovery still runs, so a parry is no way round it).</summary>
		internal void Raise() {
			Cooldown = P.CooldownTicks;
			if (Player.outOfRange && Player.whoAmI != Main.myPlayer) {
				return;                                      // a client doesn't update a player that far off: its clocks would stand still
			}
			Guard = P.WindowTicks;
			Ward = 0;
			sinceGuard = 0;
			landed = false;
			burstAt = foldAt = 0;
			Player.channel = false;
			Player.itemAnimation = Player.itemAnimationMax = 0;
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.75f, Volume = 0.35f, MaxInstances = 3 }, Player.Center);
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.5f, Volume = 0.5f, MaxInstances = 3 }, Player.Center);
			}
		}

		/// <summary>A hit was parried: the guard ends, the ward and the slow motion begin.</summary>
		internal void Land(Vector2 at, float angle) {
			Guard = 0;
			landed = true;
			HitAngle = angle;
			Ward = P.WardTicks;
			Shield(P.WardTicks);
			SlowMotion.StartZone(at, CritKillSlowMotion.ZoneHalf, P.SlowMotionTicks);
			if (!Main.dedServ) {
				foldAt = 0;
				burstAt = Main.GameUpdateCount;
				Burst(at);
			}
		}

		/// <summary>Vanilla's own hurt immunity, so that contact isn't even tried; a longer one the player already has stays.</summary>
		private void Shield(int ticks) {
			Player.immune = true;
			Player.immuneNoBlink = true;                     // the ring shows it
			Player.immuneTime = Math.Max(Player.immuneTime, ticks);
			for (int i = 0; i < Player.hurtCooldowns.Length; i++) {
				Player.hurtCooldowns[i] = Math.Max(Player.hurtCooldowns[i], ticks);
			}
		}

		public override void PreUpdate() {
			if (sinceGuard < int.MaxValue) {
				sinceGuard++;
			}
			if (clickTimer > 0) {
				clickTimer--;
			}
			if (Ward > 0) {
				Ward--;
			}
			if (Guard > 0 && --Guard == 0 && !Main.dedServ) {
				foldAt = Main.GameUpdateCount;
				Fold();
			}
			if (Cooldown > 0 && --Cooldown == 0 && Player.whoAmI == Main.myPlayer && !Main.dedServ && !Player.dead && Learned) {
				Ready();
			}
		}

		public override void UpdateDead() {
			Guard = Ward = 0;
			burstAt = foldAt = 0;
		}

		public override void PostUpdate() {
			if (Guard > 0 && !Able()) {
				Guard = 0;                                   // stunned, swallowed or turned into something else mid-guard
			}
			if (Player.whoAmI == Main.myPlayer && Cooldown > 0 && Cooldown % RemindTicks == 0 && !Player.dead
				&& !Player.HasBuff(ModContent.BuffType<ParryRecharge>())) {
				Player.AddBuff(ModContent.BuffType<ParryRecharge>(), Cooldown);       // death took the icon, not the recharge
			}
			if (Main.dedServ) {
				return;
			}
			if (Guard > 0) {
				// The arms crossed before the face.
				Player.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.ThreeQuarters, -2.25f * Player.direction);
				Player.SetCompositeArmBack(true, Player.CompositeArmStretchAmount.Full, -1.75f * Player.direction);
				Lighting.AddLight(Player.Center, 0.35f, 0.32f, 0.2f);
				return;
			}
			if (Ward > 0) {
				float glow = Ward / (float)P.WardTicks;
				Lighting.AddLight(Player.Center, 1f * glow, 0.85f * glow, 0.45f * glow);
				int open = P.WardTicks - Ward;
				if (open < OpenArmTicks && Player.itemAnimation <= 0) {
					// Thrown open by the parry, down past the hip.
					float t = 1f - open / (float)OpenArmTicks;
					t = 1f - t * t;
					Player.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, MathHelper.Lerp(-2.6f, -0.35f, t) * Player.direction);
					Player.SetCompositeArmBack(true, Player.CompositeArmStretchAmount.Full, MathHelper.Lerp(-1.75f, -1.2f, t) * Player.direction);
				}
			}
		}

		// --- looks and sounds (clients) ---

		private static readonly SoundStyle Clang = new("Cogpunk/Assets/Sounds/Weapons/MetalClash") { MaxInstances = 3 };
		private static readonly Color Gold = new(255, 226, 140), SteamWhite = new(238, 241, 243);

		private void Burst(Vector2 at) {
			SoundEngine.PlaySound(Clang with { Pitch = 0.25f, Volume = 0.9f }, at);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -1f, Volume = 0.45f, MaxInstances = 2 }, at);      // time stretching (the crit kill's)
			if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, HitAngle.ToRotationVector2(), 5f, 10f, 12, 1000f, "Cogpunk:Parry"));
			}
			CombatText.NewText(Player.Hitbox, Gold, Language.GetTextValue("Mods.Cogpunk.Parry.Parried"), dramatic: true);
			Vector2 toward = HitAngle.ToRotationVector2();
			Vector2 contact = at + toward * StarDistance;
			for (int i = 0; i < 16; i++) {                       // sparks thrown back at whatever struck, a few all round
				if (i > 5 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				Vector2 v = i % 4 == 0 ? Main.rand.NextVector2CircularEdge(4f, 4f)
					: toward.RotatedBy(Main.rand.NextFloat(-0.7f, 0.7f)) * Main.rand.NextFloat(3f, 9f);
				int type = i % 3 == 0 ? DustID.GoldFlame : DustID.Enchanted_Gold;
				if (SafeSpawn.TryNewDust(contact - new Vector2(4f), 8, 8, type, out Dust d, v.X, v.Y, 0, default, 1.2f)) {
					d.velocity = v;
					d.noGravity = true;
				}
			}
		}

		/// <summary>The window closed on nothing: the ring lets its steam go.</summary>
		private void Fold() {
			SoundEngine.PlaySound(SoundID.Item34 with { Pitch = 0.5f, Volume = 0.3f, MaxInstances = 2 }, Player.Center);
			for (int i = 0; i < 6; i++) {
				if (i > 1 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				Vector2 out_ = (MathHelper.TwoPi * (i + 0.5f) / 6f).ToRotationVector2();
				if (SafeSpawn.TryNewDust(Player.Center + out_ * StarDistance - new Vector2(4f), 8, 8, DustID.Smoke, out Dust d, 0f, 0f, 120, SteamWhite, 1.1f)) {
					d.velocity = out_ * 0.8f - Vector2.UnitY * 0.6f;
					d.noGravity = true;
				}
			}
		}

		private void Ready() {
			SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = 0.5f, Volume = 0.5f }, Player.Center);
			for (int i = 0; i < 6; i++) {
				Vector2 out_ = (MathHelper.TwoPi * i / 6f).ToRotationVector2();
				if (SafeSpawn.TryNewDust(Player.Center + out_ * 20f - new Vector2(4f), 8, 8, DustID.Enchanted_Gold, out Dust d, 0f, 0f, 0, default, 0.8f)) {
					d.velocity = out_ * 0.6f;
					d.noGravity = true;
				}
			}
		}
	}
}
