using System;
using System.IO;
using Cogpunk.Content.Bosses.Horacio.Items;
using Cogpunk.Content.Bosses.Horacio.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.UI;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Horacio.HoracioRigData;

namespace Cogpunk.Content.Bosses.Horacio
{
	/// <summary>
	/// Horacio, Co'ghuun Prelate. His soul animates a hollow suit of plate beneath a crimson hood. He served Co'ghuun,
	/// the eldritch cog god who turned the Ghedalar people into hostile machines.
	/// <para><b>Summon</b>: read a <see cref="CultistFlyer"/> at night in Hardmode. The Last Ghedalari sells it
	/// after Horacio's defeat. He leaves at dawn, kneeling as his flame goes out.</para>
	/// <para><b>Intro</b> (0.62.0, user: "make horacio introduction animation faster and more smoother, also it should be different:
	/// he should come running from a green portal"): a fel portal opens where he stands (<see cref="PortalOpen"/>), he runs out of it
	/// at the reader, his fel silhouette fading into his colours as he leaves it, skids to a stop, gathers and roars; the portal
	/// closes behind him. 136 ticks (2.3 s; the kneeling awakening before took 260).</para>
	/// <para><b>Fight</b> (0.58.0 remake, the user's six attacks; <see cref="Horacio"/>.Fight): he always opens by summoning a
	/// ghost cog (the cultists' worship cog, <see cref="HoracioGhostCog"/>) that spins up for 2 s, throws itself at a player,
	/// bounces once and comes back to do it again for the whole fight; another joins it each time he loses 20% of his life.
	/// Between attacks he runs at his target and hurts on touch. Then one of (never the same twice in a row): the leap that grabs
	/// a player out of the air (a held player is slammed into the ground; every landing sends a high shockwave both ways), the
	/// fel orb (a homing ball of fel energy that grows and slows for 2.5 s), three fel dash punches, a shotgun burst of six rusted
	/// cogs from the grille in his belly, and a standing flurry of ten punches that each throw a rusted cog. Every hit he lands
	/// on a player gives him <see cref="ShieldPerHit"/> shield (shown on his boss bar), up to a tenth of his life.</para>
	/// <para><b>Death</b>: he staggers, falls to a knee, his flame gutters out, the empty armour falls apart and the soul leaves it.</para>
	/// <para>The server decides the fight state, which syncs through <c>ai[0..3]</c> and <see cref="SendExtraAI"/>.
	/// Queen Slime is the early-Hardmode balance anchor (docs/balance/bosses.csv).</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class Horacio : BossNPC, IBossBarInfo
	{
		public enum Phase
		{
			Intro,
			Idle,
			Summon,
			Leap,
			Hadouken,
			DashPunch,
			Burst,
			Flurry,
			Leave,
			Dying,
		}

		// Queen Slime has 28,800 Expert life, 26 defense, 120 contact damage, a 160-damage smash and 120-damage Regal Gel.
		// 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%"): life and every hit; a shot's is the even number it lands on (ExpertStats)
		public const int ExpertLife = 33600;
		public const int Defense = 24;
		public const float LifePerExtraPlayer = 0.35f;
		public const int ContactDamage = 109;
		public const int GhostCogDamage = 106;                 // up to five at once, each throwing itself every ~4 s
		public const int ShockwaveDamage = 100;
		public const int FelOrbDamage = 136;
		public const int DashPunchDamage = 158;                // "deal heavy damage": his hardest normal hit
		/// <summary>"doing heavy damage": a grab attack's (<see cref="GrabAttack"/>): 237 (225 since 0.72.0, 180 before).</summary>
		public static readonly int GrabSlamDamage = GrabAttack.Damage(DashPunchDamage);
		public const int BurstCogDamage = 84;                  // six in a fan
		public const int FlurryCogDamage = 68;                 // ten in a row (vanilla's immunity spaces the hits)
		public const int FlurryFistDamage = 116;

		// --- the shield (user: "he should gain 500 shield every time he hits an player") ---
		public const int ShieldPerHit = 500;
		public const float ShieldCapFraction = 0.10f;

		// --- size (the rig's standing frames: torso, hood and legs) ---
		public const int HitboxWidth = R.BodyWidth, HitboxHeight = R.BodyHeight;

		// --- pacing ---
		public const int DowntimeTicks = 50;
		public const float FightRange = 160f * 16f;
		public const int NoTargetTicks = 180;

		// --- the chase (user: "he allways runs towards players while not attacking") ---
		public const float RunSpeed = 4.6f, RunAccel = 0.22f, ChaseDeadZone = 10f;
		public const float HopSpeed = 8f;
		public const int HopCooldown = 30, StuckTicks = 75;

		// --- 1: the ghost cogs (another each 20% of his life: up to five) ---
		public const int MaxGhostCogs = 5;
		public const float CogLifeStep = 0.2f;
		public const int CogCountEvery = 60;
		public const float CogRise = 44f;                     // game px above the raised hand where the cog takes shape

		// --- 2: the leap and its grab ---
		public const int LeapCrouch = 26, LeapLaunchTicks = 6, LeapMaxAir = 110;
		public const float LeapGravity = 0.5f, LeapMaxFall = 16f, LeapMaxSpeedX = 12f;
		public const int LeapMinFlight = 20, LeapMaxFlight = 44;
		public const int ClutchTicks = 8;                    // the catch before he lifts the held player overhead
		public const int GrabBoxW = 64, GrabBoxH = 64;
		public const float ShockwaveSpeed = 8f;

		// --- 3: the fel orb ---
		public const float OrbSpeed = 11f;

		// --- 4: the fel dash punches ---
		public const int Dashes = 3, DashCoil = 22, DashRun = 14, DashGap = 8;
		public const int DashSlamWindup = 22, DashSlamMaxFall = 90;
		public const float DashSpeed = 15f;
		public const float DashLevelTolerance = 16f, DashSlamLift = 6.5f, DashSlamLiftBrake = 0.82f;
		public const float DashSlamSpeed = 16f;              // one tile per tick keeps thin platforms in the NPC's collision scan
		public const int DashFistW = 54, DashFistH = 42;
		public const float DashLine = DashSpeed * (DashRun - 1.5f); // the final four ticks decelerate

		// --- 5: the cog burst ---
		public const int BurstCogs = 6;
		public const float BurstSpread = 0.45f, BurstSpeed = 11.5f;

		// --- 6: the punch flurry ---
		public const int FlurryGuardTicks = 18, FlurryPunches = 10, FlurryEvery = 8, FlurryOut = 3, FlurryEndTicks = 16;
		public const float FlurryCogSpeed = 12f, FlurrySpread = 0.06f;
		public const int FlurryFistW = 42, FlurryFistH = 36;

		// --- the intro, leaving and the death ---
		// the intro (0.62.0): the portal opens; the run out of it; the skid (brace, slide, plant); the rise, the gather, the swing up,
		// the roar and the settle (the frames R.Intro + 0..7 from the skid on; the run is the run cycle)
		public const int PortalOpen = 24, IntroRun = 34, SkidBrace = 4, SkidSlide = 6, SkidPlant = 5, IntroRise = 5, IntroGather = 8,
			IntroSwing = 4, IntroRoar = 36, IntroSettle = 10;
		public const int EmergeTicks = 14;                     // his fel silhouette fades into his colours as he steps out
		public const int PortalCloseAt = PortalOpen + 26, PortalCloseTicks = 18;     // once he is clear of it (~110 px out)
		public const float EmergeSpeed = 0.55f;                // of his run speed as he leaves the portal (he is at full speed after 8 ticks)
		public const int LeaveTicks = 80;
		// 0.61.1 (user: "horacio death animation needs to be a bit faster"): the collapse takes 110 ticks (was 148) and the soul's
		// rise 80 (was 92): 190 in all (3.2 s, was 4)
		public const int DeathStagger = 15, DeathReel = 15, DeathKnee = 18, DeathSlump = 22, DeathOut = 22, DeathFall1 = 9, DeathFall2 = 9;
		public const int DeathHeap = 80;
		/// <summary>0.61.0 (user: "add more frames to horacio death animation so it is more seamless"): the death's 18 frames split
		/// those key timings, so the camera, the soul and the glow keep their ticks: the recoil and the ease into the reel; the
		/// knees' buckle and drop before the kneel; the sag; the guttering flame; the tip, topple and tumble of the fall; the
		/// heap's landing and its armour settling.</summary>
		public const int DeathRecoil = 5, DeathReelIn = 5, DeathBuckle = 7, DeathDrop = 4, DeathSag = 8, DeathGutter = 8;
		public const int DeathTip = 6, DeathTopple = 5, DeathTumble = 4, DeathLand = 5, DeathSettle = 6;

		public static int IntroSkidStart => PortalOpen + IntroRun;
		public static int IntroSkidTicks => SkidBrace + SkidSlide + SkidPlant;
		public static int IntroRoarTick => IntroSkidStart + IntroSkidTicks + IntroRise + IntroGather + IntroSwing;
		public static int IntroTicks => IntroRoarTick + IntroRoar + IntroSettle;
		public static int DeathTicks => DeathStagger + DeathReel + DeathKnee + DeathSlump + DeathOut + DeathFall1 + DeathFall2 + DeathHeap;
		public static int DeathHeapTick => DeathTicks - DeathHeap;

		/// <summary>No player held.</summary>
		public const byte NoGrab = 255;

		// synced state (SendExtraAI)
		private byte lastAttack = 255;
		private byte cogsSummoned;
		private byte grabbed = NoGrab;
		private byte grabbedAt;
		private int shield;
		private Vector2 leapLanding;
		private Vector2 portalAt;                                    // the intro's portal: its bottom middle (where he spawned)
		private Vector2 dashDirection = Vector2.UnitX;
		private bool playerScaled;

		// server only
		private int downtime;
		private int stuck;
		private int hopCooldown;
		private int noTarget;
		private bool forceLeap;
		private int cogCount;

		// every side: the leap's vertical speed last tick (its landing is a fall the tiles stopped)
		private float leapFall;

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;

		/// <summary>A sub-step of the current attack (the leap's flight, a dash's number), synced.</summary>
		private ref float Step => ref NPC.ai[2];

		/// <summary>Ticks into the sub-step (synced).</summary>
		private ref float SubTimer => ref NPC.ai[3];

		private Player TargetPlayer => CurrentTarget;

		/// <summary>His shield's ceiling: a tenth of his life (it scales with the players, as his life does).</summary>
		public int ShieldCap => Math.Max(ShieldPerHit, (int)(NPC.lifeMax * ShieldCapFraction));

		public int Shield => shield;

		/// <summary>He is fighting (his ghost cogs live on): not dying, not leaving.</summary>
		public bool FightsOn => !IsDying && CurrentPhase != Phase.Leave;

		/// <summary>Any side: where <paramref name="player"/> is held this tick, if Horacio holds them (<see cref="HoracioGrabPlayer"/>).</summary>
		public static bool HoldFor(int player, out Vector2 at, out bool ground) {
			at = Vector2.Zero;
			ground = false;
			return HoracioSystem.TryGetBoss(out NPC boss) && boss.ModNPC is Horacio horacio && horacio.TryGetHold(player, out at, out ground);
		}

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			CogpunkSets.CogCultist[Type] = CogpunkSets.Mechanical[Type] = true;     // 0.85.0 (user: "it is a ascended form of a cog cultist who gave his sould to turn into machine"); so is every boss of the cult
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;        // hollow armour: nothing to poison
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.7f,
				PortraitScale = 0.85f,
				Position = new Vector2(0f, 12f),
				PortraitPositionYOverride = 20f,
			});
			LoadVisuals();
		}

		public override void Unload() {
			UnloadVisuals();
		}

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<BossBars.HoracioBossBar>();
			NPC.width = HitboxWidth;
			NPC.height = HitboxHeight;
			SetExpertStats(ExpertLife, ContactDamage, Defense);
			NPC.knockBackResist = 0f;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = null;
			NPC.noGravity = false;
			NPC.noTileCollide = false;
			NPC.lavaImmune = true;
			NPC.boss = true;
			NPC.npcSlots = 10f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 6);
			NPC.SpawnWithHigherTime(30);
			if (!Main.dedServ) {
				Music = MusicID.Boss1;
			}
			SceneEffectPriority = SceneEffectPriority.BossLow;
		}

		public override void ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment) {
			NPC.lifeMax = (int)Math.Round(ExpertStats.Snap(NPC.lifeMax, ExpertLife) * bossAdjustment * PlayerFactor(numPlayers));
			NPC.damage = ExpertStats.Snap(NPC.damage, ContactDamage);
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
			NPC.dontTakeDamage = true;
			Player t = TargetPlayer;
			NPC.direction = NPC.spriteDirection = t != null && t.Center.X > NPC.Center.X ? 1 : -1;
			portalAt = NPC.Bottom;
			NPC.netUpdate = true;
		}

		// --- sync ---

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life >= NPC.lifeMax);
			writer.Write(lastAttack);
			writer.Write(cogsSummoned);
			writer.Write(grabbed);
			writer.Write(grabbedAt);
			writer.Write(shield);
			writer.WriteVector2(leapLanding);
			writer.WriteVector2(dashDirection);
			writer.WriteVector2(portalAt);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			lastAttack = reader.ReadByte();
			cogsSummoned = reader.ReadByte();
			grabbed = reader.ReadByte();
			grabbedAt = reader.ReadByte();
			shield = Math.Max(0, reader.ReadInt32());
			Vector2 landing = reader.ReadVector2();
			leapLanding = MathSafety.IsFinite(landing) ? landing : NPC.Bottom;
			dashDirection = reader.ReadVector2().SafeNormalize(new Vector2(NPC.direction < 0 ? -1f : 1f, 0f));
			Vector2 portal = reader.ReadVector2();
			portalAt = MathSafety.IsFinite(portal) ? portal : NPC.Bottom;
			if (grabbed != NoGrab && grabbed >= Main.maxPlayers) {
				grabbed = NoGrab;
			}
			if (lifeMax > 0 && lifeMax != NPC.lifeMax) {
				NPC.lifeMax = lifeMax;
				if (full) {
					NPC.life = lifeMax;
				}
			}
		}

		// --- the bestiary and the loot ---

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Surface,
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Times.NightTime,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<HoracioBag>()));
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			HoracioBag.AddContents(classic);
			npcLoot.Add(classic);
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.HealingPotion;                      // Skeletron's tier
		}

		public override void OnKill() {
			NPC.SetEventFlagCleared(ref HoracioSystem.DownedFlag, -1);
		}

		public override bool CheckActive() => false;                       // he leaves on his own (Phase.Leave)

		public override void BossHeadSlot(ref int index) {
			if (CurrentPhase == Phase.Dying && Timer >= DeathHeapTick || CurrentPhase == Phase.Leave && Timer > LeaveTicks / 2) {
				index = -1;
			}
		}

		// --- hits: his body and his fists, matched to the art (the boss rule) ---

		/// <summary>No touch while he kneels, leaves or dies (D3: no contact damage in intros), and never on the player he holds
		/// (the slam is that player's hit).</summary>
		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			if (grabbed != NoGrab && target.whoAmI == grabbed) {
				return false;
			}
			return CurrentPhase switch {
				Phase.Intro or Phase.Leave or Phase.Dying => false,
				_ => true,
			};
		}

		/// <summary>The hit player's own client (vanilla judges contact there, from the synced state): a fist in its strike window
		/// hits with its own box and damage; otherwise his body's box.</summary>
		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier,
			ref Rectangle npcHitbox) {
			immunityCooldownSlot = ImmunityCooldownID.Bosses;
			if (TryStrikeBox(out Rectangle fist, out int damage) && fist.Intersects(victimHitbox)) {
				npcHitbox = fist;
				damageMultiplier *= damage / (float)ContactDamage;
				return false;
			}
			npcHitbox = NPC.Hitbox;
			return false;
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (CurrentPhase == Phase.DashPunch) {
				modifiers.Knockback *= 1.8f;
			}
		}

		/// <summary>Every side, after the hit took its life: his shield takes it first (the life goes back, on every side alike,
		/// as Bezorro's shield: vanilla runs this hook before the death check, decompiled <c>NPC.StrikeNPC</c>).</summary>
		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (IsDying) {
				return;
			}
			if (shield > 0 && hit.Damage > 0 && !hit.InstantKill) {
				int absorbed = Math.Min(hit.Damage, shield);
				shield -= absorbed;
				NPC.life = Math.Min(NPC.lifeMax, NPC.life + absorbed);
				if (!Main.dedServ) {
					ShieldStruck(shield <= 0);
				}
				if (IsAuthority) {
					NPC.netUpdate = true;
				}
			}
			if (!Main.dedServ) {
				HitSparks();
			}
		}

		/// <summary>Server (or singleplayer): one of his hits landed on a player: <see cref="ShieldPerHit"/> more shield, up to
		/// <see cref="ShieldCap"/>.</summary>
		internal void GainShield() {
			if (!IsAuthority || IsDying || CurrentPhase is Phase.Intro or Phase.Leave) {
				return;
			}
			int next = Math.Min(ShieldCap, shield + ShieldPerHit);
			if (next != shield) {
				shield = next;
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server (or singleplayer), from a player's <c>OnHurt</c> (vanilla replays every player hit on the server,
		/// decompiled <c>MessageBuffer</c> case 117): was it his body, his grab or one of his projectiles?</summary>
		internal static void CreditHit(PlayerDeathReason source) {
			if (source == null || !HoracioSystem.TryGetBoss(out NPC boss) || boss.ModNPC is not Horacio horacio) {
				return;
			}
			if (source.SourceNPCIndex == boss.whoAmI || IsHisProjectile(source.SourceProjectileType)) {
				horacio.GainShield();
			}
		}

		private static bool IsHisProjectile(int type) {
			return type > ProjectileID.None && (type == ModContent.ProjectileType<HoracioGhostCog>() || type == ModContent.ProjectileType<HoracioFelOrb>()
				|| type == ModContent.ProjectileType<HoracioRustedCog>() || type == ModContent.ProjectileType<HoracioShockwave>());
		}

		protected override void OnDeathStarted() {
			NPC.velocity.X = 0f;
			NPC.noGravity = false;
			ReleaseGrab();
			shield = 0;
			NPC.netUpdate = true;
		}

		// --- his boss bar: hidden while he kneels dark in the intro; his shield over his life ---

		bool IBossBarInfo.HideBossBar => CurrentPhase == Phase.Intro && Timer < PortalOpen;

		bool IBossBarInfo.TryGetBossBarShield(out float value, out float max) {
			value = shield;
			max = ShieldCap;
			return shield > 0 && !IsDying;
		}

		// --- targets ---

		protected override bool CanTarget(Player player) {
			return player != null && player.active && !player.dead
				&& Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange;
		}

		protected override bool PauseAutoTargeting => CurrentPhase is Phase.Intro or Phase.Leap or Phase.DashPunch or Phase.Leave;

		/// <summary>His grab attack: from the catch in the air to the end of the slam.</summary>
		public override bool Grabbing => CurrentPhase == Phase.Leap && (grabbed != NoGrab || (int)Step == 2);

		protected override void UpdateBoss() {
			HoracioSystem.Track(NPC.whoAmI);
			NPC.spriteDirection = NPC.direction;                       // every side draws the synced facing
			NPC.dontTakeDamage = CurrentPhase is Phase.Intro or Phase.Leave or Phase.Dying;
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro();
					break;
				case Phase.Idle:
					RunIdle();
					break;
				case Phase.Summon:
					RunSummon();
					break;
				case Phase.Leap:
					RunLeap();
					break;
				case Phase.Hadouken:
					RunHadouken();
					break;
				case Phase.DashPunch:
					RunDashPunch();
					break;
				case Phase.Burst:
					RunBurst();
					break;
				case Phase.Flurry:
					RunFlurry();
					break;
				case Phase.Leave:
					RunLeave();
					break;
				case Phase.Dying:
					RunDying();
					break;
			}
			if (!Main.dedServ) {
				UpdateVisuals();
			}
		}
	}
}
