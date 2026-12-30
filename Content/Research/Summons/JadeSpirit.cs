using System;
using System.Collections.Generic;
using Cogpunk.Content.Coghaven.Projectiles;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Bat = Cogpunk.Content.Bosses.Jadey.JadeyRigData;
using Beetle = Cogpunk.Content.Jungle.NPCs.RhinoBeetleRigData;
using Golem = Cogpunk.Content.Coghaven.NPCs.JadeGolemRigData;
using BehemothRig = Cogpunk.Content.Research.Summons.JadeBehemothRigData;
using Loong = Cogpunk.Content.Research.Summons.JadeLoongRigData;

namespace Cogpunk.Content.Research.Summons
{
	/// <summary>
	/// A jade spirit of the <see cref="JadeCoin"/>: the visible minion (no slot of its own, as vanilla's Abigail),
	/// whose form grows with its owner's <see cref="JadeCoinCounter"/>s: with s forms taught by the coin's artifact chain
	/// (<see cref="StagesFor"/>: the bat; Jademancy 1, the beetle; Jademancy 2, the golem's arm; 0.34.0, the Jade Loong or the
	/// Jade Behemoth, one path or the other), spirit <c>ai[0]</c> = k shows counters s x k + 1 to s x k + s as those forms in
	/// turn (<see cref="StageOf"/>). With Jade Menagerie researched each counter is a spirit of its own, the forms in turn
	/// (bat, beetle, arm, the fourth, then a bat again), so all of them fight at once (user, 2026-12-10: "instead of replacing the
	/// previous level the jade coin summons the next level minion (without removing the previous)").
	/// <para>The loong (0.34.0, reached through the Jade Loong node) bites with its whole body and heals its owner <see
	/// cref="LoongHeal"/> for every bite on an enemy turned to jade; it lays no curse. The behemoth (<see cref="UpdateBehemoth"/>)
	/// lands from its coin, braces, and holds its core's beam on its target for <see cref="BehemothFire"/> ticks, then cools for
	/// <see cref="BehemothRecharge"/>; its beam lays the jade curse.</para>
	/// <para>Between fights each spirit is a <b>jade coin</b>: the coins float in a row over their owner's head,
	/// turning slowly. When a spirit has a target, its coin spins up and bursts into its creature (<see
	/// cref="TransformTicks"/>.png</c>); <see cref="CoinGrace"/> ticks after its last target is gone it bursts back
	/// into its coin and floats home. Only a whole creature attacks.</para>
	/// Each form is stronger than the one before (per hit, and worth its slots: <see cref="FormDamage"/> x the
	/// coin's damage, one hit per <see cref="FormCooldown"/> ticks), and changing form plays a burst of jade and a
	/// chime on every client.
	/// <para>Targeting as ExampleMod 1.4.4's <c>ExampleSimpleMinion</c>: the owner's whip or right-click target
	/// first, else the closest chaseable enemy within <see cref="TargetRange"/> of the owner. The bat, beetle and
	/// golem need a clear line to attack. The spirit checks its target every <see cref="RetargetInterval"/> ticks.</para>
	/// <para><c>ai[0]</c> its number, <c>ai[1]</c> its target (+1), <c>ai[2]</c> the attack cycle's tick, set by the
	/// owner (synced on a change and as each dash starts); the form is derived on every client from the owner's
	/// counters (<c>ownedProjectileCounts</c>, kept by vanilla for every player).</para>
	/// </summary>
	public class JadeSpirit : CogpunkProjectile
	{
		public enum Form { None = 0, Bat = 1, Beetle = 2, Golem = 3, Loong = 4, Behemoth = 5 }

		/// <summary>16 since 0.34.0 (10 before): with Jade Menagerie every slot is a spirit of its own.</summary>
		public const int MaxSpirits = 16;
		/// <summary>
		/// Per form (index = <see cref="Form"/>): damage multiplier on the coin's base hit and ticks between hits.
		/// The arm's 4.08 multiplier is 20% higher than 3.4, giving 61 damage with the base coin. The loong (10, its bite every 34
		/// ticks) and the behemoth (4, its beam every 10 ticks for 300 of every 408) are each worth more a slot than the arm
		/// (see docs/balance/weapons.csv).
		/// </summary>
		public static readonly float[] FormDamage = { 0f, 1f, 2.4f, 4.08f, 10f, 4f };
		public static readonly int[] FormCooldown = { 20, 40, 45, 40, 34, BehemothHitInterval };
		public static readonly int[] FormWidth = { 24, 28, 52, 32, 28, 48 }, FormHeight = { 24, 24, 32, 32, 28, 56 };   // the arm: its shoulder

		public const float TargetRange = 900f, TeleportDistance = 2000f;
		public const int RetargetInterval = 10, DuplicateCheck = 30;
		// the bat: hovers BatHover px beside its target, darts at BatDashSpeed for the last BatDash ticks of each cycle
		public const int BatCycle = 40, BatDash = 18, BatFrameTicks = 4;
		public const float BatHover = 90f, BatDashSpeed = 13f, BatSpeed = 11f;
		// the beetle: backs off BeetleBack px, rams for the last BeetleRam ticks of each cycle
		public const int BeetleCycle = 45, BeetleRam = 18, BeetleFlap = 3, BeetleRamFlap = 2;
		public const float BeetleBack = 150f, BeetleRamSpeed = 15f, BeetleSpeed = 9f;
		public const float BeetleKnockbackMultiplier = 2f;
		private const int DarterTileWidth = 28, DarterTileHeight = 24;
		// the golem: a jade laser every GolemCycle ticks once its arm is on the target
		public const int GolemCycle = 40;
		public const float GolemTurn = 0.12f, GolemFollow = 0.2f, GolemAimError = 0.2f, GolemSpeed = 9f;
		public const float GolemGuard = 52f, GolemHeight = -30f;           // the arm's shoulder: beside its owner's shoulder, clear of them
		/// <summary>Idle (0.22.0, user: "should not point down on his iddle pose, it should point to where the player is looking"):
		/// the arm points straight ahead the way its owner faces (0 = forward, the arm sheet's frame 18), its shoulder this high
		/// over the owner's centre so the outstretched arm passes over their head.</summary>
		public const float GolemIdleAim = 0f, GolemIdleHeight = -46f, GolemIdleGuard = 70f;   // the hand stops just behind the head
		// the loong
		public const int LoongSegments = Loong.Pieces;
		public const float LoongSpacing = Loong.Spacing, LoongSpeed = 13f, LoongIdleSpeed = 8f, LoongTurn = 0.14f, LoongIdleTurn = 0.08f;
		public const float LoongBite = 12f;                       // a body segment's bite radius
		public const float LoongNeck = 14f, LoongSway = 5f;       // its neck lies this far behind the middle of its skull (the projectile); how wide the wave down its body is
		public const int LoongHeal = 20;                          // "heals the player (20) every time it hits a petrifyed enemy"
		// the behemoth (0.34.0): "1 screen of range, increases a bit when the laser is already locked ... after 5 seconds of
		// continuous laser it has to stop for 1.5 seconds to recharge"
		public const float BehemothRange = 960f, BehemothLockRange = 1200f;
		public const int BehemothBrace = 18, BehemothFire = 300, BehemothRecharge = 90, BehemothLandTicks = 12;
		public const int BehemothHitInterval = 10, BehemothCurseEvery = 3, BehemothHumTicks = 18;
		public const float BehemothGravity = 0.4f, BehemothMaxFall = 12f, BehemothTurn = 0.07f, BehemothBeamRadius = 12f;
		public const float BehemothLeashX = 560f, BehemothLeashY = 400f;   // farther from its owner it becomes its coin and follows
		public const float BehemothPost = 84f, BehemothPostGap = 64f, BehemothLeap = 7f;   // where it lands: behind its owner, spaced
		public const float BehemothWalk = 2.6f, BehemothStray = 60f, BehemothThere = 12f;   // px a tick; this far off its post it walks back to it, until it is this near
		// idling round the owner
		public const float IdleBack = 48f, IdleGap = 40f, IdleHeight = -56f;
		public const int TransformTicks = 14, CoinGrace = 45, CoinFrames = 8, CoinTurnTicks = 6, BurstTicks = 10, BurstFrames = 5;
		public const float CoinHeight = 30f, CoinGap = 30f, CoinSpeed = 10f;
		public const int CoinCell = 32, BurstCell = 48;
		private const float MaxParallax = 2f;

		private static Asset<Texture2D> bat, batGlow, beetleFar, beetle, beetleNear, beetleGlow, golemArm, golemArmGlow, loong,
			loongGlow, loongHead, coin, burst, behemoth, behemothGlow, behemothBeam, behemothSpark;

		private Vector2[] segments, swum;                         // the loong's pieces: where they were led, and where the wave has them (drawing)
		private bool segmentsReady;
		private int retargetTimer, duplicateTimer;
		private float aim = GolemIdleAim;                        // the golem's arm: radians below forward (0: pointing ahead)

		public override string Texture => "Cogpunk/Content/Bosses/Jadey/NPCs/JadeBat";

		public int Index => (int)Projectile.ai[0];

