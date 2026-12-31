using System;
using System.IO;
using Cogpunk.Content.Bosses.Jadey.Items;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Coghaven.Generation;
using Cogpunk.Content.Gems.Buffs;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Jadey.JadeyRigData;

namespace Cogpunk.Content.Bosses.Jadey
{
	/// <summary>
	/// Jadey, a Molda-Jade, Coghaven's boss: card); no natural spawns near her; DPS targeting with a switch every 5
	/// s; she is floaty (<see cref="Floaty"/>): a target that fights in melee gets her close, within the Blade of
	/// Grass's reach. Her hitbox is her cushion, body and head from the art (<see cref="R.BodyTop"/>).</para>
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer; <c>ai[2]</c>/<c>ai[3]</c> the vault's top-left tile (her
	/// home: the arena is reckoned from it); the clocks, the last attack, the heal cooldown and the locked aim in
	/// <see cref="SendExtraAI"/>. Every spawn through <see cref="Core.Safety.SafeSpawn"/>, minions capped, scans
	/// bounded and bounds-checked.</para>
	/// </summary>
	[AutoloadBossHead]
	public partial class Jadey : BossNPC
	{
		public enum Phase { Intro, Idle, Whip, Zone, Channel, Laser, Leave, Dying, Statue }

		public const int ExpertLife = 17325;                                 // 0.91.0 (user: "increase life and damage of all post skeletron bosses by 5%"): 16500, and her darts 100, her lasers 32 before
		public const float LifePerExtraPlayer = 0.35f;
		public const int BaseDefense = 16;
		public const int DartDamage = 106, LaserDamage = 34;                 // "high damage", "small damage" (Expert)

		// the cadence
		public const int AttackInterval = 120;
		public const int MinIdle = 16;
		/// <summary>The same while she has more than half of her life (0.101.0, user, 2026-12-31: "increase down time for jadey a bit, while above half health"): two thirds of a second more rest after each attack.</summary>
		public const int CalmInterval = 160, CalmMinIdle = 50;
		public const int CoinInterval = 240;
		public const int MaxMinions = 6;
		public const int FlickTicks = 18;                                   // the far paw's flick (6 frames x 3)

		// the attacks
		public const int WhipAimLockTick = 24;
		public const int SpinTicks = 42;
		public const int WhipTicks = 108;
		public const float LeadMax = 12f * 16f;                             // the most it leads a running target
		public const int ZoneTicks = Projectiles.JadePetrifyZone.SnapTick + 18;
		public const int ZoneGroundScan = 24;
		public const int ChannelTicks = 72, ChannelRecover = 18;
		public const int MinMinionsToChannel = 3;
		public const float HealFraction = 0.15f;
		public const int HealCooldown = 900;
		public const int LaserAim = 30, LaserGap = 18, LaserShots = 3;
		public const int LaserLockTicks = 13;
		public const int LaserTicks = LaserAim + LaserGap * (LaserShots - 1) + 18;

		// the float
		public const float HoverX = 15f * 16f, HoverY = 6f * 16f;
		// the drift: px either way of her hover spot, at range and in her melee hover
		public const float SwayX = 3f * 16f, BobY = 20f, MeleeSwayX = 12f, MeleeBobY = 8f;
		public const float HoverSpeed = 5f, AttackSpeed = 2f, HoverAccel = 0.08f, HoverApproach = 0.06f;
		// the Blade of Grass's reach (BossNPC rule); she eases in over BossNPC.MeleeBlendTicks and tracks at BossNPC.MeleeTrackSpeed
		public const float MeleeGap = 14f, MeleeLift = 6f;
		public const float ArenaMarginX = 3f * 16f, ArenaMarginTop = 2f * 16f, ArenaMarginBottom = 1f * 16f;
		public const float WallRoomShare = 0.5f, SideSwitchMargin = 16f;

