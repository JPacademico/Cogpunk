using System;
using System.IO;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Bosses.Mechactus.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Mechactus.MechactusRigData;

namespace Cogpunk.Content.Bosses.Mechactus
{
	/// <summary>
	/// Mechactus, the Desert secret boss of <c>thats punk!</c> (Tier 4, late pre-Hardmode), summoned only by striking the desert
	/// <see cref="Secrets.MetalCactus.MetalCactusTile"/> with a Meteor Hamaxe (0.29.1, user: "mechactus should still only spawn
	/// after hitting the cactus with a meteorite axe"; the Meteor Cactus Pod refights are gone). A party that loses sees him
	/// fly off and despawn (<see cref="Phase.Retreat"/>); the cactus still stands, so they strike it again. Beaten, he never
	/// comes back: the cactus blows up and gives the Mechactus Core (<see cref="Secrets.MetalCactus.MetalCactusDetonation"/>).
	/// <para><b>0.24.0 redesign</b> (user, 2026-12-07: "Redesign Mechactus boss based on the video ... make it as similar as
	/// possible. it should be a mecha with Cak-ti minuguns (instead of normal miniguns) and a Cactus nuke missile on its back
	/// ... Lower his size in 40%"): a hunched white armoured walker (52 art px, 60% of v1) carrying two Cak-ti miniguns, each
	/// an arm overlay pre-rendered every 5 degrees so every spike leaves the drawn muzzle (<see cref="FarAim"/>, <see
	/// cref="NearAim"/>), and a saguaro-shaped cactus nuke on a back rack that launches and reloads (<see cref="NukeSlide"/>).
	/// Animations follow the reference's frame study: idle breath with back exhaust, a heavy shuffle walk, the braced
	/// firing stance with a 1 px recoil shudder, barrel spin-up and heat, the overheat vent with lowered smoking guns, the
	/// far gun raised to track, a crouch-hop-land, the stagger and the damaged loop that ends in the nuke going off.</para>
	/// <para><b>Attacks</b> (timings as 0.23.0 unless noted):
	/// <list type="number">
	/// <item>Passive back cactus nuke every 4 s (paused in 2 and 4, active in 7): 8-tile "!" zone, 1.5 s fall.</item>
	/// <item>Twin minigun sweeps (bottom-&gt;up, 0.7 s pause, up-&gt;down) while walking; ends in a 0.5 s vent (0.24.0).</item>
	/// <item>Leap around a player dropping 3 rolling cacti.</item>
	/// <item>1.0 s spin-up and 3.5 s barrage with two drifting safe corridors; ends in a 0.5 s vent (0.24.0).</item>
	/// <item>0.8 s steam charge, then a one-screen ram.</item>
	/// <item>The far Cak-ti arm tracks the target for 1.2 s, locks 0.3 s, and fires a lethal pressurized spike.</item>
	/// <item>At 30% life: the shield hover; losing 5% max life breaks it into a 3 s stun.</item>
	/// </list></para>
	/// </summary>
	[AutoloadBossHead]
	public partial class Mechactus : BossNPC
	{
		public enum Phase
		{
			Intro,
			Idle,
			MinigunArcs,
			JumpCacti,
			MinigunBarrage,
			SteamDash,
			ShoulderSniper,
			ShieldHover,
			ShieldStun,
			Retreat,
			Dying,
		}

		// Expert durability before armor is about 79% of the Conductor's, including the hover shield.
		// 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%"): life and every hit; a shot's is the even number it lands on (ExpertStats)
		public const int ExpertLife = 10080;
		public const float LifePerExtraPlayer = 0.35f;
		public const int BaseDefense = 10;
		public const int ExpertContactDamage = 53;
		public const int DashContactDamage = 105;
		public const int MissileBlastDamage = 110;
		public const int SpikeDamage = 34;
		public const int RollingCactusDamage = 54;
		public const int PressurizedSpikeBaseDamage = 140;

		// --- Sizing & Pacing (0.24.0: the rig is 60% of v1's) ---
		public const int HitboxWidth = R.BodyRight - R.BodyLeft;
		public const int HitboxHeight = -R.BodyTop;
		public const float RigShiftX = (R.BodyLeft + R.BodyRight) * 0.5f;
		public const int DowntimeTicks = 120;                      // 2.0 seconds between attacks
		public const float DespawnRange = 280f * 16f;
		public const float FightRange = 180f * 16f;

		// --- The shuffle walk (0.24.0): R.WalkFrames frames held R.WalkTicks each, root motion R.WalkAdvance on frame changes ---
		public const int WalkCycleTicks = R.WalkCycleTicks;
		public const int StompFrameA = 8, StompFrameB = 18;   // the frames each step lands on (dust and thud)
		private static readonly byte[] walkFrameOfTick = BuildWalkTable();
		public const float HoldDistance = 7.5f * 16f;
		public const int SurfaceScanUp = 6, SurfaceScanDown = 14;

		// --- Intro (0.63.2: faster, smoother 9-frame meteor fall -> crater slam/settle -> 4-stage hydraulic rise -> visor ignition) ---
		public const int IntroFallTicks = 30;
		public const int IntroCrouchEnd = 44;
		public const int IntroEyesOnTick = 76;
		public const int IntroTicks = 108;
		public const int TitleHoldTicks = 90;
		public const int CameraEaseTicks = 22;
		public const float CameraLockRange = 160f * 16f;

		// --- Attack 1: Passive Back Cactus Nuke ---
		public const int MissileInterval = 240;        // every 4.0 seconds
		public const int NukeReloadTicks = 50;         // a new nuke rises into the rack (visual)

