using System;
using System.IO;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Bosses.Mechactus.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.UI;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Mechactus.MechactusRigData;

namespace Cogpunk.Content.Bosses.Mechactus
{
	/// <summary>
	/// Mechactus, the Desert secret boss of <c>thats punk!</c> (Tier 5, early Hardmode): a 4x-player-tall armored cactus
	/// mecha summoned by striking the desert <see cref="Secrets.MetalCactus.MetalCactusTile"/> with a Meteor Hamaxe (or
	/// using <see cref="MeteorCactusPod"/> for refights).
	/// <para><b>Intro:</b> drops from the sky like a blazing meteor with visor eyes dark, slams into a sand crater, rises
	/// on heavy hydraulic legs, and ignites its visor eyes for battle.</para>
	/// <para><b>Pacing &amp; Movement:</b> 2.0 s (<see cref="DowntimeTicks"/>) between attacks; walks slowly one deliberate
	/// step at a time during downtime and non-stationary attacks; high armor (<see cref="BaseDefense"/>) and heavy contact
	/// damage (<see cref="ExpertContactDamage"/>).</para>
	/// <para><b>Attacks 1-7:</b>
	/// <list type="number">
	/// <item>Passive back Cactus Missile every 4 s (<see cref="MissileInterval"/>, paused during Attacks 2 &amp; 4, active
	/// during Attack 7): 8-tile "!" target zone, 1.5 s fall, brief slow-motion on impact, and 6 upper-dome spikes.</item>
	/// <item>Sequential 120-deg minigun spike sweeps (bottom-&gt;up, 0.7 s pause, up-&gt;down) while walking slowly.</item>
	/// <item>Parabolic jump around a player while dropping 3 high-damage Rolling Cacti that burst into spikes.</item>
	/// <item>1.0 s rotary spin-charge + 3.5 s rapid 140-deg spike hail with drifting safe corridors while walking.</item>
	/// <item>0.8 s stationary steam-dash charge + 1-screen (1920 px) high-damage, heavy-knockback ram.</item>
	/// <item>Pop-up shoulder railgun: 1.2 s perfect tracking + 0.3 s locked aim + ultra-fast piercing hitkill spike.</item>
	/// <item>At &lt;= 30% life (once): 90% DR hexagonal shield + foot-rocket midair hover firing dense spike patterns while
	/// back missiles keep firing; losing 5% max life shatters the shield and drops him stunned for 3.0 s.</item>
	/// </list></para>
	/// </summary>
	[AutoloadBossHead]
	public class Mechactus : BossNPC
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

		// --- Balance (Expert-first, docs/balance/bosses.csv) ---
		public const int ExpertLife = 31680;
		public const float LifePerExtraPlayer = 0.35f;
		public const int BaseDefense = 38;
		public const int ExpertContactDamage = 110;
		public const int DashContactDamage = 180;
		public const int MissileBlastDamage = 180;
		public const int SpikeDamage = 96;
		public const int RollingCactusDamage = 140;
		public const int PressurizedSpikeBaseDamage = 300;     // ModifyHitPlayer adds +999999 flat for hitkill

		// --- Sizing & Pacing ---
		public const int HitboxWidth = R.BodyRight - R.BodyLeft;   // 112 px
		public const int HitboxHeight = -R.BodyTop;                // 156 px (~166 px to pod tips = ~4x player height)
		public const float RigShiftX = (R.BodyLeft + R.BodyRight) * 0.5f;
		public const int DowntimeTicks = 120;                      // 2.0 seconds between attacks
		public const float DespawnRange = 280f * 16f;
		public const float FightRange = 180f * 16f;

		// --- Step-by-step walk ---
		public const int StepTicks = 44;               // one discrete mech step (swing 0..23, stomp+hold 24..43)
		public const int StepSwingTicks = 24;
		public const float StepSpeed = 2.35f;
		public const float HoldDistance = 7.5f * 16f;
		public const int SurfaceScanUp = 6, SurfaceScanDown = 14;

		// --- Intro (meteor fall -> crater crouch -> hydraulic rise -> visor eyes ON) ---
		public const int IntroFallTicks = 44;
		public const int IntroCrouchEnd = 78;
		public const int IntroEyesOnTick = 106;
		public const int IntroTicks = 152;
		public const int TitleHoldTicks = 90;
		public const int CameraEaseTicks = 28;
		public const float CameraLockRange = 160f * 16f;

		// --- Attack 1: Passive Back Cactus Missile ---
		public const int MissileInterval = 240;        // every 4.0 seconds

		// --- Attack 2: Sequential Minigun Spike Sweeps (missiles STOP) ---
		public const int ArcWindupTicks = 18;
		public const int ArcSweepTicks = 48;           // 13 sequential shots every 4 ticks across 120 deg
		public const int ArcPauseTicks = 42;           // 0.7 seconds between upward & downward sweeps
		public const int ArcShotInterval = 4;
		public const float ArcHalfAngleDeg = 60f;      // 120-deg front arc
		public const float ArcSpikeSpeed = 10.4f;
		public const int ArcTotalTicks = ArcWindupTicks + ArcSweepTicks + ArcPauseTicks + ArcSweepTicks + 14;

		// --- Attack 3: Jump Around Player + 3 Rolling Cacti ---
		public const int JumpCrouchTicks = 24;
		public const int JumpAirTicks = 60;
		public const int JumpRecoverTicks = 20;
		public const float JumpApexHeight = 250f;
		public const int JumpTotalTicks = JumpCrouchTicks + JumpAirTicks + JumpRecoverTicks;

