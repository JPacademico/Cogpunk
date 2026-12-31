using System;
using Cogpunk.Content.MechArmy.Items;
using Cogpunk.Content.Elites;
using Cogpunk.Content.MechArmy;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Content.Underground.Projectiles;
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
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Underground.NPCs.BoombatRigData;

namespace Cogpunk.Content.Underground.NPCs
{
	/// <summary>
	/// Boombat: a rusted clockwork bat that carries a charge. It flies the way vanilla's Cave Bat does (decompiled 1.4.4
	/// <c>NPC.AI</c>, aiStyle 14, type 49): every tick it turns towards its target, accelerating twice by 0.1 px/tick
	/// sideways (to <see cref="SpeedX"/>) and 0.04 up or down (to <see cref="SpeedY"/>), braking at half rate when it
	/// reverses, so it swoops past and loops back; it bounces off walls at half speed, rises out of water, and after
	/// <see cref="StallTicks"/> ticks without a clear line to its target it wanders in vanilla's loop until it has one.
	/// The moment it touches a player it detonates (<see cref="BoombatBlast"/>: <see cref="BlastDamage"/> in Expert to
	/// every player within <see cref="BoombatBlast.Radius"/> px; no block is ever touched) and is gone. Its warning: the
	/// fuse spark on its head flares with a tick that speeds up as it closes in (every <see cref="TickSlowest"/> ticks at
	/// <see cref="TickRange"/>, every <see cref="TickFastest"/> point blank). Shot down first it only pops: no blast, and
	/// it drops its loot.
	/// <para>It spawns in the underground and cavern layers (<see cref="SpawnWeight"/>) and flies with the Mech Army
	/// (<see cref="MechArmyInvasion"/>'s roster); a detonation counts towards the invasion like a kill. A machine
	/// (<see cref="CogpunkSets.Mechanical"/>) the Annoy-o-tron's alarm hastens.</para>
	/// <para>D2: every side flies it from the synced state, as vanilla's bats; the server picks the target and decides the
	/// detonation. <c>ai[0]</c>/<c>ai[1]</c> state (one) and timer, <c>ai[2]</c> the stall count and <c>ai[3]</c> the
	/// wander clock (vanilla's <c>ai[1]</c> and <c>ai[2]</c>).</para>
	/// </summary>
	[LegacyName("Cogbat")]
	public class Boombat : GridWalkerNPC
	{
		public const int Life = 36, Defense = 4, BlastDamage = 44;
		public const float BlastKnockback = 6f;
		public const float KnockbackResist = 0.8f;
		public const int Width = 24, Height = 22;
		public const float SpeedX = 4f, AccelX = 0.1f, SpeedY = 1.5f, AccelY = 0.04f;
		public const int StallTicks = 200, StallReset = 1000, WanderHalf = 150, WanderLoop = 300;
		public const float WanderAccelX = 0.2f, WanderAccelY = 0.1f;
		public const int TouchMargin = 4;
		public const float TickRange = 24f * 16f;
		public const int TickSlowest = 42, TickFastest = 6, FlashTicks = 4;
		public const int FlapTicks = 4;
		public const float SpawnWeight = 0.08f;
		public const int CogOdds = 2;

		private static readonly SoundStyle Tick = new("Cogpunk/Assets/Sounds/MechArmy/BoombotBeep") {
			Volume = 0.3f,
			Pitch = 0.6f,
			MaxInstances = 4,
			SoundLimitBehavior = SoundLimitBehavior.ReplaceOldest,
		};
		private static readonly string[] GoreNames = { "Boombat_GoreWing", "Boombat_GoreHead", "Boombat_GoreCog" };
		private static Asset<Texture2D> glow;

		private int tickTimer;
		private int flash;

		private ref float Stall => ref NPC.ai[2];
		private ref float Wander => ref NPC.ai[3];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => null;
		protected override Asset<Texture2D> NearSheet => null;
		protected override Asset<Texture2D> GlowSheet => glow;

		/// <summary>The cell's bottom centre, under the body's centre (a flyer: no ground line to clip at).</summary>
		protected override Vector2 DrawAnchor => NPC.Center + new Vector2(0f, R.BelowCenter);

		/// <summary>The eyes and the fuse spark: steady, a flare on every tick of the warning.</summary>
		protected override float GlowStrength => flash > 0 ? 1f : 0.6f;