		// --- Attack 2: Sequential Minigun Spike Sweeps (missiles STOP) ---
		public const int ArcWindupTicks = 18;
		public const int ArcSweepTicks = 48;           // 13 sequential shots every 4 ticks across 120 deg
		public const int ArcPauseTicks = 42;           // 0.7 seconds between upward & downward sweeps
		public const int ArcShotInterval = 4;
		public const float ArcHalfAngleDeg = 60f;      // 120-deg front arc
		public const float ArcSpikeSpeed = 10.4f;
		public const int VentTicks = 30;               // 0.24.0: the overheat vent that ends a minigun attack
		public const int ArcFireEnd = ArcWindupTicks + ArcSweepTicks + ArcPauseTicks + ArcSweepTicks;
		public const int ArcTotalTicks = ArcFireEnd + VentTicks;

		// --- Attack 3: Jump Around Player + 3 Rolling Cacti ---
		public const int JumpCrouchTicks = 24;
		public const int JumpAirTicks = 60;
		public const int JumpRecoverTicks = 20;
		public const float JumpApexHeight = 180f;      // 0.24.0: 250 -> 180 with the smaller body
		public const int JumpTotalTicks = JumpCrouchTicks + JumpAirTicks + JumpRecoverTicks;

		// --- Attack 4: 1.0 s Spin Charge + 3.5 s 140-deg Rapid Barrage (missiles STOP) ---
		public const int BarrageChargeTicks = 60;      // 1.0 second spin-up
		public const int BarrageFireTicks = 210;       // 3.5 seconds rapid fire
		public const int BarrageShotInterval = 3;
		public const float BarrageHalfAngleDeg = 70f;  // 140-deg spread
		public const float BarrageGapHalfDeg = 12.5f;  // guaranteed moving 25-deg safe corridors
		public const float BarrageSpikeSpeed = 11.0f;
		public const int BarrageFireEnd = BarrageChargeTicks + BarrageFireTicks;
		public const int BarrageTotalTicks = BarrageFireEnd + VentTicks;

		// --- Attack 5: 0.8 s Steam Charge + 1-Screen (1920 px) Ram ---
		public const int DashChargeTicks = 48;
		public const int DashRamTicks = 60;            // 60 ticks * 32 px/tick = 1920 px
		public const float DashSpeed = 32f;
		public const int DashBrakeTicks = 18;
		public const int DashTotalTicks = DashChargeTicks + DashRamTicks + DashBrakeTicks;

		// --- Attack 6: the far Cak-ti arm (1.2 s tracking, 0.3 s lock, pressurized spike) ---
		public const int SniperTrackTicks = 72;
		public const int SniperLockTicks = 18;
		public const int SniperFireTick = SniperTrackTicks + SniperLockTicks;
		public const int SniperTotalTicks = SniperFireTick + 22;
		public const float PressurizedSpikeSpeed = 22f; // x3 updates/tick = 66 px/tick

		// --- Attack 7: <=30% Life Shield Hover (35% DR, -5% HP break -> 3.0 s Stun) ---
		public const float ShieldTriggerFraction = 0.30f;
		public const float ShieldBreakFraction = 0.05f;
		public const float ShieldDamageReduction = 0.35f;
		public const float HoverAltitude = 76f;        // 0.24.0: 112 -> 76 with the smaller body
		public const int HoverRiseTicks = 30;
		public const int StunDurationTicks = 180;

		// --- Retreat & Death (0.63.2: faster, smoother 10-frame hydraulic buckling -> back-missile blast -> desert collapse & wreck) ---
		public const int RetreatTicks = 75;
		public const int DeathBlastTick = 64;
		public const int DeathTicks = 118;

		// Synced state fields (via SendExtraAI)
		private Vector2 introStart;
		private Vector2 landingSpot;
		private Vector2 jumpStart;
		private Vector2 jumpDest;
		private Vector2 sniperAimDir = -Vector2.UnitX;
		private int missileClock;
		private int stepClock;
		private int shieldBreakLife;
		private int stunLandTick = -1;
		private sbyte dashDir = -1;
		private byte lastAttack;
		private byte fighterTurn;
		private bool shieldUsed;
		private bool playerScaled;
		private bool walking;
		private ushort barrageSeed;

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;
		protected override int DefeatCardTick => DeathBlastTick;

		public Vector2 RigOrigin => NPC.Bottom + new Vector2(RigShiftX * NPC.spriteDirection, 0f);

		/// <summary>A rig point (game px, facing left) in the world for the current facing.</summary>
		private Vector2 RigToWorld(float rx, float ry) => RigOrigin + new Vector2(rx * -NPC.spriteDirection, ry);

		private Player TargetPlayer {
			get {
				if (NPC.target >= 0 && NPC.target < Main.maxPlayers) {
					Player p = Main.player[NPC.target];
					if (p != null && p.active && !p.dead) {
						return p;
					}
				}
				return null;
			}
		}