		private int TargetIndex {
			get => (int)Projectile.ai[1] - 1;
			set => Projectile.ai[1] = value + 1;
		}

		private ref float Cycle => ref Projectile.ai[2];

		/// <summary>The form last shown on this client (each plays its own change).</summary>
		private Form Shown {
			get => (Form)(int)Projectile.localAI[0];
			set => Projectile.localAI[0] = (float)value;
		}

		/// <summary>Coin (0) to creature (<see cref="TransformTicks"/>), every side from the synced target: a creature only
		/// fights at the top. Local, as its timers.</summary>
		private ref float Morph => ref Projectile.localAI[1];

		/// <summary>Ticks since its last target (every side, from the synced target).</summary>
		private ref float Idle => ref Projectile.localAI[2];

		private bool creatureShown;                              // the drawn half of the change (flips under the burst)
		private int burstLeft;                                    // the burst's ticks left (clients)
		// the behemoth: on the ground (every side, from its own fall), its landing's ticks left, the beam's angle and length, the
		// curse's hit count per enemy (the owner's)
		private bool landed;
		private int landTicks;
		private float beamAngle = float.NaN, beamLength;
		private Vector2 beamFrom;                                 // its lens, or its middle while that is in a wall (every side alike)
		private bool walking;
		private byte[] curseHits;
		private JadeBehemothRig rig;                               // its body, clients
		private static readonly List<DrawData> stones = new(96);

		/// <summary>A whole creature (it fights).</summary>
		private bool Awake => Morph >= TransformTicks;

		/// <summary>The stage (1 to <paramref name="stages"/>; 0: none) spirit <paramref name="index"/> shows for <paramref name="counters"/>
		/// counters: growing, spirit k holds counters stages x k + 1 to stages x (k + 1); with Jade Menagerie (<paramref name="menagerie"/>)
		/// spirit k is counter k + 1 alone, its stage the next in turn.</summary>
		public static int StageOf(int counters, int index, int stages, bool menagerie) {
			if (stages <= 0 || index < 0) {
				return 0;
			}
			return menagerie ? (index < counters ? index % stages + 1 : 0) : Math.Clamp(counters - index * stages, 0, stages);
		}

		/// <summary>How many spirits <paramref name="counters"/> counters make.</summary>
		public static int SpiritsFor(int counters, int stages, bool menagerie) {
			if (counters <= 0 || stages <= 0) {
				return 0;
			}
			return Math.Min(MaxSpirits, menagerie ? counters : (counters + stages - 1) / stages);
		}

		/// <summary>A stage's creature: the fourth is the loong or the behemoth, the path its owner took (0.34.0).</summary>
		public static Form FormFor(int stage, Player owner) => stage switch {
			<= 0 => Form.None,
			1 => Form.Bat,
			2 => Form.Beetle,
			3 => Form.Golem,
			_ => owner.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.JadeBehemoth) ? Form.Behemoth : Form.Loong,
		};