		// intro, leaving, death
		public const int IntroTicks = 150, TitleTick = 50, TitleHoldTicks = 140;
		public const int LeaveTicks = 50;
		public const int DeathTicks = 240, ShatterTick = 196;
		public const int CameraEaseTicks = 30;
		public const float CameraLockRange = 120f * 16f;
		public const int CheckInterval = 30, LeaveGrace = 60;
		public const float StatueStep = 0.2f;
		public const int StatueCount = 4;                                   // at 80, 60, 40 and 20% of her life
		public const int StatueCoins = 3, StatueCoinGap = 12;
		public const int PetrifyAt = 42, PetrifyTurnTicks = 20;            // she turns to jade once the third coin is away
		public const int StatueTicks = 480;
		public const int StatueMinionGrace = 110;                           // the coins land and hatch before "every minion is killed" counts
		public const int StatueCrackWarn = 30;                              // cracks show for the last 0.5 s of a statue that times out
		public const int StatueMinionCap = 12;                              // her minions at most, statue coins included
		public const float FightRange = 260f * 16f;                         // spans all of Coghaven (220 tiles wide + sky height)

		private static LocalizedText epithet;

		public Phase CurrentPhase => (Phase)State;
		private bool Calm => NPC.life > NPC.lifeMax / 2;
		private int HomeX => (int)NPC.ai[2];
		private int HomeY => (int)NPC.ai[3];
		public bool HasHome => HomeX > 0 && HomeY > 0;

		// synced (SendExtraAI)
		private int attackClock, coinClock = CoinInterval - 60, healCooldown, flickTick = -1;
		private byte lastAttack = 255, nextKind, statuesDone;
		private Vector2 aim;
		// the server's own
		private int absentTicks;
		private bool playerScaled;

