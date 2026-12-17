using System;
using System.IO;
using Cogpunk.Content.Bosses.Horacio.Items;
using Cogpunk.Core.Safety;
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
	/// <para><b>Intro</b>: the armour kneels dark, the soul catches in the hood and the breastplate, it rises and roars.</para>
	/// <para><b>Fight</b> (<see cref="Horacio"/>.Fight): a heavy walk at his target between attacks, then one of (never the same twice
	/// in a row): the combo (two jabs and the spiked haymaker), the overhead slam (shockwaves along the ground both ways), the
	/// leaping slam (a crouch with its landing marked, then the same slam where he lands), the shoulder charge, and the soul breath
	/// (a fan of soul fire from the grille in his belly). Below half his life he roars (the rage) and fights harder: a second
	/// haymaker, soul fire erupting along the ground after his slams, a wider breath, shorter pauses.</para>
	/// <para><b>Death</b>: he staggers, falls to a knee, his flame gutters out, the empty armour falls apart and the soul leaves it.</para>
	/// <para>The server decides the fight state, which syncs through <c>ai[0..3]</c> and <see cref="SendExtraAI"/>.
	/// Queen Slime is the early-Hardmode balance anchor.</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class Horacio : BossNPC, IBossBarInfo
	{
		public enum Phase
		{
			Intro,
			Idle,
			Combo,
			Slam,
			Leap,
			Charge,
			Breath,
			Rage,
			Leave,
			Dying,
		}

		// Queen Slime has 28,800 Expert life, 26 defense, 120 contact damage and a 160-damage slam.
		// Horacio has more life and lighter hits because his slams and breath can hit in quick succession.
		public const int ExpertLife = 32000;
		public const int Defense = 24;
		public const float LifePerExtraPlayer = 0.35f;
		public const int ContactDamage = 104;
		public const int JabDamage = 90;
		public const int HookDamage = 126;
		public const int SlamDamage = 120;
		public const int ChargeDamage = 136;
		public const int ShockwaveDamage = 88;
		public const int SoulFireDamage = 78;
		public const int EruptionDamage = 100;

		// --- size (the rig's standing frames: torso, hood and legs) ---
		public const int HitboxWidth = R.BodyWidth, HitboxHeight = R.BodyHeight;

		// --- pacing ---
		public const int DowntimeTicks = 70, RageDowntimeTicks = 45;
		public const float RageLifeFraction = 0.5f;
		public const float FightRange = 160f * 16f;
		public const int NoTargetTicks = 180;

		// --- walking ---
		public const float WalkSpeed = 1.7f, RageWalkSpeed = 2.1f, WalkAccel = 0.12f;
		public const float KeepClose = 3.5f * 16f;
		public const float HopSpeed = 7.5f;
		public const int HopCooldown = 30, StuckTicks = 90;

		// --- 1: the combo (two jabs, then the haymaker; a second haymaker in the rage) ---
		public const int ComboGuard = 30;                      // the raised guard telegraphs the combo
		public const int JabWind = 8, JabStrike = 5, JabHold = 6, JabRecoil = 6, JabSettle = 5;
		public const int JabTicks = JabWind + JabStrike + JabHold + JabRecoil + JabSettle;
		public const int HookCock = 12, HookDeep = 18, HookSwing = 4, HookStrike = 6, HookFollow = 8, HookBack = 10, HookBack2 = 10;
		public const int HookTicks = HookCock + HookDeep + HookSwing + HookStrike + HookFollow + HookBack + HookBack2;
		public const float JabLunge = 3.2f, HookLunge = 4.2f;
		public const int JabFistW = 38, JabFistH = 32, HookFistW = 46, HookFistH = 40;

		// --- 2: the slam ---
		public const int SlamCrouch = 10, SlamRaise = 10, SlamApex = 30, SlamSwing = 4, SlamImpact = 6, SlamHold = 22, SlamRise = 12,
			SlamRecover = 12;
		public const float ShockwaveSpeed = 7f;
		public const int ImpactW = 72, ImpactH = 44;

		// --- 3: the leaping slam ---
		public const int LeapCrouch = 34, LeapLaunch = 8, LeapMaxAir = 110;
		public const float LeapGravity = 0.45f, LeapMaxFall = 16f, LeapMaxSpeedX = 11f;
		public const int LeapMinFlight = 36, LeapMaxFlight = 60;

		// --- 4: the shoulder charge ---
		public const int ChargePaw = 20, ChargeLow = 22, ChargeRunMax = 75, ChargeBrake = 20, ChargeStagger = 36;
		public const float ChargeSpeed = 10.5f, ChargeAccel = 0.9f, ChargeOvershoot = 12f * 16f;

		// --- 5: the soul breath ---
		public const int BreathRear = 12, BreathDeep = 26, BreathThrust = 6, BreathHold = 24, BreathBack = 12, BreathBack2 = 12;
		public const int BreathShots = 5, RageBreathShots = 7;
		public const float BreathSpread = 0.44f, SoulFireSpeed = 5f;

		// --- the rage (phase 2, at half life): a roar, untouchable ---
		public const int RageGather = 30, RageRoar = 60, RageSettle = 20;
		public const int Eruptions = 3, EruptionSpacing = 7, EruptionEvery = 12;

		// --- the intro, leaving and the death ---
		public const int IntroDark = 60, IntroSpark = 30, IntroLift = 30, IntroRising = 20, IntroUp = 20, IntroGather = 25, IntroRoar = 60,
			IntroSettle = 15;
		public const int LeaveTicks = 80;
		public const int DeathStagger = 20, DeathReel = 20, DeathKnee = 24, DeathSlump = 30, DeathOut = 30, DeathFall1 = 12, DeathFall2 = 12;
		public const int DeathHeap = 92;

		public static int IntroTicks => IntroDark + IntroSpark + IntroLift + IntroRising + IntroUp + IntroGather + IntroRoar + IntroSettle;
		public static int IntroRoarTick => IntroDark + IntroSpark + IntroLift + IntroRising + IntroUp + IntroGather;
		public static int DeathTicks => DeathStagger + DeathReel + DeathKnee + DeathSlump + DeathOut + DeathFall1 + DeathFall2 + DeathHeap;
		public static int DeathHeapTick => DeathTicks - DeathHeap;

		// synced state (SendExtraAI)
		private bool rage;
		private byte lastAttack = 255;
		private Vector2 leapLanding;
		private sbyte chargeDir = -1;
		private bool playerScaled;

		// server only
		private int downtime;
		private int stuck;
		private int hopCooldown;
		private int noTarget;
		private bool forceLeap;

		// every side: the leap's vertical speed last tick (its landing is a fall the tiles stopped)
		private float leapFall;

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;

		/// <summary>A sub-step of the current attack (the leap's flight, the charge's run), synced.</summary>
		private ref float Step => ref NPC.ai[2];

		/// <summary>Ticks into the sub-step (synced).</summary>
		private ref float SubTimer => ref NPC.ai[3];

		private Player TargetPlayer => CurrentTarget;

		public bool InRage => rage;

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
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
			NPC.netUpdate = true;
		}

		// --- sync ---

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life >= NPC.lifeMax);
			writer.Write(rage);
			writer.Write(roared);
			writer.Write(lastAttack);
			writer.WriteVector2(leapLanding);
			writer.Write(chargeDir);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			rage = reader.ReadBoolean();
			roared = reader.ReadBoolean();
			lastAttack = reader.ReadByte();
			Vector2 landing = reader.ReadVector2();
			leapLanding = MathSafety.IsFinite(landing) ? landing : NPC.Bottom;
			chargeDir = reader.ReadSByte();
			if (chargeDir != 1) {
				chargeDir = -1;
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

		/// <summary>No touch while he kneels, roars, leaves or dies (D3: no contact damage in intros and phase changes).</summary>
		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return CurrentPhase switch {
				Phase.Intro or Phase.Rage or Phase.Leave or Phase.Dying => false,
				_ => true,
			};
		}

		/// <summary>The hit player's own client (vanilla judges contact there, from the synced state): a fist in its strike window
		/// hits with its own box and damage; otherwise his body's box, the charge's run hitting harder.</summary>
		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier,
			ref Rectangle npcHitbox) {
			immunityCooldownSlot = ImmunityCooldownID.Bosses;
			if (TryStrikeBox(out Rectangle fist, out int damage) && fist.Intersects(victimHitbox)) {
				npcHitbox = fist;
				damageMultiplier *= damage / (float)ContactDamage;
				return false;
			}
			npcHitbox = NPC.Hitbox;
			if (Charging) {
				damageMultiplier *= ChargeDamage / (float)ContactDamage;
			}
			return false;
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (HookActive || Charging) {
				modifiers.Knockback *= 1.8f;
			}
		}

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (!Main.dedServ && !IsDying) {
				HitSparks();
			}
			if (IsAuthority && !rage && !IsDying && NPC.life < NPC.lifeMax * RageLifeFraction && CurrentPhase is not (Phase.Intro or Phase.Leave)) {
				rage = true;                                         // the next pick is the roar (RunIdle)
				NPC.netUpdate = true;
			}
		}

		protected override void OnDeathStarted() {
			NPC.velocity.X = 0f;
			NPC.noGravity = false;
			NPC.netUpdate = true;
		}

		// --- his boss bar: hidden while he kneels dark in the intro ---

		bool IBossBarInfo.HideBossBar => CurrentPhase == Phase.Intro && Timer < IntroDark + IntroSpark;

		// --- targets ---

		protected override bool CanTarget(Player player) {
			return player != null && player.active && !player.dead
				&& Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange;
		}

		protected override bool PauseAutoTargeting => CurrentPhase is Phase.Intro or Phase.Charge or Phase.Leap or Phase.Leave;

		protected override void UpdateBoss() {
			HoracioSystem.Track(NPC.whoAmI);
			NPC.spriteDirection = NPC.direction;                       // every side draws the synced facing
			NPC.dontTakeDamage = CurrentPhase is Phase.Intro or Phase.Rage or Phase.Leave or Phase.Dying;
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro();
					break;
				case Phase.Idle:
					RunIdle();
					break;
				case Phase.Combo:
					RunCombo();
					break;
				case Phase.Slam:
					RunSlam();
					break;
				case Phase.Leap:
					RunLeap();
					break;
				case Phase.Charge:
					RunCharge();
					break;
				case Phase.Breath:
					RunBreath();
					break;
				case Phase.Rage:
					RunRage();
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
