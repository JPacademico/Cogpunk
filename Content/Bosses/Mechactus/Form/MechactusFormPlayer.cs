using System;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Bosses.Mechactus.Projectiles;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Mechactus.Form.MechactusFormRigData;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// The Mechactus form (0.24.0; its own body since 0.65.0). The state other players must see rides the buff (vanilla syncs the
	/// local player's buffs) and the aim packet (<see cref="MechactusFormAimPacket"/>: the guns' aim and whether they fire); the
	/// plating's life, the clicks and the shots are the owner's (player projectiles are owner-only, D2). What the Core's research
	/// adds comes from <see cref="MechactusCoreChain"/>, asked here and in the form's projectiles only.
	/// <list type="bullet">
	/// <item><b>Into it</b>: the bound key (<see cref="ProcessTriggers"/>, owner) with the Core worn, not dead, not already
	/// one and not recharging: every debuff goes, the buff starts, the plating is full.</item>
	/// <item><b>Hits</b> (<see cref="FreeDodge"/>, the hurt player's own client, after vanilla worked out the final damage:
	/// decompiled <c>Player.Hurt</c>): a dodgeable hit's damage goes to the plating instead, with vanilla's hurt immunity
	/// and half its knockback (the mech is heavy); at 0 the mech breaks. Undodgeable hits reach the player as usual. The hit
	/// is worked out with the mech's own armor, not the wearer's (<see cref="UpdateBadLifeRegen"/>), and no dodge chance ever
	/// comes into it (vanilla rolls them after this hook, and they are cleared besides).</item>
	/// <item><b>Moving</b>: the Lightning Boots' rocket flight in place of the wearer's boots, and no wings.</item>
	/// <item><b>Nothing heals</b> (0.65.0): neither the plating nor the player inside, whose life can only fall.</item>
	/// <item><b>Weapons</b> (owner): the clicks are taken in <see cref="SetControls"/> (no items, no tiles, no hooks or
	/// mounts in the form); left click fires the twin Cak-ti miniguns at the cursor (<see cref="MechactusCoreSpike"/>, the guns
	/// in turn, winding up to a spike every <see cref="MechactusCore.SpikeInterval"/> ticks: <see cref="TurnGuns"/>), right click
	/// the cactus missile (<see cref="MechactusCoreNuke"/>), at the same time if both are held, and a key the pressurized spike
	/// (<see cref="MechactusCoreRail"/>). A click made while a weapon recharges fires when it is ready (<see
	/// cref="BufferTicks"/>).</item>
	/// <item><b>Out of it</b> (the time runs out, the plating breaks, the buff is cancelled, death): every debuff goes again and
	/// the recharge starts (<see cref="MechactusCooldownBuff"/>). With Self Destruction, a mech that ran out, broke or was told
	/// to throws its pilot clear and blows up (<see cref="MechactusHusk"/>); cancelled from the buff bar, it just folds away.</item>
	/// </list>
	/// </summary>
	public sealed class MechactusFormPlayer : ModPlayer
	{
		public const float RestAim = 10f;
		public const int SyncTicks = 3;
		public const float SyncStep = 1.5f;
		public const int FaceHoldTicks = 12;
		/// <summary>A click made while its weapon recharges is remembered this long.</summary>
		public const int BufferTicks = 30;
		/// <summary>The last ticks of the missile's reload, when the next one rises onto the rack.</summary>
		public const int RackRiseTicks = 24;
		public const int JetSoundTicks = 15;
		public const int LandTicks = 5;
		/// <summary>The walk's fastest turn, in frames a tick: faster than this its legs would only blur.</summary>
		public const float MaxStep = 0.5f;
		/// <summary>How long a shot's flash shows, its first and biggest frame for one tick.</summary>
		public const int ShotFlashTicks = 5;
		/// <summary>The minigun's drum in phases (22.5 degrees each) a tick, from its first turn to full speed: slow enough to be seen
		/// turning.</summary>
		public const float SlowestTurn = 0.1f, FullTurn = 0.5f;
		public const int WhirrTicks = 8;
		public const float EjectSpeed = 11f;
		public const int EjectImmunity = 60;

		private enum Ending : byte { None, Broken, Detonated, Expired }

		/// <summary>The Core is worn this tick (reset each tick).</summary>
		public bool Worn;
		/// <summary>The form's buff is up this tick (every side).</summary>
		public bool Form;
		/// <summary>The form's time left as of its last tick (every side).</summary>
		public int TimeLeft;
		/// <summary>The plating's life (owner).</summary>
		public int MechLife;
		/// <summary>The guns' aim, pitch-down degrees in the facing frame (owner: the cursor; others: the packet).</summary>
		public float Aim = RestAim;
		/// <summary>The guns are firing (owner: the left click; others: the packet).</summary>
		public bool Firing;
		/// <summary>Ticks until the missile and the pressurized spike are ready (owner; others see their own guess of the missile's,
		/// for the rack: <see cref="NoteLaunch"/>).</summary>
		internal int NukeClock, RailClock;

		private bool launching, wasForm, sentFiring, airborne;
		private float sentAim = float.NaN;
		private Ending ending;
		private int syncTimer, fireClock, faceHold, gunTurn, nukeWanted, railWanted, lifeCap, extraRocketTime, jetSound, landTicks, whirr;
		/// <summary>The miniguns' speed, 0 (still) to 1 (full), and their drum's turn in phases (every side works them out from <see
		/// cref="Firing"/>).</summary>
		private float spin, drum;
		internal float WalkClock;
		internal int FlashTicks;
		internal bool FlashNear;

		public override void ResetEffects() {
			Worn = false;
			Form = false;
			DropRocketTime();
		}

		/// <summary>Dead: vanilla skips the living player's update, so the form is put away here (<see cref="Kill"/> started its
		/// recharge).</summary>
		public override void UpdateDead() {
			Form = wasForm = Firing = launching = false;
			MechLife = 0;
			ending = Ending.None;
			DropRocketTime();
		}

		/// <summary>Vanilla never resets <c>rocketTimeMax</c> (decompiled: set to 7 once), so what the form added comes off each tick.</summary>
		private void DropRocketTime() {
			Player.rocketTimeMax -= extraRocketTime;
			extraRocketTime = 0;
		}

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (MechactusFormSystem.Transform?.JustPressed == true) {
				TryTransform();
			}
			if (!Form) {
				return;
			}
			if (MechactusFormSystem.Rail is ModKeybind rail) {
				railWanted = rail.JustPressed ? BufferTicks : Math.Max(railWanted, rail.Current ? 1 : 0);
			}
			if (MechactusFormSystem.SelfDestruct?.JustPressed == true
				&& MechactusCoreChain.Has(MechactusCoreChain.Of(Player), ResearchNodes.CoreSelfDestruct)) {
				End(Ending.Detonated);
			}
		}

		private void TryTransform() {
			if (!Worn || Player.dead || Player.HasBuff(ModContent.BuffType<MechactusFormBuff>())) {
				return;
			}
			if (Player.HasBuff(ModContent.BuffType<MechactusCooldownBuff>())) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.4f }, Player.Center);
				return;
			}
			ResearchPlayer research = MechactusCoreChain.Of(Player);
			CleanseAll();
			Player.AddBuff(ModContent.BuffType<MechactusFormBuff>(), MechactusCoreChain.FormSeconds(research) * 60);
			MechLife = MechactusCoreChain.MaxLife(research);
			lifeCap = Player.statLife;
			NukeClock = RailClock = nukeWanted = railWanted = 0;
			ending = Ending.None;
		}

		/// <summary>Owner: every debuff off the player, an overheat and Mechactus's own needles included.</summary>
		private void CleanseAll() {
			Cleanse.Debuffs(Player);
			Player.GetModPlayer<SteamPlayer>().CleanseOverheat();
		}

		/// <summary>Owner: the form ends now; <see cref="Leave"/> does the rest once its buff is gone.</summary>
		private void End(Ending how) {
			if (ending != Ending.None) {
				return;
			}
			ending = how;
			MechLife = 0;
			int index = Player.FindBuffIndex(ModContent.BuffType<MechactusFormBuff>());
			if (index >= 0) {
				Player.DelBuff(index);
			}
		}

		public override void SetControls() {
			if (!Form || Player.whoAmI != Main.myPlayer) {
				launching = false;
				return;
			}
			bool free = !Player.mouseInterface && !Main.drawingPlayerChat && !Main.mapFullscreen;
			Firing = free && Player.controlUseItem;
			// The right button is read from the input itself too: whatever makes vanilla hold its own flag back while the left one is
			// down, the missile fires without the guns stopping (user, 2026-12-23).
			bool launch = free && (Player.controlUseTile || PlayerInput.Triggers.Current.MouseRight);
			if (launch && !launching) {
				nukeWanted = BufferTicks;
			}
			launching = launch;
			Player.controlUseItem = Player.controlUseTile = Player.controlHook = Player.controlMount = false;
			Player.controlThrow = Player.controlSmart = Player.controlTorch = false;
		}

		/// <summary>No items while transformed, the quick heal, mana and buff keys' included (they ask this hook too).</summary>
		public override bool CanUseItem(Item item) => !Form;

		public override void PostUpdateEquips() {
			if (!Form) {
				if (wasForm) {
					// The first tick out of it, maybe in mid-air: the wearer's own wings, boots and jumps are back, unspent.
					Player.RefreshMovementAbilities();
				}
				return;
			}
			Player.noItems = true;
			Player.noBuilding = true;
			// The Lightning Boots' flight (decompiled: rocketBoots 2) and never wings. No vanity boots: the form has jets of its own.
			Player.wings = 0;
			Player.wingsLogic = 0;
			Player.wingTimeMax = 0;
			Player.wingTime = 0f;
			Player.rocketBoots = 2;
			Player.vanityRocketBoots = 0;
			extraRocketTime = MechactusCoreChain.ExtraRocketTime(MechactusCoreChain.Of(Player));
			Player.rocketTimeMax += extraRocketTime;
			// No dodge chance: the Black Belt's, the Brain of Confusion's, the Hallowed armor's.
			Player.blackBelt = false;
			Player.brainOfConfusionItem = null;
			Player.shadowDodge = false;
			Player.onHitDodge = false;
			// No regeneration that adds itself past lifeRegen.
			Player.palladiumRegen = false;
			Player.crimsonRegen = false;
			Player.shinyStone = false;
		}

		/// <summary>The mech's own armor in place of the wearer's. This hook runs after every mod's <c>PostUpdateMiscEffects</c> and
		/// before vanilla halves the defense for Broken Armor (decompiled <c>Player.Update</c>), so nothing adds to it and armor
		/// breaking still bites; Ichor's loss, already taken off the wearer's, is taken again.</summary>
		public override void UpdateBadLifeRegen() {
			if (!Form) {
				return;
			}
			Player.DefenseStat armor = Player.DefenseStat.Default + MechactusCoreChain.Armor(MechactusCoreChain.Of(Player));
			if (Player.ichor) {
				armor -= 15;
			}
			Player.statDefense = armor;
		}

		public override void UpdateLifeRegen() {
			if (Form && Player.lifeRegen > 0) {
				Player.lifeRegen = 0;
			}
		}

		public override void NaturalLifeRegen(ref float regen) {
			if (Form) {
				regen = 0f;
			}
		}

		public override void PreUpdate() {
			if (Form && Player.whoAmI == Main.myPlayer) {
				if (Player.mount.Active) {
					Player.mount.Dismount(Player);
				}
				Player.RemoveAllGrapplingHooks();
			}
		}

		public override void PostUpdate() {
			bool mine = Player.whoAmI == Main.myPlayer;
			if (Form != wasForm) {
				wasForm = Form;
				Transition(Form);
				if (!Form && mine) {
					Leave();
				}
			}
			if (!Form) {
				return;
			}
			Step();
			if (FlashTicks > 0) {
				FlashTicks--;
			}
			Jets();
			if (mine) {
				// No heal reaches the pilot: life only falls until the form ends.
				if (Player.statLife > lifeCap) {
					Player.statLife = lifeCap;
				}
				lifeCap = Player.statLife;
				OwnerTick();
				return;
			}
			if (NukeClock > 0) {
				NukeClock--;
			}
			if (TurnGuns()) {
				ShowShot();                                      // others see and hear the guns with the shots
			}
		}

		/// <summary>Every side, once a tick: the miniguns wind up while they fire and down again once let go (<see
		/// cref="MechactusCore.SpinUpTicks"/> either way, so a short pause keeps most of the speed), the drum turning with them. True on a
		/// tick a spike leaves: the first one at once, the next ones closer and closer together.</summary>
		private bool TurnGuns() {
			spin = MathHelper.Clamp(spin + (Firing ? 1f : -1f) / MechactusCore.SpinUpTicks, 0f, 1f);
			if (spin > 0f) {
				drum = (drum + MathHelper.Lerp(SlowestTurn, FullTurn, spin)) % F.Spins;
			}
			Whirr();
			if (fireClock < MechactusCore.SlowestSpikeInterval) {
				fireClock++;
			}
			// The rate climbs evenly with the speed; whole ticks, rounded up, so the full rate comes with the full speed and no sooner
			// (the hundredth is for the lerp's float error).
			float rate = MathHelper.Lerp(1f / MechactusCore.SlowestSpikeInterval, 1f / MechactusCore.SpikeInterval, spin);
			if (!Firing || fireClock < (int)MathF.Ceiling(1f / rate - 0.01f)) {
				return false;
			}
			fireClock = 0;
			return true;
		}

		/// <summary>The motors while the guns wind up or down, their pitch the speed (every client); at full speed the shots drown them.</summary>
		private void Whirr() {
			if (Main.dedServ) {
				return;
			}
			if (spin <= 0f || spin >= 1f) {
				whirr = 0;
				return;
			}
			if (--whirr <= 0) {
				whirr = WhirrTicks;
				SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.4f + 0.9f * spin, Volume = Firing ? 0.5f : 0.3f, MaxInstances = 3 }, Player.Center);
			}
		}

		/// <summary>The drum's drawn phase.</summary>
		internal int SpinPhase => (int)drum % F.Spins;

		/// <summary>Every side: the walk turns with the ground covered (its planted feet don't slide), and a landing squashes it.</summary>
		private void Step() {
			if (Player.velocity.Y != 0f) {
				airborne = true;
				landTicks = 0;
				return;
			}
			if (airborne) {
				airborne = false;
				landTicks = LandTicks;
			}
			else if (landTicks > 0) {
				landTicks--;
			}
			WalkClock = (WalkClock + Math.Min(Math.Abs(Player.velocity.X) * F.WalkFrames / F.WalkCycle, MaxStep)) % F.WalkFrames;
		}

		private void OwnerTick() {
			ResearchPlayer research = MechactusCoreChain.Of(Player);
			if (!MechactusCoreChain.Has(research, ResearchNodes.CoreUpgraded)) {
				railWanted = 0;
			}
			bool aiming = Firing || launching || nukeWanted > 0 || railWanted > 0;
			if (aiming) {
				Player.ChangeDir(Main.MouseWorld.X >= Player.Center.X ? 1 : -1);
				faceHold = FaceHoldTicks;
			}
			else if (faceHold > 0) {
				faceHold--;
			}
			float want = RestAim;
			if (faceHold > 0) {
				Vector2 to = Main.MouseWorld - (Player.Center + new Vector2(0f, -6f));
				float dx = Math.Max(1f, to.X * Player.direction);
				want = MathHelper.Clamp(MathHelper.ToDegrees(MathF.Atan2(to.Y * Player.gravDir, dx)), F.AimMin, F.AimMax);
			}
			Aim = float.IsFinite(want) ? want : RestAim;

			if (syncTimer > 0) {
				syncTimer--;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient && syncTimer <= 0
				&& (float.IsNaN(sentAim) || MathF.Abs(Aim - sentAim) >= SyncStep * 2f || Firing != sentFiring)) {
				ModContent.GetInstance<MechactusFormAimPacket>().Send(Player.whoAmI, Aim, Firing);
				sentAim = Aim;
				sentFiring = Firing;
				syncTimer = SyncTicks;
			}

			if (TurnGuns()) {
				ShowShot();
				FireSpike(research);
			}
			if (NukeClock > 0) {
				NukeClock--;
			}
			else if (launching || nukeWanted > 0) {
				NukeClock = MechactusCore.NukeCooldownTicks;
				nukeWanted = 0;
				LaunchNuke(research);
			}
			if (RailClock > 0) {
				RailClock--;
			}
			else if (railWanted > 0) {
				RailClock = MechactusCore.RailCooldownTicks;
				railWanted = 0;
				FireRail();
			}
			if (nukeWanted > 0) {
				nukeWanted--;
			}
			if (railWanted > 0) {
				railWanted--;
			}
		}

		/// <summary>Owner: a needle burst with Spiked takes <paramref name="ticks"/> off the other attacks' recharge.</summary>
		internal void CoolWeapons(int ticks) {
			NukeClock = Math.Max(0, NukeClock - ticks);
			RailClock = Math.Max(0, RailClock - ticks);
		}

		/// <summary>Every side but the owner's: the missile left the rack (its own first tick says so), a new one is on its way.</summary>
		internal void NoteLaunch() {
			if (Player.whoAmI != Main.myPlayer) {
				NukeClock = MechactusCore.NukeCooldownTicks;
			}
		}

		/// <summary>The rack's frame: -1 empty, 0 loaded, above it the next missile rising.</summary>
		internal int RackFrame() {
			if (NukeClock <= 0) {
				return 0;
			}
			return NukeClock > RackRiseTicks ? -1 : 1 + (NukeClock - 1) * (F.RackFrames - 1) / RackRiseTicks;
		}

		/// <summary>A gun's drawn muzzle in the world (every side: the facing, the aim and the frame are known everywhere).</summary>
		public Vector2 MuzzleWorld(bool near) {
			int i = AimIndex(Aim);
			return FromRig(near ? F.NearMuzzleX[i] : F.FarMuzzleX[i], near ? F.NearMuzzleY[i] : F.FarMuzzleY[i]);
		}

		/// <summary>A gun's kick as it fires: one art pixel back along its aim for a couple of ticks (every client).</summary>
		internal Vector2 Recoil(bool near) {
			if (FlashTicks <= 2 || near != FlashNear) {
				return Vector2.Zero;
			}
			float rad = MathHelper.ToRadians(Aim);
			return new Vector2(MathF.Round(-MathF.Cos(rad)) * 2f * Player.direction, MathF.Round(-MathF.Sin(rad)) * 2f * Player.gravDir);
		}

		/// <summary>A point of the guns or the rack, which ride the body's bob.</summary>
		private Vector2 FromRig(float x, float y) {
			int frame = FormFrame();
			return FromFeet(x + F.RideX[frame], y + F.RideY[frame]);
		}

		/// <summary>A point of the rig (game px from the feet, facing left, y down) in the world.</summary>
		public Vector2 FromFeet(float x, float y) => Feet + new Vector2(x * -Player.direction, y * Player.gravDir);

		public Vector2 Feet => new(Player.Center.X, Player.gravDir > 0f ? Player.Bottom.Y : Player.Top.Y);

		public static int AimIndex(float aim) => Math.Clamp((int)MathF.Round((aim - F.AimMin) / F.AimStep), 0, F.Aims - 1);

		/// <summary>A minigun shot's flash and sound, the guns in turn, sharper as they wind up (every client).</summary>
		private void ShowShot() {
			gunTurn ^= 1;
			FlashNear = gunTurn == 0;
			FlashTicks = ShotFlashTicks;
			SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.35f * spin, Volume = 0.45f, MaxInstances = 4 }, Player.Center);
		}

		private int Scaled(int damage) => Math.Max(1, (int)Player.GetTotalDamage(DamageClass.Generic).ApplyTo(damage));

		/// <summary>One of the form's shots (owner): generic damage, the artifacts' 8% base crit.</summary>
		private bool Fire(int type, Vector2 from, Vector2 velocity, int damage, float knockback, float ai0 = 0f, float ai1 = 0f, float ai2 = 0f,
			bool critical = false) {
			if (!SafeSpawn.TryNewProjectile(Player.GetSource_Misc("MechactusCore"), from, velocity, type, Scaled(damage), knockback,
				out Projectile shot, Player.whoAmI, ai0, ai1, ai2, critical)) {
				return false;
			}
			shot.CritChance = (int)Player.GetTotalCritChance(DamageClass.Generic) + MechactusCore.ArtifactCritBonus;
			return true;
		}

		private Vector2 AimDirection(float spread = 0f) {
			float rad = MathHelper.ToRadians(Aim + spread);
			return new Vector2(Player.direction * MathF.Cos(rad), MathF.Sin(rad) * Player.gravDir);
		}

		private void FireSpike(ResearchPlayer research) => Fire(ModContent.ProjectileType<MechactusCoreSpike>(), MuzzleWorld(FlashNear),
			AimDirection(Main.rand.NextFloat(-2f, 2f)) * MechactusCore.SpikeSpeed, MechactusCoreChain.SpikeDamage(research), 1.5f);

		/// <summary>The pressurized spike leaves the long far gun, the one Mechactus snipes with.</summary>
		private void FireRail() => Fire(ModContent.ProjectileType<MechactusCoreRail>(), MuzzleWorld(false),
			AimDirection() * MechactusCoreRail.Speed, MechactusCore.RailDamage, 6f);

		private void LaunchNuke(ResearchPlayer research) {
			Vector2 from = FromRig(F.RackX, F.RackY);
			Vector2 target = Main.MouseWorld;
			if (!MathSafety.IsFinite(target)) {
				return;
			}
			float flight = MathHelper.Clamp(Vector2.Distance(from, target) / 9f, 24f, 72f);
			Fire(ModContent.ProjectileType<MechactusCoreNuke>(), from, from - target, MechactusCoreChain.NukeDamage(research), 5f,
				target.X, target.Y, flight);
		}

		/// <summary>The feet's jets while the rockets thrust (every client; vanilla simulates everyone's rocket boots from their synced
		/// controls).</summary>
		private void Jets() {
			if (Main.dedServ) {
				return;
			}
			if (!Player.rocketFrame) {
				jetSound = 0;
				return;
			}
			if (--jetSound <= 0) {
				jetSound = JetSoundTicks;
				SoundEngine.PlaySound(SoundID.Item24 with { Pitch = -0.3f, Volume = 0.6f, MaxInstances = 3 }, Feet);
			}
			Lighting.AddLight(Feet, 0.55f, 0.8f, 0.25f);
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			int foot = (int)(Main.GameUpdateCount % (uint)F.JetX.Length);
			int type = Main.rand.NextBool(3) ? DustID.Smoke : DustID.GreenTorch;
			if (SafeSpawn.TryNewDust(FromFeet(F.JetX[foot], F.JetY[foot]) - new Vector2(3f), 6, 6, type, out Dust d)) {
				d.velocity = new Vector2(Player.velocity.X * 0.2f + Main.rand.NextFloat(-0.7f, 0.7f), 3.4f * Player.gravDir);
				d.noGravity = true;
				d.scale = type == DustID.Smoke ? 0.9f : 1.25f;
			}
		}

		/// <summary>Into or out of the form (every side, from the synced buff): a clank, a burst of steam and sand; the mech shakes
		/// Mechactus's needles off its pilot.</summary>
		private void Transition(bool into) {
			Player.GetModPlayer<MechactusNeedlePlayer>().Drop();
			NukeClock = RailClock = FlashTicks = 0;
			spin = drum = 0f;                                    // the guns start still, the first spike ready
			fireClock = MechactusCore.SlowestSpikeInterval;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound((into ? SoundID.Item113 : SoundID.Item14) with { Pitch = into ? -0.3f : 0.1f, Volume = 0.8f }, Player.Center);
			int count = CogpunkClientConfig.RollEffect() ? 24 : 8;
			for (int i = 0; i < count; i++) {
				int type = i % 3 == 0 ? DustID.GreenTorch : (i % 3 == 1 ? DustID.Smoke : DustID.OasisCactus);
				if (SafeSpawn.TryNewDust(Player.position - new Vector2(10f, 14f), Player.width + 20, Player.height + 14, type, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3.5f, 3.5f) - new Vector2(0f, 1.2f);
					d.noGravity = type != DustID.OasisCactus;
				}
			}
		}

		/// <summary>Owner, the first tick out of the form: the debuffs go, the recharge starts, and the mech ends as it must.</summary>
		private void Leave() {
			Ending how = ending == Ending.None && TimeLeft <= 1 ? Ending.Expired : ending;
			ending = Ending.None;
			MechLife = 0;
			Firing = launching = false;
			nukeWanted = railWanted = 0;
			CleanseAll();
			Player.AddBuff(ModContent.BuffType<MechactusCooldownBuff>(), MechactusCore.CooldownTicks);
			if (how != Ending.None && MechactusCoreChain.Has(MechactusCoreChain.Of(Player), ResearchNodes.CoreSelfDestruct)) {
				Eject();
			}
			else if (how == Ending.Broken) {
				// harmless: it shows the wreck flying apart on every client
				SafeSpawn.TryNewProjectile(Player.GetSource_Misc("MechactusCore"), Player.Center, Vector2.Zero, ModContent.ProjectileType<MechactusFormBurst>(),
					0, 0f, out _, Player.whoAmI);
			}
		}

		/// <summary>Self Destruction (owner): the pilot is thrown up and clear, safe for a second, and the empty mech is left to blow.</summary>
		private void Eject() {
			Fire(ModContent.ProjectileType<MechactusHusk>(), Player.Center, new Vector2(Player.velocity.X * 0.35f, 0f), MechactusCore.SelfDestructDamage, 9f,
				Player.direction, Player.gravDir, critical: true);
			Player.velocity.Y = -EjectSpeed * Player.gravDir;
			Player.fallStart = (int)(Player.position.Y / 16f);
			if (Player.immuneTime < EjectImmunity) {
				Player.SetImmuneTimeForAllTypes(EjectImmunity);
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				NetMessage.SendData(MessageID.PlayerControls, -1, -1, null, Player.whoAmI);
			}
		}

		public override bool FreeDodge(Player.HurtInfo info) {
			if (!Form || Player.whoAmI != Main.myPlayer || MechLife <= 0) {
				return false;
			}
			int absorbed = Math.Max(1, info.Damage);
			MechLife -= absorbed;
			CombatText.NewText(Player.Hitbox, new Color(164, 236, 96), absorbed);
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Volume = 0.8f }, Player.Center);
			Player.SetImmuneTimeForAllTypes(Player.longInvince ? 80 : 40);
			if (info.Knockback > 0f && info.HitDirection != 0 && !(Player.mount.Active && Player.mount.Cart)) {
				Player.velocity.X = info.Knockback * 0.5f * info.HitDirection;
				Player.velocity.Y = Math.Min(Player.velocity.Y, -info.Knockback * 0.35f);
				if (Main.netMode == NetmodeID.MultiplayerClient) {
					NetMessage.SendData(MessageID.PlayerControls, -1, -1, null, Player.whoAmI);
				}
			}
			if (MechLife <= 0) {
				End(Ending.Broken);
			}
			return true;
		}

		public override void Kill(double damage, int hitDirection, bool pvp, PlayerDeathReason damageSource) {
			if (Form && Player.whoAmI == Main.myPlayer) {
				MechLife = 0;
				Player.AddBuff(ModContent.BuffType<MechactusCooldownBuff>(), MechactusCore.CooldownTicks);
			}
		}

		/// <summary>The form hides the player's own look (every layer but its own), as the Fungimancer's polymorph does.</summary>
		public override void HideDrawLayers(PlayerDrawSet drawInfo) {
			if (!Form) {
				return;
			}
			PlayerDrawLayer own = ModContent.GetInstance<MechactusFormLayer>();
			foreach (PlayerDrawLayer layer in PlayerDrawLayerLoader.Layers) {
				if (layer != own) {
					layer.Hide();
				}
			}
		}

		/// <summary>The form's body frame from the player's motion: idle, the walk, jump, fall, landing, and its jets lit.</summary>
		public int FormFrame() {
			if (Player.velocity.Y != 0f) {
				if (Player.rocketFrame) {
					return F.Rocket + (int)(Main.GameUpdateCount / 3 % F.RocketFrames);
				}
				return Player.velocity.Y * Player.gravDir < 0f ? F.Jump : F.Fall;
			}
			if (landTicks > 0) {
				return F.Land;
			}
			if (Math.Abs(Player.velocity.X) > 0.4f) {
				return F.Walk + Math.Clamp((int)WalkClock, 0, F.WalkFrames - 1);
			}
			return F.Idle + (int)(Main.GameUpdateCount / F.IdleTicks % F.IdleFrames);
		}

		/// <summary>The aim another client was told.</summary>
		internal void Receive(float aim, bool firing) {
			Aim = MathHelper.Clamp(aim, F.AimMin, F.AimMax);
			Firing = firing;
		}
	}
}