		protected override int DyingState => (int)Phase.Dying;
		protected override int DeathAnimationTicks => DeathTicks;
		protected override int DefeatCardTick => ShatterTick + 8;
		public override bool Floaty => true;

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.MPAllowedEnemies[Type] = true;
			NPCID.Sets.BossBestiaryPriority.Add(Type);
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<JadeCurse>()] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<JadePetrified>()] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<JadeWard>()] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.52f,
				PortraitScale = 0.65f,
				PortraitPositionYOverride = 24f,
			});
			epithet = this.GetLocalization("Epithet");
			LoadVisuals();
		}

		public override void Unload() {
			epithet = null;
			UnloadVisuals();
		}

		public override void SetDefaults() {
			NPC.BossBar = ModContent.GetInstance<BossBars.JadeyBossBar>();          // 0.47.0: Cogpunk's boss bar in its colours
			NPC.width = HitboxWidth;
			NPC.height = HitboxHeight;
			NPC.lifeMax = ExpertStats.Base(ExpertLife);
			NPC.defense = BaseDefense;
			NPC.damage = 0;
			NPC.knockBackResist = 0f;
			NPC.HitSound = SoundID.NPCHit5;
			NPC.DeathSound = null;                            // the statue's burst is her death sound (Visuals)
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.boss = true;
			NPC.npcSlots = 10f;
			NPC.aiStyle = -1;
			NPC.value = Item.buyPrice(gold: 6);
			NPC.SpawnWithHigherTime(30);
			if (!Main.dedServ) {
				Music = MusicID.QueenSlime;
			}
		}

		/// <summary>Her hitbox: the cushion, the body and the head (the art's box, a little inside the cushion's tassels).</summary>
		public const int HitboxWidth = R.BodyRight - R.BodyLeft, HitboxHeight = -R.BodyTop - 2;
		                                                                                          // the arms out at her sides)

		/// <summary>Expert lands exactly on <see cref="ExpertLife"/>; Master keeps vanilla's boss adjustment; +35% per extra player.</summary>
		public override void ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment) {
			NPC.lifeMax = (int)Math.Round(ExpertStats.Snap(NPC.lifeMax, ExpertLife) * bossAdjustment * PlayerFactor(numPlayers));
			NPC.damage = 0;
			playerScaled = true;
		}

		public static float PlayerFactor(int players) => 1f + LifePerExtraPlayer * Math.Max(0, players - 1);

		public override void OnSpawn(IEntitySource source) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			// Guard against external/cheat spawns outside the Jade Vault: bind to the vault if a player is inside it, else refuse.
			if (!HasHome) {
				if (JadeySummon.TryFindWorldVault(out int vx, out int vy)) {
					bool someoneInVault = false;
					foreach (Player p in Main.ActivePlayers) {
						if (!p.dead && JadeySummon.InVault(p, vx, vy)) {
							someoneInVault = true;
							break;
						}
					}
					if (!someoneInVault) {
						NPC.active = false;
						return;
					}
					NPC.ai[2] = vx;
					NPC.ai[3] = vy;
					Rectangle hall = ArenaFor(vx, vy);
					NPC.Center = hall.Center.ToVector2();
				}
				else {
					NPC.active = false;
					return;
				}
			}
			if (!playerScaled) {
				int players = Math.Max(1, NPC.GetActivePlayerCount());
				NPC.lifeMax = (int)Math.Round(NPC.lifeMax * PlayerFactor(players));
				NPC.life = NPC.lifeMax;
				playerScaled = true;
			}
			NPC.velocity = Vector2.Zero;
			FaceTarget();
			NPC.netUpdate = true;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
			writer.Write(NPC.life >= NPC.lifeMax);
			writer.Write((short)Math.Clamp(attackClock, short.MinValue, short.MaxValue));
			writer.Write((short)Math.Clamp(coinClock, short.MinValue, short.MaxValue));
			writer.Write((short)Math.Clamp(healCooldown, 0, short.MaxValue));
			writer.Write((short)Math.Clamp(flickTick, -1, short.MaxValue));
			writer.Write(lastAttack);
			writer.Write(nextKind);
			writer.Write(aim.X);
			writer.Write(aim.Y);
			writer.Write(statuesDone);
			WriteDrift(writer);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int lifeMax = reader.ReadInt32();
			bool full = reader.ReadBoolean();
			attackClock = reader.ReadInt16();
			coinClock = reader.ReadInt16();
			healCooldown = reader.ReadInt16();
			flickTick = reader.ReadInt16();
			lastAttack = reader.ReadByte();
			nextKind = reader.ReadByte();
			float x = reader.ReadSingle(), y = reader.ReadSingle();
			aim = float.IsFinite(x) && float.IsFinite(y) ? new Vector2(x, y) : Vector2.Zero;
			statuesDone = reader.ReadByte();
			ReadDrift(reader);
			if (lifeMax > 0 && lifeMax != NPC.lifeMax) {
				NPC.lifeMax = lifeMax;
				if (full) {
					NPC.life = lifeMax;
				}
			}
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				ModContent.GetInstance<CoghavenBiome>().ModBiomeBestiaryInfoElement,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		/// <summary>A bag per player in Expert/Master (vanilla <c>ItemDropRule.BossBag</c>), its contents in Classic.</summary>
		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<JadeyBag>()));
			npcLoot.Add(Manuals.ManualDrop.Of<Manuals.Items.JadeShaperManual>());
			LeadingConditionRule classic = new(new Conditions.NotExpert());
			JadeyLoot.AddClassic(classic);
			npcLoot.Add(classic);
		}

		public override void BossLoot(ref int potionType) {
			potionType = ItemID.HealingPotion;             // Coghaven's tier: before the Wall of Flesh
		}

		/// <summary>She never touches anyone.</summary>
		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		/// <summary>The vault unseals: the world flag (sent with the world data) and a line in the chat.</summary>
		public override void OnKill() {
			NPC.SetEventFlagCleared(ref JadeySystem.DownedFlag, -1);
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.NPCs.Jadey.VaultOpens"), new Color(140, 201, 176));
			}
			else if (Main.netMode == NetmodeID.SinglePlayer) {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.NPCs.Jadey.VaultOpens"), 140, 201, 176);
			}
		}

		public override void BossHeadSlot(ref int index) {
			if (Shattered || CurrentPhase == Phase.Leave) {
				index = -1;
			}
		}

		// The state machine (every side; only the server changes state)

		private bool Untouchable => CurrentPhase == Phase.Intro || CurrentPhase == Phase.Leave || CurrentPhase == Phase.Dying
			|| (CurrentPhase == Phase.Statue && Timer >= PetrifyAt);

		/// <summary>Turned to jade (the statue's hold): she takes no damage and doesn't move.</summary>
		public bool Petrified => CurrentPhase == Phase.Statue && Timer >= PetrifyAt;

		protected override void UpdateBoss() {
			JadeySystem.Track(NPC.whoAmI);
			NPC.dontTakeDamage = Untouchable;
			if (flickTick >= 0 && ++flickTick > FlickTicks) {
				flickTick = -1;
			}
			switch (CurrentPhase) {
				case Phase.Intro:
					NPC.velocity *= 0.9f;
					FaceTarget();
					if (IsAuthority && Timer >= IntroTicks) {
						if (EnsureTarget()) {
							attackClock = CalmInterval - 40;      // her first attack soon after the intro
							ChangeState((int)Phase.Idle);
						}
						else {
							ChangeState((int)Phase.Leave);
						}
					}
					break;
				case Phase.Idle:
					Float(HoverSpeed);
					if (IsAuthority && StatueDue()) {
						StartStatue();                            // between attacks: a 20% of her life has gone
					}
					else if (IsAuthority && attackClock >= (Calm ? CalmInterval : AttackInterval) && Timer >= (Calm ? CalmMinIdle : MinIdle)) {
						StartAttack();
					}
					break;
				case Phase.Statue:
					NPC.velocity *= Petrified ? 0.8f : 0.9f;
					if (!Petrified) {
						FaceTarget();
					}
					DoStatue();
					break;
				case Phase.Whip:
					if (Timer >= WhipAimLockTick && Timer <= SpinTicks) {
						NPC.velocity = Vector2.Zero;
					}
					else {
						Float(AttackSpeed);
					}
					DoWhip();
					break;
				case Phase.Zone:
					Float(AttackSpeed);
					DoZone();
					break;
				case Phase.Channel:
					NPC.velocity *= 0.9f;
					FaceTarget();
					DoChannel();
					break;
				case Phase.Laser:
					Float(AttackSpeed);
					DoLaser();
					break;
				case Phase.Leave:
					NPC.velocity *= 0.9f;
					NPC.velocity.Y -= 0.06f;
					NPC.alpha = Math.Min(255, (int)(Timer * 255f / LeaveTicks));
					if (IsAuthority && Timer >= LeaveTicks) {
						NPC.active = false;
						if (Main.netMode == NetmodeID.Server) {
							NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
						}
					}
					break;
				case Phase.Dying:
					NPC.velocity *= 0.85f;
					UpdateDeath();
					break;
				default:
					if (IsAuthority) {
						ChangeState((int)Phase.Idle);      // an unknown state from a newer version
					}
					break;
			}
			if (CurrentPhase != Phase.Intro && CurrentPhase != Phase.Leave && CurrentPhase != Phase.Dying) {
				if (CurrentPhase != Phase.Statue) {
					attackClock++;
					UpdateCoin();                                // the coin and the attacks wait while she is a statue
				}
				if (healCooldown > 0) {
					healCooldown--;
				}
				CheckFight();
				TickDrift();
			}
			KeepInArena();
			if (!Main.dedServ) {
				StateEffects();
			}
		}

		protected override void OnDeathStarted() {
			aim = Vector2.Zero;
			flickTick = -1;
			NPC.netUpdate = true;
		}

		// the float

		private void FaceTarget() {
			Player target = CurrentTarget;
			if (target != null && Math.Abs(target.Center.X - NPC.Center.X) > 8f) {
				NPC.direction = NPC.spriteDirection = target.Center.X > NPC.Center.X ? 1 : -1;
			}
		}

		/// <summary>
		/// Every side: she eases to her spot beside and above her target (close in, at a melee fighter's side), inside
		/// the vault; slower while attacking. The spot hangs round a point that follows her target with a lag and sways
		/// side to side and up and down, a little in her melee hover so she stays in a blade's reach. She slides into
		/// the melee hover over 1.5 s and tracks a melee fighter slowly.
		/// </summary>
		private void Float(float speed) {
			Player target = CurrentTarget;
			FaceTarget();
			if (target == null) {
				NPC.velocity *= 0.92f;
				return;
			}
			TickMeleeBlend(MeleeFocus.Of(target));
			Vector2 focus = FloatFocus(target);
			float side = NPC.Center.X < focus.X ? -1f : 1f;
			Vector2 near = new(focus.X + side * (target.width * 0.5f + MeleeGap + NPC.width * 0.5f + DriftSway * MeleeSwayX),
				focus.Y + target.height * 0.5f - MeleeLift - NPC.height * 0.5f + DriftBob * MeleeBobY);
			Vector2 far = focus + new Vector2(RoomySide(side, focus.X) * HoverX + DriftSway * SwayX, -HoverY + DriftBob * BobY);
			Vector2 spot = ClampToArena(Vector2.Lerp(far, near, MeleeAmount));
			FloatSteer(spot, speed, HoverApproach, HoverAccel);
			if (IsAuthority && (int)Timer % 45 == 0) {
				NPC.netUpdate = true;                             // a gentle correction for clients' drift
			}
		}

		/// <summary>The vault's hall in world px (the inside of the shell), reckoned from her home (the vault's top-left tile)
		/// and the blueprint's numbers; empty without a home.</summary>
		public Rectangle Arena => HasHome ? ArenaFor(HomeX, HomeY) : Rectangle.Empty;

		/// <summary>
		/// The hall of the vault whose chest's top-left tile is (<paramref name="homeX"/>, <paramref name="homeY"/>),
		/// in world px (the inside of the shell; also the Jade Incense's test, <see cref="JadeySummon"/>). Measured
		/// from the world: the first Vault Gearwork left and right of the chest along the row it stands on, and over
		/// it. Each wall is looked for at most <see cref="MaxWallScan"/> tiles away; a side not found (the shell broken
		/// by another mod) falls back to the blueprint's number. Remembered for the last home asked (the shell is
		/// unbreakable: it never changes in a world).
		/// </summary>
		public static Rectangle ArenaFor(int homeX, int homeY) {
			if (homeX == arenaHomeX && homeY == arenaHomeY && !arenaCache.IsEmpty) {
				return arenaCache;
			}
			int mid = (CoghavenBlueprints.VaultLeft + 1 + CoghavenBlueprints.VaultRight - 1) / 2;
			int chestTop = CoghavenBlueprints.VaultFloor - 2;
			int row = homeY + 1;                                 // the chest's lower row: the row things stand on
			int left = WallFrom(homeX - 1, row, -1, 0, homeX - (mid - (CoghavenBlueprints.VaultLeft + 1)) - 1) + 1;
			int right = WallFrom(homeX + 2, row, 1, 0, homeX + (CoghavenBlueprints.VaultRight - 1 - mid) + 1) - 1;
			int top = WallFrom(homeX - 2, homeY - 1, 0, -1, homeY - (chestTop - (CoghavenBlueprints.VaultTop + 1)) - 1) + 1;
			int bottom = homeY + 1;                              // the floor's row is homeY + 2: the hall ends over it
			arenaHomeX = homeX;
			arenaHomeY = homeY;
			arenaCache = new Rectangle(left * 16, top * 16, Math.Max(1, right - left + 1) * 16, Math.Max(1, bottom - top + 1) * 16);
			return arenaCache;
		}

		/// <summary>The farthest the vault's walls are looked for from her chest (the hall is 60 wide: 30 a side).</summary>
		public const int MaxWallScan = 48;
		private static int arenaHomeX = int.MinValue, arenaHomeY = int.MinValue;
		private static Rectangle arenaCache;

		/// <summary>
		/// The first Vault Gearwork tile from (<paramref name="x"/>, <paramref name="y"/>) stepping (<paramref
		/// name="dx"/>, <paramref name="dy"/>), its column (dx) or row (dy); <paramref name="fallback"/> when none is
		/// met.
		/// </summary>
		private static int WallFrom(int x, int y, int dx, int dy, int fallback) {
			int shell = ModContent.TileType<Coghaven.Tiles.VaultGearworkTile>();
			for (int k = 0; k < MaxWallScan; k++, x += dx, y += dy) {
				if (!TileSafety.TryGetTile(x, y, out Tile t)) {
					break;
				}
				if (t.HasTile && t.TileType == shell) {
					return dx != 0 ? x : y;
				}
			}
			return fallback;
		}

		/// <summary>A new world: the hall is measured again.</summary>
		public static void ForgetArena() {
			arenaHomeX = arenaHomeY = int.MinValue;
			arenaCache = Rectangle.Empty;
		}

		/// <summary>Her side of the focus, or the other one when the hall's wall leaves less than <see cref="WallRoomShare"/> of
		/// <see cref="HoverX"/> on hers and the other side has <see cref="SideSwitchMargin"/> px more room (no flip-flop in a narrow
		/// hall: the side is read from where she is, so once she has crossed, the roomier side is hers).</summary>
		private float RoomySide(float side, float focusX) {
			Rectangle a = Arena;
			if (a.IsEmpty) {
				return side;
			}
			float x0 = a.Left + ArenaMarginX + NPC.width * 0.5f, x1 = a.Right - ArenaMarginX - NPC.width * 0.5f;
			float room = side < 0f ? focusX - x0 : x1 - focusX;
			float other = side < 0f ? x1 - focusX : focusX - x0;
			return room < HoverX * WallRoomShare && other > room + SideSwitchMargin ? -side : side;
		}

		private Vector2 ClampToArena(Vector2 spot) {
			Rectangle a = Arena;
			if (a.IsEmpty) {
				return spot;
			}
			float x0 = a.Left + ArenaMarginX + NPC.width * 0.5f, x1 = a.Right - ArenaMarginX - NPC.width * 0.5f;
			float y0 = a.Top + ArenaMarginTop + NPC.height * 0.5f, y1 = a.Bottom - ArenaMarginBottom - NPC.height * 0.5f;
			return new Vector2(x0 < x1 ? MathHelper.Clamp(spot.X, x0, x1) : a.Center.X, y0 < y1 ? MathHelper.Clamp(spot.Y, y0, y1) : a.Center.Y);
		}

		/// <summary>She stays in the vault's hall (she floats through blocks: nothing else would keep her in).</summary>
		private void KeepInArena() {
			Rectangle a = Arena;
			if (a.IsEmpty || CurrentPhase == Phase.Leave) {
				return;
			}
			Vector2 next = NPC.Center + NPC.velocity;
			Vector2 inside = new(MathHelper.Clamp(next.X, a.Left + NPC.width * 0.5f, a.Right - NPC.width * 0.5f),
				MathHelper.Clamp(next.Y, a.Top + NPC.height * 0.5f, a.Bottom - NPC.height * 0.5f));
			if (inside != next) {
				NPC.velocity = inside - NPC.Center;
			}
		}

		// the fight's bounds

		/// <summary>Only a living player inside Coghaven (or within <see cref="FightRange"/> in a custom world without Coghaven)
		/// may be her target.</summary>
		protected override bool CanTarget(Player player) {
			if (player == null || !player.active || player.dead) {
				return false;
			}
			if (CoghavenSystem.Exists) {
				return CoghavenSystem.Contains(player.Center);
			}
			return Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange;
		}

		/// <summary>Server, every <see cref="CheckInterval"/> ticks: Jadey stays active as long as any living player remains
		/// anywhere in Coghaven, and despawns once all players leave Coghaven for <see cref="LeaveGrace"/> ticks.</summary>
		private void CheckFight() {
			if (!IsAuthority || (int)Timer % CheckInterval != 0) {
				return;
			}
			bool anyIn = false;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead) {
					continue;
				}
				if (CoghavenSystem.Exists ? CoghavenSystem.Contains(player.Center) : Vector2.DistanceSquared(player.Center, NPC.Center) <= FightRange * FightRange) {
					anyIn = true;
					break;
				}
			}
			absentTicks = anyIn ? 0 : absentTicks + CheckInterval;
			if (absentTicks >= LeaveGrace || (!anyIn && !EnsureTarget())) {
				absentTicks = 0;
				ChangeState((int)Phase.Leave);
			}
		}
	}
}