		protected override void LoadSheets() {
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Mechanical[Type] = true;
			CogpunkSets.SelfHasting[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			// No contact damage (the blast is its damage): vanilla would skip its mode scaling (decompiled NPC.ScaleStats).
			NPCID.Sets.NeedsExpertScaling[Type] = true;
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, 0, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.noGravity = true;
			NPC.npcSlots = 0.5f;                             // the Cave Bat's
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.value = 100f;                                // a little over the Cave Bat's 90
			NPC.aiStyle = -1;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Underground,
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Caverns,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			Player player = spawnInfo.Player;
			bool underground = player.ZoneDirtLayerHeight || player.ZoneRockLayerHeight;
			return underground && !player.ZoneDungeon && !player.ZoneLihzhardTemple && !player.ZoneGlowshroom && !spawnInfo.PlayerInTown
				&& !spawnInfo.Water ? SpawnWeight : 0f;
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<RustedCog>(), CogOdds, 1, 2));
			npcLoot.Add(RustedHook.Drop());
		}

		protected override void UpdateState() {
			Retarget();
			Player target = Target;
			if (target == null) {
				NPC.velocity.Y = Math.Max(NPC.velocity.Y - AccelY, -SpeedY);   // nothing to hunt: it flutters off
				NPC.EncourageDespawn(10);
				Face();
				return;
			}
			int dir = target.Center.X >= NPC.Center.X ? 1 : -1;
			int dirY = target.Center.Y >= NPC.Center.Y ? 1 : -1;
			NPC.direction = dir;
			NPC.directionY = dirY;
			Bounce();
			float haste = NPCHaste.FactorOf(NPC);
			if (NPC.wet) {
				if (NPC.velocity.Y > 0f) {
					NPC.velocity.Y *= 0.95f;
				}
				NPC.velocity.Y = Math.Max(NPC.velocity.Y - 0.5f, -4f);   // bats never go under water
			}
			// Vanilla applies the bat's steering twice a tick for its cave bats (the generic branch and its own).
			Steer(dir, dirY, haste);
			Steer(dir, dirY, haste);
			Stalled(target, haste);
			Face();
			if (IsAuthority && NPC.active) {
				CheckTouch();
			}
			if (!Main.dedServ && NPC.active) {
				Effects(target);
			}
		}

		/// <summary>Vanilla's wall bounce: half the speed back, and never a crawl away from the wall it hit.</summary>
		private void Bounce() {
			if (NPC.collideX) {
				NPC.velocity.X = NPC.oldVelocity.X * -0.5f;
				if (NPC.direction == -1 && NPC.velocity.X > 0f && NPC.velocity.X < 2f) {
					NPC.velocity.X = 2f;
				}
				if (NPC.direction == 1 && NPC.velocity.X < 0f && NPC.velocity.X > -2f) {
					NPC.velocity.X = -2f;
				}
			}
			if (NPC.collideY) {
				NPC.velocity.Y = NPC.oldVelocity.Y * -0.5f;
				if (NPC.velocity.Y > 0f && NPC.velocity.Y < 1f) {
					NPC.velocity.Y = 1f;
				}
				if (NPC.velocity.Y < 0f && NPC.velocity.Y > -1f) {
					NPC.velocity.Y = -1f;
				}
			}
		}

		/// <summary>One pass of vanilla's bat steering (decompiled, the generic bats' branch): towards the target, braking at
		/// half rate while it still flies the other way, capped.</summary>
		private void Steer(int dir, int dirY, float haste) {
			float maxX = SpeedX * haste, accX = AccelX * haste, maxY = SpeedY * haste, accY = AccelY * haste;
			ref Vector2 v = ref NPC.velocity;
			if (dir == -1 && v.X > -maxX) {
				v.X -= accX;
				if (v.X > maxX) {
					v.X -= accX;
				}
				else if (v.X > 0f) {
					v.X += accX * 0.5f;
				}
				if (v.X < -maxX) {
					v.X = -maxX;
				}
			}
			else if (dir == 1 && v.X < maxX) {
				v.X += accX;
				if (v.X < -maxX) {
					v.X += accX;
				}
				else if (v.X < 0f) {
					v.X -= accX * 0.5f;
				}
				if (v.X > maxX) {
					v.X = maxX;
				}
			}
			if (dirY == -1 && v.Y > -maxY) {
				v.Y -= accY;
				if (v.Y > maxY) {
					v.Y -= 0.05f * haste;
				}
				else if (v.Y > 0f) {
					v.Y += 0.03f * haste;
				}
				if (v.Y < -maxY) {
					v.Y = -maxY;
				}
			}
			else if (dirY == 1 && v.Y < maxY) {
				v.Y += accY;
				if (v.Y < -maxY) {
					v.Y += 0.05f * haste;
				}
				else if (v.Y < 0f) {
					v.Y -= 0.03f * haste;
				}
				if (v.Y > maxY) {
					v.Y = maxY;
				}
			}
		}