		// --- Attack 4: 1.0 s Spin Charge + 3.5 s 140-deg Rapid Barrage (missiles STOP) ---
		public const int BarrageChargeTicks = 60;      // 1.0 second spin-up
		public const int BarrageFireTicks = 210;       // 3.5 seconds rapid fire
		public const int BarrageShotInterval = 3;
		public const float BarrageHalfAngleDeg = 70f;  // 140-deg spread
		public const float BarrageGapHalfDeg = 12.5f;  // guaranteed moving 25-deg safe corridors
		public const float BarrageSpikeSpeed = 11.0f;
		public const int BarrageTotalTicks = BarrageChargeTicks + BarrageFireTicks + 14;

		// --- Attack 5: 0.8 s Steam Charge + 1-Screen Ram ---
		public const int DashChargeTicks = 48;         // 0.8 seconds stationary charge
		public const int DashRamTicks = 60;            // 60 ticks * 32 px/tick = 1920 px (1 full screen!)
		public const float DashSpeed = 32f;
		public const int DashBrakeTicks = 18;
		public const int DashTotalTicks = DashChargeTicks + DashRamTicks + DashBrakeTicks;

		// --- Attack 6: Pop-up Shoulder Gun (1.2 s Perfect Tracking + 0.3 s Lock + Hitkill Spike) ---
		public const int SniperTrackTicks = 72;        // 1.2 seconds perfect tracking
		public const int SniperLockTicks = 18;         // 0.3 seconds frozen lock
		public const int SniperFireTick = SniperTrackTicks + SniperLockTicks;
		public const int SniperTotalTicks = SniperFireTick + 22;
		public const float PressurizedSpikeSpeed = 22f; // x3 updates/tick = 66 px/tick!

		// --- Attack 7: <=30% Life Shield Hover (90% DR, -5% HP break -> 3.0 s Stun) ---
		public const float ShieldTriggerFraction = 0.30f;
		public const float ShieldBreakFraction = 0.05f;
		public const float ShieldDamageReduction = 0.90f;
		public const float HoverAltitude = 112f;
		public const int HoverRiseTicks = 30;
		public const int StunDurationTicks = 180;      // 3.0 seconds stunned on the ground!

		// --- Retreat & Death ---
		public const int RetreatTicks = 75;
		public const int DeathBlastTick = 96;
		public const int DeathTicks = 170;

		private static readonly string[] GoreNames = {
			"Mechactus_GoreHead",
			"Mechactus_GoreMinigun",
			"Mechactus_GorePod",
			"Mechactus_GoreLeg",
		};

		private static Asset<Texture2D> farSheet, midSheet, nearSheet, glowSheet, shoulderGunSheet, shieldTexture;
		private static LocalizedText epithet;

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

		// Client-only presentation state
		private bool titleShown;
		private bool goresSpawned;
		private int lastOnce = -1;
		private float fallVelY;

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;
		protected override int DefeatCardTick => DeathBlastTick;

		public Vector2 RigOrigin => NPC.Bottom + new Vector2(RigShiftX * NPC.spriteDirection, 0f);

		private Vector2 RigToWorld(float rx, float ry) => RigOrigin + new Vector2(rx * -NPC.spriteDirection, ry);

		private Vector2 PodWorld(int frame) {
			int f = Math.Clamp(frame, 0, R.Frames - 1);
			return RigToWorld(R.PodX[f], R.PodY[f]);
		}

		private Vector2 NearMuzzleWorld(int frame) {
			int f = Math.Clamp(frame, 0, R.Frames - 1);
			return RigToWorld(R.NearMuzzleX[f], R.NearMuzzleY[f]);
		}

		private Vector2 FarMuzzleWorld(int frame) {
			int f = Math.Clamp(frame, 0, R.Frames - 1);
			return RigToWorld(R.FarMuzzleX[f], R.FarMuzzleY[f]);
		}