		public override void SetStaticDefaults() {
			CogpunkSets.Plant[Type] = true;
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.OnFire] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.72f,
				PortraitScale = 0.9f,
				Position = new Vector2(6f, 22f),
				PortraitPositionYOverride = 28f,
			});
			CogpunkSets.Mechanical[Type] = true;
			LoadVisuals();
		}

		public override void Unload() {
			UnloadVisuals();
		}

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<BossBars.MechactusBossBar>();          // 0.47.0: Cogpunk's boss bar in its colours
			NPC.width = HitboxWidth;
			NPC.height = HitboxHeight;
			NPC.lifeMax = ExpertStats.Base(ExpertLife);
			NPC.defense = BaseDefense;
			NPC.damage = ExpertStats.Base(ExpertContactDamage);
			NPC.knockBackResist = 0f;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.boss = true;
			NPC.npcSlots = 12f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 12);
			NPC.SpawnWithHigherTime(30);
			if (!Main.dedServ) {
				Music = MusicID.Boss3;
			}
		}

		public override void ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment) {
			NPC.lifeMax = (int)Math.Round(ExpertStats.Snap(NPC.lifeMax, ExpertLife) * bossAdjustment * PlayerFactor(numPlayers));
			NPC.damage = ExpertStats.Snap(NPC.damage, ExpertContactDamage);
			playerScaled = true;
		}

		public static float PlayerFactor(int players) => 1f + LifePerExtraPlayer * Math.Max(0, players - 1);

		public override void OnSpawn(IEntitySource source) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (!playerScaled) {
				int players = Math.Max(1, NPC.GetActivePlayerCount());
				NPC.lifeMax = (int)Math.Round(NPC.lifeMax * PlayerFactor(players));
				NPC.life = NPC.lifeMax;
				playerScaled = true;
			}
			introStart = NPC.Bottom;
			if (NPC.ai[2] > 16f && NPC.ai[3] > 16f) {
				landingSpot = new Vector2(NPC.ai[2], NPC.ai[3]);
			}
			else {
				landingSpot = FindGroundBelow(NPC.Center, 64);
			}
			NPC.ai[2] = 0f;
			NPC.ai[3] = 0f;
			NPC.TargetClosest(faceTarget: false);
			Player t = TargetPlayer;
			int dir = t != null && t.Center.X > landingSpot.X ? 1 : -1;
			NPC.direction = NPC.spriteDirection = dir;
			dashDir = (sbyte)dir;
			missileClock = MissileInterval - 90;   // first back nuke fires 1.5 s into combat
			NPC.netUpdate = true;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life >= NPC.lifeMax);
			writer.Write(introStart.X);
			writer.Write(introStart.Y);
			writer.Write(landingSpot.X);
			writer.Write(landingSpot.Y);
			writer.Write(jumpStart.X);
			writer.Write(jumpStart.Y);
			writer.Write(jumpDest.X);
			writer.Write(jumpDest.Y);
			writer.Write(sniperAimDir.X);
			writer.Write(sniperAimDir.Y);
			writer.Write((short)Math.Clamp(missileClock, 0, MissileInterval));
			writer.Write((short)Math.Clamp(stepClock, 0, WalkCycleTicks));
			writer.Write(shieldBreakLife);
			writer.Write((short)stunLandTick);
			writer.Write(dashDir);
			writer.Write(lastAttack);
			writer.Write(shieldUsed);
			writer.Write(walking);
			writer.Write(barrageSeed);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			introStart = ReadVec(reader, NPC.Bottom);
			landingSpot = ReadVec(reader, NPC.Bottom);
			jumpStart = ReadVec(reader, NPC.Bottom);
			jumpDest = ReadVec(reader, NPC.Bottom);
			sniperAimDir = ReadVec(reader, -Vector2.UnitX);
			missileClock = Math.Clamp((int)reader.ReadInt16(), 0, MissileInterval);
			stepClock = Math.Clamp((int)reader.ReadInt16(), 0, WalkCycleTicks - 1);
			shieldBreakLife = reader.ReadInt32();
			stunLandTick = reader.ReadInt16();
			dashDir = reader.ReadSByte();
			if (dashDir == 0) {
				dashDir = -1;
			}
			lastAttack = reader.ReadByte();
			shieldUsed = reader.ReadBoolean();
			walking = reader.ReadBoolean();
			barrageSeed = reader.ReadUInt16();
			if (lifeMax > 0 && lifeMax != NPC.lifeMax) {
				NPC.lifeMax = lifeMax;
				if (full) {
					NPC.life = lifeMax;
				}
			}
		}

		private static Vector2 ReadVec(BinaryReader reader, Vector2 fallback) {
			float x = reader.ReadSingle();
			float y = reader.ReadSingle();
			return float.IsFinite(x) && float.IsFinite(y) ? new Vector2(x, y) : fallback;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Desert,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<MechactusBag>()));
			npcLoot.Add(Manuals.ManualDrop.Of<Manuals.Items.CactusSchematic>());
			// No Mechactus Core here. 0.24.0 had the boss drop it; 0.29.1 (user: "the boss should not drop it anymore since it is
			// a artifact (only one per world). it now should only drop from the cactus explosion after defeating mechactus"):
			// it comes only out of the Metal Cactus's explosion (Secrets.MetalCactus.MetalCactusDetonation, from OnKill).
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			MechactusBag.AddContents(classic);
			npcLoot.Add(classic);
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.GreaterHealingPotion;
		}

		public override void OnKill() {
			NPC.SetEventFlagCleared(ref MechactusSystem.DownedFlag, -1);
			Secrets.MetalCactus.MetalCactusDetonation.Begin(NPC.Center);   // 0.29.0: right after the death cinematic
		}

		public override void BossHeadSlot(ref int index) {
			if ((CurrentPhase == Phase.Intro && Timer < IntroFallTicks) || (CurrentPhase == Phase.Dying && Timer >= DeathBlastTick)) {
				index = -1;
			}
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return CurrentPhase switch {
				Phase.Intro => Timer >= IntroFallTicks && Timer < IntroFallTicks + 10,
				Phase.ShieldStun or Phase.Retreat or Phase.Dying => false,
				_ => true,
			};
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (CurrentPhase == Phase.SteamDash && Timer >= DashChargeTicks && Timer < DashChargeTicks + DashRamTicks) {
				float ratio = DashContactDamage / (float)ExpertContactDamage;
				modifiers.SourceDamage *= ratio;
				modifiers.Knockback *= 2.2f;
				target.velocity.X = dashDir * 14f;
				target.velocity.Y = Math.Min(target.velocity.Y, -6.5f);
			}
		}

		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			if (CurrentPhase == Phase.ShieldHover) {
				modifiers.FinalDamage *= 1f - ShieldDamageReduction;
			}
		}

		protected override void OnDeathStarted() {
			NPC.velocity = Vector2.Zero;
			NPC.netUpdate = true;
		}

		protected override void UpdateBoss() {
			MechactusSystem.Track(NPC.whoAmI);
			NPC.dontTakeDamage = CurrentPhase is Phase.Intro or Phase.Retreat or Phase.Dying;
			// The guns' aims first: this tick's shots leave the muzzles the guns are drawn at (a barrage shot's angle is
			// known from the timer, so the gun is already on it when the spike spawns).
			UpdateAims();
			walking = false;

			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro(t);
					break;
				case Phase.Idle:
					RunIdle(t);
					break;
				case Phase.MinigunArcs:
					RunMinigunArcs(t);
					break;
				case Phase.JumpCacti:
					RunJumpCacti(t);
					break;
				case Phase.MinigunBarrage:
					RunMinigunBarrage(t);
					break;
				case Phase.SteamDash:
					RunSteamDash(t);
					break;
				case Phase.ShoulderSniper:
					RunShoulderSniper(t);
					break;
				case Phase.ShieldHover:
					RunShieldHover(t);
					break;
				case Phase.ShieldStun:
					RunShieldStun(t);
					break;
				case Phase.Retreat:
					RunRetreat(t);
					break;
				case Phase.Dying:
					NPC.velocity = Vector2.Zero;
					UpdateDeath();
					break;
				default:
					if (IsAuthority) {
						ChangeState((int)Phase.Idle);
					}
					break;
			}

			// Passive Attack 1 (Back Cactus Nuke): every 4 s, EXCEPT during Attack 2 (MinigunArcs) and Attack 4
			// (MinigunBarrage); explicitly ACTIVE in Attack 7 (ShieldHover).
			if (CurrentPhase is Phase.Idle or Phase.JumpCacti or Phase.SteamDash or Phase.ShoulderSniper or Phase.ShieldHover) {
				TickBackMissiles();
			}
			else if (missileClock < NukeReloadTicks) {
				missileClock++;                         // a launched nuke still finishes reloading
			}

			if (IsAuthority && CurrentPhase is not (Phase.Intro or Phase.Retreat or Phase.Dying)) {
				CheckTargetAndDespawn();
			}

			if (!Main.dedServ) {
				RunVisualEffects(t);
			}
		}

		// =========================================================================
		// Intro: Meteor Fall -> Crater Slam -> Hydraulic Rise -> Visor Eye ON
		// =========================================================================
		private void RunIntro(int t) {
			NPC.velocity = Vector2.Zero;
			if (landingSpot == Vector2.Zero) {
				landingSpot = NPC.Bottom;
			}
			if (introStart == Vector2.Zero) {
				introStart = landingSpot - new Vector2(0f, MechactusSummon.MeteorDropHeight);
			}

			if (t < IntroFallTicks) {
				float u = t / (float)IntroFallTicks;
				NPC.Bottom = Vector2.Lerp(introStart, landingSpot, u * u);
			}
			else {
				NPC.Bottom = landingSpot;
				if (t == IntroEyesOnTick) {
					FaceTarget();
				}
			}

			if (IsAuthority && t >= IntroTicks) {
				ChangeState((int)Phase.Idle);
			}
		}

		// =========================================================================
		// Movement: the heavy shuffle walk (root motion on walk frame changes)
		// =========================================================================
		private void FaceTarget() {
			Player p = TargetPlayer;
			if (p != null && Math.Abs(p.Center.X - NPC.Center.X) > 12f) {
				int dir = p.Center.X > NPC.Center.X ? 1 : -1;
				NPC.direction = NPC.spriteDirection = dir;
			}
		}

		/// <summary>The walk frame a step clock shows (0..R.WalkFrames-1): each frame holds its own R.WalkTicks.</summary>
		private static int WalkFrameAt(int clock) => walkFrameOfTick[Math.Clamp(clock, 0, WalkCycleTicks - 1)];

		private static byte[] BuildWalkTable() {
			byte[] table = new byte[Math.Max(1, R.WalkCycleTicks)];
			int tick = 0;
			for (int f = 0; f < R.WalkFrames && f < R.WalkTicks.Length; f++) {
				for (int k = 0; k < R.WalkTicks[f] && tick < table.Length; k++) {
					table[tick++] = (byte)f;
				}
			}
			for (; tick < table.Length; tick++) {
				table[tick] = (byte)(R.WalkFrames - 1);
			}
			return table;
		}

		/// <summary>
		/// One tick of the walk: the step clock runs only while the target is farther than <see cref="HoldDistance"/> and
		/// ahead of the facing (a forward walk is never played backwards). The body moves exactly the art's step
		/// (<see cref="R.WalkAdvance"/>) when a walk frame begins, so a planted foot never slides (D4: root motion).
		/// </summary>
		private void StepWalk(bool allowTurn = true) {
			if (allowTurn) {
				FaceTarget();
			}
			Player target = TargetPlayer;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int moveDir = dx >= 0f ? 1 : -1;
			bool shouldAdvance = target != null && Math.Abs(dx) > HoldDistance && moveDir == NPC.spriteDirection;
			NPC.velocity = Vector2.Zero;
			if (!shouldAdvance) {
				SnapToSurface();
				return;
			}

			walking = true;
			int before = WalkFrameAt(stepClock);
			stepClock = (stepClock + 1) % WalkCycleTicks;
			int after = WalkFrameAt(stepClock);
			if (after != before) {
				int advance = R.WalkAdvance[after];
				if (advance != 0) {
					float nextX = Math.Clamp(NPC.Center.X + moveDir * advance, 320f, Main.maxTilesX * 16f - 320f);
					NPC.Center = new Vector2(nextX, NPC.Center.Y);
				}
				if (!Main.dedServ && (after == StompFrameA || after == StompFrameB)) {
					Stomp(after == StompFrameA);
				}
			}
			SnapToSurface();
		}

		private void SnapToSurface() {
			float groundY = FindSurfaceNear(NPC.Center.X, NPC.Bottom.Y);
			NPC.Bottom = new Vector2(NPC.Bottom.X, MathHelper.Lerp(NPC.Bottom.Y, groundY, 0.45f));
		}

		private static float FindSurfaceNear(float worldX, float currentBottomY) {
			int tx = Math.Clamp((int)(worldX / 16f), 10, Main.maxTilesX - 11);
			int baseTy = Math.Clamp((int)(currentBottomY / 16f), 10, Main.maxTilesY - 11);
			for (int y = baseTy - SurfaceScanUp; y <= baseTy + SurfaceScanDown; y++) {
				if (IsGroundTile(tx, y) && !IsGroundTile(tx, y - 1)) {
					return y * 16f;
				}
			}
			return currentBottomY;
		}

		private static Vector2 FindGroundBelow(Vector2 fromWorld, int maxTilesDown) {
			int tx = Math.Clamp((int)(fromWorld.X / 16f), 15, Main.maxTilesX - 16);
			int ty0 = Math.Clamp((int)(fromWorld.Y / 16f), 15, Main.maxTilesY - 16);
			int limit = Math.Min(Main.maxTilesY - 20, ty0 + maxTilesDown);
			for (int y = Math.Max(15, ty0 - 8); y <= limit; y++) {
				if (IsGroundTile(tx, y) && !IsGroundTile(tx, y - 1)) {
					return new Vector2(tx * 16f + 8f, y * 16f);
				}
			}
			return fromWorld;
		}

		private static bool IsGroundTile(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile t, 2) && t.HasTile && !t.IsActuated
				&& (Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType]);
		}

		// =========================================================================
		// Downtime (2.0 seconds) & Attack Selection
		// =========================================================================
		private void RunIdle(int t) {
			StepWalk(allowTurn: true);

			if (!IsAuthority) {
				return;
			}
			if (TryEnterShieldHover()) {
				return;
			}
			if (t >= DowntimeTicks && EnsureTarget()) {
				PickNextAttack();
			}
		}

		private bool TryEnterShieldHover() {
			if (shieldUsed || NPC.life > (int)Math.Round(NPC.lifeMax * ShieldTriggerFraction)) {
				return false;
			}
			shieldUsed = true;
			int loseAmount = Math.Max(1, (int)Math.Round(NPC.lifeMax * ShieldBreakFraction));
			shieldBreakLife = Math.Max(1, NPC.life - loseAmount);
			landingSpot = new Vector2(NPC.Bottom.X, FindSurfaceNear(NPC.Center.X, NPC.Bottom.Y));
			ChangeState((int)Phase.ShieldHover);
			return true;
		}

		private void EndAttack() {
			if (!IsAuthority) {
				return;
			}
			if (TryEnterShieldHover()) {
				return;
			}
			ChangeState((int)Phase.Idle);
		}

		private void PickNextAttack() {
			EnsureTarget();
			FaceTarget();
			Span<Phase> pool = stackalloc Phase[5] {
				Phase.MinigunArcs,
				Phase.JumpCacti,
				Phase.MinigunBarrage,
				Phase.SteamDash,
				Phase.ShoulderSniper,
			};
			Phase pick = pool[Main.rand.Next(pool.Length)];
			for (int tries = 0; tries < 4 && (byte)pick == lastAttack; tries++) {
				pick = pool[Main.rand.Next(pool.Length)];
			}
			lastAttack = (byte)pick;

			if (pick == Phase.JumpCacti) {
				PrepareJump();
			}
			else if (pick == Phase.SteamDash) {
				Player target = TargetPlayer;
				dashDir = (sbyte)(target != null && target.Center.X >= NPC.Center.X ? 1 : -1);
				NPC.direction = NPC.spriteDirection = dashDir;
			}
			else if (pick == Phase.ShoulderSniper) {
				UpdateSniperTracking();
			}
			else if (pick == Phase.MinigunBarrage) {
				barrageSeed = (ushort)Main.rand.Next(1, ushort.MaxValue);   // the spray's angles, the same on every side
			}
			ChangeState((int)pick);
		}

		// =========================================================================
		// Attack 1: Passive Back Cactus Nuke (every 4.0 s, 8-tile "!" zone, 1.5 s fall)
		// =========================================================================
		private void TickBackMissiles() {
			missileClock++;
			if (!IsAuthority || missileClock < MissileInterval) {
				return;
			}
			Player fighter = NextFighter();
			if (fighter == null) {
				return;
			}
			missileClock = 0;
			float leadX = Math.Clamp(fighter.Center.X + fighter.velocity.X * 18f, 320f, Main.maxTilesX * 16f - 320f);
			Vector2 ground = FindGroundBelow(new Vector2(leadX, fighter.Bottom.Y), 32);
			Vector2 nuke = NukeLaunchWorld(BodyFrame());
			float domeJitter = Main.rand.NextFloat(-0.12f, 0.12f);
			int type = ModContent.ProjectileType<MechactusMissile>();
			int dmg = ExpertStats.HostileProjectile(NPC, MissileBlastDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), nuke, Vector2.Zero, type, dmg, 4f, out _,
				ai0: ground.X, ai1: ground.Y, ai2: domeJitter);
			NPC.netUpdate = true;
		}

		private Player NextFighter() {
			int count = 0;
			foreach (Player p in Main.ActivePlayers) {
				if (!p.dead && Vector2.DistanceSquared(p.Center, NPC.Center) <= FightRange * FightRange) {
					count++;
				}
			}
			if (count == 0) {
				return TargetPlayer;
			}
			int pick = fighterTurn++ % count;
			foreach (Player p in Main.ActivePlayers) {
				if (!p.dead && Vector2.DistanceSquared(p.Center, NPC.Center) <= FightRange * FightRange && pick-- == 0) {
					return p;
				}
			}
			return TargetPlayer;
		}

		// =========================================================================
		// Attack 2: Sequential Minigun Spike Sweeps (120 deg bottom->up, 0.7 s pause, up->down) + vent
		// =========================================================================
		/// <summary>The sweep's angle at tick <paramref name="t"/> (pitch-down degrees; every side computes it).</summary>
		public static float SweepAngle(int t) {
			int s1 = ArcWindupTicks, s1End = s1 + ArcSweepTicks, s2 = s1End + ArcPauseTicks, s2End = s2 + ArcSweepTicks;
			if (t < s1) {
				return ArcHalfAngleDeg;                                  // winding up to the bottom of the arc
			}
			if (t <= s1End) {
				return MathHelper.Lerp(ArcHalfAngleDeg, -ArcHalfAngleDeg, (t - s1) / (float)ArcSweepTicks);
			}
			if (t < s2) {
				return -ArcHalfAngleDeg;                                 // the pause, aimed at the top
			}
			if (t <= s2End) {
				return MathHelper.Lerp(-ArcHalfAngleDeg, ArcHalfAngleDeg, (t - s2) / (float)ArcSweepTicks);
			}
			return ArcHalfAngleDeg;
		}

		private void RunMinigunArcs(int t) {
			StepWalk(allowTurn: t < ArcWindupTicks);

			int sweep1Start = ArcWindupTicks;
			int sweep1End = sweep1Start + ArcSweepTicks;
			int sweep2Start = sweep1End + ArcPauseTicks;
			int sweep2End = sweep2Start + ArcSweepTicks;
			bool inSweep1 = t >= sweep1Start && t <= sweep1End;
			bool inSweep2 = t >= sweep2Start && t <= sweep2End;

			if ((inSweep1 || inSweep2) && (t - (inSweep1 ? sweep1Start : sweep2Start)) % ArcShotInterval == 0) {
				float localDeg = SweepAngle(t);
				// The near (hip) gun takes every other shot it can reach; the far arm takes the rest.
				bool near = ((t / ArcShotInterval) & 1) == 0 && localDeg >= R.NearMin && localDeg <= R.NearMax;
				FireFromGun(near, localDeg, ArcSpikeSpeed);
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.25f, Volume = 0.55f, MaxInstances = 4 }, MuzzleWorld(near));
				}
			}

			if (IsAuthority && t >= ArcTotalTicks) {
				EndAttack();
			}
		}

		/// <summary>The server spawns a spike from a gun's drawn muzzle, flying at <paramref name="localPitchDownDeg"/>.</summary>
		private void FireFromGun(bool near, float localPitchDownDeg, float speed) {
			Flash(near);
			if (!IsAuthority) {
				return;
			}
			Vector2 muzzle = MuzzleWorld(near);
			float rad = MathHelper.ToRadians(localPitchDownDeg);
			Vector2 dir = new(NPC.spriteDirection * MathF.Cos(rad), MathF.Sin(rad));
			int type = ModContent.ProjectileType<MechactusSpike>();
			int dmg = ExpertStats.HostileProjectile(NPC, SpikeDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), muzzle, dir * speed, type, dmg, 1.5f, out _);
		}

		// =========================================================================
		// Attack 3: Jump Around Player + Drop 3 High-Damage Rolling Cacti
		// =========================================================================
		private void PrepareJump() {
			jumpStart = NPC.Bottom;
			Player target = TargetPlayer;
			float targetX = target != null ? target.Center.X : NPC.Center.X + NPC.spriteDirection * 240f;
			float hopSign = targetX >= NPC.Center.X ? 1f : -1f;
			float desiredX = targetX + hopSign * 150f;
			desiredX = Math.Clamp(desiredX, 400f, Main.maxTilesX * 16f - 400f);
			jumpDest = FindGroundBelow(new Vector2(desiredX, target != null ? target.Bottom.Y : NPC.Bottom.Y), 32);
		}

		private void RunJumpCacti(int t) {
			NPC.velocity = Vector2.Zero;
			if (t < JumpCrouchTicks) {
				FaceTarget();
				SnapToSurface();
				return;
			}

			int airT = t - JumpCrouchTicks;
			if (airT <= JumpAirTicks) {
				float u = airT / (float)JumpAirTicks;
				Vector2 pos = Vector2.Lerp(jumpStart, jumpDest, u);
				pos.Y -= MathF.Sin(u * MathHelper.Pi) * JumpApexHeight;
				NPC.Bottom = pos;

				if (IsAuthority && (airT == 14 || airT == 30 || airT == 46)) {
					int idx = airT == 14 ? -1 : (airT == 30 ? 0 : 1);
					int cactusType = ModContent.ProjectileType<MechactusRollingCactus>();
					int dmg = ExpertStats.HostileProjectile(NPC, RollingCactusDamage);
					Vector2 dropVel = new(idx * 3.8f + NPC.spriteDirection * 1.1f, 2.5f);
					float spinOffset = idx * 0.26f;
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Bottom - new Vector2(0f, 14f), dropVel,
						cactusType, dmg, 3f, out _, ai1: spinOffset);
				}
				return;
			}

			NPC.Bottom = jumpDest;
			SnapToSurface();
			if (IsAuthority && t >= JumpTotalTicks) {
				EndAttack();
			}
		}

		// =========================================================================
		// Attack 4: 1.0 s Spin Charge + 3.5 s 140-deg Rapid Barrage with Safe Gaps + vent
		// =========================================================================
		/// <summary>
		/// Shot <paramref name="shot"/>'s angle (pitch-down degrees) for gun <paramref name="gun"/>: a hash of the synced
		/// <see cref="barrageSeed"/>, pushed out of two drifting 25-degree corridors; every side gets the same spray, so the
		/// guns are drawn pointing where each spike goes.
		/// </summary>
		private float BarrageAngle(int fireT, int gun) {
			int shot = fireT / BarrageShotInterval;
			uint h = (uint)barrageSeed * 2654435761u ^ (uint)(shot * 2 + gun) * 2246822519u;
			h ^= h >> 15;
			h *= 2654435761u;
			h ^= h >> 13;
			float u = (h & 0xFFFF) / 65535f;
			float candidate = MathHelper.Lerp(-BarrageHalfAngleDeg, BarrageHalfAngleDeg, u);
			float gap1 = MathF.Sin(shot * BarrageShotInterval * 0.048f) * 36f;
			float gap2 = gap1 >= 0f ? gap1 - 54f : gap1 + 54f;
			candidate = PushOutOfCorridor(candidate, gap1, BarrageGapHalfDeg);
			candidate = PushOutOfCorridor(candidate, gap2, BarrageGapHalfDeg);
			return MathHelper.Clamp(candidate, -BarrageHalfAngleDeg, BarrageHalfAngleDeg);
		}

		private void RunMinigunBarrage(int t) {
			StepWalk(allowTurn: t < BarrageChargeTicks);

			if (t >= BarrageChargeTicks && t < BarrageFireEnd) {
				int fireT = t - BarrageChargeTicks;
				if (fireT % BarrageShotInterval == 0) {
					int shots = (fireT / BarrageShotInterval) % 2 == 0 ? 2 : 1;
					for (int s = 0; s < shots; s++) {
						float angle = BarrageAngle(fireT, s);
						bool near = s == 0 && angle >= R.NearMin && angle <= R.NearMax;
						FireFromGun(near, angle, BarrageSpikeSpeed + ((fireT + s * 7) % 5 - 2) * 0.35f);
					}
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.35f, Volume = 0.5f, MaxInstances = 5 }, MuzzleWorld(true));
					}
				}
			}

			if (IsAuthority && t >= BarrageTotalTicks) {
				EndAttack();
			}
		}

		private static float PushOutOfCorridor(float angleDeg, float gapCenter, float gapHalf) {
			float diff = angleDeg - gapCenter;
			if (MathF.Abs(diff) < gapHalf) {
				return gapCenter + (diff >= 0f ? gapHalf + 2f : -(gapHalf + 2f));
			}
			return angleDeg;
		}

		// =========================================================================
		// Attack 5: 0.8 s Stationary Steam Charge + 1-Screen (1920 px) Heavy Ram
		// =========================================================================
		private void RunSteamDash(int t) {
			NPC.velocity = Vector2.Zero;
			NPC.direction = NPC.spriteDirection = dashDir;

			if (t < DashChargeTicks) {
				SnapToSurface();
				return;
			}

			if (t < DashChargeTicks + DashRamTicks) {
				float nextX = Math.Clamp(NPC.Center.X + dashDir * DashSpeed, 320f, Main.maxTilesX * 16f - 320f);
				NPC.Center = new Vector2(nextX, NPC.Center.Y);
				SnapToSurface();
				return;
			}

			float brake = 1f - (t - DashChargeTicks - DashRamTicks) / (float)DashBrakeTicks;
			float skidX = Math.Clamp(NPC.Center.X + dashDir * DashSpeed * 0.25f * Math.Max(0f, brake), 320f, Main.maxTilesX * 16f - 320f);
			NPC.Center = new Vector2(skidX, NPC.Center.Y);
			SnapToSurface();

			if (IsAuthority && t >= DashTotalTicks) {
				EndAttack();
			}
		}

		// =========================================================================
		// Attack 6: the far Cak-ti arm (1.2 s tracking, 0.3 s lock, pressurized spike)
		// =========================================================================
		private void UpdateSniperTracking() {
			Player target = TargetPlayer;
			if (target == null) {
				return;
			}
			FaceTarget();
			Vector2 pivot = PivotWorld(false);
			Vector2 delta = target.Center - pivot;
			if (delta.LengthSquared() > 1f) {
				sniperAimDir = Vector2.Normalize(delta);
			}
		}

		/// <summary>The sniper's aim as a pitch-down angle in the facing frame, held to the far arm's range.</summary>
		private float SniperPitch() {
			float localX = sniperAimDir.X * NPC.spriteDirection;
			float pitch = MathHelper.ToDegrees(MathF.Atan2(sniperAimDir.Y, Math.Max(0.05f, localX)));
			if (localX < 0.05f) {
				pitch = sniperAimDir.Y < 0f ? R.GunMin : R.GunMax;        // behind: straight up or down, the arm's limits
			}
			return MathHelper.Clamp(pitch, R.GunMin, R.GunMax);
		}

		private void RunShoulderSniper(int t) {
			if (t < SniperTrackTicks) {
				StepWalk(allowTurn: true);
				UpdateSniperTracking();
				if (IsAuthority && t == SniperTrackTicks - 1) {
					NPC.netUpdate = true;   // the locked aim, exactly, at the lock
				}
				return;
			}

			NPC.velocity = Vector2.Zero;
			SnapToSurface();

			if (t == SniperFireTick) {
				Vector2 muzzle = MuzzleWorld(false);
				Vector2 dir = SniperShotDirection();
				Flash(false);
				if (IsAuthority) {
					int type = ModContent.ProjectileType<MechactusPressurizedSpike>();
					int dmg = ExpertStats.HostileProjectile(NPC, PressurizedSpikeBaseDamage);
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), muzzle, dir * PressurizedSpikeSpeed, type, dmg, 6f, out _);
				}
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item36 with { Pitch = 0.35f, Volume = 1f }, muzzle);
					SoundEngine.PlaySound(SoundID.Item62 with { Pitch = 0.45f, Volume = 0.85f }, muzzle);
					Punch(muzzle, 5f, 14);
				}
			}

			if (IsAuthority && t >= SniperTotalTicks) {
				EndAttack();
			}
		}

		/// <summary>The rail spike flies along the far gun's drawn barrel (its aim, which tracked the target exactly).</summary>
		private Vector2 SniperShotDirection() {
			float rad = MathHelper.ToRadians(FarAim);
			return new Vector2(NPC.spriteDirection * MathF.Cos(rad), MathF.Sin(rad));
		}

		// =========================================================================
		// Attack 7: <=30% Life Overdrive Shield Hover (35% DR, -5% HP break -> 3.0 s Stun)
		// =========================================================================
		private void RunShieldHover(int t) {
			NPC.velocity = Vector2.Zero;
			FaceTarget();

			float baseGround = FindSurfaceNear(NPC.Center.X, landingSpot.Y > 16f ? landingSpot.Y : NPC.Bottom.Y);
			float hoverY = baseGround - HoverAltitude;
			if (t < HoverRiseTicks) {
				float u = t / (float)HoverRiseTicks;
				NPC.Bottom = new Vector2(NPC.Bottom.X, MathHelper.Lerp(baseGround, hoverY, MathHelper.SmoothStep(0f, 1f, u)));
			}
			else {
				float bob = MathF.Round(MathF.Sin((t - HoverRiseTicks) * 0.1f) * 2f);
				NPC.Bottom = new Vector2(NPC.Bottom.X, hoverY + bob);
			}

			if (t >= HoverRiseTicks) {
				int hoverT = t - HoverRiseTicks;
				// Pattern A (every 26 ticks): alternating 7/6-spike fans across 126/105 deg, from both guns
				if (hoverT % 26 == 0) {
					bool shifted = ((hoverT / 26) & 1) == 1;
					int count = shifted ? 6 : 7;
					float span = shifted ? 105f : 126f;
					for (int i = 0; i < count; i++) {
						float deg = MathHelper.Lerp(-span * 0.5f, span * 0.5f, i / (float)(count - 1)) + 10f;
						bool near = (i & 1) == 0 && deg >= R.NearMin && deg <= R.NearMax;
						FireFromGunQuiet(near, deg, 9.8f);
					}
					Flash(true);
					Flash(false);
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.15f, Volume = 0.65f, MaxInstances = 3 }, NPC.Center);
					}
				}
				// Pattern B (ticks 12, 16, 20): a focused 3-shot burst at the target from the far arm
				else if (hoverT % 26 is 12 or 16 or 20) {
					float spread = ((hoverT % 26) - 16) * 2.2f;
					FireFromGun(false, MathHelper.Clamp(HoverTargetPitch() + spread, -68f, 68f), 11.2f);
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.45f, Volume = 0.5f, MaxInstances = 3 }, MuzzleWorld(false));
					}
				}
			}

			if (IsAuthority && NPC.life <= shieldBreakLife) {
				stunLandTick = -1;
				fallVelY = 0f;
				ChangeState((int)Phase.ShieldStun);
			}
		}

		/// <summary>A fan's spike without a flash of its own (the fan flashes both guns once).</summary>
		private void FireFromGunQuiet(bool near, float localPitchDownDeg, float speed) {
			if (!IsAuthority) {
				return;
			}
			Vector2 muzzle = MuzzleWorld(near);
			float rad = MathHelper.ToRadians(localPitchDownDeg);
			Vector2 dir = new(NPC.spriteDirection * MathF.Cos(rad), MathF.Sin(rad));
			int dmg = ExpertStats.HostileProjectile(NPC, SpikeDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), muzzle, dir * speed, ModContent.ProjectileType<MechactusSpike>(), dmg, 1.5f, out _);
		}

		/// <summary>The far arm's angle to the target in the hover (every side, from the synced target).</summary>
		private float HoverTargetPitch() {
			Player target = TargetPlayer;
			if (target == null) {
				return 10f;
			}
			Vector2 to = target.Center - PivotWorld(false);
			float localX = to.X * NPC.spriteDirection;
			return MathHelper.ToDegrees(MathF.Atan2(to.Y, Math.Max(8f, localX)));
		}

		private float fallVelY;

		private void RunShieldStun(int t) {
			NPC.velocity = Vector2.Zero;
			if (t == 0) {
				fallVelY = 2f;
				stunLandTick = -1;
			}

			float groundY = FindSurfaceNear(NPC.Center.X, NPC.Bottom.Y + 32f);
			if (stunLandTick < 0) {
				fallVelY = Math.Min(18f, fallVelY + 0.7f);
				float nextBottom = NPC.Bottom.Y + fallVelY;
				if (nextBottom >= groundY) {
					NPC.Bottom = new Vector2(NPC.Bottom.X, groundY);
					stunLandTick = t;
					if (IsAuthority) {
						NPC.netUpdate = true;
					}
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.35f, Volume = 0.95f }, NPC.Bottom);
						Punch(NPC.Bottom, 7f, 22);
						LandingDust(26);
					}
				}
				else {
					NPC.Bottom = new Vector2(NPC.Bottom.X, nextBottom);
				}
				return;
			}

			NPC.Bottom = new Vector2(NPC.Bottom.X, groundY);
			if (IsAuthority && t - stunLandTick >= StunDurationTicks) {
				ChangeState((int)Phase.Idle);
			}
		}

		// =========================================================================
		// Target Verification & Retreat
		// =========================================================================
		private void CheckTargetAndDespawn() {
			if (!EnsureTarget()) {
				ChangeState((int)Phase.Retreat);
				return;
			}
			Player p = TargetPlayer;
			if (p == null || Vector2.DistanceSquared(p.Center, NPC.Center) > DespawnRange * DespawnRange) {
				ChangeState((int)Phase.Retreat);
			}
		}

		private void RunRetreat(int t) {
			NPC.velocity = new Vector2(0f, MathHelper.Lerp(-4f, -26f, t / (float)RetreatTicks));
			if (IsAuthority && t >= RetreatTicks) {
				NPC.active = false;
				NPC.netUpdate = true;
			}
		}
	}
}