		/// <summary>Vanilla's way out of a dead end: after <see cref="StallTicks"/> ticks it checks its line to the target each
		/// tick and, until it has one, loops (down and back, then up and on) on <see cref="Wander"/>'s 600-tick clock.</summary>
		private void Stalled(Player target, float haste) {
			Stall++;
			if (Stall <= StallTicks) {
				return;
			}
			if (!target.wet && Collision.CanHit(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height)) {
				Stall = 0f;
			}
			if (Stall > StallReset) {
				Stall = 0f;
			}
			Wander++;
			float accX = WanderAccelX * haste, accY = WanderAccelY * haste, maxX = SpeedX * haste, maxY = SpeedY * haste;
			if (Wander > 0f) {
				if (NPC.velocity.Y < maxY) {
					NPC.velocity.Y += accY;
				}
			}
			else if (NPC.velocity.Y > -maxY) {
				NPC.velocity.Y -= accY;
			}
			if (Wander < -WanderHalf || Wander > WanderHalf) {
				if (NPC.velocity.X < maxX) {
					NPC.velocity.X += accX;
				}
			}
			else if (NPC.velocity.X > -maxX) {
				NPC.velocity.X -= accX;
			}
			if (Wander > WanderLoop) {
				Wander = -WanderLoop;
			}
		}

		private void Face() {
			if (Math.Abs(NPC.velocity.X) > 0.15f) {
				NPC.spriteDirection = Math.Sign(NPC.velocity.X);
			}
		}

		/// <summary>Server: detonates on the first living player it touches.</summary>
		private void CheckTouch() {
			Rectangle box = NPC.Hitbox;
			box.Inflate(TouchMargin, TouchMargin);
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && box.Intersects(player.Hitbox)) {
					Detonate();
					return;
				}
			}
		}

		/// <summary>Server: the blast, the invasion's credit while the Mech Army is here, and the bat is gone (no loot: it was
		/// spent). With the projectile array full it waits a tick rather than vanish harmlessly.</summary>
		private void Detonate() {
			int damage = ExpertStats.HostileProjectile(NPC, BlastDamage);
			if (!SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center, Vector2.Zero, ModContent.ProjectileType<BoombatBlast>(), damage,
				BlastKnockback, out _)) {
				return;
			}
			if (!EliteEffectsNPC.IsSummonedBat(NPC)) {
				MechArmyInvasion army = ModContent.GetInstance<MechArmyInvasion>();
				army.Credit(army.KillValue(Type));
			}
			NPC.life = 0;
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		/// <summary>Clients: the tick and the fuse's flare (faster the closer it is), sparks off the fuse, its glow in the dark.</summary>
		private void Effects(Player target) {
			if (flash > 0) {
				flash--;
			}
			Vector2 fuse = NPC.Center + new Vector2(-NPC.spriteDirection * 1f, -14f);
			Lighting.AddLight(fuse, flash > 0 ? 0.55f : 0.3f, flash > 0 ? 0.3f : 0.16f, 0.05f);
			if (Main.rand.NextBool(flash > 0 ? 3 : 9) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(fuse - new Vector2(2f), 4, 4, DustID.Torch, out Dust spark, 0f, 0f, 0, default, 0.6f)) {
				spark.noGravity = true;
				spark.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), Main.rand.NextFloat(-1.4f, -0.4f));
			}
			float distance = Vector2.Distance(target.Center, NPC.Center);
			if (distance > TickRange) {
				return;
			}
			if (--tickTimer <= 0) {
				float close = 1f - distance / TickRange;
				tickTimer = (int)MathHelper.Lerp(TickSlowest, TickFastest, close * close);
				flash = FlashTicks;
				SoundEngine.PlaySound(Tick with { Pitch = 0.6f + 0.3f * close }, NPC.Center);
			}
		}

		protected override int PickFrame() => R.Flap + (int)((Timer + NPC.whoAmI * 3) / FlapTicks) % R.FlapFrames;

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 12;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.Copper : DustID.Iron, out _);
			}
			if (NPC.life > 0) {
				return;
			}
			// Shot down before it reached anyone: a dud pop, no blast.
			SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.3f, Pitch = 0.5f }, NPC.Center);
			for (int i = 0; i < 6; i++) {
				if (SafeSpawn.TryNewDust(NPC.Center - new Vector2(8f), 16, 16, DustID.Smoke, out Dust smoke)) {
					smoke.velocity = Main.rand.NextVector2Circular(2f, 2f);
				}
			}
			foreach (string name in GoreNames) {
				if (Mod.TryFind(name, out ModGore gore)) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
						NPC.velocity * 0.5f + Main.rand.NextVector2Circular(3f, 3f), gore.Type, out _);
				}
			}
		}
	}
}
