using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Bosses.Bezorro.Items;
using Cogpunk.Content.Secrets;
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
using R = Cogpunk.Content.Bosses.Bezorro.BezorroRigData;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// Bezorro, the Fundamental Ruins' guardian (0.44.0, user, 2026-12-15: "add the boss of the fundamental ruins called "Bezorro"
	/// it should be a beetle knight/swordmaster (1.5x player size)"): a rhinoceros-beetle samurai in teal and violet plate, a
	/// katana at his hip, drawn from the user's own design (art/bosses/bezorro/make_bezorro_art.py). 34% smaller since 0.71.0, his body, blade,
	/// waves and shield with him (user: "bezorro needs to be smaller (at least 32% smaller) so the fight is more balanced for his fast moves"):
	/// a 32 x 76 body, 48 x 114 before. He wakes when someone touches
	/// the ruins' sealed Fundamental Stone (<see cref="BezorroSummon"/>), and his death breaks its shield for good (<see
	/// cref="FundamentalStones.GuardianDefeated"/>). The ruins open after all four mechanical bosses, and Plantera is his balance anchor (0.94.0; until then the first of them and
	/// Queen Slime).
	/// <para><b>Intro</b> (<see cref="Bezorro"/>.Cinematics): a rift tears open, a Naga Raider and a Naga Mage come through it at
	/// the intruder, and Bezorro cuts through both in one anime stroke; the world slows, he sheathes, and they fall apart.</para>
	/// <para><b>Fight</b> (<see cref="Bezorro"/>.Fight): <see cref="DowntimeTicks"/> of walking, or hovering on his hind wings
	/// when an attack left him in the air, dodging shots with short dashes and turning 1 in 5 of them back while idle; then one of:
	/// the parry, the Z blink, three dashes, the flurry, the shielded charge whose dash runs through every player, or the marked
	/// dashes (1.5 s of slow motion while he numbers four spots by the players, then four strokes through them), never the same
	/// one twice in a row. Every hit of his ignores <see cref="DefenseIgnored"/> of the player's defense.</para>
	/// <para>The arena is sealed while he lives (<see cref="BezorroArena"/>). The server decides everything; the state rides
	/// <c>ai[0..3]</c> and <see cref="SendExtraAI"/>.</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class Bezorro : BossNPC, IBossBarInfo
	{
		public enum Phase
		{
			Intro,
			Idle,
			Parry,
			Counter,
			ZCharge,
			ZCut,
			Dashes,
			Flurry,
			Shield,
			FinalDash,
			Stunned,
			Leave,
			Dying,
			Marking,                                                 // 0.46.0: appended, so the older phases keep their numbers
			MarkDash,
		}

		// --- Expert numbers (D3 rule 0): anchor Plantera (decompiled 1.4.4 NPC 262: 30000 life, in Expert 42000; 100 by touch, 140 once she is angry), +10% life (the boss rule's low end: his parries,
		// reflections, dodges and shield already stretch the fight), and 5% more of life and of every hit since 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%").
		// 0.94.0 (user: "make so the ruins now only open after all 4 mech bosses are defeated. buff the enemies of the area ... to match the progression level"): until then Queen Slime (28800 life, 120 by
		// touch) was his anchor: 33285 life, 26 defense, and every hit a sixth weaker, as hers is than Plantera's ---
		// 0.102.0 (user, 2026-12-31: "increase health and damage for all bosses after horacio by 5%"): once more 5% (48510; 122, 172, 116, 184, 184, 282 and the mark's 196 before)
		public const int ExpertLife = 50936;
		public const int Defense = 30;
		public const float LifePerExtraPlayer = 0.35f;
		public const int ContactDamage = 128;
		public const int DashDamage = 181;
		public const int SlashDamage = 122;
		public const int CounterDamage = 194;
		public const int ZDamage = 194;
		public const int FinalDamage = 296;

		// --- size: 1.5 times a player's 20 x 42 ---
		public const int HitboxWidth = R.BodyWidth, HitboxHeight = R.BodyHeight;

		// --- pacing ---
		public const int DowntimeTicks = 90;                       // "1.5 seconds of downtime beetween attacks"
		public const float FightRange = 140f * 16f;

		// --- moving ---
		public const float WalkSpeed = 2.4f, WalkAccel = 0.14f;
		public const float KeepDistance = 9f * 16f, TooClose = 5f * 16f;
		public const float HoverSpeed = 4.6f, HoverAccel = 0.09f;
		public const float TakeoffRise = 7f * 16f;                // the target this far above: he flies
		public const float TakeoffSpeed = 6.5f;

		// --- dodging (downtime: winged flying dashes) ---
		public const int DodgeLookAhead = 22;
		public const float DodgeRadius = 40f;                      // 54 until he was made smaller (0.71.0)
		public const float DodgeSpeed = 10f;
		public const int DodgeTicks = 14, DodgeCooldown = 50;
		public const float DodgeHop = 5.6f;

		// --- reflecting (downtime) ---
		public const float ReflectChance = 0.2f;                    // "20% chance to reflect a projectyle"
		public const float ReflectKeep = 0.7f;                      // "at 70% the original speed and damage"
		public const float ReflectedTaken = 0.5f;                   // "he takes 50% less damage from the reflected projectile"

		// --- 1: the parry ---
		public const int ParryRaise = 10, ParryWindow = 60, ParryLower = 14;    // "a parry instance for 1 second"
		public const int ParryGrace = 10;                           // the server takes a hit this late (latency)
		public const int CounterWindup = 10, CounterRecover = 24;
		public const int CounterSlowTicks = 32;
		public const float CounterSlashSpeed = 13f;

		// --- 2: the Z blink ---
		public const int ZChargeTicks = 36;                         // "charge for 0.6 seconds marking a "z" shaped path"
		public const int ZHoldTicks = 26, ZSheatheTicks = 16, ZCutTicks = 8;
		public const float ZHalfWidth = 18f;                       // 26 until 0.71.0
		public const float ZWidthMin = 14f * 16f, ZWidthMax = 30f * 16f, ZHeightMin = 8f * 16f, ZHeightMax = 18f * 16f;

		// --- 3: three dashes ---
		public const int Dashes = 3;
		public const int DashFirstWindup = 26, DashWindup = 18, DashTicks = 14, DashRecover = 12;
		public const float DashSpeed = 17f;
		/// <summary>A stroke this much sideways (of 1) goes on along the floor it comes down on.</summary>
		public const float DashSlide = 0.3f;

		// --- 4: the flurry ---
		public const int FlurryDraw = 12, FlurryShots = 9, FlurryEvery = 20, FlurryWindup = 8, FlurryEnd = 20;  // "3 seconds (9 projectyles total)"
		public const float FlurrySlashSpeed = 10.5f;

		// --- 6: the shielded charge ---
		public const int ShieldDraw = 12, ShieldChargeTicks = 240;   // "concentrates/charge an attack for 4 seconds"
		public const float ShieldFraction = 0.10f;                   // "the shield should have 10% of his max life as health"
		public const int PathTelegraph = 24, FinalDashTicks = 8, FinalHold = 30, FinalSheathe = 16;
		public const int StunTicks = 120;                            // "gets stuned for 2 seconds"
		public const int MaxPathPoints = 10;
		public const float PathOvershoot = 6f * 16f;

		// --- 7: the marked dashes (0.46.0, user, 2026-12-16: "it trigers a 1.5 second slow mo while he sequencialy marks 4 places
		// next to players in numbered sequence (it shows the numbers) then the slow motion ends and he quickly sequentialy dash
		// slashes (0.3 seconds between dashes) to the marked points one after the other in straight lines dealing high damage to
		// every player on the path") ---
		public const int Marks = 4;
		public const int MarkSlowTicks = 90;                         // "a 1.5 second slow mo" (he keeps full speed in it: he slowed it)
		public const int MarkFirst = 12, MarkEvery = 18;             // the marks at 12, 30, 48 and 66: all four shown 24 ticks before it ends
		public const float MarkNearMin = 5f * 16f, MarkNearMax = 7f * 16f;     // "next to players": this far from the player's spot
		public const int MarkCandidates = 12;                        // spots tried round the player for each mark (PlaceMark)
		public const float MarkSpacing = 6f * 16f;                   // a mark this far from the others is spread enough (the numbers never overlap)
		public const float MarkMinStroke = 3f * 16f;                 // no shorter stroke
		public const int MarkDashWindup = 8;                         // the world back to speed: the first stroke
		public const int MarkDashEvery = 18;                         // "0.3 seconds between dashes"
		public const int MarkDashTicks = 5, MarkCutLinger = 4;       // a stroke crosses its line in 5 ticks; its cut lasts 4 more
		public const int MarkHold = 24, MarkSheathe = 16;
		public const int MarkDamage = 206;                           // "high damage"; 168 until 0.94.0
		public const float MarkZoneHalfX = 70f * 16f, MarkZoneHalfY = 45f * 16f;

		// --- every hit (0.46.0, user, 2026-12-16: "bezorro should ignore 50% of player defense in every attack") ---
		public const float DefenseIgnored = 0.5f;

		// --- the intro, leaving and the death ---
		public const int IntroRiftOpen = 30, IntroNaga1 = 40, IntroNaga2 = 62, IntroGleam = 112, IntroSlash = 124;
		public const int IntroKill = 172, IntroSheathe = 172, IntroClick = 186, IntroRiftClose = 186, IntroTitle = 194, IntroTicks = 250;
		public const int IntroSlowTicks = 46;
		public const int LeaveTicks = 70;
		public const int DeathTicks = 228, HelmetFade = 8;               // his end's frames and their ticks: Bezorro.Frames.cs

		// synced state (SendExtraAI)
		private bool flying;
		private byte lastAttack = 255;
		private byte attacksSinceShield;
		private Vector2 riftPos;
		private readonly Vector2[] path = new Vector2[MaxPathPoints];
		private int pathCount;
		private int shieldLife, shieldMax;
		private int dodgeTicks;
		private Vector2 dodgeVelocity;
		private Vector2 dashDir = -Vector2.UnitX;
		private byte counterTarget = 255;
		private bool playerScaled;
		private bool hidden = true;                                  // the intro, before his cut

		// server only
		private readonly int[] heralds = { -1, -1 };                 // the intro's Nagas
		private int dodgeCooldown;

		private Phase CurrentPhase => (Phase)State;
		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;

		/// <summary>A counter for multi-step attacks (the dash, the flurry's shot), synced.</summary>
		private ref float Step => ref NPC.ai[2];

		private Player TargetPlayer => CurrentTarget;

		public bool InIntro => CurrentPhase == Phase.Intro;
		public bool IsHidden => hidden;

		public override void SetStaticDefaults() {
			CogpunkSets.Insect[Type] = true;
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.56f,
				PortraitScale = 0.72f,
				Position = new Vector2(0f, 10f),
				PortraitPositionYOverride = 22f,
			});
			LoadVisuals();
		}

		public override void Unload() {
			UnloadVisuals();
		}

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<BossBars.BezorroBossBar>();          // 0.47.0: Cogpunk's boss bar in its colours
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
			NPC.npcSlots = 12f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 15);
			NPC.SpawnWithHigherTime(30);
			if (!Main.dedServ) {
				Music = FundamentalRuinsBiome.OBezorroMusicSlot;      // the user's "o_bezorro" track, made for him (0.6.3)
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
				int players = Math.Max(1, NPC.GetActivePlayerCount());
				NPC.lifeMax = (int)Math.Round(NPC.lifeMax * PlayerFactor(players));
				NPC.life = NPC.lifeMax;
				playerScaled = true;
			}
			riftPos = NPC.Bottom;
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
			writer.Write(flying);
			writer.Write(hidden);
			writer.Write(lastAttack);
			writer.Write(attacksSinceShield);
			writer.WriteVector2(riftPos);
			writer.Write((byte)pathCount);
			for (int k = 0; k < pathCount; k++) {
				writer.WriteVector2(path[k]);
			}
			writer.Write(shieldLife);
			writer.Write(shieldMax);
			writer.Write((byte)Math.Clamp(dodgeTicks, 0, 255));
			writer.WriteVector2(dodgeVelocity);
			writer.WriteVector2(dashDir);
			writer.Write(counterTarget);
			WriteDrift(writer);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			flying = reader.ReadBoolean();
			hidden = reader.ReadBoolean();
			lastAttack = reader.ReadByte();
			attacksSinceShield = reader.ReadByte();
			riftPos = Finite(reader.ReadVector2(), NPC.Bottom);
			int count = reader.ReadByte();
			pathCount = 0;
			for (int k = 0; k < count; k++) {
				Vector2 p = reader.ReadVector2();
				if (k < MaxPathPoints && MathSafety.IsFinite(p)) {
					path[pathCount++] = p;
				}
			}
			shieldLife = Math.Max(0, reader.ReadInt32());
			shieldMax = Math.Max(0, reader.ReadInt32());
			dodgeTicks = reader.ReadByte();
			dodgeVelocity = Finite(reader.ReadVector2(), Vector2.Zero);
			dashDir = Finite(reader.ReadVector2(), -Vector2.UnitX);
			counterTarget = reader.ReadByte();
			ReadDrift(reader);
			if (lifeMax > 0 && lifeMax != NPC.lifeMax) {
				NPC.lifeMax = lifeMax;
				if (full) {
					NPC.life = lifeMax;
				}
			}
		}

		private static Vector2 Finite(Vector2 v, Vector2 fallback) => MathSafety.IsFinite(v) ? v : fallback;

		// --- the bestiary and the loot ---

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				ModContent.GetInstance<FundamentalRuinsBiome>().ModBiomeBestiaryInfoElement,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(new ArtifactDropRule(ModContent.ItemType<RhinoHelmet>(), 1));       // 0.70.0: his own helmet, once a world
			npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<BezorroBag>()));
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			BezorroBag.AddContents(classic);
			npcLoot.Add(classic);
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.GreaterHealingPotion;
		}

		public override void OnKill() {
			NPC.SetEventFlagCleared(ref BezorroSystem.DownedFlag, -1);   // the ruins' stone opens for good (FundamentalStones)
		}

		public override bool CheckActive() => false;                       // he leaves on his own (Phase.Leave)

		public override void BossHeadSlot(ref int index) {
			if (hidden || CurrentPhase == Phase.Dying && Timer >= DeathPartTick + 30) {
				index = -1;
			}
		}

		// --- hits ---

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			if (hidden) {
				return false;
			}
			return CurrentPhase switch {
				Phase.Intro or Phase.Stunned or Phase.Leave or Phase.Dying => false,
				_ => true,
			};
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			Pierce(ref modifiers);
			if (Dashing) {
				modifiers.SourceDamage *= DashDamage / (float)ContactDamage;
				modifiers.Knockback *= 1.6f;
			}
		}

		/// <summary>Every hit of his (his body, his slash waves, his cuts, the shots he turns back) ignores <see
		/// cref="DefenseIgnored"/> of the player's defense: vanilla's own field, taken off the defense before the mode's defense
		/// effectiveness counts it (decompiled <c>Player.HurtModifiers.GetDamage</c>). Runs where vanilla works the hit out, the
		/// hit player's own client, so it needs no sync.</summary>
		public static void Pierce(ref Player.HurtModifiers modifiers) {
			modifiers.ScalingArmorPenetration += DefenseIgnored;
		}

		/// <summary>The hit's own client (where vanilla works it out): a hit in the parry's window deals nothing (1, unshown); the
		/// server sees it land and counters (<see cref="BossHitEffect"/>).</summary>
		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			if (InParryWindow(0)) {
				modifiers.SetMaxDamage(1);
				modifiers.HideCombatText();
				modifiers.DisableCrit();
				modifiers.Knockback *= 0f;
			}
		}

		/// <summary>The parry's window (<paramref name="grace"/> ticks longer on the server for a hit sent late).</summary>
		private bool InParryWindow(int grace) => CurrentPhase == Phase.Parry && Timer >= ParryRaise && Timer < ParryRaise + ParryWindow + grace;

		/// <summary>Every side, after the hit took its life: a shield in front takes it instead (the life goes back, on every side
		/// alike: vanilla runs this hook before the death check, decompiled <c>NPC.StrikeNPC</c>); a hit in the parry's window
		/// turns into his counter (the server).</summary>
		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (IsDying) {
				return;
			}
			if (ShieldUp && hit.Damage > 0 && !hit.InstantKill) {
				int absorbed = Math.Min(hit.Damage, shieldLife);
				shieldLife -= absorbed;
				NPC.life = Math.Min(NPC.lifeMax, NPC.life + absorbed);
				if (!Main.dedServ) {
					ShieldStruck(shieldLife <= 0);
				}
				if (IsAuthority && shieldLife <= 0) {
					BreakShield();
				}
				else if (IsAuthority) {
					NPC.netUpdate = true;
				}
				return;
			}
			if (IsAuthority && InParryWindow(ParryGrace)) {
				int who = NPC.lastInteraction;
				counterTarget = (byte)(who >= 0 && who < Main.maxPlayers ? who : 255);
				ChangeState((int)Phase.Counter);
				return;
			}
			if (!Main.dedServ) {
				HitSparks(hit);
			}
		}

		public bool ShieldUp => shieldLife > 0 && CurrentPhase == Phase.Shield;

		// --- his boss bar (0.47.0): hidden until he shows himself in the intro; his shield shown over his life while it is up ---

		bool IBossBarInfo.HideBossBar => hidden;

		bool IBossBarInfo.TryGetBossBarShield(out float shield, out float max) {
			shield = shieldLife;
			max = shieldMax;
			return ShieldUp && shieldMax > 0;
		}

		// --- the idle reflection (the shooter's client, as the Armored Beetle's) ---

		private int reflecting = -1;

		/// <summary>A shot he can turn: a player's own (not a minion's or a sentry's) of a kind vanilla's reflection turns.</summary>
		public static bool CanReflect(Projectile p) {
			return p.active && p.friendly && !p.hostile && p.damage > 0 && !p.npcProj && !p.trap && !p.minion && !p.sentry
				&& !ProjectileID.Sets.MinionShot[p.type] && !ProjectileID.Sets.SentryShot[p.type]
				&& p.owner >= 0 && p.owner < Main.maxPlayers && p.CanBeReflected();
		}

		public override void ModifyHitByProjectile(Projectile projectile, ref NPC.HitModifiers modifiers) {
			reflecting = -1;
			if (CurrentPhase != Phase.Idle || hidden || dodgeTicks > 0 || !CanReflect(projectile) || Main.rand.NextFloat() >= ReflectChance) {
				return;
			}
			modifiers.FinalDamage *= ReflectedTaken;
			reflecting = projectile.whoAmI;
		}

		/// <summary>The shooter's client: the shot flies back at the shooter at <see cref="ReflectKeep"/> of its speed and damage
		/// (half the damage field again: vanilla doubles a hostile hit on a player, decompiled <c>Projectile.Damage</c>), its
		/// pierce given back (vanilla takes one off right after this hook).</summary>
		public override void OnHitByProjectile(Projectile projectile, NPC.HitInfo hit, int damageDone) {
			if (reflecting != projectile.whoAmI) {
				return;
			}
			reflecting = -1;
			if (!projectile.active || projectile.owner < 0 || projectile.owner >= Main.maxPlayers) {
				return;
			}
			Player shooter = Main.player[projectile.owner];
			if (projectile.penetrate > 0) {
				projectile.penetrate++;
			}
			float speed = projectile.oldVelocity.Length();
			if (!float.IsFinite(speed) || speed < 2f) {
				speed = 8f;
			}
			Vector2 back = (shooter.Center - projectile.Center).SafeNormalize(-projectile.oldVelocity.SafeNormalize(Vector2.UnitX));
			projectile.reflected = true;
			projectile.hostile = true;
			projectile.friendly = false;
			projectile.velocity = back * speed * ReflectKeep;
			projectile.damage = Math.Max(1, (int)Math.Round(projectile.damage * ReflectKeep * 0.5f));
			projectile.netUpdate = true;
			BezorroTurnedShots.Mark(projectile);                       // his attack now: it ignores half the defense too
			if (!Main.dedServ) {
				Flicked(projectile.Center, back);
			}
		}

		protected override void OnDeathStarted() {
			NPC.velocity = Vector2.Zero;
			shieldLife = 0;
			pathCount = 0;
			dodgeTicks = 0;
			NPC.noGravity = false;
			NPC.netUpdate = true;
		}

		// --- targets ---

		/// <summary>The players in the fight: alive and in the arena (or near him, without ruins).</summary>
		protected override bool CanTarget(Player player) {
			if (player == null || !player.active || player.dead) {
				return false;
			}
			if (BezorroArena.TryGetArena(out Rectangle arena)) {
				return BezorroArena.InArena(player, arena, 4);
			}
			return Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange;
		}

		protected override bool PauseAutoTargeting => CurrentPhase is Phase.Intro or Phase.Counter or Phase.ZCharge or Phase.ZCut
			or Phase.Dashes or Phase.FinalDash or Phase.Leave or Phase.Marking or Phase.MarkDash;

		protected override void UpdateBoss() {
			BezorroSystem.Track(NPC.whoAmI, CurrentPhase == Phase.Intro, IsDying);
			NPC.dontTakeDamage = hidden || CurrentPhase is Phase.Intro or Phase.Leave or Phase.Dying;
			TickDrift();
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro();
					break;
				case Phase.Idle:
					RunIdle();
					break;
				case Phase.Parry:
					RunParry();
					break;
				case Phase.Counter:
					RunCounter();
					break;
				case Phase.ZCharge:
					RunZCharge();
					break;
				case Phase.ZCut:
					RunZCut();
					break;
				case Phase.Dashes:
					RunDashes();
					break;
				case Phase.Flurry:
					RunFlurry();
					break;
				case Phase.Shield:
					RunShield();
					break;
				case Phase.FinalDash:
					RunFinalDash();
					break;
				case Phase.Stunned:
					RunStunned();
					break;
				case Phase.Leave:
					RunLeave();
					break;
				case Phase.Dying:
					RunDying();
					break;
				case Phase.Marking:
					RunMarking();
					break;
				case Phase.MarkDash:
					RunMarkDash();
					break;
			}
			if (!Main.dedServ) {
				UpdateVisuals();
			}
		}
	}
}
