using System;
using Cogpunk.Content.CogCultists.Items;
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
using Terraria.GameContent.Events;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.CogCultists.NPCs.CogHogRigData;

namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>
	/// The Cog-Hog, the Cog Cult's mechanical boar (0.72.0, user, 2026-12-24: "add a new enemy to the hallow biome called "Cog-Hog" a
	/// player sized mechanical hog that rams at the player. as it is a creation of the cog cult it should drop 1-2 enchanted cogs 50% of
	/// the time. same rarity as unicorn"). It trots after its target, but keeps <see cref="RunUp"/> between them, backing off if they come
	/// closer: it needs the run. With them about level with it and in sight within <see cref="RamRange"/> it plants itself, lowers its tusks and scrapes the ground while the gear on its back spins up (<see
	/// cref="PawTicks"/> ticks: the telegraph), then rams straight at them, up to <see cref="RamSpeed"/>. It never turns in a ram: a jump
	/// or a step aside clears it. It hops what it can (<see cref="HopTiles"/> tiles); a wall leaves it dazed, open to anything, for <see
	/// cref="DazedTicks"/>. Whoever it catches is hit for <see cref="RamDamage"/> and tossed up off its tusks.
	/// <para>Anchor: the Unicorn, which shares its ground (decompiled <c>NPC.SetDefaults</c> 86: 400 life, 65 damage, 30 defense in
	/// Classic) and, as asked, its odds (<see cref="SpawnChance"/>).</para>
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the ram's direction (locked by the server with the state change),
	/// <c>ai[3]</c> the wait before the next; the server decides; every side runs the movement and sets the contact damage from the
	/// synced state (each client checks its own player's contact).</para>
	/// </summary>
	public class CogHog : GridWalkerNPC
	{
		private enum Phase { Trot, Paw, Ram, Skid, Dazed }

		public const int Life = 800, TouchDamage = 84, RamDamage = 136, Defense = 30;      // Expert; the Unicorn: 800, 130, 30
		public const int Width = 52, Height = 40;
		public const float KnockbackResist = 0.3f;
		public const float TrotSpeed = 2.4f, TrotAccel = 0.10f, JumpSpeed = 7.4f;
		public const int PawTicks = 36;
		public const float RamSpeed = 12f, RamAccel = 0.8f;
		public const float RamRange = 32f * 16f, RamHeight = 5f * 16f;
		public const float Overshoot = 9f * 16f;
		/// <summary>The run it wants before a ram; closer than that it backs off first (for <see cref="CorneredTicks"/> at most: then it
		/// rams from where it is, whatever keeps it from a run: a wall, a rise it loses sight behind).</summary>
		public const float RunUp = 11f * 16f, HoldBand = 4f * 16f;
		public const int CorneredTicks = 100;
		public const int RamMaxTicks = 90, SkidTicks = 26, DazedTicks = 80, Wait = 45;
		public const float CrashSpeed = 5f;
		/// <summary>The tallest thing it hops over in a ram, tiles; anything taller is a wall.</summary>
		public const int HopTiles = 3;
		public const float HopSpeed = 7.6f;
		/// <summary>Ticks a hop takes to rise over two and three tiles (<see cref="HopSpeed"/> against vanilla's 0.3 of gravity).</summary>
		private const int RiseTwo = 6, RiseThree = 9;
		public const float TossSpeed = 9f, RamKnockback = 1.5f;
		public const int CogDropOneIn = 2, CogMin = 1, CogMax = 2;
		/// <summary>Of ten things that spawn on hallowed ground by day, one is a Unicorn.</summary>
		public const float UnicornOdds = 0.1f;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GoreNames = { "CogHog_GoreHead", "CogHog_GoreGear", "CogHog_GoreLeg", "CogHog_GoreLeg" };

		private Phase CurrentPhase => (Phase)State;
		private ref float RamDir => ref NPC.ai[2];
		private ref float WaitLeft => ref NPC.ai[3];
		private float targetX;
		private int cornered;                                      // server: ticks it has been ready to ram
		private float clock;                                       // px of the current gait's turn (visual)

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int Columns => R.Columns;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.TheHallow;

		private bool Ramming => CurrentPhase == Phase.Ram;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			far = near = glow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Mechanical[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;   // a machine
		}

		public override void SetDefaults() {
			Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, TouchDamage, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.value = 1000f;                                     // the Unicorn's
			NPC.aiStyle = -1;
		}

		/// <summary>
		/// "Same rarity as unicorn": the Unicorn's own rule (decompiled <c>NPC.SpawnNPC</c>). In Hardmode, out of water and no deeper than
		/// the dirt layer, on hallowed grass, pearlstone, hallowed ice or pearlsand, vanilla makes 1 in 10 of what spawns a Unicorn (the
		/// rest are Pixies), twice the try with a Water Candle, half as often at night (Gastropods) and on pearlsand (Light Mummies). A
		/// modded spawn weighs against vanilla's whole pool as 1, so the same number gives the same odds: as many of these as of those.
		/// </summary>
		public override float SpawnChance(NPCSpawnInfo info) {
			Player player = info.Player;
			if (!Main.hardMode || player == null || info.Water || info.Invasion || info.Sky || info.PlayerInTown || info.SpawnTileY > Main.rockLayer) {
				return 0f;
			}
			if (info.SpawnTileType is not (TileID.HallowedGrass or TileID.Pearlstone or TileID.HallowedIce or TileID.Pearlsand)) {
				return 0f;
			}
			bool surface = info.SpawnTileY <= Main.worldSurface;
			if (player.ZoneDungeon || player.ZoneMeteor || player.ZoneTowerSolar || player.ZoneTowerVortex || player.ZoneTowerNebula
				|| player.ZoneTowerStardust || (DD2Event.Ongoing && player.ZoneOldOneArmy)
				|| (surface && (Main.dayTime ? Main.eclipse : Main.pumpkinMoon || Main.snowMoon))) {
				return 0f;                                         // vanilla sends something else then
			}
			float odds = player.ZoneWaterCandle ? 1f - (1f - UnicornOdds) * (1f - UnicornOdds) : UnicornOdds;
			if (!Main.dayTime) {
				odds *= 0.5f;
			}
			if (info.SpawnTileType == TileID.Pearlsand) {
				odds *= 0.5f;
			}
			return odds;
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<EnchantedCog>(), CogDropOneIn, CogMin, CogMax));
		}

		protected override void UpdateState() {
			if (WaitLeft > 0f) {
				WaitLeft--;
			}
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = target != null ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			// contact from the synced state, on every side (defDamage holds the mode-scaled touch)
			NPC.damage = Ramming ? (int)MathF.Round(NPC.defDamage * (RamDamage / (float)TouchDamage)) : CurrentPhase == Phase.Dazed ? 0 : NPC.defDamage;
			NPC.knockBackResist = Ramming ? 0f : KnockbackResist;      // nothing stops it once it has started
			switch (CurrentPhase) {
				case Phase.Paw:
					Run(0, 0f, 0.4f, JumpSpeed);
					NPC.direction = NPC.spriteDirection = dir;
					if (IsAuthority && Timer >= PawTicks) {
						RamDir = dir;
						ChangeState((int)Phase.Ram);
					}
					break;
				case Phase.Ram:
					Ram(target);
					break;
				case Phase.Skid:
					NPC.velocity.X *= 0.89f;
					if (IsAuthority && Timer >= SkidTicks) {
						WaitLeft = Wait;
						ChangeState((int)Phase.Trot);
					}
					break;
				case Phase.Dazed:
					NPC.velocity.X *= 0.85f;
					if (IsAuthority && Timer >= DazedTicks) {
						WaitLeft = Wait;
						ChangeState((int)Phase.Trot);
					}
					break;
				default:
					float gap = Math.Abs(dx);
					bool clear = target != null && gap < RamRange && Math.Abs(target.Bottom.Y - NPC.Bottom.Y) < RamHeight
						&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height);
					// towards them until it could ram them; then back for a run, or standing off
					int step = target == null ? 0 : !clear || gap > RunUp + HoldBand ? dir : gap < RunUp ? -dir : 0;
					Run(step, TrotSpeed, TrotAccel, JumpSpeed);
					FaceMotion(dir);
					if (!IsAuthority) {
						break;
					}
					cornered = target != null && WaitLeft <= 0f ? cornered + 1 : 0;       // ready, and still no room for a run
					if (clear && Grounded && WaitLeft <= 0f && (gap >= RunUp || cornered >= CorneredTicks)) {
						NPC.direction = NPC.spriteDirection = dir;
						cornered = 0;
						ChangeState((int)Phase.Paw);
					}
					break;
			}
			if (!Main.dedServ) {
				Effects();
			}
		}

		/// <summary>Straight along the locked direction. It hops low things; a wall at speed dazes it; past its target (where they stood as
		/// it set off) by <see cref="Overshoot"/>, out of time, or having caught someone, it skids to a stop (server).</summary>
		private void Ram(Player target) {
			int dir = RamDir >= 0f ? 1 : -1;
			if (Timer == 1f) {
				targetX = target != null ? target.Center.X : NPC.Center.X + dir * RamRange;
			}
			NPC.direction = NPC.spriteDirection = dir;
			NPC.velocity.X = dir > 0 ? Math.Min(RamSpeed, NPC.velocity.X + RamAccel) : Math.Max(-RamSpeed, NPC.velocity.X - RamAccel);
			Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
			int rise = Obstacle(dir, out float away);
			if (Grounded && rise is > 1 and <= HopTiles && away <= Math.Abs(NPC.velocity.X) * (rise == 2 ? RiseTwo : RiseThree) + 8f) {
				NPC.velocity.Y = -HopSpeed;
			}
			if (!IsAuthority) {
				return;
			}
			if (NPC.collideX && Math.Abs(NPC.oldVelocity.X) > CrashSpeed && HeightAt(FrontColumn(dir), FeetRow, 0) >= HopTiles) {
				NPC.velocity = new Vector2(-dir * 3f, -3f);            // it bounces off
				ChangeState((int)Phase.Dazed);
				return;
			}
			bool past = dir > 0 ? NPC.Center.X > targetX + Overshoot : NPC.Center.X < targetX - Overshoot;
			if (past || Timer >= RamMaxTicks || Caught()) {
				ChangeState((int)Phase.Skid);
			}
		}

		private int FeetRow => (int)((NPC.Bottom.Y - 2f) / 16f);

		/// <summary>The column of tiles its nose is about to touch.</summary>
		private int FrontColumn(int dir) => (int)((NPC.Center.X + dir * (NPC.width * 0.5f + 4f)) / 16f);

		/// <summary>How many tiles the ground of column <paramref name="x"/> stands over <paramref name="feet"/>, searched from
		/// <paramref name="from"/> tiles up to <see cref="HopTiles"/> + 1 more (bounds-checked).</summary>
		private static int HeightAt(int x, int feet, int from) {
			int high = from;
			for (int k = from; k <= from + HopTiles; k++) {
				if (!TileSafety.TryGetTile(x, feet - k, out Tile tile)) {
					break;
				}
				if (tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType]) {
					high = k + 1;
				}
			}
			return high;
		}

		/// <summary>
		/// The first thing in its way that is no slope or single step: how much higher than the ground before it, in tiles (<see
		/// cref="HopTiles"/> + 1: a wall), and how far off, px. 0: a clear run. Eight columns of at most four tiles, every side alike.
		/// </summary>
		private int Obstacle(int dir, out float away) {
			int first = FrontColumn(dir), feet = FeetRow, ground = 0;
			away = 0f;
			for (int k = 0; k < 8; k++) {
				int high = HeightAt(first + dir * k, feet, Math.Max(0, ground));
				if (high - ground > 1) {
					away = k * 16f;
					return Math.Min(high - ground, HopTiles + 1);
				}
				ground = high;
			}
			return 0;
		}

		/// <summary>Server: a player on its tusks (their hitbox as the server has it, a little slack): vanilla works the hit itself out on
		/// that player's own client.</summary>
		private bool Caught() {
			Rectangle box = NPC.Hitbox;
			box.Inflate(4, 4);
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && box.Intersects(player.Hitbox)) {
					return true;
				}
			}
			return false;
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (Ramming) {
				modifiers.Knockback *= RamKnockback;
				modifiers.HitDirectionOverride = RamDir >= 0f ? 1 : -1;
			}
		}

		/// <summary>The struck player's own client, after vanilla's knockback: up off its tusks.</summary>
		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			if (!Ramming) {
				return;
			}
			if (!target.noKnockback && !target.dead) {
				target.velocity.Y = Math.Min(target.velocity.Y, -TossSpeed * target.gravDir);
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.4f, Volume = 0.9f, MaxInstances = 2 }, target.Center);
			}
		}

		/// <summary>Clients: the runes' light, the snorts and the scraping of the telegraph, the ram's sparks, the crash.</summary>
		private void Effects() {
			int face = NPC.direction == 0 ? -1 : NPC.direction;
			Vector2 gear = NPC.Bottom + new Vector2(R.GearX * -face, R.GearY);
			Vector2 snout = NPC.Bottom + new Vector2(R.SnoutX * -face, R.SnoutY);
			bool hot = CurrentPhase is Phase.Paw or Phase.Ram;
			Lighting.AddLight(gear, hot ? 0.55f : 0.22f, hot ? 0.30f : 0.12f, 0.05f);
			switch (CurrentPhase) {
				case Phase.Paw:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item34 with { Pitch = -0.3f, Volume = 0.7f, MaxInstances = 2 }, snout);        // a snort of steam
					}
					if (Timer % 10f == 1f) {
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.5f + Timer / PawTicks, Volume = 0.45f, MaxInstances = 3 }, gear);   // the gear spins up
					}
					if (Timer % 12f == 8f) {
						SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.2f, Volume = 0.6f, MaxInstances = 3 }, NPC.Bottom);
						Spit(NPC.Bottom + new Vector2(face * 14f, -4f), DustID.Dirt, 3, new Vector2(-face * 2.5f, -2f), 1f, false);
					}
					if (Timer % 12f < 4f) {
						Spit(snout, DustID.Smoke, 1, new Vector2(face * 2.4f, 0.6f), 1.2f, true);
					}
					if (Timer % 3f == 0f) {
						Spit(gear + new Vector2(0f, -16f), DustID.Torch, 1, new Vector2(-face * 3f, -1.5f), 1.1f, true);
					}
					break;
				case Phase.Ram:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.DD2_OgreHurt with { Pitch = 0.75f, Volume = 0.6f, MaxInstances = 2 }, NPC.Center);   // a squeal
						SoundEngine.PlaySound(SoundID.Item74 with { Pitch = 0.2f, Volume = 0.5f, MaxInstances = 2 }, NPC.Center);
					}
					if (Timer % 2f == 0f) {
						Spit(gear + new Vector2(-face * 6f, -14f), DustID.Torch, 1, new Vector2(-face * 4f, -1f), 1.3f, true);
					}
					if (Grounded && Timer % 3f == 0f) {
						Spit(NPC.Bottom - new Vector2(face * 12f, 4f), DustID.Smoke, 1, new Vector2(-face * 1.5f, -1f), 1.1f, true);
					}
					break;
				case Phase.Skid:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item55 with { Pitch = -0.2f, Volume = 0.4f, MaxInstances = 2 }, NPC.Bottom);
					}
					if (Grounded && Timer % 3f == 0f && Math.Abs(NPC.velocity.X) > 1f) {
						Spit(NPC.Bottom + new Vector2(face * 18f, -4f), Timer % 6f == 0f ? DustID.Torch : DustID.Smoke, 1, new Vector2(NPC.velocity.X * 0.4f, -1.5f), 1.1f, false);
					}
					break;
				case Phase.Dazed:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.6f, Volume = 1f }, snout);
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.1f, Volume = 0.5f }, snout);
						Spit(snout, DustID.Torch, 8, new Vector2(-face * 2f, -2f), 1.3f, false);
						Spit(snout, DustID.Smoke, 6, new Vector2(-face, -1f), 1.4f, true);
					}
					if (Timer % 8f == 0f) {
						Spit(NPC.Top + new Vector2(face * 10f, 4f), DustID.Smoke, 1, new Vector2(0f, -1.2f), 1.1f, true);
					}
					break;
			}
		}

		private static void Spit(Vector2 at, int type, int count, Vector2 velocity, float scale, bool floats) {
			for (int k = 0; k < count; k++) {
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, type, out Dust d)) {
					d.velocity = velocity + Main.rand.NextVector2Circular(1.2f, 1.2f);
					d.noGravity = floats;
					d.scale = scale;
				}
			}
		}

		/// <summary>The frame: gaits by the ground covered, so its planted feet hold; visual only.</summary>
		protected override int PickFrame() {
			float moved = Math.Abs(NPC.velocity.X);
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Paw:
					return R.Paw + t / 4 % R.PawFrames;
				case Phase.Ram:
					if (!Grounded) {
						return R.Ram + 2;                              // stretched out, off the ground
					}
					clock = (clock + moved) % R.RamCycle;
					return R.Ram + (int)(clock * R.RamFrames / R.RamCycle) % R.RamFrames;
				case Phase.Skid:
					return R.Skid + t / 5 % R.SkidFrames;
				case Phase.Dazed:
					return R.Dazed + t / 8 % R.DazedFrames;
			}
			if (!Grounded) {
				return R.Air;
			}
			if (moved > 0.2f) {
				clock = (clock + moved) % R.TrotCycle;
				return R.Trot + (int)(clock * R.TrotFrames / R.TrotCycle) % R.TrotFrames;
			}
			return R.Idle + (int)((Main.GameUpdateCount / 10 + (uint)NPC.whoAmI) % R.IdleFrames);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 20;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.Torch : DustID.Copper, out _);
			}
			if (NPC.life > 0) {
				return;
			}
			foreach (string name in GoreNames) {
				if (Mod.TryFind(name, out ModGore gore)) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
						NPC.velocity * 0.5f + Main.rand.NextVector2Circular(3f, 3f) - Vector2.UnitY, gore.Type, out _);
				}
			}
		}
	}
}
