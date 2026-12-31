using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Secrets.RatFever.Buffs;
using Cogpunk.Content.Secrets.RatFever.NPCs;
using Cogpunk.Content.Secrets.RatFever.Weapons;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.UI;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.Boss.RatKingRigData;

namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>
	/// The Rat King, the end of the Rat Fever and of the rat's quest (0.67.0), redesigned in 0.68.0 (user: "The rat king should look exact
	/// like the thief rat for the first part of the quest but with a crown, Redesign it ... he should be a fast running and jumpy boss,
	/// remove his slam and rat wave attacks"). The thief at 1.7 times his size (2 until 0.69.0, user: "a bit smaller (including the boss)"), a gold crown too big for him.
	/// <para><b>Intro</b>: the ground shakes, he bursts out of it head over heels, lands, and his crown comes down after him
	/// (<see cref="IntroTicks"/>).</para>
	/// <para><b>Fight</b> (<see cref="RatKing"/>.Fight): he gallops at his target and past it, skids round, hops, and somersaults over its
	/// head; between two runs he does one of these, never the same twice in a row:</para>
	/// <list type="bullet">
	/// <item><b>Burrow</b> (user: "keep his tuneling attack but make it faster since he is smaller now"): a dive into the ground, a run under
	/// it to where his target stands, a rumble, and up through it.</item>
	/// <item><b>Double Barrel</b> ("quickly aim (0.45 seconds doted line tell, delimited gaps) and fire a burst of 5 projectiles with small
	/// bait gaps (smaller than player size) and a single bigger gap (just a bit more than a player size, the correct gap to dodge the attack)
	/// and repeat the attack one more time right after firing the first (different gap pattern)"): <see cref="LaneVolley"/>.</item>
	/// <item><b>Royal Snack</b> ("throw a cheese slice on the air and wait for it to fall (2 seconds falling time) if the players dont destroy
	/// the slice before it falls on his mouth he heals for 25% max health, he should gain 50% damage resist during this"): <see
	/// cref="RatCheeseSlice"/>.</item>
	/// <item><b>Court</b> ("summon 2 randon bronze elite rat enemies").</item>
	/// <item><b>Cheese Storm</b> ("jump and hover in the air channeling (0.65s doted line tell arround him) some sharp cheese slices then
	/// firing them in a burst arround him (3 possible gaps) then repeat 2 more times (diferent gaps)"): <see cref="StormRing"/>.</item>
	/// <item><b>Cheese Wheel</b> ("throw a flying homing cheese well (slower them his other projectiles) that explodes into chese slices when
	/// destroied or on contact"): <see cref="RatCheeseWheel"/>.</item>
	/// </list>
	/// <para><b>Half life</b> ("when it reaches half health two silver elite rat chariot should spawn (happens only once, in case he
	/// heals)"): he swears at you, whistles, and they come in from both sides; from then on he runs faster and pauses less.</para>
	/// <para><b>Leaving</b>: at dawn, or with nobody left to fight, he digs himself in; the event brings him back while the night lasts
	/// (<see cref="RatFeverInvasion"/>). From the moment day breaks nothing can kill him any more (user: "if invasion time runs out it
	/// does not complete"), unless he was already falling.</para>
	/// <para><b>Death</b>: knocked head over heels, his crown flying off on its own; he lands flat on his back, his little rats carry him
	/// under, and the last of them comes back for the crown.</para>
	/// <para>The server decides; the state syncs through <c>ai[0..3]</c> and <see cref="SendExtraAI"/>. Skeletron Prime is the balance
	/// anchor (docs/balance/bosses.csv).</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class RatKing : BossNPC, IBossBarInfo
	{
		public enum Phase
		{
			Intro,
			Stalk,
			Burrow,
			Gun,
			Snack,
			Court,
			Storm,
			Wheel,
			Rally,
			Leave,
			Dying,
		}

		// Expert. Skeletron Prime (decompiled NPC 127, wiki's Expert column): 42,000 life, 24 defense, 80 contact, 160 spinning.
		// 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%"): life and every hit; a shot's is the even number it lands on (ExpertStats)
		// 0.102.0 (user, 2026-12-31: "increase health and damage for all bosses after horacio by 5%"): the same once more (48825; 88, 80, 137, 64, 72 and 113 before)
		public const int ExpertLife = 51266, Defense = 24, ContactDamage = 92;
		public const float LifePerExtraPlayer = 0.35f;
		public const int ShotDamage = 84;
		public const int EruptDamage = 144, ClodDamage = 68;
		public const int WedgeDamage = 76, WheelDamage = 119;

		public const int HitboxWidth = R.BodyWidth, HitboxHeight = R.BodyHeight;

		// --- running about ---
		public const int Downtime = 58, HalfLifeDowntime = 38;
		public const float FightRange = 170f * 16f;
		public const int NoTargetTicks = 180;
		public const float RunSpeed = 7.4f, HalfLifeRunSpeed = 8.6f, RunAccel = 0.42f, SkidAccel = 0.62f;
		public const float Gravity = 0.44f, MaxFall = 15f;
		public const float Overshoot = 13f * 16f;                 // past his target before he turns round
		public const float VaultRange = 11f * 16f, VaultSpeedX = 8.4f, VaultSpeedY = 12.2f;      // the somersault over its head
		public const float HopSpeed = 7.4f, WallHopSpeed = 10.5f, MaxLeap = 17f;
		public const int HopCooldown = 34, StuckTicks = 70, FlipTicks = 26;

		// --- the double barrel --- (the user's 0.45 s of aim: 27 ticks)
		public const int DrawTicks = 14, AimTicks = 27, FireTicks = 11, TwirlTicks = 34, DrawMax = 60;
		public const int Volleys = 2;
		public const float SpringBackRange = 17f * 16f, SpringBackX = 7.2f, SpringBackY = 7.6f, Recoil = 5.2f;

		// --- the burrow ---
		public const int DiveMin = 8, DiveMax = 40, SinkTicks = 9, UnderMin = 12, UnderMax = 46, RumbleTicks = 24, EruptMaxAir = 120, LandTicks = 10;
		public const float DiveHop = 6.2f, DiveGravity = 0.8f, UnderSpeed = 18f, EruptSpeed = 13.2f, EruptDrift = 3.4f;
		public const int Clods = 7, HalfLifeClods = 9, EruptHurtTicks = 12;

		// --- the snack ---
		public static readonly int[] TossLens = { 10, 9, 9 };
		public const int TossTick = 19, SnackMaxWait = 260, GulpTicks = 46, HealTick = 6, ShockTicks = 48, SnackCooldown = 22 * 60;
		public const float SnackResist = 0.5f, SnackHeal = 0.25f, SnackBelow = 0.8f;             // only once he has lost a fifth of his life

		// --- the court ---
		public const int CourtTicks = 52, CourtCallTick = 32, CourtRats = 2, CourtCooldown = 20 * 60;

		// --- the storm --- (the user's 0.65 s of channeling: 39 ticks)
		public const int StormCrouch = 10, StormRise = 26, ChannelTicks = 39, CastTicks = 9, StormBursts = 3, StormMaxFall = 150;
		public const float StormHeight = 13f * 16f, StormAside = 9f * 16f;

		// --- the wheel ---
		public static readonly int[] HeaveLens = { 11, 11, 12, 6, 14 };
		public const int HeaveTick = 34, WheelCooldown = 12 * 60;

		// --- half life, leaving ---
		public const float RallyAt = 0.5f;
		public const int RallyTicks = 116, SwearTicks = 54, WhistleTicks = 26, ChariotTick = 72, LeaveTicks = 34;
		public const int ChariotTiles = 46;

		// --- the intro ---
		public const int IntroRumble = 34, IntroLand = 12, IntroCrown = 34, IntroPreen = 26, IntroSwear = 44;
		public const float IntroHopSpeed = 11f;
		/// <summary>In the air: up at <see cref="IntroHopSpeed"/>, down again under <see cref="Gravity"/>.</summary>
		public const int IntroFlight = 51;
		public const int IntroLandTick = IntroRumble + IntroFlight, IntroCrownTick = IntroLandTick + IntroLand + 8, IntroPreenTick = IntroLandTick + IntroLand + IntroCrown,
			IntroSwearTick = IntroPreenTick + IntroPreen, IntroTicks = IntroSwearTick + IntroSwear;

		// --- the death ---
		public const float FlungX = 1.6f, FlungY = 8.8f, FlungGravity = 0.34f;
		public const int DeathFlight = 52, DeathDown = 58, DeathCarry = 46, DeathCrown = 48;
		public const int DeathDownTick = DeathFlight, DeathCarryTick = DeathDownTick + DeathDown, DeathGoneTick = DeathCarryTick + DeathCarry, DeathTicks = DeathGoneTick + DeathCrown;

		// synced (SendExtraAI)
		private byte lastAttack = 255;
		private bool rallied;                                  // his chariots have been called: once, whatever he heals
		private Vector2 landing;                               // the spot he comes up at, or hovers at
		private LaneVolley volley;
		private StormRing ring;
		private bool vaulting;                                 // this jump is the somersault
		private bool playerScaled;

		// server
		private int downtime = Downtime;
		private int stuck, hopCooldown, noTarget, courtCooldown = CourtCooldown / 2, snackCooldown, wheelCooldown;
		private bool vaultThisPass = true;
		private int snackState;                                // 0 in the air, 1 eaten, 2 lost

		// every side
		private float fell;                                    // the fall speed we gave him last tick: 0 or more and stopped = he stands
		private bool onGround;

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;

		private ref float Step => ref NPC.ai[2];
		private ref float SubTimer => ref NPC.ai[3];
		private Player TargetPlayer => CurrentTarget;

		// --- who he is, for the event ---

		private static Sighting<RatKing> sighting;

		/// <summary>The king, while he lives.</summary>
		public static bool TryGet(out RatKing king) => sighting.TryGet(out king);

		/// <summary>His death scene is playing: he counts as beaten, whatever the hour.</summary>
		public static bool Falling => TryGet(out RatKing king) && king.IsDying;

		public override void SetStaticDefaults() {
			CogpunkSets.Beast[Type] = true;
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<BubonicPlague>()] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Position = new Vector2(4f, 16f),
				PortraitPositionXOverride = 4f,
				PortraitPositionYOverride = 10f,
			});
			LoadVisuals();
		}

		public override void Unload() {
			UnloadVisuals();
			sighting.Forget();
		}

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<Bosses.BossBars.RatKingBossBar>();
			NPC.width = HitboxWidth;
			NPC.height = HitboxHeight;
			SetExpertStats(ExpertLife, ContactDamage, Defense);
			NPC.knockBackResist = 0f;
			NPC.HitSound = SoundID.NPCHit1 with { Pitch = 0.35f, PitchVariance = 0.15f };
			NPC.DeathSound = null;
			NPC.lavaImmune = true;
			NPC.noGravity = true;                                // his own (Fall): every side runs the same arcs
			NPC.boss = true;
			NPC.npcSlots = 10f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 12);
			NPC.SpawnWithHigherTime(30);
			if (!Main.dedServ) {
				Music = MusicID.Boss2;
			}
			SceneEffectPriority = SceneEffectPriority.BossMedium;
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
			NPC.dontTakeDamage = true;
			Player t = TargetPlayer;
			NPC.direction = NPC.spriteDirection = t != null && t.Center.X > NPC.Center.X ? 1 : -1;
			landing = NPC.Bottom;
			NPC.netUpdate = true;
		}

		// --- sync ---

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life);
			writer.Write(lastAttack);
			writer.Write((byte)((rallied ? 1 : 0) | (vaulting ? 2 : 0)));
			writer.WriteVector2(landing);
			volley.Write(writer);
			ring.Write(writer);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32(), life = reader.ReadInt32();
			lastAttack = reader.ReadByte();
			byte flags = reader.ReadByte();
			rallied = (flags & 1) != 0;
			vaulting = (flags & 2) != 0;
			Vector2 at = reader.ReadVector2();
			landing = MathSafety.IsFinite(at) ? at : NPC.Bottom;
			volley = LaneVolley.Read(reader);
			ring = StormRing.Read(reader);
			if (lifeMax > 0) {
				NPC.lifeMax = lifeMax;
				NPC.life = Math.Clamp(life, 0, lifeMax);      // he can heal: the server's number, not the strikes seen here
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

		/// <summary>The Shitgun, for certain (once a world, as every artifact). No bag and no summon: he comes once.</summary>
		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(new ArtifactDropRule(ModContent.ItemType<TheShitgun>(), 1));
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.GreaterHealingPotion;               // the mechanical bosses' tier
		}

		public override void OnKill() {
			RatFeverInvasion.KingSlain(NPC);
		}

		public override bool CheckActive() => false;                 // he leaves on his own (Phase.Leave)

		public override void BossHeadSlot(ref int index) {
			if (CurrentPhase == Phase.Dying && Timer >= DeathGoneTick || CurrentPhase == Phase.Leave && Timer > LeaveTicks / 2
				|| CurrentPhase == Phase.Intro && Timer < IntroRumble) {
				index = -1;
			}
		}

		// --- hits ---

		/// <summary>Under the ground: not to be seen, touched or hit.</summary>
		private bool Hidden => CurrentPhase == Phase.Intro ? Timer < IntroRumble : CurrentPhase == Phase.Burrow && (int)Step is 2 or 3;

		/// <summary>His mouth open under a slice of cheese: half of every hit is lost on him.</summary>
		public bool Snacking => CurrentPhase == Phase.Snack && (int)Step <= 1;

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return !Hidden && CurrentPhase is not (Phase.Intro or Phase.Rally or Phase.Leave or Phase.Dying);
		}

		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			if (Snacking) {
				modifiers.FinalDamage *= SnackResist;
			}
		}

		private bool Erupting => CurrentPhase == Phase.Burrow && (int)Step == 4 && SubTimer <= EruptHurtTicks;

		/// <summary>Coming up through the ground he hits harder than his touch.</summary>
		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier,
			ref Rectangle npcHitbox) {
			immunityCooldownSlot = ImmunityCooldownID.Bosses;
			if (Erupting) {
				damageMultiplier *= EruptDamage / (float)ContactDamage;
			}
			return false;
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (Erupting) {
				modifiers.Knockback *= 1.6f;
			}
		}

		/// <summary>His touch carries the plague, as every rat's does (0.69.0); his shots give it themselves.</summary>
		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			BubonicPlague.Infect(target);
		}

		/// <summary>Down through a platform after a target below him.</summary>
		public override bool? CanFallThroughPlatforms() {
			Player target = TargetPlayer;
			return CurrentPhase == Phase.Stalk && target != null && target.Top.Y > NPC.Bottom.Y + 24f;
		}

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (Main.dedServ || IsDying) {
				return;
			}
			for (int k = 0; k < 3; k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, Snacking ? DustID.GoldCoin : k == 2 ? DustID.Poisoned : DustID.Blood, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f) + new Vector2(hit.HitDirection, -1f);
					d.noGravity = Snacking;
				}
			}
		}

		/// <summary>Server or singleplayer: nothing of his hurts anybody through his death scene, and the rest of the horde runs. He is flung
		/// up and back from the side he was hit from.</summary>
		protected override void OnDeathStarted() {
			NPC.noTileCollide = false;
			if (Hidden || Collision.SolidCollision(NPC.position, NPC.width, NPC.height)) {
				NPC.Bottom = landing;
			}
			NPC.velocity = new Vector2(-NPC.direction * FlungX, -FlungY);
			fell = -FlungY;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.hostile && p.ModProjectile is IRatKingShot) {
					p.Kill();
				}
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.ModNPC is RatKingCheese cheese) {
					cheese.Vanish();
				}
			}
			RatFeverRat.ScatterAll();
			NPC.netUpdate = true;
		}

		bool IBossBarInfo.HideBossBar => CurrentPhase == Phase.Intro && Timer < IntroRumble;

		bool IBossBarInfo.TryGetBossBarShield(out float value, out float max) {
			value = max = 0f;
			return false;
		}

		protected override bool CanTarget(Player player) {
			return player != null && player.active && !player.dead
				&& Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange;
		}

		protected override bool PauseAutoTargeting => CurrentPhase is not Phase.Stalk;

		protected override void UpdateBoss() {
			sighting.Note(NPC);
			onGround = NPC.velocity.Y == 0f && fell >= 0f;
			NPC.spriteDirection = NPC.direction;
			NPC.dontTakeDamage = Main.dayTime || Hidden || CurrentPhase is Phase.Intro or Phase.Rally or Phase.Leave or Phase.Dying;
			if (IsAuthority && Main.dayTime && CurrentPhase is not (Phase.Leave or Phase.Dying) && (Hidden || onGround)) {
				if (Hidden) {
					Vanish();
					return;
				}
				StartPhase(Phase.Leave);
			}
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro();
					break;
				case Phase.Burrow:
					RunBurrow();
					break;
				case Phase.Gun:
					RunGun();
					break;
				case Phase.Snack:
					RunSnack();
					break;
				case Phase.Court:
					RunCourt();
					break;
				case Phase.Storm:
					RunStorm();
					break;
				case Phase.Wheel:
					RunWheel();
					break;
				case Phase.Rally:
					RunRally();
					break;
				case Phase.Leave:
					RunLeave();
					break;
				case Phase.Dying:
					RunDeath();
					UpdateDeath();
					break;
				default:
					RunStalk();
					break;
			}
			if (!Main.dedServ) {
				UpdateVisuals();
			}
		}
	}

	/// <summary>A shot of the <see cref="RatKing"/>'s: gone when he falls.</summary>
	public interface IRatKingShot
	{
	}
}