		/// <summary>Jade Menagerie (0.34.0): every counter a spirit of its own, so every form fights at once.</summary>
		public static bool Menagerie(Player owner) => owner.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.JadeMenagerie);

		/// <summary>The menagerie fights as a pack (0.92.0, user: "buff jade coin and cursed glaives final nodes so they stay at least 30% better than their anchors at that stage of progression (lunar
		/// fragments)"): each different form out makes every one of them deal <see cref="ResearchNodes.MenagerieBonus"/> more, up to the four there are; a second bat adds itself and nothing else, so
		/// more slots don't multiply what the pack is worth.</summary>
		public static float PackFactor(Player owner) {
			if (!Menagerie(owner)) {
				return 1f;
			}
			int counters = owner.ownedProjectileCounts[ModContent.ProjectileType<JadeCoinCounter>()];
			return 1f + ResearchNodes.MenagerieBonus * Math.Min(counters, StagesFor(owner));
		}

		/// <summary>Healing Properties (0.34.0, user: "gives the player health regen while it has a jade summon and the bonus increases
		/// in +1 for every summon level (example: bats = +1 regen, beetle = +2 regen, golem arm = +3 regen)"): its owner's highest
		/// stage (the counters, up to the stages taught), +<see cref="ResearchNodes.HealingPropertiesRegen"/> life regeneration each.
		/// Every side (the research passives run there), from vanilla's own projectile counts.</summary>
		public static void HealingProperties(Player player) {
			int counters = player.ownedProjectileCounts[ModContent.ProjectileType<JadeCoinCounter>()];
			if (counters > 0) {
				player.lifeRegen += Math.Min(counters, StagesFor(player)) * ResearchNodes.HealingPropertiesRegen;
			}
		}

		/// <summary>
		/// How many forms <paramref name="owner"/>'s spirits grow through (0.19.0, user: "now jade coin should only summon jade bats
		/// until unlocking the other creatures via node upgrades on its artifact tab"): the bat; the beetle after it once Jademancy 1
		/// is researched; the golem's arm after that once Jademancy 2 is; the loong or the behemoth after the arm once the Jade
		/// Loong or the Jade Behemoth is (0.34.0). Read on every side from the owner's research bits (synced), so every client
		/// draws the same forms; a spirit past its owner's count goes.
		/// </summary>
		public static int StagesFor(Player owner) {
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			if (!research.Has(ResearchNodes.Jademancy1)) {
				return 1;
			}
			if (!research.Has(ResearchNodes.Jademancy2)) {
				return 2;
			}
			return research.Has(ResearchNodes.JadeLoong) || research.Has(ResearchNodes.JadeBehemoth) ? 4 : 3;
		}

		/// <summary>Green Target (0.19.0): +50% on a petrified enemy, for every jade spirit and the arm's laser.</summary>
		internal static void GreenTarget(Player owner, NPC target, ref NPC.HitModifiers modifiers) {
			if (owner.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.GreenTarget) && Gems.JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.GreenTargetBonus;
			}
		}

		public override void SetStaticDefaults() {
			Main.projPet[Type] = true;
			ProjectileID.Sets.MinionTargettingFeature[Type] = true;
			ProjectileID.Sets.CultistIsResistantTo[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 600;   // the loong's tail trails behind its head
			CogpunkSets.RollsOwnCrit[Type] = true;
			if (!Main.dedServ) {
				const string jadey = "Cogpunk/Content/Bosses/Jadey/NPCs/", haven = "Cogpunk/Content/Coghaven/NPCs/";
				bat = DepthLayers.RequestOptional(jadey + "JadeBat");
				batGlow = DepthLayers.RequestOptional(jadey + "JadeBat_Glow");
				beetleFar = DepthLayers.RequestOptional(jadey + "JadeBeetle_Far");
				beetle = DepthLayers.RequestOptional(jadey + "JadeBeetle");
				beetleNear = DepthLayers.RequestOptional(jadey + "JadeBeetle_Near");
				beetleGlow = DepthLayers.RequestOptional(jadey + "JadeBeetle_Glow");
				coin = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeSpirit_Coin");
				burst = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeSpirit_Burst");
				golemArm = DepthLayers.RequestOptional(haven + "JadeGolem_Arm");
				golemArmGlow = DepthLayers.RequestOptional(haven + "JadeGolem_ArmGlow");
				loong = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeLoong");
				loongGlow = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeLoong_Glow");
				loongHead = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeLoong_Head");
				behemoth = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeBehemoth");
				behemothGlow = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeBehemoth_Glow");
				behemothBeam = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeBehemothBeam");
				behemothSpark = DepthLayers.RequestOptional("Cogpunk/Content/Research/Summons/JadeBehemothSpark");
			}
		}

		public override void Unload() {
			bat = batGlow = beetleFar = beetle = beetleNear = beetleGlow = golemArm =
				golemArmGlow = loong = loongGlow = loongHead = coin = burst = behemoth = behemothGlow = behemothBeam = behemothSpark = null;
		}

		public override void SetDefaults() {
			Projectile.width = FormWidth[1];
			Projectile.height = FormHeight[1];
			Projectile.friendly = true;
			Projectile.minion = true;
			Projectile.minionSlots = 0f;                         // the counters hold the slots
			Projectile.DamageType = DamageClass.Summon;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.netImportant = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = FormCooldown[1];
			segments = new Vector2[LoongSegments];
			swum = new Vector2[LoongSegments];
		}

		/// <summary>The owner's client: the spirits that <paramref name="counters"/> counters need (spirit k for counters past
		/// k x <see cref="StagesFor"/>), the missing ones made; <paramref name="baseDamage"/> (when 0 or more) is the coin's damage they start from.</summary>
		public static void EnsureSpirits(Player player, IEntitySource source, int counters, int baseDamage) {
			if (player.whoAmI != Main.myPlayer) {
				return;
			}
			int type = ModContent.ProjectileType<JadeSpirit>();
			int needed = SpiritsFor(counters, StagesFor(player), Menagerie(player));
			int have = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				int k = (int)p.ai[0];
				if (p.owner == player.whoAmI && p.type == type && k >= 0 && k < MaxSpirits) {
					have |= 1 << k;
				}
			}
			int damage = baseDamage > 0 ? baseDamage : JadeCoin.Damage;
			for (int k = 0; k < needed; k++) {
				if ((have & (1 << k)) == 0 && SafeSpawn.TryNewProjectile(source, player.Center, Vector2.Zero, type, damage, 2f,
					out Projectile spirit, player.whoAmI, k)) {
					spirit.originalDamage = damage;
				}
			}
		}

		public override bool? CanCutTiles() => false;

		public override bool TileCollideStyle(ref int width, ref int height, ref bool fallThrough, ref Vector2 hitboxCenterFrac) {
			if (CurrentForm == Form.Behemoth) {
				width = FormWidth[(int)Form.Behemoth];                // it stands: its whole body, on platforms too
				height = FormHeight[(int)Form.Behemoth];
				fallThrough = false;
				return true;
			}
			// Use the flying body's size so the beetle's wings can fit through the same openings as the bat.
			width = DarterTileWidth;
			height = DarterTileHeight;
			fallThrough = true;
			return true;
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (CurrentForm == Form.Behemoth) {
				return false;                                      // standing on the ground: its beam's cycle goes on
			}
			if (Projectile.friendly) {
				Cycle = 0f;
				if (Projectile.owner == Main.myPlayer) {
					Projectile.netUpdate = true;
				}
			}
			return false;
		}

		public override bool MinionContactDamage() => CurrentForm is not (Form.Golem or Form.Behemoth) && Awake;

		/// <summary>While its beam is out the behemoth has to say yes: without an answer vanilla refuses for every minion that does no contact damage (decompiled <c>Projectile.Damage</c>), and its beam
		/// hurt nobody from 0.34.0 to 0.91.0.</summary>
		public override bool? CanDamage() => !Awake || CurrentForm == Form.Golem ? false : CurrentForm == Form.Behemoth ? BeamOn : null;

		/// <summary>The behemoth's beam is out (every side, from the synced cycle).</summary>
		private bool BeamOn => CurrentForm == Form.Behemoth && Awake && landed && TargetIndex >= 0 && Cycle >= BehemothBrace
			&& Cycle < BehemothBrace + BehemothFire && beamLength > 1f;

		private Form CurrentForm => Shown;

		public override void AI() {
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers || Index < 0 || Index >= MaxSpirits) {
				Projectile.Kill();
				return;
			}
			Player owner = Main.player[Projectile.owner];
			int buff = ModContent.BuffType<JadeCoinBuff>();
			if (!owner.active || owner.dead) {
				owner.ClearBuff(buff);
				Projectile.Kill();
				return;
			}
			if (owner.HasBuff(buff)) {
				Projectile.timeLeft = 2;
			}
			Form form = FormFor(StageOf(owner.ownedProjectileCounts[ModContent.ProjectileType<JadeCoinCounter>()], Index, StagesFor(owner),
				Menagerie(owner)), owner);
			if (form == Form.None) {
				Projectile.Kill();
				return;
			}
			bool isOwner = Projectile.owner == Main.myPlayer;
			if (isOwner && ++duplicateTimer >= DuplicateCheck) {
				duplicateTimer = 0;
				if (Duplicated()) {
					Projectile.Kill();
					return;
				}
			}
			bool changedForm = form != Shown;
			if (changedForm) {
				ChangeForm(Shown, form);
			}
			int i = (int)form;
			Projectile.originalDamage = (int)Math.Round(owner.GetModPlayer<JadeCoinPlayer>().CounterDamage * FormDamage[i] * PackFactor(owner));
			Projectile.localNPCHitCooldown = FormCooldown[i];
			Projectile.tileCollide = form is Form.Bat or Form.Beetle || (form == Form.Behemoth && creatureShown);   // the behemoth stands

			// Use the full body when leaving a form that could fly through solids. During normal flight,
			// check the center so grazing a slope with the edge of the body does not trigger a recall.
			bool embedded = Projectile.tileCollide && (changedForm ? InSolidTile(Projectile.Center)
				: Collision.SolidCollision(Projectile.Center - new Vector2(2f), 4, 4));
			if (isOwner && (embedded || Vector2.DistanceSquared(owner.Center, Projectile.Center) > TeleportDistance * TeleportDistance)
				&& TryRecall(owner)) {
				embedded = false;
			}
			if (embedded) {
				Projectile.friendly = false;
				Projectile.velocity = Vector2.Zero;
				Cycle = 0f;
				return;
			}
			NPC target = AcquireTarget(owner, isOwner, form);
			if (!UpdateCoin(owner, target)) {
				MathSafety.Sanitize(ref Projectile.velocity);
				return;                                          // a coin, or changing: no fighting
			}
			switch (form) {
				case Form.Bat:
					UpdateDarter(owner, target, isOwner, BatCycle, BatDash, BatHover, -60f, BatSpeed, BatDashSpeed);
					break;
				case Form.Beetle:
					UpdateDarter(owner, target, isOwner, BeetleCycle, BeetleRam, BeetleBack, -10f, BeetleSpeed, BeetleRamSpeed);
					break;
				case Form.Golem:
					UpdateGolem(owner, target, isOwner);
					break;
				case Form.Behemoth:
					UpdateBehemoth(owner, target, isOwner);
					break;
				default:
					UpdateLoong(owner, target);
					break;
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			if (!MathSafety.IsFinite(Projectile.position)) {
				Projectile.Center = owner.Center;
				segmentsReady = false;
			}
			if (!Main.dedServ) {
				Vector3 light = form is Form.Loong or Form.Behemoth ? new Vector3(0.10f, 0.32f, 0.22f) : new Vector3(0.06f, 0.20f, 0.14f);
				Lighting.AddLight(Projectile.Center, light);
			}
		}

		/// <summary>
		/// The coin: <see cref="Morph"/> climbs while it has a target and falls <see cref="CoinGrace"/> ticks after its
		/// last one; below the top it floats as a coin over its owner's head (spinning up as it changes) and doesn't
		/// fight. True: a whole creature, which fights as before. The change's burst and chime play as the drawn half
		/// flips.
		/// </summary>
		private bool UpdateCoin(Player owner, NPC target) {
			Idle = target != null ? 0f : Math.Min(Idle + 1f, 10000f);
			bool wanted = target != null || (Morph > 0f && Idle < CoinGrace);
			if (CurrentForm == Form.Behemoth && Leashed(owner)) {
				wanted = false;                                  // too far from its owner: back to its coin, which follows
			}
			Morph = Math.Clamp(Morph + (wanted ? 1f : -1f), 0f, TransformTicks);
			bool shown = Morph >= TransformTicks * 0.5f;
			if (shown != creatureShown) {
				creatureShown = shown;
				Changed(shown);
			}
			if (Awake) {
				return true;
			}
			Projectile.friendly = false;
			Cycle = 0f;
			if (!creatureShown) {
				segmentsReady = false;                           // a loong lays itself out afresh as it appears
			}
			else if (!segmentsReady && CurrentForm == Form.Loong) {
				LayOutSegments();                                // shown under the burst, still
			}
			aim = GolemIdleAim;
			landed = walking = false;
			beamAngle = float.NaN;
			if (CurrentForm == Form.Behemoth && creatureShown) {
				Embody(JadeBehemothRig.Mood.Rest, 0f);               // whole already, under the burst
			}
			else {
				rig?.Forget();
			}
			int spirits = Math.Max(1, SpiritsFor(owner.ownedProjectileCounts[ModContent.ProjectileType<JadeCoinCounter>()], StagesFor(owner),
				Menagerie(owner)));
			float bob = MathF.Sin(Main.GlobalTimeWrappedHourly * 2.4f + Index * 0.9f) * 3f;
			Vector2 spot = owner.Top + new Vector2((Index - (spirits - 1) * 0.5f) * CoinGap, -CoinHeight + bob);
			if (Morph <= 0f) {
				MoveTo(Projectile.tileCollide && !ClearFlightTo(spot) ? owner.Center : spot, CoinSpeed, 0.12f);
			}
			else {
				Projectile.velocity *= 0.85f;                    // changing: it holds still under the burst
			}
			Projectile.spriteDirection = owner.direction;
			return false;
		}

		/// <summary>The drawn half of the change flipped (to the creature, or back to the coin): the burst, a chime and jade dust.</summary>
		private void Changed(bool toCreature) {
			if (Main.dedServ) {
				return;
			}
			burstLeft = BurstTicks;
			SoundEngine.PlaySound((toCreature ? SoundID.Item29 : SoundID.Item4) with { Pitch = toCreature ? 0.35f : 0.6f, Volume = 0.45f,
				MaxInstances = 3 }, Projectile.Center);
			for (int k = 0; k < 10 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(8f), 16, 16, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.scale = 1.1f;
				}
			}
		}

		/// <summary>Another spirit of this owner already has this number (an older one): this one goes.</summary>
		private bool Duplicated() {
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.whoAmI < Projectile.whoAmI && p.owner == Projectile.owner && p.type == Projectile.type && (int)p.ai[0] == Index) {
					return true;
				}
			}
			return false;
		}

		/// <summary>A new form: the hitbox resized about its centre, the loong laid out behind its head, a burst of jade and a
		/// chime (clients).</summary>
		private void ChangeForm(Form from, Form to) {
			Shown = to;
			Projectile.Resize(FormWidth[(int)to], FormHeight[(int)to]);
			Cycle = 0f;
			segmentsReady = false;
			aim = GolemIdleAim;
			if (Main.dedServ || !Awake) {
				return;                                          // a coin takes its new form quietly: it shows when it next wakes
			}
			SoundEngine.PlaySound(SoundID.Item4 with { Pitch = -0.2f + 0.15f * (int)to, Volume = 0.6f }, Projectile.Center);
			if (from != Form.None) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.1f * (int)to, Volume = 0.5f }, Projectile.Center);
			}
			for (int k = 0; k < 24 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(4f, 4f);
					d.scale = 1.2f;
				}
			}
		}

		// targeting

		private NPC AcquireTarget(Player owner, bool isOwner, Form form) {
			int index = TargetIndex;
			if (isOwner && (--retargetTimer <= 0 || (index >= 0 && !IsValidTarget(index, owner, form)))) {
				retargetTimer = RetargetInterval;
				int found = SearchTarget(owner, form);
				if (found != index) {
					TargetIndex = found;
					if (form != Form.Behemoth) {
						Cycle = 0f;                                  // the behemoth's heat carries over to its next target
					}
					Projectile.netUpdate = true;
				}
				index = found;
			}
			return index >= 0 && index < Main.maxNPCs && Main.npc[index].active ? Main.npc[index] : null;
		}

		private bool IsValidTarget(int index, Player owner, Form form) {
			if (index < 0 || index >= Main.maxNPCs) {
				return false;
			}
			NPC npc = Main.npc[index];
			return npc.CanBeChasedBy(Projectile) && InRange(npc, owner, form, index == TargetIndex) && HasAttackLine(npc, form);
		}

		private int SearchTarget(Player owner, Form form) {
			int forced = owner.MinionAttackTargetNPC;
			if (IsValidTarget(forced, owner, form)) {
				return forced;
			}
			int best = -1;
			float bestSq = float.MaxValue;
			Vector2 from = form == Form.Behemoth ? Core() : owner.Center;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy(Projectile) || !InRange(npc, owner, form, false)) {
					continue;
				}
				float distanceSq = Vector2.DistanceSquared(npc.Center, from);
				if (distanceSq < bestSq && HasAttackLine(npc, form)) {
					best = npc.whoAmI;
					bestSq = distanceSq;
				}
			}
			return best;
		}

		private bool HasAttackLine(NPC npc, Form form) => form switch {
			Form.Loong => true,
			Form.Golem => Collision.CanHitLine(Projectile.Center, 1, 1, npc.position, npc.width, npc.height),
			Form.Behemoth => Collision.CanHitLine(Core(), 1, 1, npc.position, npc.width, npc.height),
			_ => Collision.CanHit(Projectile.Center, 1, 1, npc.position, npc.width, npc.height),
		};

		/// <summary>Where targets are looked for and how far: the behemoth from its core, <see cref="BehemothRange"/>, and <see
		/// cref="BehemothLockRange"/> to keep the one its beam holds; the others from their owner, <see cref="TargetRange"/>.</summary>
		private bool InRange(NPC npc, Player owner, Form form, bool locked) {
			if (form == Form.Behemoth) {
				float range = locked ? BehemothLockRange : BehemothRange;
				return Vector2.DistanceSquared(npc.Center, Core()) < range * range;
			}
			return Vector2.DistanceSquared(npc.Center, owner.Center) < TargetRange * TargetRange;
		}

		// movement

		private static bool InSolidTile(Vector2 center) =>
			!TileSafety.InWorld((int)(center.X / 16f), (int)(center.Y / 16f), 2)
			|| Collision.SolidCollision(center - new Vector2(DarterTileWidth, DarterTileHeight) * 0.5f, DarterTileWidth, DarterTileHeight);

		private bool ClearFlightTo(Vector2 center) =>
			!InSolidTile(center) && Collision.CanHit(Projectile.Center, 1, 1, center, 1, 1);

		private bool TryRecall(Player owner) {
			for (int step = 0; step < 4; step++) {
				Vector2 spot = owner.Center - new Vector2(0f, step * 16f);
				if (Projectile.tileCollide && InSolidTile(spot)) {
					continue;
				}
				Projectile.Center = spot;
				Projectile.velocity = Vector2.Zero;
				Projectile.friendly = false;
				Cycle = 0f;
				segmentsReady = false;
				Projectile.netUpdate = true;
				return true;
			}
			return false;
		}

		private void MoveTo(Vector2 spot, float maxSpeed, float inertia) {
			Vector2 to = spot - Projectile.Center;
			float distance = to.Length();
			if (distance < 6f) {
				Projectile.velocity *= 0.85f;
				return;
			}
			Vector2 wanted = to / distance * Math.Min(maxSpeed, distance / 6f);
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, wanted, inertia);
		}

		/// <summary>Its place round the owner: behind them, staggered by its number, bobbing.</summary>
		private Vector2 IdleSpot(Player owner, float extraBack, float height) {
			float bob = MathF.Sin(Main.GlobalTimeWrappedHourly * 2.2f + Index) * 4f;
			return owner.Center + new Vector2(-owner.direction * (IdleBack + extraBack + Slot(owner) * IdleGap), height + bob);
		}

		/// <summary>The bat and the beetle: hover <paramref name="hover"/> px beside the target, then for the last
		/// <paramref name="dash"/> ticks of each <paramref name="cycle"/> dart straight through it; idle behind the owner.</summary>
		private void UpdateDarter(Player owner, NPC target, bool isOwner, int cycle, int dash, float hover, float lift, float speed, float dashSpeed) {
			if (target == null) {
				Projectile.friendly = false;
				Cycle = 0f;
				Vector2 idleSpot = IdleSpot(owner, 0f, IdleHeight);
				MoveTo(ClearFlightTo(idleSpot) ? idleSpot : owner.Center, speed * 0.8f, 0.08f);
				Face(Projectile.velocity.X, owner.Center.X - Projectile.Center.X);
				return;
			}
			Cycle = (Cycle + 1f) % cycle;
			int t = (int)Cycle;
			if (t < cycle - dash) {
				Projectile.friendly = false;
				float side = Projectile.Center.X < target.Center.X ? -1f : 1f;
				Vector2 perch = target.Center + new Vector2(side * hover, lift);
				MoveTo(ClearFlightTo(perch) ? perch : target.Center, speed, 0.14f);
				Face(0f, target.Center.X - Projectile.Center.X);
				return;
			}
			if (t == cycle - dash) {
				Projectile.velocity = (target.Center - Projectile.Center).SafeNormalize(Vector2.UnitX) * dashSpeed;
				if (isOwner) {
					Projectile.netUpdate = true;
				}
			}
			Projectile.friendly = true;
			Face(Projectile.velocity.X, 0f);
		}

		/// <summary>spriteDirection from a horizontal speed (or, when still, from where it looks).</summary>
		private void Face(float vx, float look) {
			float x = Math.Abs(vx) > 0.4f ? vx : look;
			if (x != 0f) {
				Projectile.spriteDirection = x > 0f ? 1 : -1;
			}
		}

		/// <summary>The golem's arm: floats beside its owner (on the target's side when it has one), easing onto the target, a laser
		/// from its palm every <see cref="GolemCycle"/> ticks once it is on it; with nothing to aim at it points ahead the way its
		/// owner faces (<see cref="GolemIdleAim"/>), eased like its aiming (0.22.0: it used to hang straight down).</summary>
		private void UpdateGolem(Player owner, NPC target, bool isOwner) {
			Projectile.friendly = false;
			float side = target != null ? Math.Sign(target.Center.X - owner.Center.X) : -owner.direction;
			if (side == 0f) {
				side = -owner.direction;
			}
			float bob = MathF.Sin(Main.GlobalTimeWrappedHourly * 1.6f + Index) * 4f;
			float height = target != null ? GolemHeight : GolemIdleHeight;
			float guard = target != null ? GolemGuard : GolemIdleGuard;
			Vector2 spot = owner.Center + new Vector2(side * (guard + Slot(owner) * IdleGap), height + bob);
			MoveTo(spot, GolemSpeed, 0.1f);
			if (target == null) {
				Face(0f, owner.direction);                                    // owner.direction is synced: every client agrees
				aim += MathHelper.Clamp((GolemIdleAim - aim) * GolemFollow, -GolemTurn, GolemTurn);
				Cycle = 0f;
				return;
			}
			Face(0f, target.Center.X - Projectile.Center.X);
			Vector2 shoulder = Shoulder();
			Vector2 v = target.Center - shoulder;
			float goal = MathHelper.Clamp((float)Math.Atan2(v.Y, Math.Abs(v.X)), MathHelper.ToRadians(Golem.ArmMinDegrees),
				MathHelper.ToRadians(Golem.ArmMinDegrees + (Golem.ArmFrames - 1) * Golem.ArmStepDegrees));
			if (float.IsFinite(goal)) {
				aim += MathHelper.Clamp((goal - aim) * GolemFollow, -GolemTurn, GolemTurn);
			}
			Cycle = Math.Min(Cycle + 1f, GolemCycle);
			if (!isOwner || Cycle < GolemCycle || Math.Abs(goal - aim) >= GolemAimError) {
				return;
			}
			Vector2 palm = shoulder + Aim() * Golem.PalmReach;
			Vector2 toTarget = target.Center - palm;
			float distance = toTarget.Length();
			if (!float.IsFinite(distance) || distance > JadeRay.MaxLength
				|| !Collision.CanHitLine(palm, 1, 1, target.position, target.width, target.height)) {
				return;
			}
			Vector2 direction = toTarget.SafeNormalize(Aim());
			float length = JadeRay.RayLength(palm, direction, Math.Max(16f, distance + 8f));
			Cycle = 0f;
			Projectile.netUpdate = true;
			if (length > 1f && SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), palm, Vector2.Zero, ModContent.ProjectileType<JadeSpiritLaser>(),
				Projectile.damage, Projectile.knockBack, out Projectile ray, Projectile.owner, ai0: direction.ToRotation(), ai1: length)) {
				ray.CritChance = Projectile.CritChance;
			}
		}

		/// <summary>The arm's shoulder: the spirit's centre (it floats there).</summary>
		private Vector2 Shoulder() => Projectile.Center;

		/// <summary>Where the arm sheet's cell origin goes (the golem's hip point, which the sheet is drawn from) so that its
		/// shoulder lands on <see cref="Shoulder"/>.</summary>
		private Vector2 Anchor => Shoulder() - new Vector2(Golem.ShoulderX * -Projectile.spriteDirection, Golem.ShoulderY);

		private Vector2 Aim() => new(Projectile.spriteDirection * MathF.Cos(aim), MathF.Sin(aim));

		/// <summary>The loong: its head turns at most <see cref="LoongTurn"/> a tick towards its target (so it overshoots and
		/// loops back through it, weaving) or, idle, towards a point circling over its owner; its segments follow the head
		/// <see cref="LoongSpacing"/> px apart (each pulled after the one before, as vanilla's worms).</summary>
		private void UpdateLoong(Player owner, NPC target) {
			Projectile.friendly = target != null;
			if (!segmentsReady) {
				LayOutSegments();
			}
			float t = Main.GlobalTimeWrappedHourly;
			Vector2 goal = target != null ? target.Center
				: owner.Center + new Vector2(MathF.Cos(t * 1.8f + Index * 2f) * 140f, -110f + MathF.Sin(t * 3.6f + Index) * 30f);
			float speed = target != null ? LoongSpeed : LoongIdleSpeed;
			float turn = target != null ? LoongTurn : LoongIdleTurn;
			Vector2 heading = Projectile.velocity.SafeNormalize(new Vector2(owner.direction, 0f));
			Vector2 wanted = (goal - Projectile.Center).SafeNormalize(heading);
			float current = heading.ToRotation();
			float delta = MathHelper.WrapAngle(wanted.ToRotation() - current);
			float angle = current + MathHelper.Clamp(delta, -turn, turn);
			float pace = MathHelper.Lerp(Projectile.velocity.Length(), speed, 0.08f);
			Projectile.velocity = angle.ToRotationVector2() * Math.Max(pace, 2f);
			Projectile.spriteDirection = Projectile.velocity.X >= 0f ? 1 : -1;
			FollowSegments(Projectile.Center + Projectile.velocity);
		}

		private void LayOutSegments() {
			Vector2 back = -Projectile.velocity.SafeNormalize(Vector2.UnitX);
			for (int k = 0; k < LoongSegments; k++) {
				segments[k] = Projectile.Center + back * (LoongNeck + LoongSpacing * k);
			}
			segmentsReady = true;
		}

		/// <summary>Segment 0 is the head (where the projectile will be after this tick's move); each after it keeps
		/// <see cref="LoongSpacing"/> from the one in front.</summary>
		private void FollowSegments(Vector2 head) {
			segments[0] = head - Projectile.velocity.SafeNormalize(Vector2.UnitX) * LoongNeck;
			for (int k = 1; k < LoongSegments; k++) {
				Vector2 d = segments[k] - segments[k - 1];
				float length = d.Length();
				segments[k] = length > 0.01f ? segments[k - 1] + d / length * LoongSpacing : segments[k - 1] - Vector2.UnitX * LoongSpacing;
				if (!MathSafety.IsFinite(segments[k])) {
					segmentsReady = false;
					return;
				}
			}
		}

		/// <summary>
		/// The behemoth (0.34.0, user: "a jade construct that shoots a constant powerfull jade laser beam at enemies in range (1 screen
		/// of range, increases a bit when the laser is already locked), after 5 seconds of continuous laser it has to stop for 1.5
		/// seconds to recharge"). Awake, it drops from its coin to the ground and lands; from where it
		/// stands it turns to its target and works its cycle (<c>ai[2]</c>, synced as each phase starts): a brace of <see
		/// cref="BehemothBrace"/> ticks, its lens' beam held for <see cref="BehemothFire"/>, a recharge of <see
		/// cref="BehemothRecharge"/>, again. The cycle runs only while it has a target and carries over from one target to the next
		/// (it starts afresh only when it turns back into its coin). The beam turns towards the target at most <see
		/// cref="BehemothTurn"/> a tick and runs to the first solid block, at most <see cref="BehemothLockRange"/>, every side alike;
		/// it hits every enemy along it (<see cref="Colliding"/>). Too far from its owner (<see cref="Leashed"/>) it turns back into
		/// its coin, which follows.
		/// <para>Since 0.93.0 it walks: while it recharges, and between two targets, it treads back to its post behind its owner if they have moved on (<see cref="Walk"/>). Its body is <see
		/// cref="JadeBehemothRig"/>'s.</para>
		/// </summary>
		private void UpdateBehemoth(Player owner, NPC target, bool isOwner) {
			bool ground = Projectile.velocity.Y >= 0f && Collision.SolidCollision(Projectile.BottomLeft, Projectile.width, 4, true);
			if (!ground && landed && walking && Projectile.velocity.Y >= 0f && Stand(Projectile.Center.X, 0, 1, out float below)) {
				Projectile.position.Y = below - Projectile.height;            // down a step, not off it
				ground = true;
			}
			Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + BehemothGravity, BehemothMaxFall);
			float side = target != null ? Math.Sign(target.Center.X - owner.Center.X) : owner.direction;
			if (side == 0f) {
				side = owner.direction;
			}
			float post = LevelPost(owner.Center.X - side * (BehemothPost + Slot(owner) * BehemothPostGap), owner.Center.X);
			if (!ground) {
				// in the air (dropped from its coin): it steers for its post behind its owner, on the far side from the target, so it
				// never stands on them; more behemoths stand further back
				Projectile.velocity.X = MathHelper.Clamp((post - Projectile.Center.X) * 0.12f, -BehemothLeap, BehemothLeap);
				landed = walking = false;
				Projectile.friendly = false;
				beamLength = 0f;
				Embody(JadeBehemothRig.Mood.Rest, 0f);
				return;
			}
			bool idle = target == null || Cycle >= BehemothBrace + BehemothFire && Cycle < BehemothBrace + BehemothFire + BehemothRecharge - 12;
			Walk(post - Projectile.Center.X, idle);
			if (!landed) {
				landed = true;
				landTicks = BehemothLandTicks;
				if (!Main.dedServ) {
					Landed();
				}
			}
			if (landTicks > 0) {
				landTicks--;
			}
			if (target == null) {
				Projectile.friendly = false;                     // between targets: it holds its cycle and its heat
				beamLength = 0f;
				Face(0f, walking ? Projectile.velocity.X : owner.direction);
				Embody(JadeBehemothRig.Mood.Rest, 0f);
				return;
			}
			Face(0f, target.Center.X - Projectile.Center.X);
			beamFrom = Core();
			float goal = (target.Center - beamFrom).ToRotation();
			if (!float.IsFinite(beamAngle)) {
				beamAngle = goal;
			}
			if (float.IsFinite(goal)) {
				beamAngle = MathHelper.WrapAngle(beamAngle + MathHelper.Clamp(MathHelper.WrapAngle(goal - beamAngle), -BehemothTurn, BehemothTurn));
			}
			int span = BehemothBrace + BehemothFire + BehemothRecharge;
			float next = (Math.Clamp(Cycle, 0f, span - 1) + 1f) % span;
			if (isOwner && (next == 0f || next == BehemothBrace || next == BehemothBrace + BehemothFire)) {
				Projectile.netUpdate = true;                     // each phase's start reaches the others
			}
			Cycle = next;
			bool firing = Cycle >= BehemothBrace && Cycle < BehemothBrace + BehemothFire;
			beamLength = firing ? Mechanist.Weapons.DiamondCutterBeam.WallDistance(beamFrom, BeamDirection(), BehemothLockRange) : 0f;
			if (!float.IsFinite(beamLength)) {
				beamLength = 0f;
			}
			Projectile.friendly = firing && beamLength > 1f;
			if (firing) {
				Embody(JadeBehemothRig.Mood.Fire, (Cycle - BehemothBrace) / BehemothFire);
			}
			else if (Cycle < BehemothBrace) {
				Embody(JadeBehemothRig.Mood.Brace, Cycle / BehemothBrace);
			}
			else {
				Embody(JadeBehemothRig.Mood.Cool, (Cycle - BehemothBrace - BehemothFire) / BehemothRecharge);
			}
			if (!Main.dedServ) {
				BehemothEffects(beamFrom, firing);
			}
		}

		/// <summary>Its feet are on the ground: it has landed, or it is on its way back into its coin where it stood.</summary>
		private bool Stands => landed || !Awake && creatureShown && Collision.SolidCollision(Projectile.BottomLeft, Projectile.width, 4, true);

		/// <summary>The clients: a tick of its body.</summary>
		private void Embody(JadeBehemothRig.Mood mood, float t) {
			if (!Main.dedServ) {
				(rig ??= new JadeBehemothRig()).Tick(Projectile.Bottom, Projectile.velocity, Projectile.spriteDirection, Stands, mood, t, BehemothPitch());
			}
		}

		/// <summary>Whether there is ground to stand on at <paramref name="x"/>, <paramref name="up"/> blocks over its feet to <paramref name="down"/> under them, with room for it over that; <paramref name="top"/>:
		/// how high it is.</summary>
		private bool Stand(float x, int up, int down, out float top) {
			top = 0f;
			if (!SlamWave.Surface((int)(x / 16f), Projectile.Bottom.Y, up, down, out int row)) {
				return false;
			}
			top = row * 16f;
			return !Collision.SolidCollision(new Vector2(x - 8f, top - Projectile.height), 16, Projectile.height - 2);
		}

		/// <summary>On the ground, every side alike: <paramref name="off"/> px from its post it treads there while it is <paramref name="idle"/>, up steps of one block and down them, and stops at a wall and at
		/// the edge of anything deeper; else it stands.</summary>
		private void Walk(float off, bool idle) {
			int way = Math.Sign(off);
			float ahead = way > 0 ? Projectile.Right.X + 5f : Projectile.Left.X - 5f;
			walking = idle && landTicks <= 0 && Math.Abs(off) > (walking ? BehemothThere : BehemothStray) && Stand(ahead, 1, 1, out float top) && Stand(Projectile.Center.X, 0, 1, out _);
			if (!walking) {
				Projectile.velocity.X *= 0.8f;
				if (Math.Abs(Projectile.velocity.X) < 0.05f) {
					Projectile.velocity.X = 0f;
				}
				return;
			}
			Projectile.velocity.X = MathHelper.Clamp(Projectile.velocity.X + way * 0.2f, -BehemothWalk, BehemothWalk);
			Stand(ahead, 1, 1, out top);
			if (top < Projectile.Bottom.Y - 6f) {
				Projectile.position.Y = top - Projectile.height;                 // up the step before it
			}
		}

		private float postAt = float.NaN;
		private int postAge;

		/// <summary>The most level ground within six blocks of where it wants to stand (0.92.0, user: "verify if jade behemoth foot is actualy toutching the ground so it does not look disruptive"): its paws
		/// stand as wide apart as eight blocks, and over a step some would hang in the air. Rather than on top of <paramref name="owner"/> it stands uneven: its feet find the ground (0.93.0). Every side works it out
		/// alike, from the tiles.</summary>
		private float LevelPost(float want, float owner) {
			if (float.IsFinite(postAt) && postAge-- > 0 && Math.Abs(postAt - want) <= 7f * 16f) {
				return postAt;
			}
			postAge = 20;
			postAt = want;
			float best = float.MaxValue;
			for (int k = 0; k <= 12; k++) {
				int step = (k + 1) / 2 * ((k & 1) == 0 ? 1 : -1);                 // 0, -1, 1, -2, 2 ...
				float cost = Unevenness(want + step * 16f) * 6f + Math.Abs(step) + (Math.Abs(want + step * 16f - owner) < BehemothPost - 20f ? 14f : 0f);
				if (cost < best) {
					best = cost;
					postAt = want + step * 16f;
				}
			}
			return postAt;
		}

		/// <summary>How many blocks lie between the highest and the lowest ground under its four paws, if it came down at <paramref name="x"/>.</summary>
		private int Unevenness(float x) {
			int high = int.MaxValue, low = int.MinValue, from = (int)(Projectile.Bottom.Y / 16f) - 2;
			foreach (float foot in BehemothRig.Feet) {
				int column = (int)((x + foot * Projectile.spriteDirection) / 16f), row = from;
				for (; row < from + 40; row++) {
					if (!TileSafety.TryGetTile(column, row, out Tile tile) || tile.HasUnactuatedTile && Main.tileSolid[tile.TileType]) {
						break;
					}
				}
				high = Math.Min(high, row);
				low = Math.Max(low, row);
			}
			return low - high;
		}

		/// <summary>Its place among its owner's spirits of its own form (0 the first), for spacing them: its number, or with Jade
		/// Menagerie (where the forms take turns) its number over the stages.</summary>
		private int Slot(Player owner) => Menagerie(owner) ? Index / Math.Max(1, StagesFor(owner)) : Index;

		/// <summary>Farther from its owner than its leash: the behemoth goes back to its coin.</summary>
		private bool Leashed(Player owner) => Math.Abs(owner.Center.X - Projectile.Center.X) > BehemothLeashX
			|| Math.Abs(owner.Center.Y - Projectile.Center.Y) > BehemothLeashY;

		/// <summary>How far up its mask looks, degrees: along its beam, or straight ahead.</summary>
		private float BehemothPitch() {
			if (TargetIndex < 0 || !float.IsFinite(beamAngle)) {
				return 0f;
			}
			return JadeBehemothRig.Within(MathHelper.ToDegrees(MathF.Atan2(-MathF.Sin(beamAngle), MathF.Cos(beamAngle) * Projectile.spriteDirection)));
		}

		/// <summary>The behemoth's lens, where its beam starts; its middle while the lens is in a wall or behind one, so that a wall at its nose costs it nothing.</summary>
		private Vector2 Core() {
			Vector2 lens = JadeBehemothRig.Lens(BehemothPitch()), at = Projectile.Bottom + new Vector2(lens.X * Projectile.spriteDirection, -lens.Y), middle = new(Projectile.Center.X, Projectile.Top.Y + 8f);
			return Collision.CanHitLine(middle, 1, 1, at, 1, 1) ? at : middle;
		}

		private Vector2 BeamDirection() {
			float angle = float.IsFinite(beamAngle) ? beamAngle : Projectile.spriteDirection == 1 ? 0f : MathHelper.Pi;
			return angle.ToRotationVector2();
		}

		/// <summary>Clients: the landing's thud and dust.</summary>
		private void Landed() {
			SoundEngine.PlaySound(SoundID.DD2_MonkStaffGroundImpact with { Pitch = -0.5f, Volume = 0.6f, MaxInstances = 2 }, Projectile.Bottom);
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int k = 0; k < 10; k++) {
				if (SafeSpawn.TryNewDust(Projectile.BottomLeft - new Vector2(8f, 6f), Projectile.width + 16, 6, DustID.Smoke, out Dust d, 0f, 0f, 120)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-2.5f, 2.5f), -Main.rand.NextFloat(0.3f, 1.4f));
					d.noGravity = true;
				}
			}
		}

		/// <summary>Clients: the beam's crack as it fires, its hum and light, the motes where it ends; the recharge's hiss and steam
		/// off its crystals.</summary>
		private void BehemothEffects(Vector2 core, bool firing) {
			int c = (int)Cycle;
			if (c == BehemothBrace) {
				SoundEngine.PlaySound(SoundID.Item12 with { Pitch = -0.35f, Volume = 0.7f, MaxInstances = 3 }, core);
			}
			if (firing && beamLength > 1f) {
				Vector2 dir = BeamDirection();
				LaserShaderSystem.AddBeamLight(core, dir, beamLength, new Vector3(0.2f, 0.62f, 0.38f), 12);
				if ((c - BehemothBrace) % BehemothHumTicks == 0) {
					SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.2f, Volume = 0.45f, MaxInstances = 2 }, core);
				}
				if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(core + dir * beamLength - new Vector2(4f), 8, 8, DustID.GemEmerald, out Dust mote)) {
					mote.noGravity = true;
					mote.velocity = Main.rand.NextVector2Circular(1.6f, 1.6f);
					mote.scale = 0.9f;
				}
				return;
			}
			int r = c - BehemothBrace - BehemothFire;
			if (r == 0) {
				SoundEngine.PlaySound(SoundID.Item13 with { Pitch = -0.4f, Volume = 0.5f, MaxInstances = 2 }, core);
			}
			if (r >= 0 && r < 48 && r % 3 == 0 && rig != null && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(rig.StoneTop(r / 3 % BehemothRig.Stones) - new Vector2(6f, 2f), 12, 8, DustID.Smoke, out Dust steam, 0f, -1.6f, 130, default, 1.3f)) {
					steam.noGravity = true;
				}
			}
		}

		/// <summary>The loong bites with its whole body: the head's hitbox or any segment within <see cref="LoongBite"/>; the behemoth
		/// hits along its beam.</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (CurrentForm == Form.Behemoth) {
				if (!BeamOn) {
					return false;
				}
				return SwingPose.CapsuleHitsRect(beamFrom, beamFrom + BeamDirection() * beamLength, BehemothBeamRadius, targetHitbox);   // along its beam
			}
			if (Projectile.tileCollide) {
				return projHitbox.Intersects(targetHitbox)
					&& Collision.CanHit(Projectile.Center, 1, 1, targetHitbox.TopLeft(), targetHitbox.Width, targetHitbox.Height);
			}
			if (CurrentForm != Form.Loong || !segmentsReady) {
				return null;
			}
			if (projHitbox.Intersects(targetHitbox)) {
				return true;
			}
			for (int k = 1; k < LoongSegments; k++) {
				Vector2 nearest = Vector2.Clamp(segments[k], targetHitbox.TopLeft(), targetHitbox.BottomRight());
				if (Vector2.DistanceSquared(nearest, segments[k]) < LoongBite * LoongBite) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Summon damage skips vanilla's crit roll: rolled here on the owner's client, as the Mice-bot; Green Target.</summary>
		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (CurrentForm == Form.Beetle) {
				modifiers.Knockback *= BeetleKnockbackMultiplier;
			}
			if (!Projectile.DamageType.UseStandardCritCalcs && Main.rand.Next(100) < Projectile.CritChance) {   // a Builder's (Mechanist damage) is rolled by vanilla
				modifiers.SetCrit();
			}
			GreenTarget(Main.player[Projectile.owner], target, ref modifiers);
		}

		/// <summary>The owner (vanilla works out a minion's hits there): the loong heals on enemies turned to jade; the behemoth's beam
		/// lays the curse on its first hit of an enemy and every <see cref="BehemothCurseEvery"/>rd after (as the Jade Refractor's).</summary>
		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			if (CurrentForm == Form.Loong) {
				if (Projectile.owner == Main.myPlayer && !owner.dead && Gems.JadeCurseNPC.Petrified(target) && RealEnemy(target)) {
					owner.Heal(HitEffects.Times(Projectile, target, LoongHeal));   // a fixed heal: a doubled hit heals twice (0.44.0)
				}
				return;
			}
			if (CurrentForm != Form.Behemoth || target.whoAmI < 0 || target.whoAmI >= Main.maxNPCs) {
				return;
			}
			curseHits ??= new byte[Main.maxNPCs];
			int n = curseHits[target.whoAmI];
			curseHits[target.whoAmI] = (byte)((n + 1) % BehemothCurseEvery);
			if (n == 0) {
				Gems.JadeCurseNPC.Hit(target);
			}
		}

		/// <summary>A real enemy: not a statue spawn, a critter, a friendly NPC or a dummy.</summary>
		private static bool RealEnemy(NPC target) => !target.SpawnedFromStatue && !target.friendly && !target.CountsAsACritter
			&& !target.immortal && target.lifeMax > 5;

		// drawing

		public override bool PreDraw(ref Color lightColor) {
			if (burstLeft > 0) {
				burstLeft--;
			}
			if (!creatureShown) {
				DrawCoin(lightColor);
				DrawBurst();
				return false;
			}
			switch (CurrentForm) {
				case Form.Bat:
					DrawBat(lightColor);
					break;
				case Form.Beetle:
					DrawBeetle(lightColor);
					break;
				case Form.Golem:
					DrawGolem(lightColor);
					break;
				case Form.Loong:
					DrawLoong();
					break;
				case Form.Behemoth:
					DrawBehemoth(lightColor);
					break;
			}
			DrawBurst();
			return false;
		}

		/// <summary>The coin turning (its turn quickens as it spins up to change), lit where it is with a little of its own light.</summary>
		private void DrawCoin(Color light) {
			if (coin?.IsLoaded != true) {
				return;
			}
			int turn = Morph > 0f ? Math.Max(1, CoinTurnTicks - (int)Morph) : CoinTurnTicks;
			int frame = (int)((Main.GameUpdateCount / (uint)turn + (uint)(Index * 3)) % CoinFrames);
			Rectangle source = new(0, frame * (CoinCell + 2), CoinCell, CoinCell);
			if (source.Bottom > coin.Value.Height) {
				return;
			}
			Vector2 at = Snapped(Projectile.Center - Main.screenPosition - new Vector2(CoinCell / 2f));
			Main.EntitySpriteDraw(coin.Value, at, source, Color.Lerp(light, Color.White, 0.35f), 0f, Vector2.Zero, 1f, SpriteEffects.None);
		}

		/// <summary>The change's burst over whatever shows (full-bright), its five frames over <see cref="BurstTicks"/>.</summary>
		private void DrawBurst() {
			if (burstLeft <= 0 || burst?.IsLoaded != true) {
				return;
			}
			int frame = Math.Clamp((BurstTicks - burstLeft) * BurstFrames / BurstTicks, 0, BurstFrames - 1);
			Rectangle source = new(0, frame * (BurstCell + 2), BurstCell, BurstCell);
			if (source.Bottom > burst.Value.Height) {
				return;
			}
			Vector2 at = Snapped(Projectile.Center - Main.screenPosition - new Vector2(BurstCell / 2f));
			Main.EntitySpriteDraw(burst.Value, at, source, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
		}

		private static Vector2 Snapped(Vector2 v) => new(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y));

		/// <summary>Jadey's bat (left-facing art, mirrored when it faces right), its eyes' glow on top.</summary>
		private void DrawBat(Color light) {
			if (bat?.IsLoaded != true) {
				return;
			}
			int frame = (int)((Main.GameUpdateCount / BatFrameTicks + (uint)Projectile.whoAmI) % Bat.BatFrames);
			Rectangle source = new(0, frame * (Bat.BatHeight + 2), Bat.BatWidth, Bat.BatHeight);
			if (source.Bottom > bat.Value.Height) {
				return;
			}
			Vector2 at = Snapped(Projectile.Center - Main.screenPosition - new Vector2(Bat.BatWidth / 2f, Bat.BatHeight / 2f));
			SpriteEffects fx = Projectile.spriteDirection == 1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Main.EntitySpriteDraw(bat.Value, at, source, light, 0f, Vector2.Zero, 1f, fx);
			if (batGlow?.IsLoaded == true && source.Bottom <= batGlow.Value.Height) {
				Main.EntitySpriteDraw(batGlow.Value, at, source, new Color(255, 255, 255, 0), 0f, Vector2.Zero, 1f, fx);
			}
		}

		/// <summary>The jade beetle's three planes in a flight frame (faster wing beats while it rams), its rune glowing.</summary>
		private void DrawBeetle(Color light) {
			if (beetle?.IsLoaded != true) {
				return;
			}
			int flap = Projectile.friendly ? BeetleRamFlap : BeetleFlap;
			int frame = Beetle.Fly + (int)((Main.GameUpdateCount / (uint)flap + (uint)Projectile.whoAmI) % Beetle.FlyFrames);
			Vector2 anchor = Snapped(Projectile.Bottom - Main.screenPosition);
			bool flip = Projectile.spriteDirection == 1;          // the art faces left
			DepthLayers.DrawWalker(Main.spriteBatch, beetleFar?.Value, beetle.Value, beetleNear?.Value, frame, Beetle.CellWidth,
				Beetle.CellHeight, 2, Beetle.OriginX, Beetle.OriginY, anchor, light, flip, MaxParallax);
			if (beetleGlow?.IsLoaded == true) {
				DepthLayers.DrawCell(Main.spriteBatch, beetleGlow.Value, frame, 1, Beetle.CellWidth, Beetle.CellHeight, 2,
					Beetle.OriginX, Beetle.OriginY, anchor, 0, Color.White * (Projectile.friendly ? 1f : 0.65f), flip);
			}
		}

		/// <summary>
		/// The golem's arm alone: the arm sheet's frame nearest its aim (pointing ahead when idle), its runes glowing, and a
		/// soft jade light at the shoulder it floats from.
		/// </summary>
		private void DrawGolem(Color light) {
			if (golemArm?.IsLoaded != true) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			Vector2 anchor = Snapped(Anchor - Main.screenPosition);
			bool flip = Projectile.spriteDirection == 1;          // the art faces left
			int arm = Math.Clamp((int)Math.Round((MathHelper.ToDegrees(aim) - Golem.ArmMinDegrees) / Golem.ArmStepDegrees), 0, Golem.ArmFrames - 1);
			DepthLayers.DrawCell(sb, golemArm.Value, arm, Golem.ArmColumns, Golem.ArmCellWidth, Golem.ArmCellHeight, 2,
				Golem.ArmOriginX, Golem.ArmOriginY, anchor, 0, Color.Lerp(light, Color.White, 0.2f), flip);
			if (golemArmGlow?.IsLoaded == true) {
				DepthLayers.DrawCell(sb, golemArmGlow.Value, arm, Golem.ArmColumns, Golem.ArmCellWidth, Golem.ArmCellHeight, 2,
					Golem.ArmOriginX, Golem.ArmOriginY, anchor, 0, Color.White * 0.8f, flip);
			}
		}

		/// <summary>
		/// The behemoth: its stones, each with its own light on it (<see cref="JadeBehemothRig.Lay"/>), and over them its beam (or the charge's orb while it braces) out of the lens as it is drawn.
		/// </summary>
		private void DrawBehemoth(Color light) {
			if (behemoth?.IsLoaded != true || behemothGlow?.IsLoaded != true || rig == null) {
				return;
			}
			stones.Clear();
			rig.Lay(stones, Snapped(Projectile.Bottom - Main.screenPosition), light, behemoth.Value, behemothGlow.Value);
			foreach (DrawData stone in stones) {
				Main.EntitySpriteDraw(stone.texture, stone.position, stone.sourceRect, stone.color, 0f, stone.origin, stone.scale, stone.effect);
			}
			stones.Clear();
			Vector2 lens = Math.Abs(beamFrom.X - Projectile.Center.X) < 8f ? beamFrom : rig.LensAt;               // out of its middle while its nose is in a wall
			if (BeamOn) {
				DrawBehemothBeam(Snapped(lens - Main.screenPosition));
			}
			else if (landed && landTicks <= 0 && TargetIndex >= 0 && Cycle < BehemothBrace) {
				DrawBehemothCharge(Snapped(lens - Main.screenPosition));
			}
		}

		/// <summary>Concentrating jade focal orb centered on the glowing core face during <see cref="BehemothBrace"/>.</summary>
		private void DrawBehemothCharge(Vector2 coreScreen) {
			if (behemothSpark?.IsLoaded != true) {
				return;
			}
			float t = MathHelper.Clamp(Cycle / BehemothBrace, 0f, 1f);
			int stage = t < 0.5f ? BehemothRig.SparkCharge0 : BehemothRig.SparkCharge0 + 1;
			int size = BehemothRig.SparkSize;
			Rectangle source = new(0, stage * BehemothRig.SparkStride, size, size);
			if (source.Bottom <= behemothSpark.Value.Height) {
				Color colour = new Color(255, 255, 255, 0) * (0.35f + 0.65f * t);
				Main.EntitySpriteDraw(behemothSpark.Value, Snapped(coreScreen), source, colour, 0f, new Vector2(size / 2f), 1f, SpriteEffects.None);
			}
		}

		/// <summary>The behemoth's thick Fel-jade laser column, drawn from the exact centre of its glowing core face along its locked
		/// angle to where it ends, with core-aperture &amp; impact flares and a wide batched HLSL plasma aura.</summary>
		private void DrawBehemothBeam(Vector2 start) {
			Vector2 core = start + Main.screenPosition;
			Vector2 dir = BeamDirection();
			float rotation = dir.ToRotation();
			Color colour = new(255, 255, 255, 0);
			if (behemothBeam?.IsLoaded == true) {
				Texture2D tex = behemothBeam.Value;
				Vector2 origin = new(0f, BehemothRig.BeamHeight / 2f);
				int frames = BehemothRig.BeamFrames;
				int frame0 = (int)(Main.GameUpdateCount / (uint)BehemothRig.BeamFrameTicks);
				int piece = 0;
				for (float t = 0f; t < beamLength && piece < 96; t += BehemothRig.BeamSegmentLength, piece++) {
					int w = (int)Math.Min(BehemothRig.BeamSegmentLength, beamLength - t) & ~1;
					if (w < 2) {
						break;
					}
					int f = ((frame0 - piece) % frames + frames) % frames;
					Rectangle source = new(0, f * BehemothRig.BeamStride, w, BehemothRig.BeamHeight);
					if (source.Bottom > tex.Height) {
						break;
					}
					Main.EntitySpriteDraw(tex, start + dir * t, source, colour, rotation, origin, 1f, SpriteEffects.None);
				}
			}
			if (behemothSpark?.IsLoaded == true) {
				int size = BehemothRig.SparkSize;
				int sf = (int)(Main.GameUpdateCount / (uint)BehemothRig.SparkFrameTicks) % BehemothRig.SparkFrames;
				Rectangle source = new(0, sf * BehemothRig.SparkStride, size, size);
				if (source.Bottom <= behemothSpark.Value.Height) {
					Vector2 o = new(size / 2f);
					Main.EntitySpriteDraw(behemothSpark.Value, Snapped(start), source, colour * 0.78f, 0f, o, 1f, SpriteEffects.None);
					Main.EntitySpriteDraw(behemothSpark.Value, Snapped(start + dir * beamLength), source, colour, 0f, o, 1f, SpriteEffects.None);
				}
			}
			LaserShaderSystem.QueueBeam(core, core + dir * beamLength, new Color(92, 244, 108), 68f, 1f);
		}

		/// <summary>The loong (drawn anew in 0.92.0, user: "improve jade loong design so it looks more like a jade chinese dragon (like terraria wyverns but smaler)"): from the flame at the end of its tail to
		/// its head, each piece the pre-rendered one for the way it lies and laid on the one behind it, so they read as one body. It swims: a wave runs down it, wider towards the tail. Its legs paddle, and
		/// its jaws are open while it is at somebody.</summary>
		private void DrawLoong() {
			if (loong?.IsLoaded != true || loongHead?.IsLoaded != true || !segmentsReady) {
				return;
			}
			float swim = (Main.GameUpdateCount % 100000) * 0.17f + Index * 2f;
			Vector2 before = segments[0] + Projectile.velocity;                    // the place in front of the piece, on the line it was led along
			for (int k = 0; k < LoongSegments; k++) {
				Vector2 way = (before - segments[k]).SafeNormalize(Vector2.UnitX);
				before = segments[k];
				swum[k] = segments[k] + new Vector2(-way.Y, way.X) * (MathF.Sin(swim - k * 0.72f) * LoongSway * Math.Min(1f, k / 5f));
			}
			for (int k = LoongSegments - 1; k >= 0; k--) {
				Vector2 at = swum[k], forward = k == 0 ? Projectile.velocity : swum[k - 1] - swum[k];
				int heading = (int)Math.Round(forward.ToRotation() / MathHelper.TwoPi * Loong.Headings);
				heading = (heading % Loong.Headings + Loong.Headings) % Loong.Headings;
				Point tile = at.ToTileCoordinates();
				Color light = TileSafety.InWorld(tile.X, tile.Y, 0) ? Lighting.GetColor(tile.X, tile.Y) : Color.White;
				if (k > 0) {
					int row = Loong.Row[k] + (k is Loong.Fore or Loong.Hind ? (int)(Main.GameUpdateCount / 7 + (k == Loong.Hind ? 2 : 0)) % Loong.Strokes : 0);
					Rectangle piece = new(heading * Loong.Stride, row * Loong.Stride, Loong.Cell, Loong.Cell);
					Main.EntitySpriteDraw(loong.Value, Snapped(at - Main.screenPosition - new Vector2(Loong.Cell / 2f)), piece, light, 0f, Vector2.Zero, 1f, SpriteEffects.None);
					continue;
				}
				bool bites = TargetIndex >= 0 && TargetIndex < Main.maxNPCs && Vector2.DistanceSquared(Main.npc[TargetIndex].Center, at) < 150f * 150f;
				int line = (bites ? Loong.Headings / Loong.HeadColumns : 0) + heading / Loong.HeadColumns;
				Rectangle head = new(heading % Loong.HeadColumns * Loong.HeadStride, line * Loong.HeadStride, Loong.HeadCell, Loong.HeadCell);
				Vector2 draw = Snapped(at - Main.screenPosition - new Vector2(Loong.HeadCell / 2f));
				Main.EntitySpriteDraw(loongHead.Value, draw, head, light, 0f, Vector2.Zero, 1f, SpriteEffects.None);
				if (loongGlow?.IsLoaded == true) {
					Main.EntitySpriteDraw(loongGlow.Value, draw, head, new Color(255, 255, 255, 0), 0f, Vector2.Zero, 1f, SpriteEffects.None);
				}
			}
		}
	}

	/// <summary>The arm's shot uses the Jade Ray's geometry and visuals, deals summon damage, and can hit one NPC.</summary>
	public class JadeSpiritLaser : JadeRay
	{
		public override string Texture => "Cogpunk/Content/Coghaven/Projectiles/JadeRay";
		private bool CanStrike => Age < HitTicks && Projectile.ai[2] == 0f;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.RollsOwnCrit[Type] = true;
			ProjectileID.Sets.MinionShot[Type] = true;
		}

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.hostile = false;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Summon;
		}

		public override bool CanHitPlayer(Player target) => false;
		public override bool CanHitPvp(Player target) => false;

		public override bool? CanDamage() => CanStrike ? null : false;
		public override bool? CanHitNPC(NPC target) => CanStrike ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) =>
			base.Colliding(projHitbox, targetHitbox) == true
			&& Collision.CanHitLine(Start, 1, 1, targetHitbox.TopLeft(), targetHitbox.Width, targetHitbox.Height);

		/// <summary>The crit rolled as the spirit's; Green Target as the spirit's (0.19.0).</summary>
		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (!Projectile.DamageType.UseStandardCritCalcs && Main.rand.Next(100) < Projectile.CritChance) {   // a Builder's (Mechanist damage) is rolled by vanilla
				modifiers.SetCrit();
			}
			JadeSpirit.GreenTarget(Main.player[Projectile.owner], target, ref modifiers);
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			// Keep the visual tail after the shot spends its hit.
			Projectile.ai[2] = 1f;
			Projectile.netUpdate = true;
		}
	}
}