		private Vector2 ShoulderMountWorld => RigToWorld(R.ShoulderMountX, R.ShoulderMountY);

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
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.OnFire] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.52f,
				PortraitScale = 0.68f,
				Position = new Vector2(8f, 24f),
				PortraitPositionYOverride = 28f,
			});
			CogpunkSets.Mechanical[Type] = true;
			epithet = this.GetLocalization("Epithet");
			if (!Main.dedServ) {
				const string BasePath = "Cogpunk/Content/Bosses/Mechactus/Mechactus";
				farSheet = DepthLayers.RequestOptional(BasePath + "_Far");
				midSheet = DepthLayers.RequestOptional(BasePath);
				nearSheet = DepthLayers.RequestOptional(BasePath + "_Near");
				glowSheet = DepthLayers.RequestOptional(BasePath + "_Glow");
				shoulderGunSheet = DepthLayers.RequestOptional(BasePath + "_ShoulderGun");
				shieldTexture = DepthLayers.RequestOptional(BasePath + "_Shield");
			}
		}

		public override void Unload() {
			epithet = null;
			farSheet = midSheet = nearSheet = glowSheet = shoulderGunSheet = shieldTexture = null;
		}

		public override void SetDefaults() {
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
			missileClock = MissileInterval - 90;   // first back missile fires 1.5 s into combat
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
			writer.Write((short)Math.Clamp(stepClock, 0, StepTicks * 2));
			writer.Write(shieldBreakLife);
			writer.Write((short)stunLandTick);
			writer.Write(dashDir);
			writer.Write(lastAttack);
			writer.Write(shieldUsed);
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
			stepClock = Math.Clamp((int)reader.ReadInt16(), 0, StepTicks * 2);
			shieldBreakLife = reader.ReadInt32();
			stunLandTick = reader.ReadInt16();
			dashDir = reader.ReadSByte();
			if (dashDir == 0) {
				dashDir = -1;
			}
			lastAttack = reader.ReadByte();
			shieldUsed = reader.ReadBoolean();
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
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			MechactusBag.AddContents(classic);
			npcLoot.Add(classic);
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.GreaterHealingPotion;
		}

		public override void OnKill() {
			NPC.SetEventFlagCleared(ref MechactusSystem.DownedFlag, -1);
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
				// Heavy forward ram knockback impulse
				target.velocity.X = dashDir * 14f;
				target.velocity.Y = Math.Min(target.velocity.Y, -6.5f);
			}
		}

		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			if (CurrentPhase == Phase.ShieldHover) {
				modifiers.FinalDamage *= 1f - ShieldDamageReduction;   // 90% damage reduction while shield holds!
			}
		}

		protected override void OnDeathStarted() {
			NPC.velocity = Vector2.Zero;
			NPC.netUpdate = true;
		}

		protected override void UpdateBoss() {
			MechactusSystem.Track(NPC.whoAmI);
			NPC.dontTakeDamage = CurrentPhase is Phase.Intro or Phase.Retreat or Phase.Dying;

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

			// Passive Attack 1 (Back Cactus Missiles): runs every 4 s without stopping other attacks,
			// EXCEPT paused during Attack 2 (MinigunArcs) and Attack 4 (MinigunBarrage), and explicitly ACTIVE in Attack 7 (ShieldHover).
			if (CurrentPhase is Phase.Idle or Phase.JumpCacti or Phase.SteamDash or Phase.ShoulderSniper or Phase.ShieldHover) {
				TickBackMissiles();
			}

			if (IsAuthority && CurrentPhase is not (Phase.Intro or Phase.Retreat or Phase.Dying)) {
				CheckTargetAndDespawn();
			}

			if (!Main.dedServ) {
				RunVisualEffects(t);
			}
		}

		// =========================================================================
		// Intro: Meteor Fall -> Crater Slam -> Hydraulic Rise -> Visor Eyes ON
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
				float easeIn = u * u;
				NPC.Bottom = Vector2.Lerp(introStart, landingSpot, easeIn);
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
		// Movement: Deliberate Step-by-Step Mech Walk
		// =========================================================================
		private void FaceTarget() {
			Player p = TargetPlayer;
			if (p != null && Math.Abs(p.Center.X - NPC.Center.X) > 12f) {
				int dir = p.Center.X > NPC.Center.X ? 1 : -1;
				NPC.direction = NPC.spriteDirection = dir;
			}
		}

		private void StepWalk(bool allowTurn = true) {
			if (allowTurn) {
				FaceTarget();
			}
			Player target = TargetPlayer;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			bool shouldAdvance = target != null && Math.Abs(dx) > HoldDistance;

			if (!shouldAdvance) {
				NPC.velocity = Vector2.Zero;
				SnapToSurface();
				return;
			}

			stepClock = (stepClock + 1) % (StepTicks * 2);
			int phaseInStep = stepClock % StepTicks;
			if (phaseInStep < StepSwingTicks) {
				int moveDir = dx >= 0f ? 1 : -1;
				float nextX = Math.Clamp(NPC.Center.X + moveDir * StepSpeed, 320f, Main.maxTilesX * 16f - 320f);
				NPC.Center = new Vector2(nextX, NPC.Center.Y);
			}
			NPC.velocity = Vector2.Zero;
			SnapToSurface();

			if (!Main.dedServ && phaseInStep == StepSwingTicks) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.65f, Volume = 0.28f, MaxInstances = 2 }, NPC.Bottom);
				if (CogpunkClientConfig.RollEffect()) {
					for (int i = 0; i < 4; i++) {
						if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(24f, 4f), 48, 6, DustID.Sand, out Dust d)) {
							d.velocity = new Vector2(Main.rand.NextFloat(-1.8f, 1.8f), -1.1f);
						}
					}
				}
			}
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

			// Trigger Attack 7 immediately upon reaching <= 30% life!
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
			ChangeState((int)pick);
		}

		// =========================================================================
		// Attack 1: Passive Back Cactus Missile (every 4.0 s, 8-tile "!" zone, 1.5 s fall)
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
			Vector2 pod = PodWorld(BodyFrame());
			float domeJitter = Main.rand.NextFloat(-0.12f, 0.12f);
			int type = ModContent.ProjectileType<MechactusMissile>();
			int dmg = ExpertStats.HostileProjectile(NPC, MissileBlastDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), pod, Vector2.Zero, type, dmg, 4f, out _,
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
		// Attack 2: Sequential Minigun Spike Sweeps (120 deg bottom->up, 0.7 s pause, up->down)
		// =========================================================================
		private void RunMinigunArcs(int t) {
			// Keeps walking slowly one step at a time while locking facing direction for the sweep!
			StepWalk(allowTurn: t < ArcWindupTicks);

			int sweep1Start = ArcWindupTicks;
			int sweep1End = sweep1Start + ArcSweepTicks;
			int sweep2Start = sweep1End + ArcPauseTicks;
			int sweep2End = sweep2Start + ArcSweepTicks;

			bool inSweep1 = t >= sweep1Start && t <= sweep1End;
			bool inSweep2 = t >= sweep2Start && t <= sweep2End;

			if ((inSweep1 || inSweep2) && (t - (inSweep1 ? sweep1Start : sweep2Start)) % ArcShotInterval == 0) {
				float u = inSweep1
					? (t - sweep1Start) / (float)ArcSweepTicks
					: (t - sweep2Start) / (float)ArcSweepTicks;
				// Sweep 1: bottom (+60 deg down) -> top (-60 deg up). Sweep 2: top (-60 deg) -> bottom (+60 deg).
				float localDeg = inSweep1
					? MathHelper.Lerp(ArcHalfAngleDeg, -ArcHalfAngleDeg, u)
					: MathHelper.Lerp(-ArcHalfAngleDeg, ArcHalfAngleDeg, u);

				int frame = BodyFrame();
				bool useNear = ((t / ArcShotInterval) & 1) == 0;
				Vector2 muz = useNear ? NearMuzzleWorld(frame) : FarMuzzleWorld(frame);
				FireSpikeAtLocalAngle(muz, localDeg, ArcSpikeSpeed);

				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.25f, Volume = 0.55f, MaxInstances = 4 }, muz);
				}
			}

			if (IsAuthority && t >= ArcTotalTicks) {
				EndAttack();
			}
		}

		private void FireSpikeAtLocalAngle(Vector2 muzzle, float localPitchDownDeg, float speed) {
			if (!IsAuthority) {
				return;
			}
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
			float desiredX = targetX + hopSign * 170f;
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

				// Drop 3 high-damage Rolling Cacti across the leap!
				if (IsAuthority && (airT == 14 || airT == 30 || airT == 46)) {
					int idx = airT == 14 ? -1 : (airT == 30 ? 0 : 1);
					int cactusType = ModContent.ProjectileType<MechactusRollingCactus>();
					int dmg = ExpertStats.HostileProjectile(NPC, RollingCactusDamage);
					Vector2 dropVel = new(idx * 3.8f + NPC.spriteDirection * 1.1f, 2.5f);
					float spinOffset = idx * 0.26f;
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Bottom - new Vector2(0f, 18f), dropVel,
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
		// Attack 4: 1.0 s Spin Charge + 3.5 s 140-deg Rapid Barrage with Safe Gaps
		// =========================================================================
		private void RunMinigunBarrage(int t) {
			StepWalk(allowTurn: t < BarrageChargeTicks);

			if (t >= BarrageChargeTicks && t < BarrageChargeTicks + BarrageFireTicks) {
				int fireT = t - BarrageChargeTicks;
				if (fireT % BarrageShotInterval == 0) {
					int frame = BodyFrame();
					// Two smoothly drifting 25-degree safe corridors inside [-70, +70] so players can always weave!
					float gap1 = MathF.Sin(fireT * 0.048f) * 36f;
					float gap2 = gap1 >= 0f ? gap1 - 54f : gap1 + 54f;

					if (IsAuthority) {
						int shots = (fireT / BarrageShotInterval) % 2 == 0 ? 2 : 1;
						for (int s = 0; s < shots; s++) {
							float candidate = Main.rand.NextFloat(-BarrageHalfAngleDeg, BarrageHalfAngleDeg);
							candidate = PushOutOfCorridor(candidate, gap1, BarrageGapHalfDeg);
							candidate = PushOutOfCorridor(candidate, gap2, BarrageGapHalfDeg);
							candidate = MathHelper.Clamp(candidate, -BarrageHalfAngleDeg, BarrageHalfAngleDeg);
							Vector2 muz = (s == 0) ? NearMuzzleWorld(frame) : FarMuzzleWorld(frame);
							FireSpikeAtLocalAngle(muz, candidate, BarrageSpikeSpeed + Main.rand.NextFloat(-0.7f, 0.7f));
						}
					}

					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.35f, Volume = 0.5f, MaxInstances = 5 }, NearMuzzleWorld(frame));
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
				// Stationary charge!
				SnapToSurface();
				return;
			}

			if (t < DashChargeTicks + DashRamTicks) {
				float nextX = Math.Clamp(NPC.Center.X + dashDir * DashSpeed, 320f, Main.maxTilesX * 16f - 320f);
				NPC.Center = new Vector2(nextX, NPC.Center.Y);
				SnapToSurface();
				return;
			}

			// Braking skid
			float brake = 1f - (t - DashChargeTicks - DashRamTicks) / (float)DashBrakeTicks;
			float skidX = Math.Clamp(NPC.Center.X + dashDir * DashSpeed * 0.25f * Math.Max(0f, brake), 320f, Main.maxTilesX * 16f - 320f);
			NPC.Center = new Vector2(skidX, NPC.Center.Y);
			SnapToSurface();

			if (IsAuthority && t >= DashTotalTicks) {
				EndAttack();
			}
		}

		// =========================================================================
		// Attack 6: Pop-up Shoulder Gun (1.2 s Perfect Track + 0.3 s Lock + Hitkill)
		// =========================================================================
		private void UpdateSniperTracking() {
			Player target = TargetPlayer;
			if (target == null) {
				return;
			}
			FaceTarget();
			Vector2 mount = ShoulderMountWorld;
			Vector2 delta = target.Center - mount;
			if (delta.LengthSquared() > 1f) {
				sniperAimDir = Vector2.Normalize(delta);
			}
		}

		private void RunShoulderSniper(int t) {
			if (t < SniperTrackTicks) {
				// Walks slowly one step at a time while tracking target with 100% accuracy.
				StepWalk(allowTurn: true);
				UpdateSniperTracking();
				if (IsAuthority && t == SniperTrackTicks - 1) {
					NPC.netUpdate = true;   // broadcast exact locked aim vector at lock transition!
				}
				return;
			}

			// Locked phase (0.3 s = 18 ticks) & fire: stops walking so the locked laser sight stays rock-solid!
			NPC.velocity = Vector2.Zero;
			SnapToSurface();

			if (t == SniperFireTick) {
				Vector2 muzzle = GetShoulderGunMuzzleWorld(out _);
				if (IsAuthority) {
					int type = ModContent.ProjectileType<MechactusPressurizedSpike>();
					int dmg = ExpertStats.HostileProjectile(NPC, PressurizedSpikeBaseDamage);
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), muzzle, sniperAimDir * PressurizedSpikeSpeed,
						type, dmg, 6f, out _);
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

		private Vector2 GetShoulderGunMuzzleWorld(out int frameIndex) {
			float localX = sniperAimDir.X * NPC.spriteDirection;
			float localY = sniperAimDir.Y;
			float pitchDownDeg = MathHelper.ToDegrees(MathF.Atan2(localY, Math.Max(0.15f, localX)));
			pitchDownDeg = MathHelper.Clamp(pitchDownDeg, R.ShoulderGunMinDeg, -R.ShoulderGunMinDeg);
			frameIndex = Math.Clamp((int)MathF.Round((pitchDownDeg - R.ShoulderGunMinDeg) / R.ShoulderGunStepDeg), 0, R.ShoulderGunFrames - 1);
			Vector2 mount = ShoulderMountWorld;
			return mount + new Vector2(R.ShoulderMuzzleX[frameIndex] * -NPC.spriteDirection, R.ShoulderMuzzleY[frameIndex]);
		}

		// =========================================================================
		// Attack 7: <=30% Life Overdrive Shield Hover (90% DR, -5% HP break -> 3.0 s Stun)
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
				// Hovers still in the air on foot rockets (1-px gentle thruster bob).
				float bob = MathF.Round(MathF.Sin((t - HoverRiseTicks) * 0.1f) * 2f);
				NPC.Bottom = new Vector2(NPC.Bottom.X, hoverY + bob);
			}

			// Hard-to-dodge alternating spike sequences while hovering (plus back cactus missiles keep firing!)
			if (t >= HoverRiseTicks) {
				int hoverT = t - HoverRiseTicks;
				int frame = BodyFrame();
				// Pattern A (every 26 ticks): alternating odd/even 7-spike fans across 126 deg
				if (hoverT % 26 == 0) {
					bool shifted = ((hoverT / 26) & 1) == 1;
					int count = shifted ? 6 : 7;
					float span = shifted ? 105f : 126f;
					for (int i = 0; i < count; i++) {
						float deg = count == 1 ? 0f : MathHelper.Lerp(-span * 0.5f, span * 0.5f, i / (float)(count - 1));
						Vector2 muz = (i & 1) == 0 ? NearMuzzleWorld(frame) : FarMuzzleWorld(frame);
						FireSpikeAtLocalAngle(muz, deg + 10f, 9.8f);
					}
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.15f, Volume = 0.65f, MaxInstances = 3 }, NPC.Center);
					}
				}
				// Pattern B (ticks 13..21 between fans): focused 3-shot aimed burst at target
				else if (hoverT % 26 is 12 or 16 or 20) {
					Player target = TargetPlayer;
					if (target != null) {
						Vector2 muz = NearMuzzleWorld(frame);
						Vector2 toTarget = (target.Center - muz).SafeNormalize(new Vector2(NPC.spriteDirection, 0.2f));
						float spread = ((hoverT % 26) - 16) * 2.2f;
						float baseDeg = MathHelper.ToDegrees(MathF.Atan2(toTarget.Y, Math.Abs(toTarget.X)));
						FireSpikeAtLocalAngle(muz, MathHelper.Clamp(baseDeg + spread, -68f, 68f), 11.2f);
						if (!Main.dedServ) {
							SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.45f, Volume = 0.5f, MaxInstances = 3 }, muz);
						}
					}
				}
			}

			// Shield breaks once Mechactus loses 5% of max life!
			if (IsAuthority && NPC.life <= shieldBreakLife) {
				stunLandTick = -1;
				fallVelY = 0f;
				ChangeState((int)Phase.ShieldStun);
			}
		}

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
					}
				}
				else {
					NPC.Bottom = new Vector2(NPC.Bottom.X, nextBottom);
				}
				return;
			}

			NPC.Bottom = new Vector2(NPC.Bottom.X, groundY);
			// Stunned for a full 3.0 seconds (180 ticks) after hitting the ground!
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

		// =========================================================================
		// Animation Frame Selection & Client Visuals
		// =========================================================================
		public int BodyFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Intro:
					if (t < IntroFallTicks) {
						return R.Intro;
					}
					if (t < IntroCrouchEnd) {
						return R.Intro + 1;
					}
					if (t < IntroEyesOnTick) {
						return R.Intro + 2;
					}
					return R.Intro + 3;

				case Phase.JumpCacti:
					if (t < JumpCrouchTicks) {
						return R.Intro + 1;
					}
					if (t < JumpCrouchTicks + JumpAirTicks) {
						return R.Intro;
					}
					return R.Intro + 2;

				case Phase.MinigunArcs: {
					int s1 = ArcWindupTicks, s1End = s1 + ArcSweepTicks, s2 = s1End + ArcPauseTicks, s2End = s2 + ArcSweepTicks;
					float pitch = 0f;
					if (t >= s1 && t <= s1End) {
						pitch = MathHelper.Lerp(60f, -60f, (t - s1) / (float)ArcSweepTicks);
					}
					else if (t > s1End && t < s2) {
						pitch = -40f;
					}
					else if (t >= s2 && t <= s2End) {
						pitch = MathHelper.Lerp(-60f, 60f, (t - s2) / (float)ArcSweepTicks);
					}
					int aimBase = pitch > 18f ? R.AimDown : (pitch < -18f ? R.AimUp : R.AimMid);
					return aimBase + ((t / 3) & 1);
				}

				case Phase.MinigunBarrage: {
					int spin = (t < BarrageChargeTicks ? (t / Math.Max(2, 6 - t / 12)) : (t / 2)) & 1;
					if (t < BarrageChargeTicks) {
						return R.AimMid + spin;
					}
					int cycle = ((t - BarrageChargeTicks) / 14) % 3;
					int baseAim = cycle == 0 ? R.AimMid : (cycle == 1 ? R.AimUp : R.AimDown);
					return baseAim + spin;
				}

				case Phase.SteamDash:
					return t < DashChargeTicks ? R.DashCharge : R.DashRam;

				case Phase.ShieldHover:
					return R.Hover + ((t / 3) & 1);

				case Phase.ShieldStun:
					return R.Stun + ((t / 12) & 1);

				case Phase.Dying:
					return t < DeathBlastTick ? R.Overload : R.Wreck;

				case Phase.ShoulderSniper:
					if (t >= SniperTrackTicks) {
						return R.Idle + ((t / 14) % R.IdleFrames);
					}
					return WalkOrIdleFrame();

				default:
					return WalkOrIdleFrame();
			}
		}

		private int WalkOrIdleFrame() {
			Player target = TargetPlayer;
			if (target == null || Math.Abs(target.Center.X - NPC.Center.X) <= HoldDistance) {
				return R.Idle + ((int)(Main.GameUpdateCount / 12) % R.IdleFrames);
			}
			int legOffset = stepClock >= StepTicks ? 6 : 0;
			int phase = stepClock % StepTicks;
			int sub = phase < StepSwingTicks
				? Math.Clamp(phase * 4 / StepSwingTicks, 0, 3)
				: (phase < StepSwingTicks + 8 ? 4 : 5);
			return R.Walk + legOffset + sub;
		}

		private bool Once(int tick) {
			int key = State * 10000 + tick;
			if ((int)Timer != tick || lastOnce == key) {
				return false;
			}
			lastOnce = key;
			return true;
		}

		private float CameraLock(Player viewer) {
			if (viewer == null || !viewer.active || Vector2.DistanceSquared(viewer.Center, NPC.Center) > CameraLockRange * CameraLockRange) {
				return 0f;
			}
			if (CurrentPhase == Phase.Intro && Timer >= IntroFallTicks - 12) {
				return CinematicCamera.Envelope(Timer - (IntroFallTicks - 12), IntroTicks - (IntroFallTicks - 12), 16f, CameraEaseTicks);
			}
			if (CurrentPhase == Phase.Dying) {
				return CinematicCamera.Envelope(Timer, DeathTicks, CameraEaseTicks, 28f);
			}
			return 0f;
		}

		private void RunVisualEffects(int t) {
			Lighting.AddLight(NPC.Center, 0.45f, 0.28f, 0.12f);

			switch (CurrentPhase) {
				case Phase.Intro: {
					float lockAmt = CameraLock(Main.LocalPlayer);
					if (lockAmt > 0f) {
						CinematicCamera.Request(NPC.Center, lockAmt);
					}
					if (t < IntroFallTicks) {
						// Blazing meteor fall trail!
						for (int i = 0; i < 4; i++) {
							int dtype = i == 0 ? DustID.Meteorite : (i == 1 ? DustID.Torch : DustID.Smoke);
							if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, dtype, out Dust d)) {
								d.velocity = new Vector2(Main.rand.NextFloat(-2.5f, 2.5f), -Main.rand.NextFloat(3f, 7f));
								d.noGravity = dtype != DustID.Meteorite;
								d.scale = 1.5f;
							}
						}
					}
					if (Once(IntroFallTicks)) {
						SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.3f, Volume = 1.1f }, NPC.Bottom);
						Punch(NPC.Bottom, 11f, 30);
						int count = CogpunkClientConfig.RollEffect() ? 45 : 18;
						for (int i = 0; i < count; i++) {
							int dtype = i % 3 == 0 ? DustID.Meteorite : (i % 2 == 0 ? DustID.Sand : DustID.Torch);
							if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(64f, 12f), 128, 16, dtype, out Dust d)) {
								d.velocity = new Vector2(Main.rand.NextFloat(-8f, 8f), Main.rand.NextFloat(-8f, -1f));
								d.scale = 1.4f;
							}
						}
					}
					if (Once(IntroCrouchEnd)) {
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.4f, Volume = 0.8f }, NPC.Center);
					}
					if (Once(IntroEyesOnTick)) {
						SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.35f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Roar with { Pitch = -0.25f, Volume = 0.9f }, NPC.Center);
						Punch(NPC.Center, 4.5f, 16);
						if (!titleShown && lockAmt > 0f) {
							titleShown = true;
							BossTitleSystem.Show(DisplayName, epithet, TitleHoldTicks);
						}
					}
					break;
				}

				case Phase.JumpCacti:
					if (Once(JumpCrouchTicks)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.1f, Volume = 0.85f }, NPC.Bottom);
						Punch(NPC.Bottom, 5f, 14);
					}
					if (Once(JumpCrouchTicks + JumpAirTicks)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.45f, Volume = 1f }, NPC.Bottom);
						Punch(NPC.Bottom, 8f, 22);
					}
					break;

				case Phase.MinigunBarrage:
					if (t < BarrageChargeTicks && t % 8 == 0) {
						float pitch = -0.4f + 0.9f * (t / (float)BarrageChargeTicks);
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = pitch, Volume = 0.55f, MaxInstances = 3 }, NPC.Center);
					}
					break;

				case Phase.SteamDash:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = 0.2f, Volume = 0.85f }, NPC.Center);
					}
					if (t < DashChargeTicks && t % 2 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Center - new Vector2(20f), 40, 40, DustID.Cloud, out Dust s)) {
							s.velocity = new Vector2(-dashDir * Main.rand.NextFloat(3f, 7f), Main.rand.NextFloat(-2.5f, 0.5f));
							s.noGravity = true;
							s.scale = 1.35f;
						}
					}
					if (Once(DashChargeTicks)) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.1f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.DD2_BetsyFireballShot with { Pitch = -0.2f, Volume = 0.9f }, NPC.Center);
						Punch(NPC.Center, 7.5f, 20);
					}
					if (t >= DashChargeTicks && t < DashChargeTicks + DashRamTicks && CogpunkClientConfig.RollEffect()) {
						for (int i = 0; i < 2; i++) {
							if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(20f, 16f), 40, 16, i == 0 ? DustID.Cloud : DustID.Torch, out Dust d)) {
								d.velocity = new Vector2(-dashDir * 5f, Main.rand.NextFloat(-2f, 0.5f));
								d.noGravity = true;
							}
						}
					}
					break;

				case Phase.ShoulderSniper:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item23 with { Pitch = 0.35f, Volume = 0.75f }, ShoulderMountWorld);
					}
					if (t >= SniperTrackTicks && t < SniperFireTick && t % 4 == 0) {
						SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = 0.65f, Volume = 0.65f, MaxInstances = 3 }, ShoulderMountWorld);
					}
					break;

				case Phase.ShieldHover:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.25f, Volume = 0.95f }, NPC.Center);
					}
					Lighting.AddLight(NPC.Center, 0.2f, 0.85f, 0.45f);
					if (t % 2 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(24f, 0f), 48, 8, DustID.Torch, out Dust rocket)) {
							rocket.velocity = new Vector2(Main.rand.NextFloat(-1f, 1f), Main.rand.NextFloat(3.5f, 6.5f));
							rocket.noGravity = true;
							rocket.scale = 1.3f;
						}
					}
					break;

				case Phase.ShieldStun:
					if (Once(1)) {
						SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.35f, Volume = 1.1f }, NPC.Center);
						int shards = CogpunkClientConfig.RollEffect() ? 32 : 12;
						for (int i = 0; i < shards; i++) {
							if (SafeSpawn.TryNewDust(NPC.Center - new Vector2(48f), 96, 96, DustID.GemEmerald, out Dust sh)) {
								sh.velocity = Main.rand.NextVector2Circular(7f, 7f);
								sh.noGravity = true;
								sh.scale = 1.3f;
							}
						}
					}
					if (stunLandTick >= 0 && t % 6 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Top + new Vector2(Main.rand.NextFloat(-24f, 24f), 8f), 6, 6, DustID.Electric, out Dust sp)) {
							sp.velocity = Main.rand.NextVector2Circular(2f, 2f);
							sp.noGravity = true;
							sp.scale = 0.8f;
						}
					}
					break;

				case Phase.Dying: {
					float lockAmt = CameraLock(Main.LocalPlayer);
					if (lockAmt > 0f) {
						CinematicCamera.Request(NPC.Center, lockAmt);
					}
					if (t < DeathBlastTick && t % 5 == 0) {
						Vector2 popAt = NPC.Center + Main.rand.NextVector2Circular(46f, 58f);
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.25f, Volume = 0.55f, MaxInstances = 4 }, popAt);
						for (int i = 0; i < 6; i++) {
							if (SafeSpawn.TryNewDust(popAt, 6, 6, i % 2 == 0 ? DustID.Torch : DustID.Electric, out Dust d)) {
								d.velocity = Main.rand.NextVector2Circular(4f, 4f);
								d.noGravity = true;
							}
						}
					}
					if (Once(DeathBlastTick)) {
						SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.35f, Volume = 1.2f }, NPC.Center);
						Punch(NPC.Center, 12f, 32);
						if (!goresSpawned) {
							goresSpawned = true;
							foreach (string goreName in GoreNames) {
								if (Mod.TryFind(goreName, out ModGore gore)) {
									SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Center + Main.rand.NextVector2Circular(28f, 36f),
										Main.rand.NextVector2Circular(6f, 6f) - new Vector2(0f, 3.5f), gore.Type, out _);
								}
							}
						}
						int count = CogpunkClientConfig.RollEffect() ? 55 : 22;
						for (int i = 0; i < count; i++) {
							int dtype = i % 3 == 0 ? DustID.OasisCactus : (i % 2 == 0 ? DustID.Torch : DustID.Smoke);
							if (SafeSpawn.TryNewDust(NPC.Center - new Vector2(50f), 100, 100, dtype, out Dust d)) {
								d.velocity = Main.rand.NextVector2Circular(8f, 8f);
								d.scale = 1.5f;
							}
						}
					}
					if (t >= DeathBlastTick && t % 4 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(NPC.Bottom - new Vector2(30f, 24f), 60, 12, DustID.Smoke, out Dust sm)) {
							sm.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), -1.8f);
							sm.scale = 1.35f;
						}
					}
					break;
				}
			}
		}

		private static void Punch(Vector2 at, float strength, int frames) {
			if (CogpunkClientConfig.Instance?.ScreenShake == false) {
				return;
			}
			Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Vector2.UnitY, strength, 6f, frames, 1200f, "Cogpunk:Mechactus"));
		}

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 4; i++) {
				int dtype = i == 0 ? DustID.OasisCactus : DustID.Iron;
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, dtype, out _);
			}
		}

		// =========================================================================
		// Multiplane Rendering (_Far, base, _Near, _Glow, _ShoulderGun, _Shield)
		// =========================================================================
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			Vector2 anchor = (dummy ? NPC.Bottom : RigOrigin) - screenPos + new Vector2(0f, NPC.gfxOffY);
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			bool flip = NPC.spriteDirection == 1;       // sprite sheets face left
			SpriteEffects fx = flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None;

			int frame = dummy ? R.Idle : BodyFrame();
			Rectangle src = CellRect(frame, R.Columns, R.CellWidth, R.CellHeight);
			Vector2 origin = new(flip ? R.CellWidth - R.OriginX : R.OriginX, R.OriginY);
			Color lit = NPC.GetAlpha(drawColor);
			Color farLit = NPC.GetAlpha(Color.Multiply(drawColor, 0.86f));

			// Subtle meteor glow envelope while falling in Intro
			if (!dummy && CurrentPhase == Phase.Intro && Timer < IntroFallTicks && midSheet?.IsLoaded == true) {
				Color meteorHalo = new Color(255, 110, 30, 0) * 0.65f;
				for (int k = 1; k <= 2; k++) {
					spriteBatch.Draw(midSheet.Value, anchor + new Vector2(0f, -k * 10f), src, meteorHalo * (1f - k * 0.35f), 0f, origin, 1f, fx, 0f);
				}
			}

			if (farSheet?.IsLoaded == true) {
				spriteBatch.Draw(farSheet.Value, anchor, src, farLit, 0f, origin, 1f, fx, 0f);
			}
			if (midSheet?.IsLoaded == true) {
				spriteBatch.Draw(midSheet.Value, anchor, src, lit, 0f, origin, 1f, fx, 0f);
			}

			// Pop-up Shoulder Gun + Tracking / Locked Laser Sight (Attack 6)
			if (!dummy && CurrentPhase == Phase.ShoulderSniper) {
				DrawShoulderGunAndSight(spriteBatch, screenPos, lit, fx, flip);
			}

			if (nearSheet?.IsLoaded == true) {
				spriteBatch.Draw(nearSheet.Value, anchor, src, lit, 0f, origin, 1f, fx, 0f);
			}
			if (glowSheet?.IsLoaded == true) {
				spriteBatch.Draw(glowSheet.Value, anchor, src, Color.White, 0f, origin, 1f, fx, 0f);
			}

			// Hexagonal Energy Shield (Attack 7: ShieldHover)
			if (!dummy && CurrentPhase == Phase.ShieldHover && shieldTexture?.IsLoaded == true) {
				Texture2D sh = shieldTexture.Value;
				float pulse = 0.65f + 0.25f * MathF.Sin(Timer * 0.2f);
				Color shCol = new Color(160, 255, 190, 0) * pulse;
				Vector2 shPos = NPC.Center - screenPos;
				shPos = new Vector2(MathF.Round(shPos.X), MathF.Round(shPos.Y));
				spriteBatch.Draw(sh, shPos, null, shCol, 0f, sh.Size() * 0.5f, 1f, SpriteEffects.None, 0f);
			}

			return false;
		}

		private void DrawShoulderGunAndSight(SpriteBatch spriteBatch, Vector2 screenPos, Color lit, SpriteEffects fx, bool flip) {
			int t = (int)Timer;
			Vector2 muzzleWorld = GetShoulderGunMuzzleWorld(out int sgFrame);

			// Laser sight line during tracking (0..71) and locked flash (72..89)
			if (t < SniperFireTick) {
				bool locked = t >= SniperTrackTicks;
				bool blinkOn = !locked || ((t / 2) & 1) == 0;
				if (blinkOn) {
					Texture2D pixel = TextureAssets.MagicPixel.Value;
					Color beamCol = locked ? new Color(255, 240, 140, 0) * 0.95f : new Color(255, 55, 55, 0) * 0.68f;
					int thickness = locked ? 3 : 2;
					float rot = sniperAimDir.ToRotation();
					Vector2 beamStart = muzzleWorld - screenPos;
					spriteBatch.Draw(pixel, beamStart, new Rectangle(0, 0, 1800, thickness), beamCol, rot,
						new Vector2(0f, thickness * 0.5f), 1f, SpriteEffects.None, 0f);
				}
			}

			if (shoulderGunSheet?.IsLoaded == true) {
				Rectangle sgSrc = CellRect(sgFrame, R.ShoulderGunColumns, R.ShoulderGunCellW, R.ShoulderGunCellH);
				Vector2 sgOrigin = new(flip ? R.ShoulderGunCellW - R.ShoulderGunOriginX : R.ShoulderGunOriginX, R.ShoulderGunOriginY);
				Vector2 mountScreen = ShoulderMountWorld - screenPos + new Vector2(0f, NPC.gfxOffY);
				mountScreen = new Vector2(MathF.Round(mountScreen.X), MathF.Round(mountScreen.Y));
				spriteBatch.Draw(shoulderGunSheet.Value, mountScreen, sgSrc, lit, 0f, sgOrigin, 1f, fx, 0f);
			}
		}

		private static Rectangle CellRect(int frame, int cols, int cw, int ch) {
			int col = frame % cols;
			int row = frame / cols;
			return new Rectangle(col * (cw + 2), row * (ch + 2), cw, ch);
		}
	}
}
