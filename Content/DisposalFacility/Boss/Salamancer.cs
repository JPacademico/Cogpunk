using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.DisposalFacility.Items;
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
using L = Cogpunk.Content.DisposalFacility.Generation.FacilityLayout;
using R = Cogpunk.Content.DisposalFacility.Boss.SalamancerRigData;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer, the Failed Experiment (0.75.0, user: "the boss on the main arena called "Salamancer, the failed experiment" a godzilla inspired
	/// irradiated salamander during the boss fight all players get an effect called "irradiated" that reduces speed and flight time by 20% and healing
	/// effects by 50%"): what the repository grew in the great vessel of its containment hall. The hall's lever lets her out (<see cref="SalamancerSystem"/>),
	/// the first time and every time after; the hall holds whoever is in it until one of the two is dead (<see cref="HallHold"/>).
	/// <para>Redrawn in 0.76.0 (user: "improve the design of salamancer she should be a bit bigger and more threatening ... Polish some of her animations to feel
	/// impactfull (she should walk slower so it feels heavy), add a brief slow motion before firing the mega laser (it also should deal 400 damage)"): a quarter
	/// taller; she goes foot by foot (<see cref="Stride"/>, <c>R.WalkStep</c>: the planted foot stays where it is), every blow is wound up, quick, and then
	/// still; time all but stops as she draws the last of her breath (<see cref="HoldBreath"/>).</para>
	/// <para><b>Intro and death</b> (<see cref="Salamancer"/>.Visuals): she wakes, breaks her glass and roars; and she dies with one last breath at the ceiling and
	/// runs away to sludge. The camera holds both.</para>
	/// <para><b>Fight</b> (0.77.0, the user's list; <see cref="Salamancer"/>.Fight): she walks at her target, and every <see cref="Downtime"/> ticks or so does one of: a
	/// sweep of her tail that throws a fan of <see cref="FanShots"/> shards ("she should shoot a fan burst off 6 projectyle with player sized gaps"); a lunge that
	/// bites, shakes and throws whom it catches into a basin ("a lunge bite grab attack"), and is a leap when they are on a catwalk (0.79.0); a great bubble she burps up ("a big radioactive bubble that floats
	/// randomly and bursts sending projectyles arround after 4 seconds"); and, only when her target is on the far side of the hall, into the near basin and out of
	/// the other one ("so she dives on the closest pool and comes out on the other side to force player displacement").</para>
	/// <para><b>Her plates</b> (<see cref="Salamancer"/>.Plates): meanwhile they light one a second ("the scale plates on her back should light up one at a time
	/// every second, once all light up she gains 5% of her max health as shield and perform one of the two attacks"): then comes her breath, or the shout (<see
	/// cref="Salamancer"/>.Shout: four patterns of lights). From <see cref="MeltdownAt"/> of her life on they light every <see cref="PlateTicksMeltdown"/>, and she
	/// is faster.</para>
	/// <para><b>Her last charge</b> (<see cref="Phase.Critical"/>): at <see cref="CriticalAt"/> of her life everything in her goes out, and for eight seconds her plates
	/// fill once more; whoever is in the hall then dies ("killing intantly any players on the fight"). All the while the current runs into one of the hall's
	/// catwalks every five seconds (<see cref="Projectiles.HallCurrent"/>).</para>
	/// <para>The server decides; the state rides <c>ai[0..3]</c> and <see cref="SendExtraAI"/>. Her hurt boxes are her flesh as drawn, band by band (<see
	/// cref="TouchesFlesh"/>).</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class Salamancer : BossNPC, IBossBarInfo, IFacilityNative
	{
		public enum Phase
		{
			Intro,
			Walk,
			Sweep,
			Bite,
			Breath,
			Burp,
			Dive,
			Shout,
			Shift,
			Critical,
			Leave,
			Dying,
		}

		// --- Expert numbers (D3 rule 0): anchor Golem (decompiled NPC 245-247: 15000 life the body, 25000 the head, 60000 the two in Expert; 26 defense; 144, 128 and 118 by touch in Expert) ---
		// 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%"): life and every hit; a shot's is the even number it lands on (ExpertStats)
		// 0.102.0 (user, 2026-12-31: "increase health and damage for all bosses after horacio by 5%"): the same once more (69300; 116, 137, 158, 420, 210, 88, 106, 94, 88, 94, 74 and her bubble's 84 before)
		public const int ExpertLife = 72765;                // the Golem's +10%, the low end of the boss rule (Irradiated and the shield of her plates stretch the fight), and those 5%, twice
		public const int Defense = 30;
		public const float LifePerExtraPlayer = 0.35f;
		public const int ContactDamage = 122, TailDamage = 144, SlamDamage = 166;
		/// <summary>Her bite, 1.5 times her hardest normal hit, the slam (D3 rule 14; her breath and her last charge are what her plates pay for, not normal hits).</summary>
		public static readonly int BiteDamage = GrabAttack.Damage(SlamDamage);
		public const int BreathDamage = 442;                       // user, 2026-12-25: "the mega laser (it also should deal 400 damage)", and the two times 5%
		public const int ShockDamage = 220;                        // the current in a catwalk (user: "dealing heavy damage"): between her slam and her breath
		public const int GlobDamage = 92, WaveDamage = 112, ChunkDamage = 98, OrbDamage = 92, ShardDamage = 98, FalloutDamage = 78;
		public const float MeltdownAt = 0.50f, CriticalAt = 0.05f;      // user: "at 50% health her iddle scales should light faster"; 0.78.0: "make so she uses at 5% max health instead" (a tenth in 0.77.0)

		public const int BoxWidth = 300, BoxHeight = 200;           // only the broad box: her flesh is what counts

		// --- moving ---
		public const float Gravity = 0.55f, StandOff = 8f * 16f;
		public const int BodyHalf = 74;                            // px each side of her that keep off the hall's walls and basins
		public const int StepFrames = R.WalkFrames / 2, TurnTicks = 9;
		/// <summary>Ticks each frame of a step lasts: she drops onto her foot, stands on it, heaves herself over it. 52 px a step: 1.2 px a tick, 2 in the meltdown
		/// (2.2 and 3 until 0.76.0).</summary>
		private static readonly int[] StepLens = { 4, 6, 7, 6, 5, 5, 5, 4 }, StepLensMeltdown = { 3, 4, 4, 4, 3, 3, 3, 2 };

		// --- pacing (ticks) ---
		public const int DowntimeFirst = 74, DowntimeMeltdown = 44;
		/// <summary>The fan off her tail: how many, how far apart (degrees), how fast (px a tick), and the lowest one's way in its two kinds (0: along the floor; else over
		/// the head of somebody who stands).</summary>
		public const int FanShots = 6;
		public const float FanStep = 16f, FanSpeed = 9f, FanSpeedMeltdown = 10.5f, FanLow = 0f, FanHigh = 8f, FanFrom = 132f, FanUp = 26f;
		public const int FanWarn = 17;
		// the bite: drawn back, thrown at them, shut on them, shaken, thrown away
		public const int CoilTicks = 34, CoilMeltdown = 27, AimLock = 9, LungeOpen = 4, LungeTicks = 17, MissTicks = 46, ClampTicks = 8, ShakeTicks = 36, ShakeFrame = 3, ThrowTicks = 32, ThrowAt = 12, FlyTicks = 46, StrikeAt = 4;
		public const float LungeSpeed = 22f, LungeDrag = 0.90f, FlyFall = 0.5f;
		public const int BiteBox = 92;
		/// <summary>How high over her feet the middle of somebody is for her jaws to go low, level, or up from the floor; above the last she leaps at them (0.79.0, user: "make so
		/// salamancer lunge grab can be made higher like a jump to catch players on plataforms").</summary>
		public const float BiteLow = 78f, BiteLevel = 146f, BiteUp = 222f;
		/// <summary>The leap: the highest her jaws go (px over the floor), how near that takes her to a ceiling, how long she rises (ticks, by how high), how far past the dry floor she
		/// may go in the air, how long she stays down where she lands, and how much longer when she caught nobody.</summary>
		public const float LeapTop = 510f, LeapHeadroom = 62f, LeapAside = 110f, LeapFall = 0.95f;
		public const int RiseLeast = 13, RiseMost = 22, ThudTicks = 18, LeapMiss = 34;
		// the burp
		public const int BurpOpen = 40, BurpGrow = 30, BurpTicks = 104, MaxBubbles = 2;
		public const int ChargeTicks = 60, BreathTicks = 84, BreathBack = 132, BreathEnd = 44;
		/// <summary>The slow motion before her breath: how long it lasts (real ticks), and how many of her own before the beam it begins: time runs again just as it
		/// comes (<see cref="Core.Systems.SlowMotion.Speed"/>: 18 of her ticks pass in it).</summary>
		public const int SlowTicks = 50, SlowLead = 18;
		public const float BreathLow = -14f, BreathHigh = 54f;      // degrees up from level
		public const int Chunks = 5, ChunksMeltdown = 7;
		public const int DiveCrouch = 22, DiveFlight = 34, DiveFlightLong = 54, SwimTicks = 30, SunkTicks = 34, BubbleTicks = 44, BurstFlight = 46, BurstGlobs = 8;
		/// <summary>Her target is far enough for the dive (user: "only when she is targeting a far away player (like she is on the left corner and the player in the
		/// right corner)"): this far off, and on the other side of the hall's middle.</summary>
		public const float DiveFar = 34f * 16f;
		public const int StaggerTicks = 40, ShiftTicks = 126;
		public const int IntroTicks = 268, IntroEyes = 40, IntroCrack = 66, IntroCrack2 = 88, IntroBreak = 108, IntroRoar = 160;
		public const int LeaveTicks = 80;
		public const int NobodyTicks = 120;

		private static readonly int[] SweepLens = { 9, 9, 9, 8, 3, 3, 7, 5, 6, 8, 9 };        // wound up, held, and round in six ticks
		private static readonly int[] LandLens = { 6, 10, 9, 9, 8 };
		/// <summary>How far her tail lies out over the ground before her, in each part of the sweep (px, as drawn).</summary>
		private static readonly int[] TailReach = { 0, 0, 0, 0, 34, 132, 188, 160, 84, 0, 0 };
		/// <summary>Its end: totters, kneels, cries out, runs away (frames from <see cref="R.Dying"/>, ticks each).</summary>
		private static readonly int[] DyingLens = { 18, 14, 20, 16, 26, 10, 30, 30, 30, 9, 9, 9, 9, 9, 9, 9, 34 };
		public const int CryTick = 104, CryTicks = 90, MeltTick = 194, DeathTicks = 300;

		/// <summary>Nobody (<see cref="held"/>, <see cref="flung"/>).</summary>
		public const byte Nobody = 255;

		// synced (SendExtraAI)
		private bool meltdown, hidden = true, upward;               // upward: which way her breath goes, which of its two kinds the fan is
		private float leapX;                                       // where it comes down (world px)
		private byte lastAttack = 255;
		private byte lit, litClock;                                // her plates (Plates)
		private int shield;
		private byte held = Nobody, flung = Nobody, flungClock, aim, basin;      // the bite: whom she has, whom she has thrown and since when, where it goes (low, level, up, a leap), into which basin
		private Vector2 flungFrom, leapAt;                         // where her jaws are to meet them, in a leap
		private float leapPull;                                    // and what pulls her down as she rises (px a tick, a tick)
		private bool playerScaled;

		// server
		private int nobody, sinceShock;
		private byte lastSpecial = 255;
		// every side
		private bool heldBreath;
		private int thud;                                          // since she came down out of a leap (0: she is in the air)

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;

		/// <summary>The part of an attack that has several.</summary>
		private ref float Step => ref NPC.ai[2];
		/// <summary>The tick <see cref="Step"/> began.</summary>
		private ref float StepAt => ref NPC.ai[3];
		private int StepTimer => (int)(Timer - StepAt);

		private Player TargetPlayer => CurrentTarget;
		private int Downtime => meltdown ? DowntimeMeltdown : DowntimeFirst;
		private int[] Stride => meltdown ? StepLensMeltdown : StepLens;
		public bool InIntro => CurrentPhase == Phase.Intro;
		public bool Meltdown => meltdown;
		/// <summary>Its feet: the art's origin.</summary>
		private Vector2 Feet => NPC.Bottom;

		public override void SetStaticDefaults() {
			CogpunkSets.Beast[Type] = true;
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.MustAlwaysDraw[Type] = true;                 // the line of her breath must show across the whole hall, and vanilla draws nothing 800 px off the screen (decompiled Main.DrawNPCs); PreDraw has its own distance
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<Sludge.CorrosiveStain>()] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.4f,
				PortraitScale = 0.6f,
				Position = new Vector2(10f, 44f),
				PortraitPositionYOverride = 60f,
			});
			LoadVisuals();
		}

		public override void Unload() => UnloadVisuals();

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<Bosses.BossBars.SalamancerBossBar>();
			NPC.width = BoxWidth;
			NPC.height = BoxHeight;
			SetExpertStats(ExpertLife, ContactDamage, Defense);
			NPC.knockBackResist = 0f;
			NPC.HitSound = SoundID.NPCHit56 with { Pitch = -0.4f };
			NPC.DeathSound = null;
			NPC.noGravity = true;                                  // its own ground: the hall's floor (Settle)
			NPC.noTileCollide = true;
			NPC.lavaImmune = true;
			NPC.boss = true;
			NPC.npcSlots = 14f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 18);
			NPC.SpawnWithHigherTime(30);
			SpawnModBiomes = new[] { ModContent.GetInstance<FacilityBiome>().Type };
			if (!Main.dedServ) {
				Music = MusicID.OtherworldlyBoss2;
			}
			SceneEffectPriority = SceneEffectPriority.BossHigh;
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
				NPC.lifeMax = (int)Math.Round(NPC.lifeMax * PlayerFactor(Math.Max(1, NPC.GetActivePlayerCount())));
				NPC.life = NPC.lifeMax;
				playerScaled = true;
			}
			hidden = true;
			NPC.dontTakeDamage = true;
			Player t = TargetPlayer;
			NPC.direction = NPC.spriteDirection = t != null && t.Center.X > NPC.Center.X ? 1 : -1;
			NPC.netUpdate = true;
		}

		// --- sync ---

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life >= NPC.lifeMax);
			BitsByte flags = new(meltdown, hidden, upward, NPC.direction > 0);
			writer.Write(flags);
			writer.Write(leapX);
			writer.Write(lastAttack);
			writer.Write(lit);
			writer.Write(litClock);
			writer.Write(shield);
			writer.Write(held);
			writer.Write(flung);
			writer.Write((byte)(aim | basin << 4));
			if (aim == Leaping) {
				writer.WriteVector2(leapAt);
				writer.Write(leapPull);
			}
			if (flung != Nobody) {
				writer.Write(flungClock);
				writer.WriteVector2(flungFrom);
			}
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			BitsByte flags = reader.ReadByte();
			meltdown = flags[0];
			hidden = flags[1];
			upward = flags[2];
			NPC.direction = NPC.spriteDirection = flags[3] ? 1 : -1;
			float x = reader.ReadSingle();
			leapX = float.IsFinite(x) ? x : NPC.Center.X;
			lastAttack = reader.ReadByte();
			lit = Math.Min(reader.ReadByte(), (byte)R.Plates);
			litClock = reader.ReadByte();
			shield = Math.Max(0, reader.ReadInt32());
			held = Whom(reader.ReadByte());
			byte thrown = reader.ReadByte();
			int ways = reader.ReadByte();
			aim = (byte)Math.Min(ways & 15, Leaping);
			basin = (byte)(ways >> 4 & 1);
			if (aim == Leaping) {
				Vector2 to = reader.ReadVector2();
				float pull = reader.ReadSingle();
				leapAt = MathSafety.IsFinite(to) ? to : NPC.Center;
				leapPull = float.IsFinite(pull) ? MathHelper.Clamp(pull, 0.1f, 6f) : Gravity;
			}
			if (thrown != Nobody) {
				flungClock = reader.ReadByte();
				Vector2 from = reader.ReadVector2();
				flungFrom = MathSafety.IsFinite(from) ? from : NPC.Center;
			}
			flung = Whom(thrown);
			if (lifeMax > 0 && lifeMax != NPC.lifeMax) {
				NPC.lifeMax = lifeMax;
				if (full) {
					NPC.life = lifeMax;
				}
			}
		}

		private static byte Whom(byte player) => player < Main.maxPlayers ? player : Nobody;

		// --- the bestiary and the loot ---

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				ModContent.GetInstance<FacilityBiome>().ModBiomeBestiaryInfoElement,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<SalamancerBag>()));
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			SalamancerBag.AddContents(classic);
			npcLoot.Add(classic);
			npcLoot.Add(new ArtifactDropRule(ModContent.ItemType<IrradiatedScales>(), 1));      // 0.78.0: her own scales, once a world (user: "salamancer drop should be a new artifact accessory")
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.GreaterHealingPotion;
		}

		public override void OnKill() {
			NPC.SetEventFlagCleared(ref SalamancerSystem.DownedFlag, -1);
		}

		public override bool CheckActive() => false;                 // it leaves on its own (Phase.Leave)

		public override void BossHeadSlot(ref int index) {
			if (hidden || Sunk || CurrentPhase == Phase.Dying && Timer >= MeltTick) {
				index = -1;
			}
		}

		bool IBossBarInfo.HideBossBar => hidden;

		// --- its flesh ---

		/// <summary>One band of it in frame <paramref name="frame"/>, in the world; empty where it has none.</summary>
		private Rectangle Band(int frame, int band) {
			int k = (frame * R.HitBands + band) * 2;
			if (frame < 0 || k + 1 >= R.Hit.Length || R.Hit[k] == R.Hit[k + 1]) {
				return Rectangle.Empty;
			}
			int left = R.Hit[k], right = R.Hit[k + 1];
			if (NPC.direction > 0) {
				(left, right) = (-right, -left);
			}
			return new Rectangle((int)Feet.X + left, (int)Feet.Y - (band + 1) * R.HitBandHeight, right - left, R.HitBandHeight);
		}

		/// <summary>Whether <paramref name="attack"/> (or the projectile's own shape) meets its flesh, and where.</summary>
		public bool TouchesFlesh(Rectangle attack, out Rectangle where, Projectile shot = null, Vector2 offset = default) {
			int frame = Frame;
			for (int band = 0; band < R.HitBands; band++) {
				Rectangle flesh = Band(frame, band);
				if (flesh.Width <= 0) {
					continue;
				}
				flesh.Offset((int)offset.X, (int)offset.Y);
				if (shot != null ? shot.Colliding(attack, flesh) : attack.Intersects(flesh)) {
					where = flesh;
					return true;
				}
			}
			where = Rectangle.Empty;
			return false;
		}

		private bool Harmless => hidden || Sunk || CurrentPhase is Phase.Intro or Phase.Shift or Phase.Critical or Phase.Leave or Phase.Dying;

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return !Harmless && !(CurrentPhase == Phase.Bite && Step is >= 1f and <= 4f) && target.whoAmI != flung;      // in her lunge it is her jaws, or nothing
		}

		/// <summary>What it hurts by touch: its flesh, harder while it falls on somebody, and the tail as it sweeps the ground before it.</summary>
		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier, ref Rectangle npcHitbox) {
			if (TailBox(out Rectangle tail) && victimHitbox.Intersects(tail)) {
				npcHitbox = tail;
				damageMultiplier *= TailDamage / (float)ContactDamage;
				return false;
			}
			npcHitbox = TouchesFlesh(victimHitbox, out Rectangle flesh) ? flesh : Rectangle.Empty;
			if (Falling) {
				damageMultiplier *= SlamDamage / (float)ContactDamage;
			}
			return false;
		}

		public override bool? CanCollideWithPlayerMeleeAttack(Player player, Item item, Rectangle meleeAttackHitbox) => TouchesFlesh(meleeAttackHitbox, out _);

		public override bool? CanBeHitByProjectile(Projectile projectile) {
			Rectangle attack = projectile.Hitbox, broad = NPC.Hitbox;
			broad.Location = (NPC.position + NPC.netOffset).ToPoint();     // vanilla adds it just after asking
			if (!projectile.Colliding(attack, broad)) {
				return null;
			}
			return TouchesFlesh(attack, out _, projectile, NPC.netOffset) ? null : false;
		}

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (IsDying) {
				return;
			}
			bool shielded = ShieldTakes(hit);
			if (!Main.dedServ && !shielded) {
				HitSpray(hit);
			}
		}

		protected override void OnDeathStarted() {
			NPC.velocity = Vector2.Zero;
			Step = StepAt = 0f;
			shield = 0;
			held = flung = Nobody;
			NPC.netUpdate = true;
		}

		/// <summary>From the catch to the end of the throw (D3 rule 14).</summary>
		public override bool Grabbing => CurrentPhase == Phase.Bite && Step is >= 2f and <= 4f;

		bool IBossBarInfo.TryGetBossBarShield(out float value, out float max) {
			value = shield;
			max = ShieldCap;
			return shield > 0 && !IsDying;
		}

		// --- who is in the fight ---

		protected override bool CanTarget(Player player) {
			if (player == null || !player.active || player.dead) {
				return false;
			}
			return FacilitySystem.InHall(NPC.Center, 6) ? FacilitySystem.InHall(player.Center, 2) : Vector2.DistanceSquared(player.Center, NPC.Center) <= 120f * 16f * 120f * 16f;
		}

		protected override bool PauseAutoTargeting => CurrentPhase is not Phase.Walk;

		/// <summary>Server: every five seconds, one of the hall's catwalks (user: "make so the plataforms on the arena eletrocute at random, one plataform every 5 seconds").</summary>
		private void RunCurrent() {
			if (CurrentPhase is Phase.Intro or Phase.Leave or Phase.Dying || CurrentPhase == Phase.Critical && Timer > CriticalTicks - Projectiles.CatwalkShock.WarnTicks) {
				sinceShock = 0;                                    // nor any more in the last moment before her last light: nothing else is to be seen then
			}
			else if (++sinceShock >= Projectiles.HallCurrent.Every) {
				sinceShock = 0;
				Projectiles.HallCurrent.Strike(NPC);
			}
		}

		protected override void UpdateBoss() {
			SalamancerSystem.Track(NPC.whoAmI, InIntro, IsDying);
			if (IsAuthority) {
				RunCurrent();
				WatchLife();
			}
			FillPlates();
			CarryFlung();
			NPC.dontTakeDamage = hidden || Sunk || CurrentPhase is Phase.Intro or Phase.Shift or Phase.Leave or Phase.Dying;
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro();
					break;
				case Phase.Walk:
					RunWalk();
					break;
				case Phase.Sweep:
					RunSweep();
					break;
				case Phase.Bite:
					RunBite();
					break;
				case Phase.Breath:
					RunBreath();
					break;
				case Phase.Burp:
					RunBurp();
					break;
				case Phase.Dive:
					RunDive();
					break;
				case Phase.Shout:
					RunShout();
					break;
				case Phase.Shift:
					RunShift();
					break;
				case Phase.Critical:
					RunCritical();
					break;
				case Phase.Leave:
					RunLeave();
					break;
				case Phase.Dying:
					NPC.velocity.X = 0f;
					Settle(gravity: LeapFall);                       // killed in the air, she comes down first
					UpdateDeath();
					break;
			}
			CarryVictims();
			if (!Main.dedServ) {
				UpdateVisuals();
			}
		}

		// --- the hall ---

		/// <summary>The dry floor it walks on (world px): the hall's between its basins; where there is no hall, the ground it stands on.</summary>
		private void Ground(out float left, out float right, out float floor) {
			if (FacilitySystem.InHall(NPC.Center, 8)) {
				Rectangle hall = FacilitySystem.Hall;
				const int Basin = 14;
				left = (hall.Left + Basin) * 16f + BodyHalf;
				right = (hall.Right - Basin) * 16f - BodyHalf;
				floor = hall.Bottom * 16f;
				return;
			}
			left = NPC.Center.X - 4000f;
			right = NPC.Center.X + 4000f;
			int x = (int)(Feet.X / 16f), y = (int)(Feet.Y / 16f) - 4;
			for (int k = 0; k < 60; k++) {
				if (!TileSafety.TryGetTile(x, y + k, out Tile t, 10) || t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) {
					floor = (y + k) * 16f;
					return;
				}
			}
			floor = Feet.Y;
		}

		/// <summary>The middle of a sludge basin's surface (0 the one at the hall's left, 1 at its right; world px).</summary>
		private static Vector2 Basin(int side) {
			Rectangle hall = FacilitySystem.Hall;
			return new Vector2((side == 0 ? hall.Left + 7 : hall.Right - 7) * 16f, hall.Bottom * 16f + 4f);
		}

		/// <summary>Every side, once a tick: it falls, it stands on the floor, it keeps off the walls. True on the tick it comes down.</summary>
		private bool Settle(bool anywhere = false, float gravity = Gravity) {
			Ground(out float left, out float right, out float floor);
			if (!anywhere) {
				if (Feet.X + NPC.velocity.X < left) {
					NPC.velocity.X = Math.Max(NPC.velocity.X, Math.Min(6f, left - Feet.X));
				}
				else if (Feet.X + NPC.velocity.X > right) {
					NPC.velocity.X = Math.Min(NPC.velocity.X, Math.Max(-6f, right - Feet.X));
				}
			}
			if (Feet.Y >= floor - 0.5f && NPC.velocity.Y >= 0f) {
				bool landed = NPC.velocity.Y > 0.5f;
				NPC.velocity.Y = 0f;
				NPC.position.Y = floor - NPC.height;
				return landed;
			}
			NPC.velocity.Y = Math.Min(NPC.velocity.Y + gravity, 18f);
			if (Feet.Y + NPC.velocity.Y > floor) {
				NPC.velocity.Y = Math.Max(0.6f, floor - Feet.Y);       // it stops on the floor, not in it
			}
			return false;
		}
	}
}
