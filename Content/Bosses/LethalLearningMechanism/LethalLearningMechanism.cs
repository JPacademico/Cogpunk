using System;
using System.IO;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Items;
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
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism, the fourth mechanical boss (0.87.0, user: "it is suposed to be the missing mechanical brain boss", "the hardest mechanical boss", "a mechanical AI
	/// brain mastermind with wire tentacles and a very expressive eye that also changes color"). Vanilla made a machine of every evil boss but the Brain of Cthulhu; this is it. Called with
	/// a <see cref="MechanicalBrain"/> at night, or it comes by itself as the others do (<see cref="MindSystem"/>); gone at dawn. Its fall is worth as much as theirs: Souls of Insight,
	/// and Plantera waits for all four (<see cref="MechProgression"/>).
	/// <para><b>The fight</b> (rebuilt in 0.88.0 from the user's playtest): he floats by his target (<see cref="Floaty"/>: no harm in touching him, close to somebody who fights hand to hand) and picks
	/// one attack after another, never by a list (.Choices.cs). The colour of his eye says which.</para>
	/// <list type="bullet">
	/// <item><b>Sentence</b> (amber): he types lines as wide as a screen; the letters fall, or rise at who flies, the spaces between the words are the way through (<see cref="Projectiles.TypedSentence"/>).</item>
	/// <item><b>Grab</b> (orange): his tentacles strike at up to four who are near; whoever they catch is drawn in, and the current runs through the tentacle into them (<see cref="Projectiles.WireGrab"/>,
	/// <see cref="MindVictim"/>).</item>
	/// <item><b>Net</b> (cyan): neurons all over the screen; signals run through them, a few lines at a time (<see cref="Projectiles.SynapseNet"/>).</item>
	/// <item><b>Beam</b> (white): his whole attention, in any direction: after somebody, round himself, or in short shots from wherever he turns up (<see cref="Projectiles.AttentionBeam"/>).</item>
	/// <item><b>Invert</b> (blue; a trick attack: rarer): everybody in one place, their screens upside down (<see cref="MindScreen"/>), and five gates of live wire to get through (<see
	/// cref="Projectiles.WireGate"/>).</item>
	/// <item><b>Blackout</b> (a trick attack): nothing to be seen but his eye and the players' own. He comes at them five times, at somebody else each time: the only time his body hurts.</item>
	/// </list>
	/// <para><b>His idle tricks</b> have a clock of their own and come whenever they like, also in the middle of an attack (.Tricks.cs): he blinks to another place; two players change places (violet);
	/// what everybody holds changes places with something else they carry (green); and once he has a duplicate, he and it change places.</para>
	/// <para><b>His probes</b> (0.89.0, .Probes.cs): two with him from the start, two more for every tenth of his life.</para>
	/// <para><b>At half his life</b> his skin tears off, as the Twins', the machine under it opens, and there are two of him (<see cref="LethalLearningMechanismCopy"/>); in the last quarter he is in a hurry.</para>
	/// <para><b>Sides</b>: the server picks attacks, tricks, places, pairs and shots; each side works everything else out from the synced state. <c>ai[0]</c>/<c>ai[1]</c> state and timer,
	/// <c>ai[2]</c> the round of an attack, <c>ai[3]</c> flags; the rest in <see cref="SendExtraAI"/>. What a player's own client does to their own player (the hand, the screen, the grace after a
	/// swap, being caught) it does as its copy of him gets there.</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class LethalLearningMechanism : BossNPC, IBossBarInfo
	{
		public enum Phase { Intro, Hover, Sentence, Grab, Net, Beam, Invert, Blackout, Tear, Split, Dying, Leaving }

		// --- numbers (docs/balance/bosses.csv): Expert values ---
		// The Twins: 64,500 Expert life together (78,000 with Cogpunk's boost), lasers 76-92, 10 defense; Skeletron Prime: 42,000, 24 defense, 80 contact, 160 spinning.
		// 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%"): life and every hit (84,000; 180, 58, 66, 88 and 90 before).
		// 0.102.0 (user, 2026-12-31: "increase health and damage for all bosses after horacio by 5%"): the same once more (88,200; 189, 60, 70, 92 and 94 before).
		public const int ExpertLife = 92610;
		public const int Defense = 22;
		public const float LifePerExtraPlayer = 0.35f;
		// His body lands as written; a shot lands at twice its number in Expert (ExpertStats: the game counts the mode once more), so before armor: a letter 128, a signal of the net 148, the beam 192, and
		// the two "high damage" ones, a gate 196 and his body 198.
		public const int RushDamage = 198;                             // his body, only while he comes out of the dark
		public const int LetterDamage = 64, SynapseDamage = 74, BeamDamage = 96, GateDamage = 98;
		/// <summary>The current through his tentacles: a grab attack's hit (D3 rule 14), from the hardest of all his blows, in <see cref="Jolts"/> parts.</summary>
		public static readonly int CurrentDamage = GrabAttack.Damage(RushDamage);
		public const float SecondAt = 0.50f, LastAt = 0.25f;
		/// <summary>"the boss should still be able to take damage during blackout (reduced by 50%)".</summary>
		public const float BlackoutTaken = 0.5f;

		public const int HitboxWidth = 200, HitboxHeight = 190;

		// --- the float (every floaty boss's rule) ---
		public const float HoverX = 17f * 16f, HoverY = 11f * 16f, SwayX = 4f * 16f, BobY = 24f;
		public const float HoverSpeed = 8.5f, HoverApproach = 0.055f, HoverAccel = 0.075f;
		public const float MeleeGap = 16f, MeleeLift = 4f, MeleeSwayX = 12f, MeleeBobY = 8f;
		public const float FightRange = 150f * 16f;
		public const int NoTargetTicks = 180;

		public const byte Nobody = 255, Himself = 254;
		private const int FlagSecond = 1, FlagLast = 2;

		// synced (SendExtraAI)
		internal Vector2 spot, dash;                          // a place and a way an attack keeps to
		internal int seed;
		internal byte cast, kind;                             // counts his attacks; which way of doing one it is
		internal short wait;                                  // ticks he has held this one back (MindFair)
		internal byte ease;                                   // 1: there were two of him at work when he began it: more warning, less of it (MindFair)
		internal sbyte side = 1;                              // where he floats: -1 left of his target, 1 right
		private readonly byte[] pair = { Nobody, Nobody, Nobody, Nobody };
		private bool playerScaled;

		// the server's own
		private int noTarget;
		internal static readonly byte[] fighters = new byte[Main.maxPlayers];
		internal static int fighterCount;

		public Phase CurrentPhase => (Phase)State;
		internal ref float Round => ref NPC.ai[2];
		public bool Second => ((int)NPC.ai[3] & FlagSecond) != 0;
		public bool Last => ((int)NPC.ai[3] & FlagLast) != 0;
		public byte Cast => cast;
		public byte Kind => kind;

		/// <summary>Whom he is after.</summary>
		internal Player Quarry => CurrentTarget;

		/// <summary>This one is the duplicate (<see cref="LethalLearningMechanismCopy"/>).</summary>
		public virtual bool IsCopy => false;

		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;
		public override bool Floaty => true;

		/// <summary>He keeps the target an attack began with.</summary>
		protected override bool PauseAutoTargeting => CurrentPhase is not (Phase.Hover or Phase.Sentence or Phase.Net);

		public override void SetStaticDefaults() {
			CommonStatics();
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				CustomTexturePath = "Cogpunk/Content/Bosses/LethalLearningMechanism/LethalLearningMechanism_Bestiary",      // his eye in its middle
				Scale = 0.5f,                                                   // all of him, cables too: a px of his art a px of the page
				PortraitScale = 0.5f,
				Position = Vector2.Zero,
				PortraitPositionYOverride = -14f,
			});
			MindArt.Request();
		}

		internal void CommonStatics() {
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MustAlwaysDraw[Type] = true;                     // his cables reach further than he does
			CogpunkSets.Mechanical[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;     // as the vanilla machines
		}

		public override void Unload() {
			MindArt.Forget();
			UnloadVisuals();
		}

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<BossBars.LethalLearningMechanismBossBar>();
			NPC.width = HitboxWidth;
			NPC.height = HitboxHeight;
			SetExpertStats(ExpertLife, RushDamage, Defense);
			NPC.knockBackResist = 0f;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = null;                                       // his end has its own
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.lavaImmune = true;
			NPC.boss = true;
			NPC.netAlways = true;
			NPC.npcSlots = 10f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 12);                         // the mechanical bosses' own
			NPC.SpawnWithHigherTime(30);
			if (!Main.dedServ) {
				Music = MusicID.Boss3;                                  // the Brain of Cthulhu's and the Destroyer's
			}
			SceneEffectPriority = SceneEffectPriority.BossMedium;
		}

		public override void ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment) {
			NPC.lifeMax = (int)Math.Round(ExpertStats.Snap(NPC.lifeMax, ExpertLife) * bossAdjustment * PlayerFactor(numPlayers));
			NPC.damage = ExpertStats.Snap(NPC.damage, RushDamage);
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
			Player target = EnsureTarget() ? CurrentTarget : null;
			if (target != null) {
				side = (sbyte)(target.direction == 0 ? 1 : target.direction);
				NPC.Center = target.Center + new Vector2(side * 6f * 16f, -IntroHeight);
				spot = NPC.Center;
			}
			ForgetChoices();
			NPC.netUpdate = true;
		}

		// --- sync ---

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life >= NPC.lifeMax);
			writer.WriteVector2(spot);
			writer.WriteVector2(dash);
			writer.Write(seed);
			writer.Write(cast);
			writer.Write(kind);
			writer.Write(wait);
			writer.Write(ease);
			writer.Write(side);
			for (int k = 0; k < pair.Length; k++) {
				writer.Write(pair[k]);
			}
			writer.Write((byte)trick);
			writer.Write((short)trickTimer);
			writer.Write(trickCast);
			writer.WriteVector2(trickTo);
			WriteHeld(writer);
			WriteDrift(writer);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			Vector2 place = reader.ReadVector2(), way = reader.ReadVector2();
			spot = MathSafety.IsFinite(place) ? place : NPC.Center;
			dash = MathSafety.IsFinite(way) ? way : Vector2.Zero;
			seed = reader.ReadInt32();
			cast = reader.ReadByte();
			kind = reader.ReadByte();
			wait = Math.Clamp(reader.ReadInt16(), (short)0, (short)3000);
			ease = Math.Min(reader.ReadByte(), (byte)1);
			side = (sbyte)(reader.ReadSByte() < 0 ? -1 : 1);
			for (int k = 0; k < pair.Length; k++) {
				byte who = reader.ReadByte();
				pair[k] = who < Main.maxPlayers || who == Himself ? who : Nobody;
			}
			trick = (Trick)Math.Min(reader.ReadByte(), (byte)Trick.Trade);
			trickTimer = Math.Clamp((int)reader.ReadInt16(), 0, MostTrickTicks);
			trickCast = reader.ReadByte();
			Vector2 to = reader.ReadVector2();
			trickTo = MathSafety.IsFinite(to) ? to : NPC.Center;
			ReadHeld(reader);
			ReadDrift(reader);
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
			npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<LethalLearningMechanismBag>()));
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			LethalLearningMechanismBag.AddClassic(classic);
			npcLoot.Add(classic);
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.GreaterHealingPotion;
		}

		public override void OnKill() => MechProgression.Defeated();

		public override bool CheckActive() => false;                       // he leaves on his own (Phase.Leaving)

		public override void BossHeadSlot(ref int index) {
			if (Vanished || MindScreen.Black > 0.5f) {
				index = -1;
			}
		}

		bool IBossBarInfo.HideBossBar => CurrentPhase == Phase.Intro && Timer < IntroWake || Vanished;

		/// <summary>No life bar on him nor on his duplicate (his own is at the foot of the screen): it would say which is which.</summary>
		public override bool? DrawHealthBar(byte hbPosition, ref float scale, ref Vector2 position) => false;

		/// <summary>And, while there are two of him, no name and life under the cursor either.</summary>
		public override void ModifyHoverBoundingBox(ref Rectangle boundingBox) {
			if (IsCopy || MindSystem.TryGetCopy(out _)) {
				boundingBox = Rectangle.Empty;
			}
		}

		// --- hits: his outline, and only out of the dark his touch ---

		protected override bool FloatyContactDamage => Rushing;

		/// <summary>He comes at somebody out of the dark: the only time his body hurts (user, 0.88.0: "he should not deal contact damage except on the blackout attack"; 0.89.1: "make so the bran only deals damage on
		/// this attack during the dash and not while its eye is white (pre-targeting)"). On his way, at full speed, on the machine that asks: not while he looks, not while he is about to go, not as he comes to rest.</summary>
		public bool Rushing => CurrentPhase == Phase.Blackout && BlackoutRushing && NPC.velocity.LengthSquared() > RamSpeed * RamSpeed * 0.7f;

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return Rushing;
		}

		/// <summary>All of his brain, and none of his tentacles.</summary>
		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier, ref Rectangle npcHitbox) {
			immunityCooldownSlot = ImmunityCooldownID.Bosses;
			npcHitbox = Touches(victimHitbox, out Rectangle hit, null) ? hit : Rectangle.Empty;
			return false;
		}

		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			if (CurrentPhase == Phase.Blackout) {
				modifiers.FinalDamage *= BlackoutTaken;
			}
		}

		private bool Touches(Rectangle box, out Rectangle hit, Projectile projectile) {
			int x = (int)MathF.Round(NPC.Center.X), y = (int)MathF.Round(NPC.Center.Y);
			for (int k = 0; k + 3 < R.Strips.Length; k += 4) {
				hit = new Rectangle(x + R.Strips[k], y + R.Strips[k + 1], R.Strips[k + 2] - R.Strips[k], R.Strips[k + 3] - R.Strips[k + 1]);
				if (projectile?.Colliding(box, hit) ?? hit.Intersects(box)) {
					return true;
				}
			}
			hit = Rectangle.Empty;
			return false;
		}

		public override bool? CanCollideWithPlayerMeleeAttack(Player player, Item item, Rectangle meleeAttackHitbox) => Touches(meleeAttackHitbox, out _, null);

		public override bool? CanBeHitByProjectile(Projectile projectile) => Touches(projectile.Hitbox, out _, projectile) ? null : false;

		protected override void BossHitEffect(NPC.HitInfo hit) {
			if (!Main.dedServ) {
				Struck(hit);
			}
		}

		// --- who is fighting ---

		protected override bool CanTarget(Player player) => player != null && player.active && !player.dead && !player.ghost
			&& Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange;

		/// <summary>Server: everybody who fights him now, his target first; how many there are.</summary>
		internal virtual int Gather() {
			fighterCount = 0;
			Player target = CurrentTarget;
			if (target != null && CanTarget(target)) {
				fighters[fighterCount++] = (byte)target.whoAmI;
			}
			foreach (Player player in Main.ActivePlayers) {
				if (player != target && player.whoAmI < Main.maxPlayers && fighterCount < fighters.Length && CanTarget(player)) {
					fighters[fighterCount++] = (byte)player.whoAmI;
				}
			}
			return fighterCount;
		}

		private readonly byte[] visits = new byte[Main.maxPlayers];             // how often each has been chosen since the attack began
		private byte lastVisited = Nobody;

		/// <summary>
		/// Server: whom next, for an attack that comes several times: his target first, then whoever has been chosen least, never the same one twice running as long as there is somebody else (user, 0.88.0:
		/// "every dash shouls target a different player if available"); null when nobody is left.
		/// </summary>
		internal Player Next() {
			int n = Gather(), pick = -1, least = int.MaxValue, seen = 0;
			for (int k = 0; k < n; k++) {
				int who = fighters[k], much = visits[who];
				if (n > 1 && who == lastVisited || much > least) {
					continue;
				}
				if (much < least) {
					(least, seen, pick) = (much, 1, who);
					if (lastVisited == Nobody) {
						break;                                                    // the first of all: his target
					}
				}
				else if (Main.rand.NextBool(++seen)) {
					pick = who;
				}
			}
			if (pick < 0) {
				return null;
			}
			visits[pick] = (byte)Math.Min(250, visits[pick] + 1);
			lastVisited = (byte)pick;
			return Main.player[pick];
		}

		// --- the state machine ---

		protected override void UpdateBoss() {
			Note();
			NPC.dontTakeDamage = CurrentPhase is Phase.Intro or Phase.Tear or Phase.Split or Phase.Dying or Phase.Leaving || Hidden;
			NPC.spriteDirection = 1;
			NPC.rotation = 0f;
			RunTrick();
			if (IsAuthority && !IsCopy) {
				RunProbes();
			}
			switch (CurrentPhase) {
				case Phase.Intro:
					RunIntro();
					break;
				case Phase.Hover:
					RunHover();
					break;
				case Phase.Sentence:
					RunSentence();
					break;
				case Phase.Grab:
					RunGrab();
					break;
				case Phase.Net:
					RunNet();
					break;
				case Phase.Beam:
					RunBeam();
					break;
				case Phase.Invert:
					RunInvert();
					break;
				case Phase.Blackout:
					RunBlackout();
					break;
				case Phase.Tear:
					RunTear();
					break;
				case Phase.Split:
					RunSplit();
					break;
				case Phase.Dying:
					RunDying();
					break;
				case Phase.Leaving:
					RunLeaving();
					break;
				default:
					EndAttack();
					break;
			}
			CarryHeld();
			if (!Main.dedServ) {
				UpdateVisuals();
			}
		}

		/// <summary>Where the others find him.</summary>
		internal virtual void Note() => MindSystem.Track(NPC);

		internal void SetFlag(int flag) {
			int now = (int)NPC.ai[3] | flag;
			if (now != (int)NPC.ai[3]) {
				NPC.ai[3] = now;
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server: an attack from its first tick.</summary>
		internal void Begin(Phase phase) {
			if (!IsAuthority) {
				return;
			}
			cast = (byte)(cast % 250 + 1);
			seed = Main.rand.Next(1, int.MaxValue);
			Round = 0f;
			kind = 0;
			wait = 0;
			waited = 0;
			ease = (byte)(AreTwo ? 1 : 0);
			LetEverybodyGo();
			Array.Clear(visits);
			lastVisited = Nobody;
			Player target = CurrentTarget;
			spot = target != null ? target.Center : NPC.Center;
			dash = Vector2.Zero;
			ChangeState((int)phase);
		}

		internal void EndAttack() {
			if (IsAuthority) {
				RollRest();
			}
			ChangeState((int)Phase.Hover);
		}

		/// <summary>Server: what he has thrown is gone (a change of skin, his end, the dark), the duplicate's too.</summary>
		private void CallOff() {
			if (!IsAuthority) {
				return;
			}
			foreach (Projectile shot in Main.ActiveProjectiles) {
				if (shot.ModProjectile is Projectiles.IMindShot) {
					shot.Kill();
				}
			}
		}
	}
}
